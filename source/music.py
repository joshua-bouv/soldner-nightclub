"""The club's music, all of it the game's own. python music.py <Soldner folder>\\game  ->  Content/Sound/music/*.mp3
Needs ffmpeg.
One DJ set of 200 bars (5:43) at 140 beats a minute, in four parts. Every room plays the whole set, each from another song on (NightClub.py).
club_theme     bars   0-48   secretwarstheme, its 16 bar build over the last 16 bars of ambience1
club_credits       48-112   pxmf_credits from its bar 16 on, sped up from 110; the theme's end under its start
club_loading      112-160   Dyn_MapLoad (the loading screen), sped up from 103
club_techno       160-200   ambience1; then bar 0 again
club_out_*     the same, heard through the wall
club_theme_4, club_credits_8 ..   the rest of a song from its bar 4, 8, 16 .. on, for who joins in the middle
club_set       the whole set, for score.py (stays in this folder)"""
import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'Content', 'Sound', 'music')
FF = 'ffmpeg'
SRC = os.path.join(sys.argv[1], 'Content', 'Sound', 'music')
SR, BAR = 44100, 4 * 60 / 140
LOAD1 = 0.194				# where beat 1 of the sped up Dyn_MapLoad is, seconds
CREDITS1 = 0.244			# the same of pxmf_credits
PARTS = [('theme', 0, 48), ('credits', 48, 112), ('loading', 112, 160), ('techno', 160, 200)]
BARS, TAIL = 200, 0.07			# the tail of a part fades out over the start of the next

