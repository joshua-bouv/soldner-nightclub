"""The light score of a song: how bright at every quarter of a beat, the drum hits, when the colour changes, when the machines go off.
python score.py  ->  score.txt, which build.py packs and NightClub.py plays.
Needs numpy, ffmpeg and club_set.mp3 (music.py)."""
import bisect, json, os, re, subprocess
import numpy as np
FF, SR, HOP = 'ffmpeg', 44100, 220
CALM, GROOVE, PEAK, DARK, DROP, FLASH, RUSH = range(7)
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


BANDS = ((40, 120, .025), (1200, 5000, .010), (7000, 14000, .008))    # kick, snare, hat: from, to (Hz), how long a look (s)
RISE = 6                                    # dB: a drum makes its band jump at least this much, a chord or a voice does not


def hear(path, bpm, beats, late):
    """what a listener hears. rise[kick, snare, hat][quarter beat]: how far the band jumps there, dB; near[...]: how close to its loud places it gets, dB;
    spec[beat][28 bands] and loud[beat], bass, top: how loud, dB"""
    x = np.frombuffer(subprocess.run([FF, '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, 'f4')
    x = np.pad(x, (0, max(0, int((late + (beats + 2) * 60 / bpm) * SR) - len(x)))); grid = np.arange(beats * 4) / 4; rise, near = np.zeros((2, 3, beats * 4))
    for k, (lo, hi, w) in enumerate(BANDS):
        es, n, pad = [], SR * 60, SR; w = int(w * SR)
        for i in range(0, len(x), n):                                   # a minute at a time
            y = x[max(0, i - pad):i + n + pad]; f = np.fft.rfftfreq(len(y), 1 / SR); X = np.fft.rfft(y); X[(f < lo) | (f >= hi)] = 0
            z = np.fft.irfft(X, len(y)); z = np.pad(z, (pad if i == 0 else 0, w)); c = np.concatenate([[0], np.cumsum(z ** 2)])
            at = pad + np.arange(-i % HOP, min(n, len(x) - i), HOP); es.append(10 * np.log10((c[at + w] - c[at]) / w + 1e-8).astype('f4'))
        e = np.concatenate(es); tb = ((np.arange(len(e)) * HOP + w / 2) / SR - late) * bpm / 60; hop = HOP / SR; a, b, m = int(.09 / hop), int(.055 / hop), int(.01 / hop); loud = np.percentile(e, 95)
        for q, j in enumerate(np.searchsorted(tb, grid)):
            top = e[j:j + b].max(); rise[k, q] = top - np.median(e[max(0, j - a):max(1, j - m)]); near[k, q] = top - loud
    edge = np.geomspace(40, 14000, 29); spec, loud, bass, high = np.zeros((beats, 28)), np.zeros(beats), np.zeros(beats), np.zeros(beats); n = int(60 / bpm * SR); f = np.fft.rfftfreq(n, 1 / SR)
    for b in range(beats):
        i = max(0, int((late + b * 60 / bpm) * SR)); e = np.abs(np.fft.rfft(x[i:i + n])) ** 2 / n ** 2; c = np.concatenate([[0], np.cumsum(e)]); db = lambda lo, hi: 10 * np.log10(c[np.searchsorted(f, hi)] - c[np.searchsorted(f, lo)] + 1e-9)
        spec[b] = [db(p, q) for p, q in zip(edge, edge[1:])]; loud[b], bass[b], high[b] = db(30, 14000), db(30, 130), db(6000, 11000)
    return dict(rise=rise, near=near, spec=spec, loud=loud, bass=bass, top=high)


def drums(h, e, bpm, beats, late):
    """(beat, strength) of the kicks, of the snares and of the hats, at the time they are really played; how many play in a beat, over the 8 beats around it"""
    t = (np.arange(len(e)) * HOP / SR - late) * bpm / 60
    l = np.log1p(20 * np.sqrt(e)); up = np.maximum(l[3:] - l[:-3], 0); tb = t[1:-2]; out, many = [], np.zeros(beats)
    for k, o in enumerate((up[:, 0], up[:, 2], up[:, 4])):
        hits = []
        for q in np.flatnonzero((h['rise'][k] > RISE) & (h['near'][k] > -18)):
            i, j = np.searchsorted(tb, (q / 4 - .06, q / 4 + .12)); hits.append((max(0., float(tb[i + int(o[i:j].argmax())]) if j > i else q / 4), float(h['rise'][k, q] + h['near'][k, q] / 2)))
            many[q // 4] += (1, 1, .5)[k]
        out.append(hits)
    return out, np.convolve(np.pad(many, (4, 3), 'edge'), np.ones(8) / 8, 'valid')


def size(h, plays, b):
    """how big a drop is: what the 8 beats after it have more than the 8 before; nothing without drums"""
    step = lambda x: float(np.mean(x[b:b + 8]) - np.mean(x[max(0, b - 9):max(1, b - 1)]))
    if b < 8 or plays[min(len(plays) - 1, b + 4)] < .6: return 0
    return max(0, step(h['loud'])) / 5 + max(0, min(1, step(h['bass']) / 10)) + max(0, min(1, step(h['top']) / 12)) + min(1, max(0, plays[min(len(plays) - 1, b + 4)] - plays[max(0, b - 5)]) / 2)


def thin(hits, gap=None):
    """the strongest first, none closer than gap"""
    out, gap = [], gap or GAP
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
    """how much the music plays at every quarter beat (0..1), its accents [(beat, 0..1, more)] and its rolls [(beat, beats)]"""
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
    return en, accents, rolls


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


def blinds(flash, bursts, rolls, beats):
    """{lamp: hits} of the blinders: all at once, or a run over the lamps in one of four orders; upwards in a roll"""
    out = {g: [(b, 3) for b in flash] for g in BLINDS}
    for i, (b, k) in enumerate(bursts):
        run = RUNS[0 if any(p < b + k and b < p + m for p, m in rolls) else 1 + i % 3]; turn = (max(run.values()) + 1) / 4; turn = max(turn, 1)
        for g in BLINDS:
            t = b + run[g] / 4
            while t < b + k: out[g].append((t, 1)); t += turn
    return {g: packed(thin(out[g]), beats) for g in BLINDS}


BIG = .8                                    # size() of a drop that gets everything; three quarters will do after a dark
MOST = .08                                  # of all beats have blinders


def make(path, bpm, beats, cues, late=.0251, own=()):
    """late: where beat 1 is in the file, seconds (an MP3 of music.py: 25 ms, the encoder's delay); own: looks written by hand (looks.py)"""
    import looks
    global GAP
    GAP = max(.97, bpm / 60 / 2.98)              # never more than 3 flashes in a second
    e, h = bands(path), hear(path, bpm, beats, late)
    en, accents, rolls = follow(e, bpm, beats, late)
    hits, plays = drums(h, e, bpm, beats, late)
    dark = [(c[0], n[0]) for c, n in zip(cues, cues[1:] + [(beats, 0)]) if c[1] == DARK]
    black = lambda b: any(d <= b + .1 < u for d, u in dark)
    hits = [[x for x in l if not black(x[0])] for l in hits]
    kick, snare, hats = hits
    # the drops: the real ones get everything, the others a new picture and one flash
    drops = sorted({at for at, what in cues if what == DROP} | {int(u) for d, u in dark if u < beats}); sizes = {d: size(h, plays, int(d)) for d in drops}
    big = spaced([d for d in drops if sizes[d] >= (BIG, .75 * BIG)[any(u == d for _, u in dark)]], 48)
    # blinders: 8 beats on the real drops, one flash on the others, a roll that leads into something, and the strongest accents until there are enough
    beat = lambda b: min(beats - 1, max(0, int(b))); bursts, left = [], MOST * beats
    def put(b, n, sure=0):
        nonlocal left
        n = min([n, beats - b, n if sure else int(left)] + [d - b for d, _ in dark if d >= b] + [p - b for p, _ in bursts if p > b])
        if n < 2 or black(b) or any(d - 16 <= b < d - 4.1 for d in big) or any(p <= b < p + l + 6 for p, l in bursts): return
        bursts.append((b, n)); bursts.sort(); left -= n
    for d in big: put(d, 8, 1)
    small = [d for d in drops if d not in big and plays[beat(d + 4)] > .6]; left -= len(small)
    real = [(b, n) for b, n in rolls if n >= 3 and (b + n) % 8 == 0 and plays[beat(b + n + 2)] > .6]
    for b, n in real: put(b, n)
    for b, f, r in sorted(accents, key=lambda a: -a[1]):
        if f >= .6 and plays[beat(b)] > .8 and all(abs(b - d) >= 8 for d in drops): put(b, 4)
    flash = sorted(set(big + small)); room = thin([(t, 99) for t in flash] + snare + kick)
    # fire: at the real drops everything, twice; at the smaller ones flames, smoke, flames with sparks, in turn, but not while a real one builds up
    mild = spaced([d for d in small if not any(u - 32 < d < u + 40 for u in big)], 40); twice = big + [d + 8 for d in big]; fire = [d for i, d in enumerate(mild) if i % 3 != 1]
    shots = {'nc_flame': spaced(twice + fire, 6), 'nc_co2': spaced(twice + mild[1::3], 6), 'nc_spark': spaced(big + mild[2::3], 12), 'nc_confetti': big}
    out = dict(blinds=blinds(flash, bursts, real, beats), beats=beats, a=thin(kick), b=thin(snare), room=room, fa=flash, fb=flash, bs=[p for p, _ in bursts], bl=[l for _, l in bursts], shots=shots, sizes=sizes, big=big)
    return looks.design(out, h, plays, en, beats, dark, big, drops, hits, own)


def join(parts, blocks):
    """the scores of several songs in a row, each from its own beat on: one score"""
    out = dict(beats=sum(blocks), level='', groups={g: ('', '') for g in parts[0]['groups']}, blinds={g: '' for g in BLINDS}, shots={k: [] for k in parts[0]['shots']}, **{k: [] for k in ('a', 'b', 'room', 'fa', 'fb', 'bs', 'bl', 'steps', 'looks', 'big')}); at = 0
    for p, n in zip(parts, blocks):
        full = lambda t, x: (t + x * (n * 4))[:n * 4]
        out['level'] += full(p['level'], '0'); out['bl'] += p['bl']; out['looks'] += [(l[0] + at,) + tuple(l[1:]) for l in p['looks']]
        out['groups'] = {g: (a + full(p['groups'][g][0], '0'), b + full(p['groups'][g][1], ' ')) for g, (a, b) in out['groups'].items()}; out['blinds'] = {g: a + full(p['blinds'][g], ' ') for g, a in out['blinds'].items()}
        for k in ('a', 'b', 'room', 'fa', 'fb', 'bs', 'steps', 'big'): out[k] += [v + at for v in p[k]]
        for k in out['shots']: out['shots'][k] += [v + at for v in p['shots'][k]]
        at += n
    return out


def lit(s):
    """as Python for the game"""
    num = lambda l: '[' + ', '.join('%.6g' % round(v, 3) for v in l) + ']'
    return '{ "beats" : %d, "level" : %s,\n\t"a" : %s,\n\t"b" : %s,\n\t"room" : %s,\n\t"fa" : %s,\n\t"fb" : %s,\n\t"bs" : %s,\n\t"bl" : %s,\n\t"steps" : %s,\n\t"shots" : { %s },\n\t"looks" : %s,\n\t"groups" : %s,\n\t"blinds" : %s }' % (
        s['beats'], json.dumps(s['level']), *[num(s[k]) for k in ('a', 'b', 'room', 'fa', 'fb', 'bs', 'bl', 'steps')], ', '.join('"%s" : %s' % (k, num(v)) for k, v in s['shots'].items()), '[' + ', '.join('(%g, %d, %d, %d, %g' % tuple(l[:5]) + (', (%d, %d)' % tuple(l[5]) if len(l) > 5 else '') + ')' for l in s['looks']) + ']', '{ %s }' % ', '.join('"%s" : (%s, %s)' % (g, json.dumps(a), json.dumps(b)) for g, (a, b) in s['groups'].items()), json.dumps(s['blinds']))


if __name__ == '__main__':
    import looks
    HERE = os.path.dirname(os.path.abspath(__file__)); env = {}
    game = open(os.path.join(HERE, '..', 'Content', 'Data', 'Scripts', 'NightClub.py'), encoding='latin-1').read()
    exec(re.search(r'^CALM, .*?^BARCUES = [^\n]*', game, re.S | re.M).group(0), env)
    with open(os.path.join(HERE, 'score.txt'), 'w', newline='\n') as f:
        f.write(lit(make(os.path.join(HERE, 'club_set.mp3'), 140, 800, env['HALLCUES'], own=(looks.THEME, 224))) + '\n')
