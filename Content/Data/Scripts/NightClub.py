# NightClub.py - the club: its parts, the real lights, the dancers.
# The pictures, beams, lasers, fog, fire and sparks move by themselves (Effects/nc*.txt).
import math, random
import MsgSys, Net, Property, DI, sgp, default, GameUnitSoldier, Sound
import NightClubVisitors
from NightClubData import PARTS, SOLIDS, GUESTS, FEEDS, SCORES
from default import LOG

BEAT = 60000.0 / 140			# ms; the shaders use the same clock and tempo, the music too
LEAD = 58.0				# ms from starting the music to hearing its first beat
FLOOR = 0.012				# the club stands 12 cm above the ground
LIGHTS = 5				# real lights; the game has 8 and needs 3 itself
GROUP = "L"				# the club's gesture group in Gestures.xml
DANCES = "ABCDEFG"			# H clap, I wave, J breakdance
BODIES = [ "Body_CombatSuit", "Body_Medic", "Body_Sniper", "Body_Swat", "Body1" ]

# what the show does: (beat of the song, look)
CALM, GROOVE, PEAK, DARK, DROP, FLASH, RUSH = range(7)	# DROP: blinders and everything on, FLASH: blinders in a groove, RUSH: the blinders one after the other
HALLCUES = [ (0, GROOVE), (32, FLASH), (34, GROOVE), (48, CALM), (56, FLASH), (57, CALM), (60, FLASH), (61, CALM), (62, DARK), (64, DROP), (72, PEAK), (96, DROP), (98, PEAK), (128, DROP), (132, PEAK), (160, DROP), (162, PEAK),
	(192, CALM), (224, FLASH), (226, GROOVE), (240, FLASH), (241, GROOVE), (248, FLASH), (249, GROOVE), (254, DARK), (256, DROP), (264, PEAK), (288, DROP), (290, PEAK), (320, CALM), (336, FLASH), (337, CALM), (344, FLASH), (345, CALM),
	(352, FLASH), (354, GROOVE), (384, DROP), (392, PEAK), (416, DROP), (418, PEAK), (448, FLASH), (450, GROOVE), (462, DARK), (464, DROP), (466, PEAK), (480, FLASH), (482, GROOVE), (512, DROP), (514, PEAK), (528, FLASH), (530, GROOVE),
	(560, CALM), (608, GROOVE), (624, FLASH), (625, GROOVE), (640, FLASH), (644, PEAK), (672, FLASH), (674, GROOVE), (704, FLASH), (706, GROOVE), (736, FLASH), (738, GROOVE), (768, FLASH), (770, GROOVE), (784, DROP), (786, PEAK) ]
BARCUES = HALLCUES
DIM = (0.6, 1.0, 1.2, 0.15, 1.0, 1.0, 1.0)	# the real lights in each look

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


def After(times, b) :
	# how many of the sorted times are at or before b
	lo, hi = 0, len(times)
	while lo < hi :
		mid = (lo + hi) / 2
		if times[mid] <= b :
			lo = mid + 1
		else :
			hi = mid
	return lo


