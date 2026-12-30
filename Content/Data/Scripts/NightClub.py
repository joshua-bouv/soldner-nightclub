# NightClub.py - the club: its parts, the real lights, the dancers.
# The pictures, beams, lasers, fog, fire and sparks move by themselves (Effects/nc*.txt).
import math, random
import MsgSys, Net, Property, DI, sgp, default, GameUnitSoldier, Sound
import NightClubVisitors
from NightClubData import PARTS, SOLIDS, GUESTS
from default import LOG

BEAT = 60000.0 / 140			# ms; the shaders use the same clock and tempo, the music too
LEAD = 120.0				# ms from starting the music to hearing its first beat
FLOOR = 0.012				# the club stands 12 cm above the ground
LIGHTS = 5				# real lights; the game has 8 and needs 3 itself
GROUP = "L"				# the club's gesture group in Gestures.xml
DANCES = "ABCDEFG"			# H clap, I wave, J breakdance
BODIES = [ "Body_CombatSuit", "Body_Medic", "Body_Sniper", "Body_Swat", "Body1" ]

# what the show does: (beat of the song, look)
CALM, GROOVE, PEAK, DARK, DROP = range(5)
HALLCUES = [ (0, GROOVE), (48, CALM), (62, DARK), (64, DROP), (68, PEAK), (128, DROP), (132, PEAK), (192, CALM), (222, DARK), (224, DROP), (228, GROOVE), (320, CALM), (336, GROOVE) ]
BARCUES = [ (0, GROOVE), (108, CALM), (160, GROOVE) ]
DIM = (0.6, 1.0, 1.2, 0.15, 1.0)	# the real lights in each look

club = None


def Look(cues, beat) :
	look = GROOVE
	for at, what in cues :
		if beat >= at :
			look = what
	return look


def Hue(h, v = 1.0) :
	h = (h % 1.0) * 6
	c = []
	for o in (0, 4, 2) :
		c.append(int(255 * v * max(0.0, min(1.0, abs((h + o) % 6 - 3) - 1))))
	return (c[0] << 16) | (c[1] << 8) | c[2]


def Clamp(v) :
	return max(0.0, min(1.0, v))


def Zone(x, y, z) :
	# the room a point is in; metres from the middle of the main hall
	if abs(x) < 20.3 and -14.3 < z < 40.3 and y > -1 :
		if y > 9.9 :
			return "roof"
		if z < 14.3 :
			return "hall"
		if y < 4.7 :
			return ("foyer", "tunnel")[z < 28.3]
		return ("landing", "bar")[x < 11.8]
	if y > 9.9 and abs(x) < 20.3 and 40 < z < 44.6 :
		return "roof"
	if abs(x) < 2.3 and 40 < z < 44.3 and -1 < y < 4 :
		return "foyer"
	return "street"


