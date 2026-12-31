"""The lighting designer: the looks of the moving heads and the lasers, and which one comes when.
A look is four rows of numbers in the shaders (shaders.py); the script only says: from this look to that one, at this beat, in so many beats."""

# aim   (ax, az, turn, cz): where a head at (px, pz) from the mirror ball points, metres sideways per metre down: x = ax px + turn pz, z = az pz - turn px + cz (-z = the stage)
# wave  (x, z, waves round the ring, waves in 16 beats): how it swings; whole numbers, or it jumps every 16 beats.
#       The second number also says how fast the heads get there: 0 in 8 beats, 1 in 4, 2 in 2.7, 4 in 1.6, 8 in .9, 16 in half a beat
# dim   (base, more, waves round the ring, runs in 16 beats): a lamp's brightness: base + more * a light that runs round the ring and fades behind itself. 8 is every second beat; more, and a fast song flashes more than 3 times a second
# paint (colour of the second half of the lamps, what a drum hit adds, beam width, white)
IN = -.129                                       # all beams meet on the floor under the mirror ball
HEADS = dict(
    pillars=((.0, .0, 0, 0),      (.0, .0, 0, 0),      (.75, 0, 0, 0),     (0, 0, .8, .15)),       # straight down, still
    breathe=((-.03, .02, 0, 0),   (.35, .25, 1, 1),    (.7, 0, 0, 0),      (.4, 0, .9, 0)),        # sways slowly
    point=((IN, IN, 0, 0),        (.0, .0, 0, 1),      (.8, 0, 0, 0),      (0, 0, .6, .35)),       # all on one spot
    tighten=((-.09, -.07, .13, 0), (.0, .0, 2, 2),     (.35, 1.3, 4, 8),  (0, 0, .9, .35)),        # a corkscrew, light running round it
    burst=((.15, .04, 0, .22),    (.0, .0, 0, 16),     (.75, 0, 0, 0),     (1.4, .9, 1.9, .35)),   # wide open and frozen
    swirl=((-.06, -.06, .16, 0),  (.30, .30, 1, 4),    (.45, 1.2, 2, 8),   (1.4, 0, 1.25, .05)),    # turns round the ball
    cross=((-.30, .0, 0, .1),     (.45, .10, 0, 4),    (.45, 1.2, 8, 8),   (1.4, 0, 1.2, .05)),    # crossing swords, every other lamp in turn
    crowd=((.10, .03, 0, .4),     (.10, .9, 0, 4),     (.6, 0, 0, 0),      (1.4, .9, 1.3, .1)),   # all together over the crowd and back
    wave=((.06, .03, 0, 0),      (.55, .40, 2, 4),    (.45, .9, 1, 8),    (1.0, .15, 1.1, 0)),     # a wave through the ring
    stage=((-.12, -.14, 0, -1.1), (.0, .0, 0, 8),      (.7, 0, 0, 0),      (0, .8, 1.0, .3)),       # everything on the DJ
    fan=((.22, .0, 0, .15),     (.20, .15, 0, 2),    (.45, 1.2, 4, 8),   (1.4, 0, 1.1, .05)),     # opens like a fan, a light running over it
    scatter=((.10, -.12, .1, 0),    (.60, .60, 5, 4),    (.45, 1.1, 3, 8),   (.7, 0, 1.1, .05)),      # busy: neighbours apart
    orbit=((IN, IN, 0, 0),        (.52, .52, 4, 2),    (.8, 0, 0, 0),      (0, .3, .8, .2)),        # four bundles that circle the floor
    sweep=((-.03, .02, 0, 0),     (.70, .05, 0, 2),    (.75, 0, 0, 0),     (.7, .3, 1.0, .1)),      # searchlights: all side by side, from wall to wall
    carousel=((.0, .0, 0, 0),     (.0, .0, 0, 4),      (.04, 1.5, 2, 4),   (0, 0, 1.6, .25)),       # upright columns, only two at a time, round and round
    scanner=((-.04, IN, 0, 0),    (.0, .60, 0, 2),     (.75, 0, 0, 0),     (1.4, .3, .9, .1)),      # one wall of light that walks through the crowd
)
# opening, roll (turns, mirrored left and right), roll swing, swings in 16 beats, height, up and down, light running over the lasers, runs in 16 beats
LASERS = dict(
    shut=((.02, 0, 0, 0), (.0, 0, 0, 16)),
    sheet=((1.25, 0, .0, 0), (.02, .16, 0, 2)),     # a flat ceiling of light that sinks and rises
    fans=((.8, .06, .05, 4), (.05, .10, 0, 4)),
    blades=((.45, .20, .10, 4), (.06, .05, 0, 4)),  # upright blades
    wide=((1.5, .03, .0, 0), (.10, .0, 0, 16)),
    spin=((.9, .12, .22, 2), (.05, .10, 0, 2)),
)
NAMES, LNAMES = list(HEADS), list(LASERS)
ALL = 'flrkij'
# which part of the rig plays: (groups, beats, beats it is on, from beat) of a round; u and v are the two pairs of lasers. A group that is not named is off
RIGS = dict(
    all=[(ALL + 'uv', 1, 1, 0)],
    split=[(ALL + 'uv', 1, 1, 0)],                                             # the inner ring has a look and a colour of its own
    answer=[('lfiu', 4, 2, 0), ('rkjv', 4, 2, 2)],                             # one half asks, the other answers
    turns=[('f', 4, 1, 0), ('r', 4, 1, 1), ('k', 4, 1, 2), ('l', 4, 1, 3), ('uv', 1, 1, 0)],
    outer=[('flrkuv', 1, 1, 0)], core=[('ijuv', 1, 1, 0)], ends=[('fkuv', 1, 1, 0)],
    grow=[('ijuv', 1, 1, 0), ('lr', 8, 6, 2), ('fk', 8, 4, 4)],                # ring by ring, until all are on
    lasers=[('u', 4, 3, 0), ('v', 4, 3, 2)],                                   # no lamps at all
)
OFF = .03                                        # as good as black, but the script still looks ahead


