# NightClubVisitors.py - people who come by car, walk in, dance and leave again, and people who walk round the club.
# All are the game's own bots with an AI file that never fights (Bot_ClubGuest.xml). Runs on the server, or in single player.
import math, random
import Common, DI, Message, GameUnitBotAI, GameUnits, GameUnitSoldier, GameUnitVehicle, MsgSys, Net, Property, default, sgp
from Common import Vector3
from default import LOG

CARS = [ "lada", "izh2126", "ladaniva" ]
RIDERS = 3
BODIES = [ "Body_CombatSuit", "Body_Medic", "Body_Sniper", "Body_Swat", "Body1" ]
NAMES = [ "Boris", "Natasha", "Big Dave", "Sergei", "Olga", "Tommy", "Svetlana", "Uncle Vlad", "Kev", "Irina", "Dimitri", "Shaz", "Yuri", "Gaz", "Katya", "Igor" ]
AI = "ClubGuest"
GAP = 4.8				# metres before its place a bot stops; upstairs 0
STEP = 5.4				# a walker is sent this far beyond a point it only passes

# metres from the middle of the hall; x east, z south
# the cars' round: along the street, past the carpet, back on the other side of the street
ROAD = [ (190, 116), (120, 115), (60, 108), (0, 75), (-55, 110), (-110, 117), (-190, 117), (-215, 130), (-190, 121), (-110, 121), (-30, 121), (50, 121), (130, 121), (190, 121), (215, 105) ]
STOP = 3				# the point in front of the carpet

# where people walk: name, place, the places it is straight on to
NODES = {
	"kerb" : (0, 59, "carpet"), "carpet" : (0, 50, "door kerb"), "door" : (0, 42, "foyer carpet"), "foyer" : (0, 35, "mouth door desk"),
	"desk" : (5, 31.8, "foyer"), "mouth" : (0, 29.5, "tunnel foyer"), "tunnel" : (0, 21, "lobby mouth"),
	"lobby" : (0, 12, "tunnel east south_e west"), "hall" : (0, 9.5, "tunnel lobby"), "east" : (11.4, 12, "bar1 bar2 bar3"),
	"bar1" : (11.4, 2.6, "floor_e"), "bar2" : (11.4, 0, "floor_e"), "bar3" : (11.4, -2.2, "floor_e"),
	"south_e" : (7.2, 7.5, "hall floor_e"), "floor_e" : (7.2, 1, "south_e"),
	"west" : (-4.2, 6.2, "floor_w hall"), "floor_w" : (-7.5, 4.4, "west sofa1 sofa2"), "sofa1" : (-11.5, 0.5, "floor_w"), "sofa2" : (-11.5, -2.5, "floor_w"),
	"behind_stairs" : (-9, 11.7, "lobby"),
	# upstairs, not joined to the rest
	"loading" : (8.6, 27.4, "table"), "table" : (6.8, 32, "back loading"), "back" : (3.6, 34.4, "corner table"), "corner" : (-2.6, 34, "counter back"), "counter" : (-3.8, 30.6, "corner"),
}
UPSTAIRS = [ "loading", "table", "back", "corner", "counter" ]
SPOTS = [ "bar1", "bar2", "bar3", "floor_e", "south_e", "floor_w", "sofa1", "sofa2", "desk" ]


def Way(a, b) :
	# the names of the places on the way from a to b
	came, todo = { a : None }, [ a ]
	while todo :
		n = todo.pop(0)
		for m in NODES[n][2].split() :
			if not came.has_key(m) :
				came[m] = n
				todo.append(m)
	way = []
	while b != a :
		way.insert(0, b)
		b = came[b]
	return way


sent = 0