def load(name, first, effect='anull'):
    raw = subprocess.run([FF, '-v', 'error', '-i', os.path.join(SRC, name + '.mp3'), '-af', effect, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, 'f4').reshape(-1, 2)[int(first * SR):]		# first: where beat 1 is, seconds

def low(x, hz):
    # everything above hz gone, 24 dB an octave, no phase shift
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(np.fft.rfft(x, axis=0) / (1 + (f / hz) ** 4)[:, None], len(x), axis=0)

BOOM, BOOMHZ, MOST = 6, 105, 9		# how loud the bass is next to all the rest, dB; what counts as bass; the most it is raised by
ROOM, DECAY = .4, 1.5			# how loud the hall's echo is, and seconds until it is gone

def echo():
    # the hall: a few early reflections, then noise that dies away, the highs first. No bass in it, that stays tight
    rng, n = np.random.default_rng(3), int(DECAY * SR); t = np.arange(n) / SR; f = np.fft.rfftfreq(n, 1 / SR); ir = np.zeros((n, 2))
    for lo, hi, dies in ((180, 700, 1), (700, 2500, .8), (2500, 9000, .5)):
        ir += np.fft.irfft(np.fft.rfft(rng.standard_normal((n, 2)), axis=0) * ((f >= lo) & (f < hi))[:, None], n, axis=0) * 10 ** (-3 * t / (DECAY * dies))[:, None]
    ir[:int(.022 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum(0))
    for ms, side, g in ((23, 0, .3), (29, 1, .3), (41, 0, .22), (47, 1, .22), (61, 0, .15), (67, 1, .15)): ir[int(ms * SR / 1000), side] += g
    return ir * ROOM

def fast_n(n):
    # a length the Fourier transform is quick at
    return min(2 ** a * 3 ** b * 5 ** c for a in range(1, 26) for b in range(4) for c in range(4) if 2 ** a * 3 ** b * 5 ** c >= n)

def through(x, ir):
    n = fast_n(len(x) + len(ir)); return np.fft.irfft(np.fft.rfft(x, n, axis=0) * np.fft.rfft(ir, n, axis=0), n, axis=0)

def limit(x, top=.86):
    # turns the loudest moments down smoothly instead of cutting them off
    k = int(.004 * SR); p = np.abs(x).max(1); m = np.array([p[i:i + k].max() for i in range(0, len(p), k)])
    g = np.minimum(1, top / np.maximum(m, 1e-9)); q = np.pad(g, 6, mode='edge')
    g = np.min([q[i:i + len(g)] for i in range(13)], 0); g = np.convolve(np.pad(g, 4, mode='edge'), np.ones(9) / 9, 'valid')
    return x * np.interp(np.arange(len(p)), (np.arange(len(g)) + .5) * k, g)[:, None]

def club(mix, at):
    """the set as the club's sound system plays it, and the hall's echo of all before a place"""
    n = at(BARS); x = mix[:n]; bass = low(x, BOOMHZ); gain = np.zeros(n)
    for part, a, b in PARTS:
        p = lambda y: (y[at(a):at(b)] ** 2).mean()
        up = min(MOST, max(0, 10 * np.log10(p(x - bass) / p(bass)) + BOOM)); gain[at(a):at(b)] = 10 ** (up / 20) - 1
        print(part, 'bass +%.1f dB' % up)
    k = int(.4 * SR); c = np.concatenate([[0], np.cumsum(np.pad(gain, (k // 2, k - k // 2 - 1), mode='wrap'))]); gain = (c[k:] - c[:-k]) / k		# the bass changes over .4 s
    f = np.fft.rfftfreq(n, 1 / SR); soft = np.fft.irfft(np.fft.rfft(x, axis=0) * (.72 + .28 / (1 + (f / 7000) ** 4))[:, None], n, axis=0)
    ir = echo(); wet = through(x, ir); wet[:len(ir)] += wet[n:n + len(ir)]; y = soft + bass * gain[:, None] + wet[:n]
    y *= .25 / np.sqrt((y ** 2).mean()); scale = .25 / np.sqrt(((soft + bass * gain[:, None] + wet[:n]) ** 2).mean())
    return limit(y), lambda bar: through(x[at(bar) - 2 * SR:at(bar)], ir)[2 * SR:][:int(TAIL * SR)] * scale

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
    fast = lambda bpm: 'rubberband=tempo=%.6f:transients=crisp' % (140 / bpm)
    credits, loading = load('pxmf_credits', CREDITS1, fast(110)), load('Dyn_MapLoad', LOAD1, fast(103))
    put(techno, 0, 40, 56, [(0, .85), (8, .85), (15.5, .45), (16, 0)])
    put(theme, 0, 0, 55, [(0, .55), (8, .9), (15.9, 1), (48, 1), (52, .5), (55, 0)])
    put(credits, 48, 16, 81, [(48, .7), (52, 1.2), (111.9, 1.2), (112.5, 0)])
    put(loading, 112, 0, 49, [(112, 1.5), (160, 1.35), (160.5, 0)])
    put(techno, 160, 0, 40, [(160, 1.3), (182, 1.3), (192, .85), (200.1, .85)])
    wall = low(mix, 140)
    rms = np.sqrt((mix ** 2).mean()); mix *= .176 / rms; wall *= .176 / rms
    write('club_set', mix)
    ramp = lambda k: np.linspace(0, 1, k)[:, None]
    loud, after = club(mix, at); jobs = []
    for part, a, b in PARTS:
        for name, m, rate, rest in (('club_' + part, loud, '192k', '128k'), ('club_out_' + part, wall, '64k', '40k')):
            for late in [0, 4][:1 + (a == 0)] + list(range(8, b - a, 8)):
                x = np.concatenate([m[at(a + late):at(b)], after(b)]) if m is loud else m[at(a + late):at(b) + int(TAIL * SR)].copy()		# inside a part ends in the echo
                if len(x) < at(b) - at(a + late) + int(TAIL * SR): x = np.concatenate([x, np.zeros((int(TAIL * SR), 2))])
                x[:200] *= ramp(200); k = int(TAIL * SR); x[-k:] *= ramp(k)[::-1]
                jobs.append((name + '_%d' % late * (late > 0), x, rate if late < 8 else rest))
    with ThreadPoolExecutor(8) as ex: list(ex.map(lambda j: write(*j), jobs))

def write(name, x, rate='160k'):
    to = os.path.join(HERE if name == 'club_set' else OUT, name + '.mp3')
    x = np.where(abs(x) > .7, np.sign(x) * (.7 + .28 * np.tanh((abs(x) - .7) / .28)), x)		# soft limit
    subprocess.run([FF, '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-map_metadata', '-1', '-write_xing', '0', '-id3v2_version', '0',
                    '-c:a', 'libmp3lame', '-b:a', rate, to], input=x.astype('f4').tobytes(), check=True)
    print(name, '%.2f s' % (len(x) / SR), 'peak %.2f rms %.3f' % (abs(x).max(), np.sqrt((x ** 2).mean())), os.path.getsize(to) // 1024, 'KB')

main()