class Music :
	# Every room's music plays all the time, the room decides how loud each is.
	# sound, length in ms, starts on a bar line
	# LATE: the same from bar 4 on. The songs start on an 8 bar line of the lights
	LATE = { "club_in" : "club_in_b", "club_out" : "club_out_b" }
	TRACKS = [ ("club_in", 352 * BEAT, 1), ("club_out", 352 * BEAT, 1), ("club_load", 192 * BEAT, 1), ("club_roof", 201000.0, 0) ]

	def __init__(self) :
		folder = MsgSys.GetFolderID("\\Sound\\Sounds")
		self.config = MsgSys.GetPropertyID(MsgSys.GetFolderID("\\Config"), "Config")
		self.sounds = [ MsgSys.GetPropertyID(folder, t[0]) for t in self.TRACKS ]
		self.late = [ self.LATE.has_key(t[0]) and MsgSys.GetPropertyID(folder, self.LATE[t[0]]) for t in self.TRACKS ]
		self.ids = [ None ] * len(self.TRACKS)
		self.starts = [ None ] * len(self.TRACKS)
		self.next = [ None ] * len(self.TRACKS)
		self.skip = [ 0 ] * len(self.TRACKS)
		self.level, self.nudge = (0.0, 0.0, 0.0, 0.0), 0


	def Levels(self, zone, x, y, z) :
		# main hall, main hall through the wall, The Loading Bar, roof
		if zone == "hall" :
			return (1.0, 0.0, 0.0, 0.0)
		if zone == "tunnel" :
			near = Clamp((28.3 - z) / 14)
			return (near * near, 1 - 0.7 * near, 0.0, 0.0)
		if zone == "foyer" :
			return (0.0, 0.8, 0.0, 0.0)
		if zone == "landing" :
			near = Clamp(1 - math.hypot(x - 14.5, z - 14.3) / 9)
			bar = Clamp(1 - math.hypot(x - 12, z - 27.5) / 9)
			return (0.7 * near, 0.5 * (1 - near), 0.7 * bar, 0.0)
		if zone == "bar" :
			return (0.0, 0.1, 1.0, 0.0)
		if zone == "roof" :
			return (0.0, 0.2, 0.0, 1.0)
		away = math.hypot(max(0, abs(x) - 20), max(0, -14 - z, z - 44))
		return (0.0, 0.9 * Clamp(1 - away / 150), 0.0, 0.15 * Clamp(1 - away / 60))


	def Tick(self, now, zone, x, y, z) :
		for i in range(len(self.TRACKS)) :
			name, length, onbar = self.TRACKS[i]
			if self.next[i] is None :
				self.next[i] = now
				if onbar :
					line = int((now + LEAD) / (16 * BEAT)) + 1
					self.skip[i] = line % 2 * 16 * BEAT
					if self.skip[i] and not self.late[i] :
						line, self.skip[i] = line + 1, 0
					self.next[i] = line * 16 * BEAT - LEAD
			if now >= self.next[i] - 32 :		# the tick closest to it
				self.ids[i] = Sound.Play2D(self.skip[i] and self.LATE[name] or name)
				self.starts[i] = self.next[i] + LEAD - self.skip[i]
				self.next[i] += length - self.skip[i]
				self.skip[i] = 0
			elif self.ids[i] is not None and now < self.next[i] - 1000 and not Sound.IsPlaying(self.ids[i]) :
				self.next[i] = None			# the game was paused
				self.ids[i] = None
		want = tuple([ int(l * 20 + 0.5) / 20.0 for l in self.Levels(zone, x, y, z) ])
		if want != self.level :
			self.level = tuple([ (w, l + max(-0.2, min(0.2, w - l)))[abs(w - l) > 0.21] for l, w in zip(self.level, want) ])
			self.SetLevels()
		elif self.nudge :
			self.SetLevels()


	def SetLevels(self) :
		for pid, level in zip(self.sounds, self.level) + [ (p, l) for p, l in zip(self.late, self.level) if p ] :
			s = Property.CAccess(pid)
			s.Lock()
			s.volume = level
			s.Unlock()
		# moving the volume slider makes playing sounds take their new level
		c = Property.CAccess(self.config)
		c.Lock()
		if self.nudge :
			c.SoundConfig.EffectsVolume = self.slider
		else :
			self.slider = c.SoundConfig.EffectsVolume
			c.SoundConfig.EffectsVolume = self.slider + 0.0001
		c.Unlock()
		self.nudge = not self.nudge