def gate(rig, g, m):
    """when a group plays, for m quarter beats"""
    import numpy as np
    b = np.arange(m) / 4
    for groups, every, on, at in RIGS[rig]:
        if g in groups: return (b - at) % every < on
    return np.zeros(m, bool)


def table(rows, base=32):
    """{constant: numbers}: every row of 16 looks after the other"""
    return {base + 16 * k + i: row[k] for i, row in enumerate(rows) for k in range(len(row))}


# which look when: beat, look, groups that are on, how bright, how bright the room, colour (0..6), its second colour (parts of a turn), drums it listens to (0 kick 1 snare 2 hat None), lasers, how bright
R, G, C, P, O, L, B = range(7)                  # .00 red, .27 green, .54 cyan, .81 purple, .08 orange, .35 lime, .62 blue
def shot(at, look, laser, rig, one, two, wall=.6, drum=3, inner=None, second=.6):
    """eight loud beats"""
    return (at, look, ALL, 1, wall, one, second, drum, laser, 0 if laser == 'shut' else 1, rig, inner, two)
def calm(at, look, on, power, wall, drum=None): return (at, look, on, power, wall, B, .4 if drum else .1, drum, 'shut', 0)
THEME = [calm(0, 'pillars', 'ij', .5, .3), calm(16, 'breathe', 'ijfk', .55, .35), calm(32, 'wave', ALL, .7, .5, 1), calm(48, 'point', ALL, .55, .16), calm(56, 'tighten', ALL, 1, .34),
         shot(64, 'burst', 'wide', 'all', P, C, 1, 0), shot(72, 'swirl', 'shut', 'all', P, C, .5), shot(80, 'cross', 'blades', 'split', C, P, .6, 3, 'orbit'), shot(88, 'fan', 'fans', 'grow', C, P, .55),
         shot(96, 'crowd', 'sheet', 'all', P, B, .85, 0), shot(104, 'sweep', 'spin', 'answer', P, B, .38), shot(112, 'scatter', 'spin', 'split', B, P, .6, 3, 'scanner', .35), shot(120, 'stage', 'wide', 'grow', B, P, .65, 0),
         shot(128, 'burst', 'blades', 'all', C, O, 1, 0), shot(136, 'orbit', 'shut', 'split', C, O, .6, 3, 'sweep'), shot(144, 'wave', 'fans', 'outer', O, C, .4), shot(152, 'carousel', 'shut', 'all', O, C, .6, None),
         shot(160, 'crowd', 'spin', 'all', O, P, .85, 0), shot(168, 'scanner', 'blades', 'lasers', O, P, .25), shot(176, 'scanner', 'wide', 'split', P, O, .65, 3, 'cross'), shot(184, 'stage', 'sheet', 'all', P, O, .7, 0),
         calm(192, 'pillars', 'ij', .45, .2), calm(208, 'breathe', 'ijfk', .55, .3)]


