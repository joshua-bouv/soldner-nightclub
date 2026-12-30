# Missions/__init__.py of nightclub.pak: single player, straight into the club.
from default import LOG
from BaseMission import *
from Common import Vector3
import Camera, DI, Net, Property, menusystem, sgp
import Common, GamePlay, NightClub

MAP = "Siberia_nightclub"
CLUB = (257696.0, 194863.5)


class NightClubMission(BaseMission) :

	def __init__(self) :
		BaseMission.__init__(self)
		self.name = "MissionTitleSandbox"
		self.started = 0
		self.club = None

	def Launch(self) :
		self.started, self.club = 0, None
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
		self.club = NightClub.Club(CLUB[0], CLUB[1], area[0], area[1])
		self.club.Crowd()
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
		if self.club :
			p = Property.CAccess(Camera.PID()).Position
			self.club.Tick(gametime, p.x, p.y, p.z)
#TEST


def ListMissions() :
	mission = NightClubMission()
	return dict([(name, mission) for name in ("Player_Base", "Siberia", "Sandbox", "GeneratedMission")])