class Score :
	# The light score of a song (score.py), at the beat it is at.
	HIT = 0.75			# beats a hit takes to fade, as in the shaders

	def __init__(self, data) :
		self.data = data


	def Level(self, b, text = None) :
		# a letter for every quarter beat
		text = text or self.data["level"]
		i = min(max(0, int(b * 4)), len(text) - 2)
		p, q = (ord(text[i]) - 48) / 70.0, (ord(text[i + 1]) - 48) / 70.0
		if abs(p - q) > 0.3 :			# a jump, not a slope
			return p
		return p + (q - p) * min(1.0, max(0.0, b * 4 - i))


	def Ahead(self, b, text = None) :
		# half a tick ahead, but black stays black until the flash is there
		if self.Level(b, text) < 0.02 :
			return 0.0
		return self.Level(b + 32 / BEAT, text)


	def Step(self, b, inner = 0) :
		# the colour; the inner ring of lamps can have its own
		i = max(0, After(self.data["steps"], b) - 1)
		if self.data["looks"] :
			look = self.data["looks"][i]
			if inner and len(look) > 5 :
				return look[5][1]
			return look[3]
		return i % 7


	def Change(self, b, k, inner = 0) :
		# what the lamps change from and to, and when; k: 1 heads, 2 lasers, inner: the inner ring of heads. The shaders know what is less than 8 beats away
		looks = self.data["looks"]
		if not looks :
			return 1, 1, b - 4
		i = max(0, After(self.data["steps"], b) - 1)
		p = [ (inner and len(l) > 5) and l[5][0] or l[k] for l in looks[max(0, i - 1):i + 2] ]
		if not i :
			p.insert(0, p[0])
		if i + 1 < len(looks) and looks[i + 1][0] - b < min(2.5, (looks[i + 1][0] - looks[i][0]) / 2) :
			return p[1], p[2], looks[i + 1][0]
		if i and b - looks[i][0] < 7.7 :
			return p[0], p[1], looks[i][0]
		return p[1], p[1], b - 4


	def Second(self, b) :
		# how far the second colour is from the first
		looks = self.data["looks"]
		if not looks :
			return 0.5
		return looks[max(0, After(self.data["steps"], b) - 1)][4]


	def Next(self, times, b, lasts, far = 3.0) :
		# the hit that is fading now or the one that comes next; none near: one long gone
		i = After(times, b - lasts)
		if i < len(times) and times[i] - b < far :
			return times[i]
		return b - 13


	def Soon(self, text, b) :
		# Next() for hits packed as text (score.py)
		i = max(0, int((b - self.HIT) * 4))
		for q in range(i, min(len(text), i + 16)) :
			if text[q] != " " :
				at = (q + (ord(text[q]) - 48) / 70.0 - 0.5) / 4
				if at > b - self.HIT :
					return at
		return b - 13


	def Hit(self, times, b) :
		# 1 at a hit, 0 when it has faded
		i = After(times, b)
		return i and max(0.0, 1 - (b - times[i - 1]) / self.HIT) ** 2 or 0.0


# the set: (song, beats); it goes round and round
SET = [ ("theme", 192), ("credits", 256), ("loading", 192), ("techno", 160) ]


def Songs(room) :
	# where a player can come in: (beat of the set, sound, beat its song ends at). The rest of a song from every 8th bar on is a sound of its own
	songs, at = [], 0
	for song, beats in SET :
		for b in [ 0, 16 ][:1 + (at == 0)] + range(32, beats, 32) :
			songs.append((at + b, room + song + ("", "_%d" % (b / 4))[b > 0], at + beats))
		at += beats
	return songs


class Music :
	# Every room's music plays all the time, the room decides how loud each is: main hall, main hall through the wall, The Loading Bar, roof.
	# SHARED: what plays depends only on the game's clock, so everybody in a game hears the same; else the set starts when a player comes
	# OFFSET: how many beats of the set each room is ahead. The songs start on an 8 bar line of the lights
	SHARED = 1
	TRACKS = [ Songs(room) for room in ("club_", "club_out_", "club_bar_", "club_roof_") ]
	OFFSET = (0, 0, 448, 192)

	def __init__(self) :
		folder = MsgSys.GetFolderID("\\Sound\\Sounds")
		self.config = MsgSys.GetPropertyID(MsgSys.GetFolderID("\\Config"), "Config")
		self.sounds = [ (MsgSys.GetPropertyID(folder, name), i) for name, i in self.Names() ]
		n = len(self.TRACKS)
		self.ids = [ None ] * n
		self.zero = [ -beats * BEAT for beats in self.OFFSET ]	# where a round of the set starts
		self.starts = [ None ] * n		# the same for the round that plays, by when its song really started
		self.next = [ None ] * n
		self.ends = [ 0 ] * n
		self.level, self.nudge = (0.0, 0.0, 0.0, 0.0), 0


	def Names(self) :
		# every sound and its room
		return [ (name, i) for i in range(len(self.TRACKS)) for beat, name, end in self.TRACKS[i] ]


	def Find(self, i, t) :
		# the first place at or after t where a sound comes in: when, sound, start of the round, end of the song
		songs = self.TRACKS[i]
		total = songs[-1][2] * BEAT
		if self.zero[i] is None :
			line = 32 * BEAT
			self.zero[i] = math.floor(t / line) * line
			if t > self.zero[i] + max([ s[0] for s in songs if s[0] < 32 ]) * BEAT :
				self.zero[i] += line
		start = self.zero[i] + math.floor((t - self.zero[i]) / total) * total
		while 1 :
			for beat, name, end in songs :
				if start + beat * BEAT >= t - 1 :
					return start + beat * BEAT, name, start, start + end * BEAT
			start += total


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
			if self.next[i] is None :
				if not self.SHARED :
					self.zero[i] = None
				self.next[i] = self.Find(i, now + LEAD)
			at, name, start, end = self.next[i]
			late = now + LEAD - at
			if late > 250 :
				self.next[i] = None
			elif late >= -32 :			# the tick closest to it
				self.ids[i] = Sound.Play2D(name)
				self.starts[i], self.ends[i] = start + late, end	# the tick it really started at
				self.next[i] = self.Find(i, end)
				LOG("NIGHTCLUB: %s, %d ms after its beat" % (name, late))
			elif self.ids[i] is not None and now < self.ends[i] - 1000 and not Sound.IsPlaying(self.ids[i]) :
				self.next[i] = self.ids[i] = None	# the game was paused
		want = tuple([ int(l * 20 + 0.5) / 20.0 for l in self.Levels(zone, x, y, z) ])
		if want != self.level :
			self.level = tuple([ (w, l + max(-0.2, min(0.2, w - l)))[abs(w - l) > 0.21] for l, w in zip(self.level, want) ])
			self.SetLevels()
		elif self.nudge :
			self.SetLevels()


	def SetLevels(self) :
		for pid, i in self.sounds :
			s = Property.CAccess(pid)
			s.Lock()
			s.volume = self.level[i]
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