# ---- the songs nobody has written looks for: planned from what is heard
COLOURS = [(P, C), (O, B), (C, R), (L, P), (B, O), (R, C), (G, P)]
SHOW = dict(
    quiet=(16, ('pillars', 'breathe', 'carousel', 'breathe'), .5, .28),      # few lamps, blue
    choir=(16, ('breathe', 'orbit', 'wave', 'sweep', 'swirl', 'pillars', 'scanner', 'stage'), .85, .5),             # loud without drums: wide and slow
    groove=(16, ('fan', 'wave', 'breathe', 'cross'), .75, .5),
    full=(8, ('crowd', 'swirl', 'cross', 'fan', 'stage', 'wave', 'scatter', 'swirl'), 1, .7))
FAST = ('swirl', 'cross', 'fan', 'scatter', 'wave', 'carousel')                            # these pulse by themselves: a drum hit every second beat at most
DARK = ('carousel', 'tighten', 'point')                                        # need the whole rig
LOUD = ('crowd', 'swirl', 'cross', 'fan', 'stage', 'wave', 'scatter', 'orbit', 'sweep', 'carousel', 'scanner')
RAYS = ('sheet', 'fans', 'blades', 'wide', 'spin')
SMALL = ('answer', 'lasers', 'core', 'turns', 'outer', 'ends')
OPEN = [('burst', 'wide'), ('burst', 'blades'), ('crowd', 'spin'), ('burst', 'sheet'), ('stage', 'fans'), ('burst', 'spin')]        # how a real drop starts


class Bag:
    """hands out what was not seen for longest, with some luck"""
    def __init__(self, things, luck):
        import random
        self.luck, self.rnd, self.at, self.n = luck, random.Random(7), {}, 0
        for i, t in enumerate(things): self.at[t] = -len(things) + i
    def pick(self, bar=(), only=None):
        self.n += 1; t = max([t for t in self.at if t not in bar and (only is None or t in only)], key=lambda t: self.n - self.at[t] + self.luck * self.rnd.random()); self.at[t] = self.n; return t


def sections(h, plays, beats, must):
    """[(beat, end, kind, which)]: where the music changes, on a line of 8 beats; parts that sound the same have the same number"""
    import numpy as np
    x = np.maximum(h['spec'], h['spec'].max(0) - 40); x = x - x.mean(0); mean = lambda a, b: x[max(0, a):max(a + 1, min(b, beats))].mean(0); new = {}
    for b in range(8, beats - 7, 8):
        new[b] = sum(float(np.sqrt(((mean(b, b + n) - mean(b - n, b)) ** 2).mean())) for n in (8, 16)) / 2
    cut = sorted({0} | {b for b in must if 0 < b < beats}); least = max(2.5, 1.15 * np.median(list(new.values()) or [0]))
    for b in sorted(new, key=lambda b: -new[b]):
        if new[b] > least and all(abs(b - c) >= 16 for c in cut) and beats - b >= 16: cut = sorted(cut + [b])
    loud = h['loud']; high = np.percentile(loud, 85); out, seen = [], []
    for a, b in zip(cut, cut[1:] + [beats]):
        v, l, d = mean(a, b), loud[a:b].mean() - high, plays[a:b].mean(); kind = ('quiet', 'choir')[l > -4] if d < .6 else ('groove', 'full')[l > -2.6]
        near = [k for k, (w, q) in enumerate(seen) if q == kind and np.sqrt(((w - v) ** 2).mean()) < 2.5 and k != (out[-1][3] if out else -1)]
        if near: which = near[0]
        else: which = len(seen); seen.append((v, kind))
        out.append((a, b, kind, which))
    return out