def MoveTo(soldierpid, x, z) :
	# sends a bot to a place in the world
	global sent
	sent += 1
	pid = Property.Create(MsgSys.GetFolderID("\\AI\\Trigger"), "clubway%d" % sent, DI.T_TRIGGER)
	o = Property.CAccess(pid)
	o.Lock()
	o.TriggerTemplateId = 4			# Command_Target; the bot deletes it when it gets there
	o.Priority = o.Source = o.ExpirationTime = o.DynamicPos = o.Data = o.UserCount = 0
	o.Radius = 0.0
	o.TimeStamp = default.CurrentTime()
	o.Position.x, o.Position.y, o.Position.z = x, sgp.HeightAt(x, z), z
	o.Unlock()
	Message.Create(0x25, 0, Property.CAccess(soldierpid).BotID, 0, 1, pid)


ENTER, LEAVE = 1, 2

def Order(gmpid, kind, carpid) :
	# an order like a commander's: ENTER or LEAVE a car
	pid = Property.Create(Common.folders.GameTickers, "Commander_Task_0", DI.T_COMMANDERTASK)
	o = Property.CAccess(pid)
	o.Lock()
	o.Type, o.Data[0], o.Data[1] = kind, carpid, 0
	o.OwnerGMId = o.CommanderGMId = gmpid
	o.WayPointId = o.VehicleIcon = 0
	o.Unlock()
	Net.AddNetProperty(pid, Net.localClient, Net.reliableOnly)


