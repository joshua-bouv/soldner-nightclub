# Club Söldner: a nightclub for Söldner: Secret Wars

![Club Söldner](preview.png)

A single-player nightclub. You start outside the door; walk in.

- Lasers, moving spotlights, a disco ball, haze and CO2 jets.
- Flame and spark machines on the stage.
- A flashing dancefloor, a video wall, and six screens that turn and move up and down.
- A DJ, a barman and 22 dancing soldiers.
- A mix of two of the game's own tracks, `ambience1` and `secretwarstheme`. The lights follow the beat. From outside you hear it muffled through the wall.

## Install

Download [`nightclub.pak`](nightclub.pak).

1. Copy `nightclub.pak` into `game\mods` in your Söldner folder. Create the `mods` folder if it's missing.
2. Make a shortcut to `SoeldnerSecretWars.exe` in `game\Bin`.
3. Right-click the shortcut, choose **Properties** and add this to the end of **Target**, after a space (and outside the quotes, if there are any):

```
-uncertified -mods:nightclub.pak
```

The game starts straight in the club.

- The music's volume is the **effects** slider in the options, not the music slider.
- Don't load it together with other mods, and use your normal shortcut to play online or the other single-player missions.

## Source

`Content` holds everything in the pak. `source` holds the Python 3 scripts that make it:

- `build.py`: makes the meshes and shaders, then packs `Content` into `nightclub.pak`.
- `tex.py`: draws the textures. Needs numpy and Pillow.
- `music.py`: mixes the music from the game's files. Needs numpy and ffmpeg.
- `check_shaders.py`: checks the shaders for mistakes (Windows only).
