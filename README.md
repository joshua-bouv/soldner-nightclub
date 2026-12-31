# Club Söldner: a nightclub for Söldner: Secret Wars

![Club Söldner](preview.png)

A nightclub on three levels, with 51 guests, for single player and multiplayer. You start in the street; walk in. Cars keep dropping off more guests, who dance, wander round and get picked up again.

- **Main hall**: through the foyer and a round tunnel of light. Lasers, moving spotlights, a spinning mirror ball, haze, CO2 jets, flames, sparks, blinders over the stage, a round flashing dancefloor, a curved wall of eight LED panels that turn and move together, and stacks of loudspeakers whose cones jump on the beat.
- **Balcony**: over the main hall, up the stairs from the dancefloor or from the first floor.
- **The Loading Bar**: first floor, up the stairs in the foyer. Its own stage, bar and dancefloor.
- **Rooftop**: up the next stairs. An open-air stage and bar.
- **New Year**: signs, confetti in the main hall and fireworks behind the club.

The music is one mixed set of 5:43, all of it from the game: `secretwarstheme`, `pxmf_credits`, the loading screen's `Dyn_MapLoad` and `ambience1`. Every room plays the whole set, each starting with another song, and everyone on a server hears the same at the same time. Flames, CO2, sparks and fireworks have sounds of their own.

The lights follow the music. The main hall has 16 looks for its 24 moving heads and five for its lasers, and a new picture every few seconds: few lamps in the quiet parts, tighter and tighter before a drop, everything on at the drop, and sometimes only part of the lamps, or only lasers. The lamps hit with the kick, the snare and the hi-hats, the blinders on the drops and drum rolls.

## Install

Download [`nightclub.pak`](nightclub.pak).

1. Copy `nightclub.pak` into `game\mods` in your Söldner folder. Create the `mods` folder if it's missing.
2. Make a shortcut to `SoeldnerSecretWars.exe` in `game\Bin`.
3. Right-click the shortcut, choose **Properties** and add this to the end of **Target**, after a space (and outside the quotes, if there are any):

```
-uncertified -mods:nightclub.pak
```

The game starts straight in the club. To visit someone else's, join their server from the menu as usual.

- The music's volume is the **effects** slider in the options, not the music slider.
- Don't load it together with other mods, and use your normal shortcut for other servers and the other single-player missions.

## Server

The server and every player need `nightclub.pak`. Make a shortcut to `SoeldnerSecretWarsServer.exe` and add this to its **Target**:

```
-uncertified -mods:nightclub.pak
```

- The mod sets the game mode, the map and the server's name itself. The other settings come from `server.ini`.
- To run it beside another server from the same game folder, also add `-port:20001 -wwwport:7891`. The LAN list only finds ports 20000 to 20003.
- Changes made in the web admin last until the server restarts. Lasting ones go in `server.ini`.
- There's no score and no time limit. Guests who get shot are replaced.

## Source

`Content` holds everything in the pak. `source` holds the Python 3 scripts that make it:

- `build.py`: makes the meshes and shaders, then packs `Content` into `nightclub.pak`. `--plain` leaves out the New Year decorations.
- `tex.py`: draws the textures. Needs numpy and Pillow.
- `music.py`: mixes the music from the game's files. Needs numpy and ffmpeg.
- `score.py`: works out the light show from the music, into `score.txt`. Needs numpy and ffmpeg.
- `looks.py`: the looks of the lamps and lasers, and the choice of which comes when.
- `sfx.py`: makes the sound effects. Needs numpy.
- `check_shaders.py`: checks the shaders for mistakes (Windows only).
