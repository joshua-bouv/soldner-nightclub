"""The club's sound effects, all made here from noise. python sfx.py  ->  Content/Sound/music/club_*.wav
club_bang1-4   fireworks: crack, boom, echo off the woods; 2 and 4 crackle after it
club_flame1-2  the flame jets: 0.34 s of gas, then it burns out (Effects/ncfr.txt)
club_co2       the CO2 cannons: valve, 0.82 s of hiss (ncco.txt)
club_spark     the sparkler fountains: 3.1 s of fizz (ncsk.txt)"""
import os, wave
import numpy as np
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'Content', 'Sound', 'music')
SR = 44100
NAMES = ('club_bang1', 'club_bang2', 'club_bang3', 'club_bang4', 'club_flame1', 'club_flame2', 'club_co2', 'club_spark')

def band(x, lo, hi, order=2):
    f = np.fft.rfftfreq(len(x), 1 / SR) + 1e-6
    return np.fft.irfft(np.fft.rfft(x) / np.sqrt((1 + (lo / f) ** (2 * order)) * (1 + (f / hi) ** (2 * order))), len(x))
def line(t, *points): return np.interp(t, *zip(*points))
def unit(x): return x / np.sqrt((x ** 2).mean())
def drops(r, t, rate):
    """random ticks, rate(t) of them a second, each a very short burst"""
    x = (r.random(len(t)) < rate / SR) * r.normal(0, 1, len(t)) * r.random(len(t)) ** 2
    k = np.exp(-np.arange(int(.006 * SR)) / (.0012 * SR))
    return np.convolve(x, k)[:len(t)]

def bang(seed, deep, crackle):
    r = np.random.default_rng(seed); t = np.arange(int(3.4 * SR)) / SR; n = lambda: r.normal(0, 1, len(t))
    crack = unit(band(n(), 500, 4500)) * np.exp(-t / .028) * .55
    body = unit(band(n(), 45, 260 * deep)) * np.exp(-t / .20) * .8
    drop = np.sin(2 * np.pi * np.cumsum(deep * (42 + 60 * np.exp(-t / .07))) / SR) * np.exp(-t / .24) * .9
    x = crack + body + drop; x[:40] *= np.linspace(0, 1, 40)
    far = band(x, 40, 650); y = x.copy()
    for at, how in ((.17, .30), (.31, .24), (.52, .20), (.83, .13), (1.2, .08)):       # back from the trees
        k = int((at + r.uniform(-.03, .03)) * SR); y[k:] += far[:-k] * how
    y += unit(band(n(), 50, 420)) * .11 * line(t, (0, 0), (.08, 1), (.8, .45), (2.2, .08), (3.2, 0))
    if crackle: y += band(drops(r, t, line(t, (.25, 0), (.5, 420), (1.3, 300), (2.4, 0))), 1500, 7500) * line(t, (.25, 0), (.5, 1), (1.4, .7), (2.4, 0)) * .9
    return y

def flame(seed):
    r = np.random.default_rng(seed); t = np.arange(int(1.25 * SR)) / SR; n = lambda: r.normal(0, 1, len(t))
    loud = line(t, (0, 0), (.035, 1), (.34, .85), (.62, .30), (1.2, 0)); flutter = 1 + .38 * unit(band(n(), 6, 24))
    x = unit(band(n(), 50, 240)) * .8 + unit(band(n(), 260, 1300)) * .55 * line(t, (0, 1), (.35, 1), (.8, .2), (1.2, 0)) + unit(band(n(), 1800, 6000)) * .16 * line(t, (0, 1), (.3, .6), (.55, 0))
    thump = np.sin(2 * np.pi * np.cumsum(55 + 45 * np.exp(-t / .03)) / SR) * np.exp(-t / .07) * .8
    return x * loud * flutter + thump * line(t, (0, 0), (.004, 1))

def co2():
    r = np.random.default_rng(7); t = np.arange(int(1.75 * SR)) / SR; n = lambda: r.normal(0, 1, len(t))
    loud = line(t, (0, 0), (.02, 1), (.12, .8), (.82, .7), (.98, .22), (1.7, 0))
    x = unit(band(n(), 2300, 9500)) * .7 + unit(band(n(), 500, 2200)) * .38 + unit(band(n(), 70, 260)) * .30
    valve = unit(band(n(), 180, 1600)) * (np.exp(-t / .012) * .9 + np.where(t > .82, np.exp(-abs(t - .82) / .010), 0) * .3)
    return x * loud * (1 + .10 * unit(band(n(), 9, 40))) + valve

def spark():
    r = np.random.default_rng(9); t = np.arange(int(4.2 * SR)) / SR; n = lambda: r.normal(0, 1, len(t))
    loud = line(t, (0, 0), (.06, 1), (3.05, .9), (3.4, .35), (4.15, 0))
    return (unit(band(n(), 3200, 11000)) * .20 * (1 + .3 * unit(band(n(), 8, 45))) + unit(band(n(), 700, 2400)) * .06 + band(drops(r, t, np.full(len(t), 700.)), 1700, 12000) * .8) * loud

def main():
    os.makedirs(OUT, exist_ok=True)
    made = dict(club_bang1=bang(1, 1.0, 0), club_bang2=bang(2, 1.15, 1), club_bang3=bang(3, .82, 0), club_bang4=bang(4, .95, 1), club_flame1=flame(5), club_flame2=flame(6), club_co2=co2(), club_spark=spark())
    for name in NAMES:
        x = made[name] - made[name].mean(); x = np.tanh(x / abs(x).max() * 1.5); x *= .89 / abs(x).max(); x[-400:] *= np.linspace(1, 0, 400)
        w = wave.open(os.path.join(OUT, name + '.wav'), 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes()); w.close()
        f = abs(np.fft.rfft(x)) ** 2; q = np.fft.rfftfreq(len(x), 1 / SR); c = np.cumsum(f) / f.sum()
        print('%-12s %.2f s  rms of the loudest 0.2 s %.2f  half of it below %d Hz, 90%% below %d Hz' % (name, len(x) / SR, np.sqrt(np.convolve(x ** 2, np.ones(8820) / 8820, 'valid').max()), q[np.searchsorted(c, .5)], q[np.searchsorted(c, .9)]))
if __name__ == '__main__': main()