class Effects :
	# The sounds of the fire, the CO2, the sparklers and the fireworks, where they happen, timed as in Effects/ncfr, ncco, ncsk and ncfw.txt
	EARLY = 65.0			# ms from starting a sound to hearing it, and half a tick
	STAGE = -6.7
	# mesh, sounds, loudness, every .. beats, first at, places (metres from the middle of the hall)
	SHOTS = [ ("nc_flame", ("club_flame1", "club_flame2"), 0.7, 8, 4, [ (-7.4, 1.8, STAGE), (7.4, 1.8, STAGE) ]),
		("nc_r_flame", ("club_flame2", "club_flame1"), 0.7, 8, 4, [ (-13.8, 11.8, 40.2), (13.8, 11.8, 40.2), (0, 11.2, 17) ]),
		("nc_co2", ("club_co2",), 0.6, 16, 0, [ (-10.6, 1.8, -8.4), (10.6, 1.8, -8.4) ]),
		("nc_spark", ("club_spark",), 0.5, 16, 12, [ (-4.7, 1.8, STAGE), (4.7, 1.8, STAGE) ]) ]
	# fireworks: a shell bursts every 16/3 beats, three times, then 16 beats nothing. Its place in the row, where
	SHELLS = [ (.08, -38, 44, -45), (.46, 22, 52, -55), (.84, -10, 60, -60), (.27, 46, 42, -48), (.65, 4, 46, -50) ]
	BANGS = ("club_bang1", "club_bang2", "club_bang3", "club_bang4")

	def __init__(self, club) :
		self.club, self.last = club, None
		self.times = []			# every .. beats, at, mesh, sounds, loudness, place
		for mesh, sounds, loud, every, at, places in self.SHOTS :
			for i in range(len(places)) :
				self.times.append((every, at, mesh, (sounds[i % len(sounds)],), loud, places[i]))
		for seed, x, y, z in self.SHELLS :
			for k in range(3) :
				self.times.append((32, (k - seed) * 16 / 3.0, "nc_fireworks", self.BANGS, 0.9, (x, y, z)))


	def Tick(self, now) :
		c = self.club
		beat = (now + self.EARLY) / BEAT
		last, self.last = self.last, beat
		if last is None or not 0 < beat - last < 2 :		# the first tick, or the clock jumped
			return
		if c.score and c.zone in ("hall", "tunnel", "landing") :
			for every, at, mesh, sounds, loud, p in self.times :
				for t in c.score.data["shots"].get(mesh, ()) :
					if last < t + c.start <= beat :
						Sound.Play3D(random.choice(sounds), c.x + p[0] * 0.1, c.y + p[1] * 0.1, c.z + p[2] * 0.1, loud)
			return
		here = (c.zone in ("roof", "street"), None)[c.zone in ("foyer", "bar")]
		for every, at, mesh, sounds, loud, p in self.times :
			zones = mesh in ("nc_r_flame", "nc_fireworks")		# out in the open, or in the main hall
			if int((beat - at) / every) > int((last - at) / every) and zones == here and c.places.has_key(mesh) and not c.hidden.get(mesh, 0) :
				Sound.Play3D(random.choice(sounds), c.x + p[0] * 0.1, c.y + p[1] * 0.1, c.z + p[2] * 0.1, loud)


