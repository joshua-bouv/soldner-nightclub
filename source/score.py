"""The light score of a song: how bright at every quarter of a beat, the drum hits, when the colour changes, when the machines go off.
python score.py  ->  score.txt, which build.py packs and NightClub.py plays.
Needs numpy, ffmpeg and club_set.mp3 (music.py)."""
import bisect, json, os, re, subprocess
import numpy as np
FF, SR, HOP = 'ffmpeg', 44100, 220
CALM, GROOVE, PEAK, DARK, DROP, FLASH, RUSH = range(7)
LEVEL = (.4, .75, .95, 0, 1, .85, 1)         # of each look, when the song brings no levels of its own
# the normal club's set (music.py): (beat, 0..1), a line between the points, jumps stay jumps; dark only just before the drops
CLUB = [(0, .5), (31.9, .62), (32, .72), (47.9, .75), (48, .45), (61.9, .72), (62, 0), (63.9, 0), (64, 1), (191.9, .97), (192, .5), (223.9, .55), (224, .66), (253.9, .78), (254, 0), (255.9, 0),
        (256, 1), (319.9, .95), (320, .5), (351.9, .62), (352, .74), (381.9, .82), (382, 0), (383.9, 0), (384, 1), (447.9, .97), (448, .66), (463.9, .7), (464, .92), (479.9, .88), (480, .76), (511.9, .76),
        (512, .92), (527.9, .88), (528, .76), (559.9, .74), (560, .48), (607.9, .55), (608, .62), (631.9, .85), (632, .95), (637.9, 1), (638, 0), (639.9, 0), (640, 1), (671.9, .88), (672, .78), (735.9, .72),
        (736, .8), (783.9, .76), (784, .95), (800, .9)]
GAP = .97                                   # beats between two hits of the same lamps, and of the whole room


