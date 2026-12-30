# NightClub.py - the club: its parts, the real lights, the dancers.
# The pictures, beams, lasers, fog, fire and sparks move by themselves (Effects/nc*.txt).
import math, random
import MsgSys, Property, DI, sgp, default, GameUnitSoldier, Sound
from default import LOG

BEAT = 60000.0 / 140			# ms; the shaders use the same clock and tempo, the music too
ROUND = 88 * 4 * BEAT			# the music (music.py) starts again after this
LEAD = 120.0				# ms from starting the music to hearing its first beat
HALF_X, HALF_Z, HEIGHT = 2.0, 1.4, 0.9	# the hall, units of 10 m
FLOOR = 0.012				# the club stands 12 cm above the ground
SOLIDS = 33				# unseen boxes people bump into
PARTS = [ "nc_shell", "nc_rig", "nc_screens", "nc_moving", "nc_neon",
	"nc_beam", "nc_spot", "nc_glow", "nc_laser", "nc_dots", "nc_haze", "nc_co2", "nc_flame", "nc_spark" ]
MOVED = { "nc_moving" : (0, 0, -7.3) }	# metres; every other part has the middle of the hall as its origin
LIGHTS = 5				# real lights; the game has 8 and needs 3 itself
GROUP = "L"				# the club's gesture group in Gestures.xml
DANCES = "ABCDEFG"			# H clap, I wave, J breakdance
BODIES = [ "Body_CombatSuit", "Body_Medic", "Body_Sniper", "Body_Swat", "Body1" ]

club = None


def Hue(h, v = 1.0) :
	h = (h % 1.0) * 6
	c = []
	for o in (0, 4, 2) :
		c.append(int(255 * v * max(0.0, min(1.0, abs((h + o) % 6 - 3) - 1))))
	return (c[0] << 16) | (c[1] << 8) | c[2]