class Walker :
	# one bot: a driver or a guest

	def __init__(self, visitors, x, z, up = 0) :
		self.v = visitors
		self.name = visitors.names.pop(0)
		visitors.names.append(self.name)
		self.path, self.leg, self.since, self.best, self.lost, self.up = [], None, 0, 0, 0, up
		self.at, self.stage, self.until, self.visits, self.danced, self.dead, self.car = "kerb", "", 0, 0, 0, 0, None
		c = visitors.club
		Common.botcount += 1
		prop = "ClubVisitor_%d" % Common.botcount
		self.gm = Common.CreateGameMain((Net.noClient, Net.localClient)[Common.isserver], self.name)		# no team
		Common.CreateGameMainAdditionals(self.gm)
		wx, wz = c.x + x * 0.1, c.z + z * 0.1
		self.pid = GameUnitSoldier.Create("Soldier", wx, (sgp.HeightAt(wx, wz), c.y + 0.52)[up], wz, 0.0, prop, 1, 0, up)
		GameUnitSoldier.DressSoldier(self.pid, random.choice(BODIES))
		so = Property.CAccess(self.pid)
		Net.AddNetProperty(so.SoldierCtrlID, Net.localClient, 125)
		Net.AddNetProperty(so.ShotHelperID, Net.localClient, Net.reliableOnly)
		Net.AddNetProperty(self.pid, Net.localClient, Net.reliableOnly)
		g = Property.CAccess(self.gm)
		g.Lock()
		g.soldierunit = self.pid
		g.tmTargetID = 0
		g.respawnscheduled = 0
		g.Unlock()
		GameUnitBotAI.Create(AI, prop, self.gm, visitors.group)


	def Alive(self) :
		return MsgSys.PropertyExists(self.pid) and not GameUnitSoldier.IsDead(self.pid)


	def Where(self) :
		p = Property.CAccess(Property.CAccess(self.pid).SGPObjectPropertyID).Position
		c = self.v.club
		return (p.x - c.x) * 10, (p.z - c.z) * 10


	def In(self) :
		return GameUnitSoldier.CurrentVehicle(self.pid)


	def To(self, name) :
		# off to a place of NODES, never quite the same spot
		way = Way(self.at, name) or [ name ]		# [ name ]: there already
		self.path = [ NODES[n][:2] for n in way ]
		x, z = self.path.pop()
		self.path.append((x + random.uniform(-0.4, 0.4), z + random.uniform(-0.4, 0.4)))
		self.at, self.leg = name, None


	def Go(self, path) :
		self.path, self.leg = list(path), None


	def Walk(self, now) :
		# 1: there
		if not self.path :
			return 1
		x, z = self.Where()
		tx, tz = self.path[0]
		far = math.hypot(tx - x, tz - z)
		if self.leg :
			ax, az, long = self.leg
			along = ((x - ax) * (tx - ax) + (z - az) * (tz - az)) / long
		if far < 1.2 or self.leg and along > long - 0.3 and far < 3 :
			self.path.pop(0)
			self.leg, self.lost = None, 0
			return not self.path
		if self.leg and far < self.best - 0.5 :
			self.best, self.since = far, now
		if not self.leg or now - self.since > 3000 :
			if self.leg :
				self.lost += 1
				LOG("NIGHTCLUB: %s stands at (%.1f, %.1f), %.1f m before (%.1f, %.1f)" % (self.name, x, z, far, tx, tz))
				near = [ (math.hypot(NODES[n][0] - x, NODES[n][1] - z), n) for n in NODES.keys() if (n in UPSTAIRS) == self.up ]
				near = min(near)[1]
				if self.lost > 4 :			# somebody stands there: somewhere else then
					self.lost, self.at, self.path, self.stage, self.until = 0, near, [], "dance", 0
					return 1
				if self.lost % 2 and far > 3 :		# off the way: from the nearest place again
					self.path, self.leg = [ NODES[near][:2] ], None
					if not self.up and (z > 43.5 and abs(x) > 2 or abs(x) > 20.3) :		# outside, beside the carpet
						self.path, near = [ (x, 59), NODES["kerb"][:2] ], "kerb"
					self.path += [ NODES[n][:2] for n in Way(near, self.at) ]
					return 0
			self.leg, self.since, self.best = (x, z, max(far, 0.1)), now, far
			step = STEP
			if len(self.path) == 1 and self.at != "kerb" :
				step = (GAP, 0)[self.up]
			dx, dz = (tx - x) / far, (tz - z) / far
			if len(self.path) > 1 and tx == self.path[1][0] == 0 and abs(x) < 2.5 :
				# down the middle of the carpet, the door and the tunnel
				dx, dz = 0, cmp(self.path[1][1], tz)
			self.Send(tx + dx * step, tz + dz * step)
		return 0


	def Send(self, x, z) :
		c = self.v.club
		MoveTo(self.pid, c.x + x * 0.1, c.z + z * 0.1)


	def Dance(self, now) :
		if now >= self.danced :
			self.danced = now + random.uniform(9000, 13000)
			self.v.club.Move(self.pid, random.choice("ABCDEFGHI"))


	def Next(self, now) :
		# arrived: dance here for a while, then somewhere else, then home
		if self.stage == "out" :
			# out of the car: first to the end of the carpet
			if now >= self.until :
				self.path, self.leg, self.stage, self.until = [ NODES["kerb"][:2] ], None, "dance", 0
		elif self.stage == "walk" :
			self.stage, self.until = "dance", now + random.randint(20000, 50000)
		elif now < self.until :
			self.Dance(now)
		elif self.visits > 0 or self.up :
			self.visits -= 1
			taken = [ w.at for w in self.v.guests + self.v.upstairs ]
			spots = (SPOTS, UPSTAIRS)[self.up]
			self.To(random.choice([ n for n in spots if n not in taken ] or spots))
			self.stage = "walk"
		elif self.at != "kerb" :
			self.To("kerb")
			self.stage = "home"
		else :
			self.stage = "wait"			# for a car
			self.Dance(now)