def plan(h, plays, beats, big, drops, dark):
    """the list of looks"""
    out = []; lead = {u: d for d, u in dark}; last = None; heads, rays, small, wide, opens = Bag(LOUD, 4), Bag(RAYS, 2), Bag(SMALL, 2), Bag(('all', 'split', 'grow'), 1), 0
    power8 = lambda b: float(h['loud'][b:b + 8].mean())
    for a, b, kind, which in sections(h, plays, beats, big + [int(u) for u in lead if u < beats]):
        long, names, power, wall = SHOW[kind]; at, k = a, 0; one, two = COLOURS[which % len(COLOURS)]
        if kind == 'quiet': one, two = (B, P, C)[which % 3], None
        if kind != 'quiet' and last == one: one, two = two, one
        if kind in ('full', 'groove'):
            # loud parts: 8 beats each (a groove 16). The quietest bit of every 32 beats is for a part of the rig, so the whole of it hits again after that
            spots = list(range(a, b, long)); spots = spots[:-1] if len(spots) > 1 and b - spots[-1] < long else spots; less = set()
            for i in range(0, len(spots), 4):
                four = [s for s in spots[i:i + 4] if s not in big and s - 8 not in big or kind == 'groove']
                if len(four) > 1: less.add(min(four, key=power8))
                if len(four) > 3 and (len(out) + i) % 3: less.add(min((s for s in four if all(abs(s - q) > long for q in less)), key=power8, default=min(four, key=power8)))
            for s, e in zip(spots, spots[1:] + [b]):
                now = one if (s - a) % 32 < 16 else two; before = {out[-1][1], out[-1][11]} if out else set(); inner = None
                if s in big:
                    look, laser = OPEN[opens % len(OPEN)]; opens += 1; rays.at[laser] = rays.n; heads.at.update({look: heads.n} if look in LOUD else {})
                    out.append((s, look, ALL, 1, 1, now, .7, 0, laser, 1, 'all', None, 0)); last = now
                    if e - s > 8: out.append((s + 8, heads.pick({look} | set(DARK)), ALL, 1, .6, two, .6, None, 'shut', 0, 'all', None, 0))
                    continue
                rig = small.pick() if s in less else wide.pick(('all',) if out and out[-1][10] in ('all', 'split') else ())
                look = heads.pick(before | set(DARK if rig != 'all' else ()) | set(FAST if rig == 'turns' else ()))
                if rig == 'split': inner = heads.pick(before | {look} | set(DARK))
                # the lasers rest on every third picture or so
                laser = 'shut' if rig in ('core', 'turns') or rig != 'lasers' and out and out[-1][8] != 'shut' and out[-2:][0][8] != 'shut' else rays.pick()
                out.append((s, look, ALL, 1 if kind == 'full' or s in less else power, dict(lasers=.25, all=wall, split=wall, grow=.55).get(rig, .38), now, .1 if rig in ('ends', 'core') else .35 if look == 'scatter' else .6,
                            None if look == 'carousel' else 0 if look in ('crowd', 'stage') else 3, laser, 0 if laser == 'shut' else 1 if kind == 'full' or rig == 'lasers' else .75, rig, inner, two if now == one else one)); last = now
            continue
        while at < b:
            n = long if b - at >= long + 8 or b - at == long else b - at
            if a in big and at == a: look, n = 'burst', min(8, b - at)
            else:
                k += bool(out) and out[-1][1] == names[(which * 3 + k) % len(names)]; look = names[(which * 3 + k) % len(names)]
            full = kind == 'full' or look == 'burst'
            track = None if kind in ('quiet', 'choir') else 0 if look in ('burst', 'crowd', 'stage') else 3
            laser = 'wide' if full else 'sheet' if kind == 'choir' and look in ('wave', 'stage', 'sweep') else 'fans' if look in ('fan', 'cross') or kind == 'choir' and look == 'swirl' else 'shut'
            now = one if two is None or (at - a) % 32 < 16 else two
            out.append((at, look, 'ijfk' if kind == 'quiet' else ALL, 1 if full else power, 1 if look == 'burst' else wall, now, .1 if two is None else .35 if look == 'scatter' else .6, track, laser, 0 if laser == 'shut' else .7 + .3 * full, 'all', None, 0)); last = now
            at += n; k += 1
    # before a real drop: everything on one spot, then it twists tighter and tighter
    for u in sorted(set(big) | {u for u in lead if u in big}):
        s = u - 16
        if s < 0 or any(s < d < u for d in big): continue
        before = [c for c in out if c[0] <= s][-1]; out = [c for c in out if not s <= c[0] < u]
        out += [(s, 'point', ALL, .6, .2, before[5], 0, None, 'shut', 0, 'all', None, 0), (s + 8, 'tighten', ALL, 1, .34, before[5], 0, None, 'shut', 0, 'all', None, 0)]; out.sort()
    # too short to get there: the look before stays on
    k = 0
    while k + 1 < len(out):
        gap = out[k + 1][0] - out[k][0]; there = max(gap / 2, gap - 2.5) >= min(7.6, 16 / (2 * min(HEADS[x][1][3] for x in (out[k][1], out[k][11] or out[k][1])) + 2))
        if there: k += 1
        elif k and out[k][0] not in big and out[k][1] not in ('tighten', 'point'): out.pop(k); k -= 1
        else: out.pop(k + 1)
    return out