class Music :
	# One set in two versions playing together: club_in (inside) and club_out (through the wall).

	def __init__(self) :
		folder = MsgSys.GetFolderID("\\Sound\\Sounds")
		self.config = MsgSys.GetPropertyID(MsgSys.GetFolderID("\\Config"), "Config")
		self.sounds = [ (n, MsgSys.GetPropertyID(folder, n)) for n in ("club_in", "club_out") ]
		self.ids, self.next, self.level, self.nudge = [], None, (0.0, 1.0), 0


	def Tick(self, now, inside, away) :
		# away: metres from the hall
		if self.next is None :
			# the first bar of the set on a 4 bar line of the lights
			self.next = (int((now + LEAD) / (16 * BEAT)) + 1) * 16 * BEAT - LEAD
		if now >= self.next - 32 :		# the tick closest to it
			self.ids = [ Sound.Play2D(n) for n, pid in self.sounds ]
			LOG("NIGHTCLUB: music %s at %d, %d ms off" % (self.ids, now, now - self.next))
			self.next += ROUND
		elif self.ids and now < self.next - 1000 and not Sound.IsPlaying(self.ids[0]) :
			self.ids, self.next = [], None		# the game was paused
		if inside :
			want = (1.0, 0.0)
		else :
			want = (0.0, round(max(0.0, 1.0 - away / 150.0), 1))
		if want != self.level :
			self.level = tuple([ (w, l + max(-0.2, min(0.2, w - l)))[abs(w - l) > 0.21] for l, w in zip(self.level, want) ])
			self.SetLevels()
		elif self.nudge :
			self.SetLevels()


	def SetLevels(self) :
		for (n, pid), level in zip(self.sounds, self.level) :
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

	def __init__(self, x, z, areax, areaz) :
		# x, z: middle of the hall; areax, areaz: middle of the game area, where the scene's zero is
		self.x, self.y, self.z = x, sgp.HeightAt(x, z) + FLOOR, z
		self.ax, self.az = areax, areaz
		self.objects, self.lights, self.dancers = [], [], []
		self.inside = None
		self.music = Music()
		self.config = MsgSys.GetPropertyID(MsgSys.GetFolderID("\\Config"), "Config")
		self.scene = MsgSys.GetFolderID("\\Scenegraph\\Scene")
		self.sun = MsgSys.GetPropertyID(self.scene, "Sun")
		self.sun2 = MsgSys.GetPropertyID(self.scene, "Sun2")
		for mesh in PARTS :
			self.objects.append(self.Object(mesh, 0, MOVED.get(mesh, (0, 0, 0))))
		for i in range(SOLIDS) :
			self.objects.append(self.Object("nc_solid%d" % i, 1, (0, 0, 0)))
		for i in range(LIGHTS) :
			self.lights.append(self.Light("ClubLight%d" % i))
		LOG("NIGHTCLUB: built at (%.2f, %.3f, %.2f), objects %s, lights %s, sun %x" % (self.x, self.y, self.z,
			["%x" % o for o in self.objects], ["%x" % l for l in self.lights], self.sun))


	def Object(self, mesh, solid, at) :
		pid = Property.Create(self.scene, "Club_" + mesh, DI.T_SGP3DOBJECT)
		o = Property.CAccess(pid, DI.T_SGP3DOBJECT)
		o.Lock()
		o.flags = (2, 0)[solid]
		o.MeshID = MsgSys.GetPropertyID(MsgSys.GetFolderID("\\Scenegraph\\Data\\Mesh"), mesh)
		o.LastMeshID = 0
		o.Scale.x = o.Scale.y = o.Scale.z = 1.0
		o.Position.x = self.x + at[0] * 0.1
		o.Position.y = self.y + at[1] * 0.1
		o.Position.z = self.z + at[2] * 0.1
		o.Rotation.x = o.Rotation.y = o.Rotation.z = 0.0
		o.Rotation.w = 1.0
		o.opacity = 1.0
		o.Unlock()
		o = Property.CAccess(pid, DI.T_SGP3DOBJECT)
		o.Lock()
		o.opacity = 1.0
		o.Unlock()
		return pid


	def Light(self, name) :
		pid = Property.Create(self.scene, name, DI.T_LIGHT)
		return pid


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


	def AddDancer(self, x, y, z, roty, body, style) :
		pid = GameUnitSoldier.Create("Soldier", self.x + x * 0.1, self.y + y * 0.1 + 0.02, self.z + z * 0.1, roty,
			"ClubGuest_%d" % len(self.dancers), 0, 0, 1)	# 1: at this height, not on the ground
		GameUnitSoldier.ShowSoldier(pid)
		GameUnitSoldier.DressSoldier(pid, body)
		self.dancers.append([ pid, 0, style, "" ])	# soldier, next move at, who, last three moves
		return pid


	def Crowd(self, count) :
		random.seed(5)
		spots = []
		for tries in range(2000) :
			x, z = random.uniform(-6.3, 6.3), random.uniform(-4.8, 5.8)
			if min([ 99 ] + [ (x - a) ** 2 + (z - b) ** 2 for a, b in spots ]) > 1.7 :
				spots.append((x, z))
			if len(spots) == count :
				break
		for x, z in spots :
			# most look at the stage (north)
			self.AddDancer(x, 0, z, random.uniform(-0.9, 0.9), random.choice(BODIES), "")
		self.AddDancer(0, 1.2, -10.6, math.pi, "Body_CombatSuit", "DJ")
		self.AddDancer(16.6, 0, 2, -math.pi / 2, "Body_Medic", "BAR")
		LOG("NIGHTCLUB: %d guests" % len(self.dancers))


	def Dance(self, now) :
		for d in self.dancers :
			if now < d[1] :
				continue
			d[1] = now + random.uniform(11000, 14000)
			moves = { "DJ" : "AHIC", "BAR" : "HIHI" }.get(d[2], DANCES)
			if not d[2] and random.random() < 0.08 :
				moves = "J"			# breakdance
			moves = [ m for m in moves if m not in d[3] ]
			if not moves :
				continue
			key = random.choice(moves)
			d[3] = d[3][-2:] + key
			s = Property.CAccess(d[0])
			if not s :
				continue
			s.Lock()
			s.Gesture = ((ord(GROUP) - 64) << 8) | (ord(key) - 64)
			s.GestureTrigger = (s.GestureTrigger + 1) & 0xff
			s.Unlock()


	def Inside(self, x, z) :
		return abs(x - self.x) < HALF_X + 0.02 and abs(z - self.z) < HALF_Z + 0.02


	def Tick(self, now, x, z) :
		# x, z: where the player looks from
		beat = now / BEAT
		b = beat % 1.0
		pulse = 1.0 - 0.6 * b
		bar = int(beat / 4)
		for i in range(LIGHTS - 1) :
			a = beat / 16 * 2 * math.pi + i * math.pi / 2
			self.SetLight(self.lights[i], 9 * math.cos(a), 5.5, 8 * math.sin(a), Hue(bar * 0.27 + i * 0.25), 1.3 * pulse, 14)
		# the last one belongs to the fire: flames every 2 bars (same formula as Effects/ncfr.txt)
		f = (beat / 8 + 0.5) % 1.0
		if f < 0.2 :
			self.SetLight(self.lights[-1], 0, 4, -6, 0xff8830, 3.0 * (1 - f / 0.2), 22)
		else :
			self.SetLight(self.lights[-1], 0, 6.5, -11, Hue(bar * 0.27 + 0.6), 0.9 * pulse, 12)
		inside = self.Inside(x, z)
		self.music.Tick(now, inside, 10 * math.hypot(max(0, abs(x - self.x) - HALF_X), max(0, abs(z - self.z) - HALF_Z)))
		if inside != self.inside :
			self.inside = inside
			c = Property.CAccess(self.config)
			c.Lock()
			c.RenderWeather = (1, 0)[inside]	# off: no sky
			c.Unlock()
			LOG("NIGHTCLUB: player %s" % ("outside", "inside")[inside])
		if inside :
			# the two suns light the people
			for pid, h, v in ((self.sun, 0.0, 0.85 * pulse), (self.sun2, 0.45, 0.55)) :
				s = Property.CAccess(pid, DI.T_LIGHT)
				s.Lock()
				s.Diffuse = Hue(bar * 0.27 + h, v)
				s.Ambient = 0x0c0a12
				s.Unlock()
		self.Dance(now)
