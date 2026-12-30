# Club Söldner: a nightclub for Söldner: Secret Wars

![Club Söldner](preview.png)

A single-player nightclub on three levels, with 51 guests. You start in the street; walk in.

- **Main hall**: through the foyer and a round tunnel of light. Lasers, moving spotlights, a spinning mirror ball, haze, CO2 jets, flames and sparks, a round flashing dancefloor, and a curved wall of eight LED panels that turn and move together.
- **Balcony**: over the main hall, up the stairs from the dancefloor or from the first floor.
- **The Loading Bar**: first floor, up the stairs in the foyer. Its own stage, bar and dancefloor.
- **Rooftop**: up the next stairs. An open-air stage and bar.

Every room plays its own music, all of it from the game: `ambience1` and `secretwarstheme` in the main hall, the loading screen's `Dyn_MapLoad` (sped up) in The Loading Bar and `pxmf_credits` on the roof. The lights follow the beat, except on the roof.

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