class Club :

	def __init__(self, x, z, areax, areaz, show = 1) :
		# x, z: middle of the hall; areax, areaz: middle of the game area, where the scene's zero is
		# show 0: only the walls and floors (a server)
		self.x, self.y, self.z = x, sgp.HeightAt(x, z) + FLOOR, z
		self.ax, self.az = areax, areaz
		self.objects, self.lights, self.dancers, self.guests = [], [], [], 0
		self.inside = self.zone = self.look = self.visitors = None
		self.show = show
		self.config = MsgSys.GetPropertyID(MsgSys.GetFolderID("\\Config"), "Config")
		self.scene = MsgSys.GetFolderID("\\Scenegraph\\Scene")
		self.sun = MsgSys.GetPropertyID(self.scene, "Sun")
		self.sun2 = MsgSys.GetPropertyID(self.scene, "Sun2")
		self.hidden, self.places = {}, {}
		if show :
			self.music = Music()
		for mesh, at in (PARTS, [])[not show] :
			self.places[mesh] = (self.Object(mesh, 0, at), self.y + at[1] * 0.1)
			self.objects.append(self.places[mesh][0])
		for at, size, turn in SOLIDS :
			self.objects.append(self.Object("nc_box", 1, at, size, turn))
		for i in range((0, LIGHTS)[show]) :
			self.lights.append(self.Light("ClubLight%d" % i))
		LOG("NIGHTCLUB: built, %d objects" % len(self.objects))


	def Remove(self) :
		for pid in self.objects :
			Property.Delete(pid)
		for pid in self.lights :
			l = Property.CAccess(pid, DI.T_LIGHT)
			l.Lock()
			l.Enable = 0
			l.Unlock()
		self.objects, self.lights, self.dancers = [], [], []
		if self.inside :
			self.Weather(1)
		LOG("NIGHTCLUB: removed")


	def Weather(self, on) :
		c = Property.CAccess(self.config)
		c.Lock()
		c.RenderWeather = on
		c.Unlock()


	def Object(self, mesh, solid, at, size = (1, 1, 1), turn = (0, 0, 0, 1)) :
		pid = Property.Create(self.scene, "Club_%s_%d" % (mesh, len(self.objects)), DI.T_SGP3DOBJECT)
		o = Property.CAccess(pid, DI.T_SGP3DOBJECT)
		o.Lock()
		o.flags = (2, 0)[solid]
		o.MeshID = MsgSys.GetPropertyID(MsgSys.GetFolderID("\\Scenegraph\\Data\\Mesh"), mesh)
		o.LastMeshID = 0
		o.Scale.x, o.Scale.y, o.Scale.z = [ float(v) for v in size ]
		o.Position.x = self.x + at[0] * 0.1
		o.Position.y = self.y + at[1] * 0.1
		o.Position.z = self.z + at[2] * 0.1
		o.Rotation.x, o.Rotation.y, o.Rotation.z, o.Rotation.w = [ float(v) for v in turn ]
		o.opacity = 1.0
		o.Unlock()
		o = Property.CAccess(pid, DI.T_SGP3DOBJECT)
		o.Lock()
		o.opacity = 1.0
		o.Unlock()
		return pid


	def Look(self, zone, now) :
		# where the song of this room is
		i = (0, 2)[zone == "bar"]
		start = self.music.starts[i]
		if start is None or zone == "roof" :
			return GROOVE
		return Look((HALLCUES, BARCUES)[zone == "bar"], (now + 40 - start) / BEAT)


	def Show(self, zone, look) :
		# lasers and haze go through walls and floors, so only the rooms that can see them show them
		lit, full = look != DARK, look in (PEAK, DROP)
		lasers = lit and look != CALM
		deep = zone in ("hall", "tunnel", "bar")
		hall = zone in ("hall", "tunnel", "landing")
		for mesh, on in (("nc_night", deep), ("nc_laser", hall and lasers), ("nc_dots", hall), ("nc_haze", hall), ("nc_beam", hall and lit), ("nc_spot", not hall or lit),
				("nc_spark", not hall or lasers), ("nc_flame", not hall or full), ("nc_co2", not hall or full),
				("nc_b_laser", zone == "bar" and lasers), ("nc_b_beam", zone in ("bar", "landing") and lit), ("nc_b_haze", zone in ("bar", "landing")),
				("nc_r_beam", zone in ("roof", "street")), ("nc_blinder", hall and look == DROP), ("nc_confetti", hall and full),
				("nc_fireworks", zone in ("roof", "street"))) :
			if not self.places.has_key(mesh) :
				continue
			if self.hidden.get(mesh, 0) == (not on) :
				continue
			self.hidden[mesh] = not on
			pid, y = self.places[mesh]
			o = Property.CAccess(pid, DI.T_SGP3DOBJECT)
			o.Lock()
			o.Position.y = y - (0, 20)[not on]
			o.Unlock()


	def Light(self, name) :
		# made once, then reused
		return MsgSys.GetPropertyID(self.scene, name) or Property.Create(self.scene, name, DI.T_LIGHT)


	def SetLight(self, pid, x, y, z, colour, bright, reach) :
		l = Property.CAccess(pid, DI.T_LIGHT)
		l.Lock()
		l.Type = 1
		l.Diffuse = colour
		l.Ambient = 0
		l.Specular = 0
		l.Position.x = self.x + x * 0.1 - self.ax
		l.Position.y = self.y + y * 0.1
		l.Position.z = self.z + z * 0.1 - self.az
		l.Direction.x, l.Direction.y, l.Direction.z = 0.0, -1.0, 0.0
		l.Range = reach * 0.1
		l.FallOff = 1.0
		# brightness 1 at half the reach, more below it
		l.Att0 = 0.25 / bright
		l.Att1 = 0.0
		l.Att2 = 3.0 / (bright * reach * reach * 0.01)
		l.Enable = 1
		l.Unlock()


	def Guest(self, x, y, z, roty, body) :
		pid = GameUnitSoldier.Create("Soldier", self.x + x * 0.1, self.y + y * 0.1 + 0.02, self.z + z * 0.1, roty,
			"ClubGuest_%d" % self.guests, 0, 0, 1)	# 1: at this height, not on the ground
		self.guests += 1
		GameUnitSoldier.ShowSoldier(pid)
		GameUnitSoldier.DressSoldier(pid, body)
		if not self.show :		# a server: send this soldier to the players
			so = Property.CAccess(pid)
			Net.AddNetProperty(so.SoldierCtrlID, Net.localClient, 125)
			Net.AddNetProperty(so.ShotHelperID, Net.localClient, Net.reliableOnly)
			Net.AddNetProperty(pid, Net.localClient, Net.reliableOnly)
		return pid


	def Crowd(self) :
		random.seed(5)
		for x, y, z, way, what in GUESTS :
			body = random.choice(BODIES)
			if what :
				body = { "DJ" : "Body_CombatSuit", "BAR" : "Body_Medic", "STAFF" : "Body_Swat", "QUEUE" : body }[what]
			place = (x, y, z, way, body)
			# soldier, next move at, who, last three moves, place
			self.dancers.append([ self.Guest(*place), 0, what, "", place ])
		LOG("NIGHTCLUB: %d guests" % len(self.dancers))
		self.visitors = NightClubVisitors.Visitors(self)


	def Dance(self, now) :
		if self.visitors :
			self.visitors.Tick(now)
		for d in self.dancers :
			if now < d[1] :
				continue
			d[1] = now + random.uniform(11000, 14000)
			if not MsgSys.PropertyExists(d[0]) or GameUnitSoldier.IsDead(d[0]) :	# shot: someone else comes in
				if MsgSys.PropertyExists(d[0]) :
					Property.Delete(d[0])
				d[0] = self.Guest(*d[4])
				continue
			moves = { "DJ" : "AHIC", "BAR" : "HIHI", "STAFF" : "I", "QUEUE" : "HI" }.get(d[2], DANCES)
			if not d[2] and random.random() < 0.08 :
				moves = "J"			# breakdance
			if d[2] == "STAFF" and random.random() < 0.7 :
				continue
			if len(moves) > 3 :
				moves = [ m for m in moves if m not in d[3] ] or moves
			key = random.choice(moves)
			d[3] = d[3][-2:] + key
			self.Move(d[0], key)


	def Move(self, pid, key) :
		# a dance move: a letter of the club's gestures
		s = Property.CAccess(pid)
		s.Lock()
		s.Gesture = ((ord(GROUP) - 64) << 8) | (ord(key) - 64)
		s.GestureTrigger = (s.GestureTrigger + 1) & 0xff
		s.Unlock()


	def Lights(self, zone, beat, look) :
		# The game has 8 real lights in all, so all of the club's go to the room the player is in.
		# x, y, z, colour, brightness, reach
		pulse = (1.0 - 0.6 * (beat % 1.0)) * DIM[look]
		bar = int(beat / 4)
		slow = beat / 64.0
		turn = [ beat / 16 * 2 * math.pi + i * math.pi / 2 for i in range(4) ]
		if zone == "hall" :
			l = [ (9 * math.cos(turn[i]), 5.5, 8 * math.sin(turn[i]), Hue(bar * 0.27 + i * 0.25), 1.3 * pulse, 14) for i in range(4) ]
			if look == DROP :		# the blinders (Effects/ncgl.txt)
				return l + [ (0, 7.5, -4, 0xfff0d0, 0.2 + 5.0 * (1 - beat % 1.0) ** 2, 26) ]
			# flames every 2 bars (same formula as Effects/ncfr.txt)
			f = (beat / 8 + 0.5) % 1.0
			if f < 0.2 and look == PEAK :
				return l + [ (0, 4, -6, 0xff8830, 3.0 * (1 - f / 0.2), 22) ]
			return l + [ (0, 6.5, -11, Hue(bar * 0.27 + 0.6), 0.9 * pulse, 12) ]
		if zone == "tunnel" :
			l = [ (0, 2.6, z, Hue(slow + z * 0.075), 1.1, 6) for z in (17, 21.5, 26) ]
			return l + [ (0, 5, 6, Hue(bar * 0.27), 1.3 * pulse, 14), (0, 3.6, 34, 0xb060ff, 1.0, 9) ]
		if zone == "foyer" :
			return [ (-8, 3.4, 34, 0xc070ff, 1.1, 10), (2, 3.6, 36.4, 0xffb070, 1.2, 9), (11, 3.4, 34, 0xc070ff, 1.0, 10),
				(18, 4, 34, 0xff60a0, 1.0, 8), (0, 2.6, 26, Hue(slow), 1.1, 7) ]
		if zone == "landing" :
			return [ (14.5, 8.6, 18, 0x60a0ff, 1.1, 9), (14.5, 8.6, 27, 0xff60c0, 1.1, 9), (14.5, 8.6, 36, 0x60a0ff, 1.1, 9),
				(5, 8, 28, Hue(bar * 0.27), 1.2 * pulse, 11), (14.5, 7, 10, Hue(bar * 0.27 + 0.5), 1.2 * pulse, 12) ]
		if zone == "bar" :
			l = [ (1.5 + 6 * math.cos(turn[i]), 8.4, 28 + 5 * math.sin(turn[i]), Hue(bar * 0.27 + i * 0.25), 1.2 * pulse, 9) for i in range(4) ]
			return l + [ (1.5, 7.5, 21.5, 0x50ffb0, 1.0 * pulse, 8) ]
		if zone == "roof" :
			return [ (-8, 13.6, 26, 0xffb070, 1.8, 15), (8, 13.6, 26, 0xffa0c0, 1.8, 15), (0, 13.6, 35, 0xffb070, 1.7, 15),
				(0, 13, 18, Hue(bar * 0.27), 1.3 * pulse, 10), (-17, 12.6, 29, 0xff80ff, 1.0, 8) ]
		return [ (0, 3.0, 47.5, 0xffd0a0, 1.3, 9), (-12.5, 1.5, 45.5, 0x9050ff, 1.5, 11), (12.5, 1.5, 45.5, 0x9050ff, 1.5, 11),
			(0, 7.5, 47.5, Hue(beat / 64 + 0.9), 1.2, 12), (0, 3, 34, 0xff90d0, 1.2, 10) ]


	def Tick(self, now, x, y, z) :
		# x, y, z: where the player looks from
		x, y, z = (x - self.x) * 10, (y - self.y) * 10, (z - self.z) * 10
		beat = now / BEAT
		zone = Zone(x, y, z)
		self.music.Tick(now, zone, x, y, z)
		look = self.Look(zone, now)
		for pid, l in zip(self.lights, self.Lights(zone, beat, look)) :
			self.SetLight(pid, *l)
		inside = zone in ("hall", "tunnel", "bar")
		if zone != self.zone :
			LOG("NIGHTCLUB: player in %s" % zone)
		if (zone, look) != (self.zone, self.look) :
			self.zone, self.look = zone, look
			self.Show(zone, look)
		if inside != self.inside :
			self.inside = inside
			self.Weather((1, 0)[inside])		# off: no sky
		if inside :
			# the two suns light the people
			bar = int(beat / 4)
			if zone in ("hall", "bar") :
				k = min(1.0, DIM[look] + 0.1)
				a, b = Hue(bar * 0.27, k * (0.85 - 0.5 * (beat % 1.0))), Hue(bar * 0.27 + 0.45, k * 0.55)
			else :
				a, b = Hue(beat / 64, 0.6), Hue(beat / 64 + 0.4, 0.5)
			for pid, colour in ((self.sun, a), (self.sun2, b)) :
				s = Property.CAccess(pid, DI.T_LIGHT)
				s.Lock()
				s.Diffuse = colour
				s.Ambient = 0x0c0a12
				s.Unlock()
		self.Dance(now)