class Car :
	# one car with its driver, going round and round

	def __init__(self, visitors, kind, i) :
		self.v, self.kind, self.i = visitors, kind, i
		c = visitors.club
		x, z = ROAD[i]
		self.next = (i + 1) % len(ROAD)
		way = math.degrees(math.atan2(x - ROAD[self.next][0], z - ROAD[self.next][1])) % 360.0
		wx, wz = c.x + x * 0.1, c.z + z * 0.1
		self.pid = Common.RespawnVehicle(DI.T_VEHICLE, kind, Vector3(wx, sgp.HeightAt(wx, wz), wz), default.Euler2Quaternion(way, 0, 0), "Club Car", "", 0, 0)
		self.driver = Walker(visitors, x + 5, z + 5)
		GameUnits.EnterUser(self.pid, self.driver.gm)
		self.stage, self.since, self.still, self.moved, self.ordered, self.wait = "drive", 0, 0, (x, z), 0, 3000
		self.Fill()


	def Where(self) :
		p = Property.CAccess(self.pid).Position
		c = self.v.club
		return (p.x - c.x) * 10, (p.z - c.z) * 10


	def Riders(self) :
		return [ w for w in self.v.guests if w.car is self ]


	def Fill(self) :
		# out of sight at the end of the street: new guests for the ones who are gone
		x, z = self.Where()
		while len(self.v.guests) < self.v.limit and len(self.Riders()) < RIDERS :
			w = Walker(self.v, x + 5, z - 5)
			self.v.guests.append(w)
			self.Seat(w)
			if w.car is None :
				w.stage = "wait"
				break


	def Seat(self, w) :
		GameUnits.EnterUser(self.pid, w.gm)
		if w.In() == self.pid :
			w.car, w.stage, w.path = self, "ride", []


	def Drive(self, now) :
		self.driver.Send(*ROAD[self.next])
		self.ordered = now


	def Tick(self, now) :
		# 1: this car is no use any more
		if not MsgSys.PropertyExists(self.pid) or GameUnitVehicle.IsDestroyed(self.pid) or not self.driver.Alive() or self.driver.In() != self.pid :
			LOG("NIGHTCLUB: a %s: destroyed %s, driver alive %s" % (self.kind, MsgSys.PropertyExists(self.pid) and GameUnitVehicle.IsDestroyed(self.pid), self.driver.Alive()))
			return 1
		x, z = self.Where()
		if math.hypot(x - self.moved[0], z - self.moved[1]) > 0.5 :
			self.moved, self.still = (x, z), now
		tx, tz = ROAD[self.next]
		far = math.hypot(x - tx, z - tz)
		if self.stage == "drive" :
			if not self.ordered :
				self.Drive(now)
				self.still = now
			elif self.next == STOP :
				if far < 15 and now - self.still > 1200 :
					self.stage, self.since = "out", now
					LOG("NIGHTCLUB: a %s stops at (%.1f, %.1f) with %d" % (self.kind, x, z, len(self.Riders())))
			elif far < 25 :
				self.next = (self.next + 1) % len(ROAD)
				self.Drive(now)
				if self.next == 0 and not self.v.Near((x, z), 80) :
					self.Fill()
			if self.stage == "drive" and now - self.still > self.wait and now - self.ordered > self.wait :
				if self.wait == 20000 :
					LOG("NIGHTCLUB: a %s stands at (%.1f, %.1f), %.1f m before (%d, %d)" % (self.kind, x, z, far, tx, tz))
				self.Drive(now)
		elif self.stage == "out" :
			# one after the other
			if now - self.since > 900 :
				self.since = now
				riders = self.Riders()
				if riders :
					w = riders[0]
					GameUnitSoldier.Eject(w.pid)
					w.car, w.at, w.visits, w.path = None, "kerb", random.randint(3, 6), []
					w.stage, w.until, w.danced = "out", now + 1000, now + 9000
				else :
					self.stage = "in"
					for w in [ w for w in self.v.guests if w.stage == "wait" and w.Alive() ][:RIDERS] :
						w.car, w.stage = self, "board"
						Order(w.gm, ENTER, self.pid)
		elif self.stage == "in" :
			waiting = [ w for w in self.Riders() if w.stage == "board" ]
			for w in waiting :
				if w.In() == self.pid :
					w.stage = "ride"
			if not waiting or now - self.since > 20000 :
				for w in waiting :
					if w.stage == "board" :
						w.car, w.stage = None, "wait"
						Order(w.gm, LEAVE, self.pid)
				if now - self.since > 4000 :
					self.stage = "drive"
					self.next = (STOP + 1) % len(ROAD)
					self.Drive(now)
					self.still = now
		return 0


