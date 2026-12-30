# Missions/__init__.py of nightclub.pak: single player, straight into the club.
from default import LOG
from BaseMission import *
from Common import Vector3
import DI, Net, Property, menusystem, sgp
import sys
import Common, GamePlay, NightClub, NightClubNet

MAP = NightClubNet.MAP
CLUB = NightClubNet.CLUB


class NightClubMission(BaseMission) :

	def __init__(self) :
		BaseMission.__init__(self)
		self.name = "MissionTitleSandbox"
		self.started = 0

	def Launch(self) :
		self.started = 0
		BaseMission.Launch(self)
		from GameModes.MapLoader import GameMap
		info = GameMap(MAP)
		area = (info.gamearea_x, info.gamearea_z, info.gamearea_half_edge)
		Common.LoadMap(info.mapfile, Common.GameArea(area[0], area[1], area[2]), 1)
		gs = Property.CAccess(self.gamestatepid)
		gs.Lock()
		gs.gamemap_mapfile = info.mapfile
		gs.gamemap_maptitle = "MapTitleSiberia"
		gs.gamemap_gamearea_x, gs.gamemap_gamearea_z, gs.gamemap_gamearea_half_edge = area
		gs.gamemap_desc_strid = "MissionDescSandbox"
		gs.Unlock()
		Common.NewTeam("Blue", 1, 1)
		Common.NewTeam("Red", 2, 2)
		info.Configure()
		Common.SetDaytime(23, 30)
		NightClubNet.club = NightClub.Club(CLUB[0], CLUB[1], area[0], area[1])
		NightClubNet.club.Crowd()
		self.gamemain = Common.CreateGameMain(Net.localClient, "Player", 1)
		Common.CreateGameMainAdditionals(self.gamemain)
		self.RespawnPlayer()		# last: the view goes to the newest soldier
		return 0

	def RespawnPlayer(self) :
		x, z = CLUB[0], CLUB[1] + 5.6		# in the street, in front of the door
		Common.RespawnPlayer(self.gamemain, Vector3(x, sgp.HeightAt(x, z), z), 0)
		GamePlay.NominateCommander(self.gamemain)

	def Tick(self, gametime) :
		if not self.started :
			self.started = 1
			menusystem.Hide(True)
			Common.StopMusic(0.0)
			LOG("NIGHTCLUB: started")


def ListMissions() :
	NightClubNet.Hook(sys._getframe(1).f_globals)
	mission = NightClubMission()
	return dict([(name, mission) for name in ("Player_Base", "Siberia", "Sandbox", "GeneratedMission")])