class Club :

	def __init__(self, x, z, areax, areaz, show = 1) :
		# x, z: middle of the hall; areax, areaz: middle of the game area, where the scene's zero is
		# show 0: only the walls and floors (a server)
		self.x, self.y, self.z = x, sgp.HeightAt(x, z) + FLOOR, z
		self.ax, self.az = areax, areaz
		self.objects, self.lights, self.dancers, self.guests = [], [], [], 0
		self.inside = self.zone = self.look = self.visitors = None
		self.loud = False
		self.show = show
		self.config = MsgSys.GetPropertyID(MsgSys.GetFolderID("\\Config"), "Config")
		self.scene = MsgSys.GetFolderID("\\Scenegraph\\Scene")
		self.sun = MsgSys.GetPropertyID(self.scene, "Sun")
		self.sun2 = MsgSys.GetPropertyID(self.scene, "Sun2")
		self.hidden, self.places = {}, {}
		self.scores = [ Score(s) for s in SCORES ]
		self.score, self.start, self.level, self.step, self.hit, self.flash = None, 0.0, 0.9, 0, 0.0, 0.0
		if show :
			self.music = Music()
			self.effects = Effects(self)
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


	# wave, cross, breathe, swirl, scatter, fan (looks.py)
	IDLE = Score({ "steps" : range(0, 128, 16), "looks" : [ (i * 16, (9, 7, 2, 6, 12, 11)[i % 6], 1, 0, 0.5) for i in range(8) ] })

	def Feed(self, zone, now) :
		# Tells every light how bright and which colour, and when exactly its next hit is: in the Scale of its object (Effects/nc*.txt).
		# Hits are sent ahead.
		beat = now / BEAT
		start = self.music.starts[(0, 2)[zone == "bar"]]
		if start is None or zone in ("roof", "street", "foyer") :
			self.score, self.start = None, 0.0
			self.level, self.step = 0.9, int(beat / 4) % 7
			a = b = math.floor(beat - Score.HIT) + 1
			fa = fb = beat - 13
			self.hit, self.flash = (1 - beat % 1.0) ** 2, 0.0
			if zone in ("hall", "tunnel", "bar") :		# the music has not started yet
				self.level, self.hit, a, b = 0.35, 0.0, fa, fb
		else :
			s = self.score = self.scores[zone == "bar"]
			self.start = start / BEAT
			at = beat - self.start
			d = s.data
			self.level, self.step = s.Ahead(at), s.Step(at + 32 / BEAT)
			a, b, fa, fb = [ s.Next(d[k], at, s.HIT) + self.start for k in ("a", "b", "fa", "fb") ]
			self.hit, self.flash = s.Hit(d["room"], at), s.Hit(d["fa"], at)
			i = After(d["bs"], at)
			if i and at < d["bs"][i - 1] + d["bl"][i - 1] :
				self.flash = max(self.flash, 0.3)	# the room stays lit during a burst, only the lamps flash
		size = 1 + self.step + 0.9 * self.level
		b = 16 + (beat - 16) % 96			# the rooftop: another look every 16 beats, round and round
		p, q, t = self.IDLE.Change(b, 1)
		change = [ (p, q, beat - b + t), (1, 1, beat - 4), (p, q, beat - b + t) ]
		if self.score :
			change = [ self.score.Change(beat - self.start, *k) for k in ((1, ), (2, ), (1, 1)) ]
			change = [ (p, q, t + self.start) for p, q, t in change ]
		for mesh, kind in FEEDS.items() :
			if self.hidden.get(mesh, 0) or not self.places.has_key(mesh) :
				continue
			x, y, z = size, a, b
			if kind == 2 :
				y = z = beat - 13
				if self.score :
					y = z = self.score.Soon(self.score.data["blinds"][mesh[-2:]], beat - self.start) + self.start
			elif kind == 7 :
				level, y = (0.0, 0.35)[mesh[-1] == "i"], beat - 13		# before the music: one ring
				if self.score :
					level, y = self.score.data["groups"][mesh[-1]]
					level, y = self.score.Ahead(beat - self.start, level), self.score.Soon(y, beat - self.start) + self.start
				x = 1 + self.step + 0.9 * level
				if self.score and mesh[-1] in "ij" :
					x = 1 + self.score.Step(beat - self.start + 32 / BEAT, 1) + 0.9 * level
			elif kind == 1 and mesh[-5:] in ("_beam", "_spot", "_glow") :
				y = a
			elif kind == 6 :			# the screens: always as bright, but black when the lights go out
				x, y, z = 1 + self.step + (0, 0.99)[self.level > 0.1], beat - 13, beat - 13
			elif kind == 3 :
				if mesh == "nc_r_flame" :
					y = math.floor((beat + 1) / 8) * 8 + 4
					if y - beat > 3 :
						y -= 8
				elif self.score :
					y = self.score.Next(self.score.data["shots"].get(mesh, ()), beat - self.start, self.SHOTS[mesh]) + self.start
				else :
					y = beat - 13
			every = (16.0, 32.0)[mesh in ("nc_confetti", "nc_fireworks")]
			if kind == 4 :
				y = 32 * 5 / 6.0		# the same sums as in Effects, SHELLS
			elif mesh == "nc_confetti" and y < beat - 12.9 :
				y = beat - 27
			o = Property.CAccess(self.places[mesh][0], DI.T_SGP3DOBJECT)
			o.Lock()
			y, z = 1 + y / every % 1.0, 1 + z / every % 1.0
			if kind == 7 or mesh[-5:] in ("_beam", "_spot", "_glow", "laser") :
				# heads and lasers: from which look to which, and when
				p, q, t = change[(mesh.find("laser") >= 0) or 2 * (mesh[-2:] in ("_i", "_j"))]
				y, z = y + q - 1, p + (int((t / 16 + 0.5) % 1.0 * 256) + 0.5) / 256
			self.Send(o, x, y, z)
			o.Unlock()


	def Send(self, o, x, y, z) :
		o.Scale.x, o.Scale.y, o.Scale.z = x, y, z


	# beats until the last bit of a burst is gone
	SHOTS = { "nc_flame" : 3.0, "nc_co2" : 5.5, "nc_spark" : 11.5, "nc_confetti" : 22.0 }

	def Show(self, zone, look) :
		# lasers and haze go through walls and floors, so only the rooms that can see them show them
		deep = zone in ("hall", "tunnel", "bar")
		hall = zone in ("hall", "tunnel", "landing")
		lit, full = look != DARK, look in (PEAK, DROP, RUSH)
		lasers = lit and look != CALM
		if self.scores :
			full, lit, lasers = 1, 1, self.loud or hall		# the score decides
		for mesh, on in (("nc_night", deep), ("nc_laser", hall and lasers), ("nc_dots", hall), ("nc_haze", hall), ("nc_beam", hall and lit), ("nc_spot", not hall or lit),
				("nc_spark", not hall or lasers), ("nc_flame", not hall or full), ("nc_co2", not hall or full),
				("nc_b_laser", zone == "bar" and lasers), ("nc_b_beam", zone in ("bar", "landing") and lit), ("nc_b_haze", zone in ("bar", "landing")),
				("nc_r_beam", zone in ("roof", "street")), ("nc_blinder", hall and (look in (DROP, FLASH), 1)[len(self.scores) > 0]), ("nc_rush", hall and (look == RUSH or len(self.scores) > 0)), ("nc_confetti", hall and full),
				("nc_fireworks", zone in ("roof", "street"))) :
			for part in self.places.keys() :
				if part != mesh and not part.startswith(mesh + "_") or self.hidden.get(part, 0) == (not on) :
					continue
				self.hidden[part] = not on
				pid, y = self.places[part]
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
		if self.scores :
			pulse, bar = (0.02, 0.17 + 1.35 * self.level)[self.level > 0.02] * (0.6 + 0.4 * self.hit), self.step
		two = 0.5
		if self.score :
			two = self.score.Second(beat - self.start)
		slow = beat / 64.0
		turn = [ beat / 16 * 2 * math.pi + i * math.pi / 2 for i in range(4) ]
		if zone == "hall" :
			l = [ (9 * math.cos(turn[i]), 5.5, 8 * math.sin(turn[i]), Hue(bar * 0.27 + i * (0.25, two)[len(self.scores) > 0]), 1.3 * pulse, 14) for i in range(4) ]
			if self.scores :
				if self.flash > 0.03 :
					return l + [ (0, 7, -2, 0xfff0d0, 0.2 + 6.5 * self.flash, 30) ]
				fire = self.score and self.score.data["shots"].get("nc_flame", ()) or ()
				f = After(fire, beat - self.start)
				f = f and (beat - self.start - fire[f - 1]) / 1.6 or 1.0
				if f < 1 :
					return l + [ (0, 4, -6, 0xff8830, 3.0 * (1 - f), 22) ]
				return l + [ (0, 6.5, -11, Hue(bar * 0.27 + two), 0.9 * pulse, 12) ]
			if look in (DROP, FLASH, RUSH) :		# the blinders (Effects/ncgl.txt)
				return l + [ (0, 7, -2, 0xfff0d0, 0.2 + 6.5 * (1 - beat % 1.0) ** 2, 30) ]
			# flames every 2 bars (same formula as Effects/ncfr.txt)
			f = (beat / 8 + 0.5) % 1.0
			if f < 0.2 and look == PEAK :
				return l + [ (0, 4, -6, 0xff8830, 3.0 * (1 - f / 0.2), 22) ]
			return l + [ (0, 6.5, -11, Hue(bar * 0.27 + 0.5), 0.9 * pulse, 12) ]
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
			l = [ (1.5 + 6 * math.cos(turn[i]), 8.4, 28 + 5 * math.sin(turn[i]), Hue(bar * 0.27 + i * (0.25, two)[len(self.scores) > 0]), 1.2 * pulse, 9) for i in range(4) ]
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
		if self.scores :
			self.Feed(zone, now)
		for pid, l in zip(self.lights, self.Lights(zone, beat, look)) :
			self.SetLight(pid, *l)
		inside = zone in ("hall", "tunnel", "bar")
		if zone != self.zone :
			LOG("NIGHTCLUB: player in %s" % zone)
		loud = self.scores and self.level > (0.62, 0.5)[self.loud]		# the lasers only when a lot plays
		if (zone, look, loud) != (self.zone, self.look, self.loud) :
			self.zone, self.look, self.loud = zone, look, loud
			self.Show(zone, look)
		self.effects.Tick(now)
		if inside != self.inside :
			self.inside = inside
			self.Weather((1, 0)[inside])		# off: no sky
		if inside :
			# the two suns light the people
			bar = int(beat / 4)
			if zone in ("hall", "bar") :
				k = min(1.0, DIM[look] + 0.1)
				a, b = Hue(bar * 0.27, k * (0.85 - 0.5 * (beat % 1.0))), Hue(bar * 0.27 + 0.45, k * 0.55)
				if self.scores :
					k = 0.05 + 0.9 * self.level
					a, b = Hue(self.step * 0.27, k * (0.6 + 0.35 * self.hit)), Hue(self.step * 0.27 + (self.score and self.score.Second(beat - self.start) or 0), k * 0.55)
					if self.flash > 0.03 :
						a = int(255 * max(k * 0.3, 0.75 * self.flash)) * 0x010101
				if zone == "hall" and look in (DROP, FLASH, RUSH) and not self.scores :
					a = int(70 + 130 * (1 - beat % 1.0) ** 2) * 0x010101
			else :
				a, b = Hue(beat / 64, 0.6), Hue(beat / 64 + 0.4, 0.5)
			for pid, colour in ((self.sun, a), (self.sun2, b)) :
				s = Property.CAccess(pid, DI.T_LIGHT)
				s.Lock()
				s.Diffuse = colour
				s.Ambient = 0x0c0a12
				s.Unlock()
		self.Dance(now)