class Visitors :

	def __init__(self, club) :
		self.club = club
		self.names = NAMES[:]
		random.shuffle(self.names)
		self.guests, self.upstairs, self.cars, self.old, self.gone = [], [], [], [], []
		self.limit = len(CARS) * RIDERS
		self.start = self.next = 0
		self.group = "Club Visitors"
		GameUnitBotAI.CreateGroup(self.group, GameUnitBotAI.CreateArea(self.group, 60.0, 60.0, 30.0, 30.0, club.x, club.y, club.z))


	def Near(self, place, reach) :
		# is a player within reach metres
		bots = [ w.gm for w in self.guests + self.upstairs + [ c.driver for c in self.cars ] + [ g[1] for g in self.gone ] ]
		for gmpid in MsgSys.GetPropertyList(Common.folders.GameTickers) :
			if gmpid in bots or DI.getFCC(gmpid) != DI.T_GAMEMAIN :
				continue
			gm = Property.CAccess(gmpid)
			if gm.soldierunit and MsgSys.PropertyExists(gm.soldierunit) :
				p = Property.CAccess(Property.CAccess(gm.soldierunit).SGPObjectPropertyID).Position
				if math.hypot((p.x - self.club.x) * 10 - place[0], (p.z - self.club.z) * 10 - place[1]) < reach :
					return 1
		return 0


	def Leave(self, w, now) :
		# a dead one's game main goes 10 s later
		if w.Alive() :
			GameUnitSoldier.Kill(w.pid)
		self.gone.append((now + 10000, w))


	def Tick(self, now) :
		if now < self.next :
			return
		self.next = now + 190
		if not self.start :
			self.start = now			# nobody in the first tick
			return
		for t, w in self.gone[:] :
			if now >= t :
				self.gone.remove((t, w))
				Common.DeleteGameMain(w.gm)
		if len(self.cars) < len(CARS) and now >= self.start :
			self.start = now + 30000
			kinds = [ k for k in CARS if k not in [ c.kind for c in self.cars ] ]
			x, z = ROAD[0]
			if not [ c for c in self.cars + self.old if math.hypot(c.Where()[0] - x, c.Where()[1] - z) < 30 ] :
				self.cars.append(Car(self, kinds[0], 0))
		for c in self.cars[:] :
			if c.Tick(now) :
				LOG("NIGHTCLUB: a %s is out of use" % c.kind)
				self.cars.remove(c)
				self.start = now + 30000
				for w in c.Riders() :
					w.car = None
					self.guests.remove(w)
					self.Leave(w, now)
				self.Leave(c.driver, now)
				c.since = now + 60000
				self.old.append(c)
		for c in self.old[:] :
			# wrecks and stolen cars go when nobody has been near for a minute
			if not MsgSys.PropertyExists(c.pid) :
				self.old.remove(c)
			elif self.Near(c.Where(), 60) :
				c.since = now + 60000
			elif now >= c.since :
				self.old.remove(c)
				GameUnits.EjectUsers(c.pid)
				Property.Delete(c.pid)
		if len(self.upstairs) < 2 :
			name = ("table", "corner")[len(self.upstairs)]
			w = Walker(self, NODES[name][0], NODES[name][1], 1)
			w.at = name
			self.upstairs.append(w)
		for w in self.guests + self.upstairs :
			if not w.Alive() :
				(self.guests, self.upstairs)[w.up].remove(w)
				self.Leave(w, now)
			elif w.stage not in ("ride", "board") and w.Walk(now) :
				w.Next(now)
