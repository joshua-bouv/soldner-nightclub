"""The club's music: one 88 bar DJ set (2:31) out of two of the game's own tracks, both 140 beats a minute.
python music.py <Soldner folder>\\game  ->  Content/Sound/music/club_in.mp3 and club_out.mp3 (the same, heard through the wall)
Needs ffmpeg.

bars  0-16  last 16 bars of ambience1 (techno) under the 16 bar build of secretwarstheme
     16-48  the theme at full energy
     48-88  techno from its start, under the theme's outro; then bar 0 again (NightClub.py restarts it on the beat)"""
import os, subprocess, sys
import numpy as np
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'Content', 'Sound', 'music')
FF = 'ffmpeg'
SRC = os.path.join(sys.argv[1], 'Content', 'Sound', 'music')
SR, BAR = 44100, 4 * 60 / 140
BARS, TAIL = 88, 0.07			# the tail fades out over the start of the next round

def load(name, first):
    raw = subprocess.run([FF, '-v', 'error', '-i', os.path.join(SRC, name + '.mp3'), '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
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
    for name, x in (('club_in', mix), ('club_out', wall)):
        x = x * (.8 / np.sqrt((mix ** 2).mean()) * .22)
        x = np.where(abs(x) > .7, np.sign(x) * (.7 + .28 * np.tanh((abs(x) - .7) / .28)), x)		# soft limit
        subprocess.run([FF, '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-map_metadata', '-1', '-write_xing', '0', '-id3v2_version', '0',
                        '-c:a', 'libmp3lame', '-b:a', '160k', os.path.join(OUT, name + '.mp3')], input=x.astype('f4').tobytes(), check=True)
        print(name, '%.2f s' % (n / SR), 'peak %.2f rms %.3f' % (abs(x).max(), np.sqrt((x ** 2).mean())), os.path.getsize(os.path.join(OUT, name + '.mp3')) // 1024, 'KB')
main()