def bands(path):
    x = np.frombuffer(subprocess.run([FF, '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, 'f4')
    w, fr = 1024, np.fft.rfftfreq(1024, 1 / SR)
    x = np.pad(x, w // 2); win = np.hanning(w).astype('f4'); out = []
    for i in range(0, len(x) - w, HOP * 4000):                      # in pieces: the whole song at once takes gigabytes
        s = np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(x[i:i + HOP * 3999 + w], w)[::HOP] * win)) ** 2
        out.append(np.stack([s[:, (fr >= a) & (fr < b)].sum(1) for a, b in ((30, 130), (180, 320), (1500, 5000), (30, 11000), (6000, 11000))], 1))
    return np.concatenate(out)


def look(cues, b):
    return cues[max(0, bisect.bisect_right([c[0] for c in cues], b) - 1)][1]


def drums(e, bpm, beats, late):
    """(beat, strength) of the kicks, of the snares and of the hats: only the places where the pattern has one, at the time it is really played"""
    t = (np.arange(len(e)) * HOP / SR - late) * bpm / 60
    l = np.log1p(20 * np.sqrt(e)); up = np.maximum(l[3:] - l[:-3], 0); tb = t[1:-2]
    out = []
    for o in (up[:, 0], up[:, 1] + up[:, 2], up[:, 4]):
        hits, tops = [], []
        for s in range(0, beats, 32):
            peak = np.zeros((4, 32)); when = np.zeros((4, 32))
            for r in range(4):
                for k in range(32):
                    b = s + r * 8 + k / 4; i, j = np.searchsorted(tb, (b - .09, b + .09))
                    if j > i: q = i + int(o[i:j].argmax()); peak[r, k], when[r, k] = o[q], tb[q]
            mean = peak.mean(0); top = mean.max(); tops.append(top)
            hits += [(max(0, float(when[r, k])), float(peak[r, k] / top), float(peak[r, k])) for r in range(4) for k in range(32) if mean[k] > .42 * top and mean[k] >= max(mean[k - 1], mean[(k + 1) % 32]) and peak[r, k] > .4 * top]
        least = .45 * np.percentile(tops, 75)                          # a voice or a chord in a quiet part is no drum
        out.append(sorted(h[:2] for h in hits if h[2] > least))
    return out


def thin(hits, gap=GAP):
    """the strongest first, none closer than gap"""
    out = []
    for b, s in sorted(hits, key=lambda h: -h[1]):
        i = bisect.bisect(out, b)
        if (i == 0 or b - out[i - 1] >= gap) and (i == len(out) or out[i] - b >= gap): out.insert(i, b)
    return out


def spaced(times, gap):
    out = []
    for t in sorted(times):
        if not out or t - out[-1] >= gap: out.append(t)
    return out


def follow(e, bpm, beats, late):
    """how much the music plays at every quarter beat (0..1), its accents [(beat, 0..1)] and its rolls [(beat, beats)]"""
    t = (np.arange(len(e)) * HOP / SR - late) * bpm / 60; grid = np.arange(beats * 4) / 4
    def mean(x, before, after):
        c = np.concatenate([[0], np.cumsum(x, dtype='f8')]); i, j = np.searchsorted(t, grid - before), np.searchsorted(t, grid + after); j = np.maximum(j, i + 1); j = np.minimum(j, len(x)); i = np.minimum(i, j - 1)
        return (c[j] - c[i]) / (j - i)
    db = lambda k, *w: 10 * np.log10(mean(e[:, k], *w) + 1e-6)
    part = lambda x, span: np.clip((x - np.percentile(x, 85)) / span + 1, 0, 1)
    en = .3 * part(db(3, .1, .9), 16) + .4 * part(db(0, .1, .9), 18) + .3 * part(db(2, .1, .9), 16)
    for i in range(1, len(en)): en[i] = max(en[i], en[i - 1] - .14)                             # up at once, down within two beats
    # accents: more plays after this beat than before it, or a crash
    c = np.concatenate([[0], np.cumsum(en)]); at = np.arange(4, beats - 4); q = at * 4
    rise = (c[q + 8] - c[q]) / 8 - (c[q] - c[q - 8]) / 8
    high = db(2, 0, .8); before = 10 * np.log10(mean(e[:, 2], 4, -.05) + 1e-6); crash = np.clip((high - before)[q] / 5, 0, 1) * (en[q] > .5)
    force = (np.clip(rise / .35, 0, 1) + .8 * crash) * np.where(at % 8 == 0, 1.3, np.where(at % 4 == 0, 1.1, .75)) * np.clip((np.minimum(en[q + 3], en[q + 7]) - .6) / .2, 0, 1)
    accents = [(int(b), float(min(1, f)), float(r)) for b, f, r in zip(at, force, rise) if f > .3]
    # rolls: a hit on every quarter of the beat, where the beats before had fewer
    l = np.log1p(20 * np.sqrt(e[:, 1])); up = np.maximum(l[3:] - l[:-3], 0); top = np.percentile(up, 97)
    i, j = np.searchsorted(t[1:-2], grid - .08), np.searchsorted(t[1:-2], grid + .08)
    on = np.array([up[a:b].max() if b > a else 0 for a, b in zip(i, j)]) > .5 * top; many = on.reshape(-1, 4).sum(1) >= 4; rolls, b = [], 0
    while b < beats:
        n = b
        while n < beats and many[n]: n += 1
        if 2 <= n - b <= 16 and many[max(0, b - 16):b].mean() < .4: rolls.append((b, n - b))
        b = max(n, b + 1)
    tracks = [part(db(0, .05, .5), 14), part(db(1, .1, .9), 14), part(db(4, .1, .9), 16)]            # the bass, the middle and the highs on their own
    for x in tracks:
        for i in range(1, len(x)): x[i] = max(x[i], x[i - 1] - .2)
    return en, accents, rolls, tracks


# the lamps in groups: heads front, left, right, back and two rings inside; what each listens to: (track, which of its hits), the first ones stay on the longest
HEADS, FANS = ('f', 'l', 'r', 'k', 'i', 'j'), ('u', 'v')
PARTS = [
    dict(i=(2, 0), j=(2, 1), f=(0, None), l=(1, 0), r=(1, 1), k=(0, None)),
    dict(f=(1, None), l=(0, 0), r=(0, 1), i=(2, 0), j=(2, 1), k=(1, None)),
    dict(l=(1, None), r=(1, None), i=(0, 0), j=(0, 1), f=(2, 0), k=(2, 1)),
    dict(j=(1, 1), i=(1, 0), l=(2, 0), r=(2, 1), f=(0, None), k=(0, None))]
ON = (0, .3, .42, .54, .64, .72)                                    # the level from which one more group joins
BLINDS = ('l0', 'l1', 'l2', 'r0', 'r1', 'r2', 't0', 't1', 't2')     # the towers from the bottom up, the truss from the outside in
RUNS = [{'l0': 0, 'r0': 0, 'l1': 1, 'r1': 1, 'l2': 2, 'r2': 2, 't0': 3, 't1': 4, 't2': 5},                          # up both towers and in to the middle
        {'l0': 0, 'l1': 1, 'l2': 2, 't0': 3, 'r2': 0, 'r1': 1, 'r0': 2, 't1': 1, 't2': 2},                          # up on the left, down on the right
        {'t2': 0, 't1': 1, 't0': 2, 'l2': 3, 'r2': 3, 'l1': 4, 'r1': 4, 'l0': 5, 'r0': 5},                          # out of the middle and down
        {'l0': 0, 'l2': 0, 't1': 0, 'r0': 2, 'r2': 2, 't0': 2, 'l1': 1, 'r1': 3, 't2': 1}]                          # to and fro


def packed(hits, beats):
    """hits as text, a letter for every quarter beat: blank or when exactly"""
    out = [' '] * (beats * 4)
    for b in hits:
        q = int(round(b * 4))
        if 0 <= q < len(out): out[q] = chr(48 + int(round((b * 4 - q + .5) * 70)))
    return ''.join(out)


def groups(lv, tracks, hits, accents, rolls, steps, dark, flash, beats):
    """{group: (level, hits)} of the heads and the laser fans"""
    n = beats * 4; level = {g: np.zeros(n) for g in HEADS + FANS}; mine = {g: [] for g in HEADS + FANS}
    heard = [np.clip((x[:n] - .25) / .5, 0, 1) for x in tracks]
    calm = np.convolve(np.pad(lv, 4, 'edge'), np.ones(9) / 9, 'valid')
    rolling = np.zeros(n, bool)
    for b, k in rolls: rolling[int(b * 4):int((b + k) * 4)] = True
    at = lambda b: min(n - 1, max(0, int(b * 4 + .5)))
    grid = np.arange(n) // 4; every = grid // 8 % 4; full = np.zeros(n, bool)       # every 8 beats others rest, the fourth time none; none after a drop
    for b in flash: full[int(b * 4):int(b * 4) + 32] = True
    rest = {g: ~full & (every == k) for k, who in enumerate((('k', 'u'), ('l', 'r', 'v'), ('i', 'j', 'u'))) for g in who}
    rest['v'], rest['u'] = ~full & (every == 1), ~full & ((every == 0) | (every == 2)); rest['f'] = np.zeros(n, bool)
    for s, (p, q) in enumerate(zip(steps, steps[1:] + [beats])):
        for k, (g, (track, which)) in enumerate(PARTS[s % len(PARTS)].items()):
            z = slice(p * 4, q * 4); gate = np.clip((calm[z] - ON[k]) / .08, 0, 1) if k else 1
            own = heard[track][z] if k else np.maximum(heard[track][z], .8)
            level[g][z] = lv[z] * gate * np.maximum(own, np.where(full[z], .9, 0)) * ~(rest[g][z] & (k > 0))
            mine[g] += [(b, f) for i, (b, f) in enumerate(h for h in hits[track] if p <= h[0] < q) if which is None or i % 2 == which]
        for k, g in enumerate(FANS):                                # the lasers: the highs, only when a lot plays
            z = slice(p * 4, q * 4); level[g][z] = np.clip((calm[z] - (.6, .74)[k ^ s % 2]) / .06, 0, 1) * lv[z] * heard[2][z] * ~rest[g][z]
            mine[g] += [(b, f) for i, (b, f) in enumerate(h for h in hits[2] if p <= h[0] < q) if i % 2 == k]
    for g in level: mine[g] = [h for h in mine[g] if level[g][at(h[0])] > .1 and not rolling[at(h[0])]] + [(b, 2) for b, f, r in accents if f > .8 and level[g][at(b)] > .1]
    for b, k in rolls:                                              # a roll runs round the room
        for i in range(int(k * 4)): mine[('f', 'l', 'i', 'r', 'j', 'k')[i % 6]].append((b + i / 4, 1.5))
        z = slice(int(b * 4), int((b + k) * 4))
        for g in HEADS: level[g][z] = np.maximum(level[g][z], .8 * lv[z])
    for d, u in dark:
        for g in level: level[g][int(d * 4):int(u * 4)] = 0
    return {g: (''.join(chr(48 + int(round(v * 70))) for v in np.clip(level[g], 0, 1)), packed(thin(mine[g]), beats)) for g in level}


def blinds(flash, bursts, rolls, beats):
    """{lamp: hits} of the blinders: all at once, or a run over the lamps in one of four orders; upwards in a roll"""
    out = {g: [(b, 3) for b in flash] for g in BLINDS}
    for i, (b, k) in enumerate(bursts):
        run = RUNS[0 if any(p < b + k and b < p + m for p, m in rolls) else 1 + i % 3]; turn = (max(run.values()) + 1) / 4; turn = max(turn, 1)
        for g in BLINDS:
            t = b + run[g] / 4
            while t < b + k: out[g].append((t, 1)); t += turn
    return {g: packed(thin(out[g]), beats) for g in BLINDS}


def make(path, bpm, beats, cues, levels=None, late=.0251, hand=.4):
    """late: where beat 1 is in the file, seconds (an MP3 of music.py: 25 ms, the encoder's delay); hand: how much of the level comes from levels or the looks, the rest from what is heard"""
    e = bands(path) if isinstance(path, str) else path
    en, accents, rolls, tracks = follow(e, bpm, beats, late)
    kick, snare, hats = drums(e, bpm, beats, late)
    plays = lambda b: look(cues, b + .1) != DARK and en[min(len(en) - 1, int(b * 4 + 1))] > .3
    kick, snare, hats = [[h for h in l if plays(h[0])] for l in (kick, snare, hats)]
    ha, hb = thin(kick), thin(snare)
    room = thin([(t, s * 1.1) for t, s in snare] + kick)
    # the blinders: all at once where the music comes back, then a burst that runs from lamp to lamp; bursts at the accents and rolls, the strongest first
    drop = [at for at, what in cues if what == DROP]
    want = [(at, 2, 8) for at, what in cues if what == DROP and (hand or en[min(len(en) - 1, int(at) * 4 + 2)] > .7)] + [(b, 1.5, n) for b, n in rolls if n >= 3 and (b + n) % 4 == 0 and en[b * 4:(b + n) * 4].mean() > .45 and en[min(len(en) - 1, (b + n) * 4 + 4)] > .7] + [(b, f, 3 + round(5 * f)) for b, f, r in accents]
    for i, (at, what) in enumerate(cues):
        if what == RUSH: want.append((at, 1.6, (cues[i + 1][0] if i + 1 < len(cues) else beats) - at))
        if what == FLASH and hand: want.append((at, .8, 4))
    dark = [(c[0], n[0]) for c, n in zip(cues, cues[1:] + [(beats, 0)]) if c[1] == DARK]
    bursts = []
    def put(b, n):
        n = min([n, 12, beats - b] + [d - b for d, _ in dark if d >= b] + [p - b for p, _ in bursts if p > b])
        if n < 2 or any(d <= b < u for d, u in dark) or any(p <= b < p + l + 3 for p, l in bursts): return
        bursts.append((b, n)); bursts.sort()
    for b, f, n in sorted(want, key=lambda w: -w[1]):
        if f >= .6: put(b, n)
    for b in range(0, beats - 4, 8):                                 # a long loud part without any accent: one on the line of 8 bars
        if b % 32 == 28 and en[b * 4:b * 4 + 16].min() > .85 and not any(p + l > b - 20 and p < b + 12 for p, l in bursts): put(b, 4)
    flash = sorted(set(thin([(b, 2) for b in drop if (b, 2, 8) in want] + [(b, f) for b, f, r in accents if r > .3 and f > .8], 8)))
    room = thin([(t, 2) for t in flash] + [(t, 1) for t in room])
    # level: what is heard, with the song's own points or looks; black only where the looks say so
    grid = np.arange(beats * 4) / 4; lv = en
    if hand:
        own = np.interp(grid, *zip(*levels)) if levels else np.array([LEVEL[look(cues, g)] for g in grid])
        lv = hand * own + (1 - hand) * en
    long = np.convolve(np.pad(lv, 64, 'edge'), np.ones(129) / 129, 'valid'); rank = np.argsort(np.argsort(long)) / len(long)
    lv = np.clip(.14 + .86 * lv ** 1.25 * (.84 + .2 * rank), 0, 1)
    for d, u in dark: lv[(grid >= d) & (grid < u)] = 0
    # colour: with every new part, and every 16 beats in the loud ones
    steps, last = [0], cues[0][1]
    for g in range(1, beats):
        now = look(cues, g)
        kind = {DROP: PEAK, FLASH: last, RUSH: last}.get(now, now)
        if (kind != last or look(cues, g - .5) != DROP == now or g - steps[-1] >= (32 if kind == CALM else 16)) and kind != DARK and g - steps[-1] >= 4: steps.append(g)
        if kind != DARK: last = kind
    drops = [at for at, what in cues if what == DROP]
    peaks = [d + k for d in drops for k in range(16, 64, 16) if look(cues, d + k) in (PEAK, DROP) and not any(d < x <= d + k for x in drops)]
    shots = {'nc_flame': spaced(drops + peaks, 6), 'nc_co2': spaced(drops + [p + 8 for p in drops + peaks if look(cues, p + 8) == PEAK], 6),
             'nc_spark': spaced(drops + peaks, 31), 'nc_confetti': spaced([d for d in drops if look(cues, d + 15) == PEAK], 32)}
    real = [(b, n) for b, n in rolls if n >= 3 and en[b * 4:(b + n) * 4].mean() > .45] + [(at, (cues[i + 1][0] if i + 1 < len(cues) else beats) - at) for i, (at, what) in enumerate(cues) if what == RUSH]
    return dict(groups=groups(lv, tracks, (kick, snare, hats), accents, real, steps, dark, flash, beats), blinds=blinds(flash, bursts, real, beats), beats=beats, level=''.join(chr(48 + int(round(v * 70))) for v in lv), a=ha, b=hb, room=room, fa=flash, fb=flash, bs=[p for p, _ in bursts], bl=[l for _, l in bursts], steps=steps, shots=shots)


def lit(s):
    """as Python for the game"""
    num = lambda l: '[' + ', '.join('%.6g' % round(v, 3) for v in l) + ']'
    return '{ "beats" : %d, "level" : %s,\n\t"a" : %s,\n\t"b" : %s,\n\t"room" : %s,\n\t"fa" : %s,\n\t"fb" : %s,\n\t"bs" : %s,\n\t"bl" : %s,\n\t"steps" : %s,\n\t"shots" : { %s },\n\t"groups" : %s,\n\t"blinds" : %s }' % (
        s['beats'], json.dumps(s['level']), *[num(s[k]) for k in ('a', 'b', 'room', 'fa', 'fb', 'bs', 'bl', 'steps')], ', '.join('"%s" : %s' % (k, num(v)) for k, v in s['shots'].items()), '{ %s }' % ', '.join('"%s" : (%s, %s)' % (g, json.dumps(a), json.dumps(b)) for g, (a, b) in s['groups'].items()), json.dumps(s['blinds']))


if __name__ == '__main__':
    HERE = os.path.dirname(os.path.abspath(__file__)); env = {}
    game = open(os.path.join(HERE, '..', 'Content', 'Data', 'Scripts', 'NightClub.py'), encoding='latin-1').read()
    exec(re.search(r'^CALM, .*?^BARCUES = [^\n]*', game, re.S | re.M).group(0), env)
    with open(os.path.join(HERE, 'score.txt'), 'w', newline='\n') as f:
        f.write(lit(make(os.path.join(HERE, 'club_set.mp3'), 140, 800, env['HALLCUES'], CLUB)) + '\n')
