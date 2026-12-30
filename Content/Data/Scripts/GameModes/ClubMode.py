# ClubMode.py - the game mode "Nightclub": no score and no end, the server keeps the guests.
from BaseGameMode import *
import sys
import NightClub, NightClubNet
from Common import Vector3
import sgp

INI = "$0/bin/config/nightclub.ini"


def Create() :
	return ClubMode()


class ClubMode(TeamGameMode) :

	def __init__(self) :
		TeamGameMode.__init__(self)
		self.modename = "Nightclub"
		self.localized_modename = NightClubNet.MODE
		self.localized_modedesc = "GMDescNightclub"
		self.night = self.arrivals = 0


	def ConfigureForMap(self, gamemap) :
		if gamemap.resourcename != NightClubNet.MAP :
			return "the club is only on %s" % NightClubNet.MAP
		return TeamGameMode.ConfigureForMap(self, gamemap)


	def StartNextRound(self) :
		NightClubNet.NoGuestScore(sys._getframe(1).f_globals)
		TeamGameMode.StartNextRound(self)
		NightClubNet.Remove()
		area = Common.currentgamearea
		NightClubNet.club = NightClub.Club(NightClubNet.CLUB[0], NightClubNet.CLUB[1], area.x, area.z, 0)
		NightClubNet.club.Crowd()


	def RespawnPlayer(self, gmpid, preferredgoal) :
		# on the street in front of the red carpet, 18 places
		place = self.arrivals % 18
		self.arrivals += 1
		x = NightClubNet.CLUB[0] + (place % 3 - 1) * 0.12
		z = NightClubNet.CLUB[1] + 5.5 + (place / 3) * 0.15
		Common.RespawnPlayer(gmpid, Vector3(x, sgp.HeightAt(x, z), z), 0)
		return True


	def Tick(self, gametime) :
		TeamGameMode.Tick(self, gametime)
		if gametime >= self.night :		# always the same time of night
			self.night = gametime + 600000
			Common.SetDaytime(23, 30)
		NightClubNet.club.Dance(gametime)


	def MapGoalsAchieved(self, gametime) :
		return 0


#
# A server with this mod always runs the club. It reads server.ini, but never writes to it.
#

def _LoadServerConfig(pid, load = AdvancedServerConfig.LoadServerConfig) :
	load(pid)
	serverconfig = Property.CAccess(pid)
	serverconfig.Lock()
	serverconfig.servername = "Club S\xf6ldner"
	serverconfig.gamemode = "Nightclub"
	serverconfig.gamemap = NightClubNet.MAP
	serverconfig.Unlock()


def _LoadAdvancedConfig(pid, load = AdvancedServerConfig.LoadAdvancedConfig) :
	load(pid)
	for name in ("AdvancedServerConfig", "admin") :
		if sys.modules.has_key(name) :
			sys.modules[name].server_ini_path = INI
	Common.mapcyclefilename = "$0/bin/config/nightclub_maps.txt"


AdvancedServerConfig.LoadServerConfig = _LoadServerConfig
AdvancedServerConfig.LoadAdvancedConfig = _LoadAdvancedConfig
