"""The club's music, all of it the game's own. python music.py <Soldner folder>\\game  ->  Content/Sound/music/*.mp3
Needs ffmpeg.
club_load  The Loading Bar: Dyn_MapLoad (the loading screen) sped up from 103 to 140 beats a minute, 48 bars
club_roof  roof terrace: pxmf_credits as it is
club_in    main hall: one 88 bar DJ set (2:31) out of two tracks, both 140 beats a minute
club_out   the same, heard through the wall
club_in_b, club_out_b   both from bar 4 on

bars  0-16  last 16 bars of ambience1 (techno) under the 16 bar build of secretwarstheme
     16-48  the theme at full energy
     48-88  techno from its start, under the theme's outro; then bar 0 again (NightClub.py restarts it on the beat)"""
import os, subprocess, sys
import numpy as np
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'Content', 'Sound', 'music')
FF = 'ffmpeg'
SRC = os.path.join(sys.argv[1], 'Content', 'Sound', 'music')
SR, BAR = 44100, 4 * 60 / 140
LOAD1 = 0.17				# where beat 1 of the sped up Dyn_MapLoad is, seconds
BARS, TAIL = 88, 0.07			# the tail fades out over the start of the next round

def load(name, first, effect='anull'):
    raw = subprocess.run([FF, '-v', 'error', '-i', os.path.join(SRC, name + '.mp3'), '-af', effect, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, 'f4').reshape(-1, 2)[int(first * SR):]		# first: where beat 1 is, seconds

def low(x, hz):
    # everything above hz gone, 24 dB an octave, no phase shift
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(np.fft.rfft(x, axis=0) / (1 + (f / hz) ** 4)[:, None], len(x), axis=0)

def main():
    os.makedirs(OUT, exist_ok=True)
    techno, theme = load('ambience1', .035), load('secretwarstheme', .018)
    n = int((BARS * BAR + TAIL) * SR); at = lambda bar: int(bar * BAR * SR)
    mix = np.zeros((n, 2))
    def put(x, bar, first, last, points):
        # x from its bar `first` to `last` at `bar` of the set; points: (bar of the set, loudness)
        part = x[at(first):at(last) + int(TAIL * SR)]; a = at(bar); part = part[:n - a]
        t = (a + np.arange(len(part))) / SR / BAR
        mix[a:a + len(part)] += part * np.interp(t, *zip(*points))[:, None]
    put(techno, 0, 40, 56, [(0, .85), (8, .85), (15.5, .45), (16, 0)])
    put(theme, 0, 0, 55, [(0, .55), (8, .9), (15.9, 1), (48, 1), (52, .6), (55, 0)])
    put(techno, 48, 0, 40, [(48, 1.3), (70, 1.3), (80, .85), (88.1, .85)])
    k = int(.005 * SR); mix[:k] *= np.linspace(0, 1, k)[:, None]
    k = int(TAIL * SR); mix[-k:] *= np.linspace(1, 0, k)[:, None]
    wall = low(mix, 140)
    rms = np.sqrt((mix ** 2).mean())
    write('club_in', mix * .176 / rms); write('club_out', wall * .176 / rms, '64k')
    for name, m, rate in (('club_in_b', mix, '160k'), ('club_out_b', wall, '64k')):
        m = m[at(4):] * .176 / rms; m[:200] *= np.linspace(0, 1, 200)[:, None]; write(name, m, rate)
    x = load('Dyn_MapLoad', LOAD1, 'rubberband=tempo=%.6f:transients=crisp' % (140 / 103.02))[:int((48 * BAR + TAIL) * SR)].astype(float)
    x[-k:] *= np.linspace(1, 0, k)[:, None]; x[:200] *= np.linspace(0, 1, 200)[:, None]
    write('club_load', x * .17 / np.sqrt((x ** 2).mean()))
    x = load('pxmf_credits', 0)
    write('club_roof', x * .13 / np.sqrt((x ** 2).mean()))

def write(name, x, rate='160k'):
    x = np.where(abs(x) > .7, np.sign(x) * (.7 + .28 * np.tanh((abs(x) - .7) / .28)), x)		# soft limit
    subprocess.run([FF, '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-map_metadata', '-1', '-write_xing', '0', '-id3v2_version', '0',
                    '-c:a', 'libmp3lame', '-b:a', rate, os.path.join(OUT, name + '.mp3')], input=x.astype('f4').tobytes(), check=True)
    print(name, '%.2f s' % (len(x) / SR), 'peak %.2f rms %.3f' % (abs(x).max(), np.sqrt((x ** 2).mean())), os.path.getsize(os.path.join(OUT, name + '.mp3')) // 1024, 'KB')

main()