def design(s, h, plays, en, beats, dark, big, drops, hits, own=()):
    """puts the looks into a light score: the groups' levels and hits, the lasers, the room, the colours"""
    import numpy as np
    import score
    end = own[1] if own else 0; n = beats * 4
    cues = [c + ('all', None, 0) * (len(c) == 10) for c in own[0] if c[0] < beats] if own else []; cues = cues + [c for c in plan(h, plays, beats, big, drops, dark) if c[0] >= end]
    if cues[len(own[0]) if own else 0][0] > end: raise ValueError('a hole at %s' % end)
    for c, d in zip(cues, cues[1:]):                                 # there before the next change is sent, or the heads jump
        rate = min(HEADS[x][1][3] for x in (c[1], c[11] or c[1])); assert max((d[0] - c[0]) / 2, d[0] - c[0] - 2.5) >= min(7.6, 16 / (2 * rate + 2)), (c[:2], d[:2])
    top = np.percentile(h['loud'], 92); low = max(top - 16, np.percentile(h['loud'], 8)); loud = np.clip((h['loud'] - low) / (top - low), 0, 1)
    loud = np.interp(np.arange(n) / 4, np.arange(beats) + .5, np.convolve(np.pad(loud, 1, 'edge'), (.25, .5, .25), 'valid'))       # how loud, 0..1
    level = {g: np.zeros(n) for g in ALL + 'uv'}; mine = {g: [] for g in ALL + 'uv'}; room = np.zeros(n)
    mind = lambda c, g: c[11] if c[11] and g in 'ij' else c[1]
    for o, c, d in zip([None] + cues, cues, cues[1:] + [(beats,)]):
        at, look, on, power, wall, colour, second, track, laser, lp, rig, inner, colour2 = c; z = slice(int(at * 4), int(d[0] * 4)); m = z.stop - z.start
        inside = lambda t: [x for x in hits[t] if at - .05 <= x[0] < d[0] - .05]; swell = np.linspace(.55, 1, m) if look == 'tighten' else 1
        plain = lambda l, g: [x for x in l if gate(rig, g, m)[min(m - 1, max(0, int((x[0] - at) * 4 + .5)))]]
        for g in on:
            look = inner if inner and g in 'ij' else c[1]
            level[g][z] = np.minimum(1, power * (swell if look == 'tighten' else .62 + .45 * loud[z]))
            # 3: the kick for the front, the back and one ring, the snare for the others
            own_hits = [] if track is None else inside((0, 1)[g in 'lrj'] if track == 3 else track)
            if len(d) > 1 and mind(d, g) in FAST: own_hits = [x for x in own_hits if x[0] < d[0] - 2]        # the next one pulses by itself
            if o and (mind(o, g) in FAST or o[10] not in ('all', 'split')): own_hits = [x for x in own_hits if x[0] < at + .5 or x[0] > at + 1.9]
            if rig not in ('all', 'split'): level[g][z] = np.where(gate(rig, g, m), level[g][z], OFF); own_hits = plain(own_hits, g)
            mine[g] += [(b, 1) for b in score.thin(own_hits, 1.97 if look in FAST else score.GAP)]
        for k, g in enumerate('uv'):
            pump = score.thin(inside(k), score.GAP) if plays[min(beats - 1, int(at) + 2)] > .6 else []
            level[g][z] = lp * (.72 if pump else .9) * (.6 + .4 * loud[z])
            if lp and rig in ('answer', 'lasers'): level[g][z] = np.where(gate(rig, g, m), level[g][z], OFF); pump = [b for b, _ in plain([(b, 1) for b in pump], g)]
            mine[g] += [(b, 1) for b in pump]
        look = c[1]; room[z] = np.minimum(1, wall * swell if look == 'tighten' else wall * (.35 + .75 * loud[z]))
    room = np.maximum(room, .16)                                     # the screens stay on: they only go out in a black
    for a, b in dark:
        for x in list(level.values()) + [room]: x[int(a * 4):int(b * 4)] = 0
    text = lambda x: ''.join(chr(48 + int(round(v * 70))) for v in np.clip(x, 0, 1))
    s['level'] = text(room)
    s['groups'] = {g: (text(level[g]), score.packed(score.thin(mine[g]), beats)) for g in level}
    s['looks'] = [(c[0], NAMES.index(c[1]) + 1, LNAMES.index(c[8]) + 1, c[5], c[6]) + (((NAMES.index(c[11]) + 1, c[12]),) if c[11] else ()) for c in cues]        # the last: look and colour of the inner ring
    s['steps'] = [c[0] for c in cues]; s['plan'] = cues
    return s
