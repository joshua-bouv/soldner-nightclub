# NightClubNet.py - the club in a network game: every player's PC builds its own club and runs its own show.
import Camera, MsgSys, Property
import NightClub
from default import LOG

MODE = "GMNightclub"
MAP = "Siberia_nightclub"
CLUB = (257696.0, 194863.5)		# middle of the main hall on the map
club = None


def NoGuestScore(ns) :
	# guests are not players: hitting one does not count
	if not ns.has_key("NightClubScore") :
		score = ns["NightClubScore"] = ns["OnScore"]
		ns["OnScore"] = lambda fromplayer, toplayer, weaponname : toplayer and score(fromplayer, toplayer, weaponname)


def Hook(ns) :
	# ns: the names of MileStone.py, whose functions the game calls
	if ns.has_key("NightClubHook") :
		return
	ns["NightClubHook"] = 1
	NoGuestScore(ns)
	start, clean, restart, tick = [ ns[n] for n in ("OnGameStart", "CleanGame", "OnMapRestart", "GameTick") ]

	def OnGameStart() :
		start()
		Build(Property.CAccess(ns["gamestatepid"]))

	def CleanGame() :
		Remove()
		clean()

	def OnMapRestart(roundrestartonly) :
		Remove()
		restart(roundrestartonly)

	def GameTick(gametime) :
		tick(gametime)
		if club :
			p = Property.CAccess(Camera.PID()).Position
			club.Tick(gametime, p.x, p.y, p.z)

	for f in (OnGameStart, CleanGame, OnMapRestart, GameTick) :
		ns[f.__name__] = f


def Build(gs) :
	global club
	Remove()
	LOG("NIGHTCLUB: joined a game of %s on %s" % (gs.gamemodename, gs.gamemap_mapname))
	if gs.gamemodename == MODE :
		club = NightClub.Club(CLUB[0], CLUB[1], gs.gamemap_gamearea_x, gs.gamemap_gamearea_z)


def Remove() :
	global club
	if club :
		club.Remove()
		club = None
