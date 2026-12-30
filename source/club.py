"""The club's geometry: every mesh as a list of Parts. Metres; origin = middle of the hall at floor level,
x east, y up, z south. The stage is at the north end (-z), the entrance in the south wall."""
import math, random
from lib import Part
W, D, H = 20.0, 14.0, 9.0            # inner half width, half depth, height
HALL = [(-W, 0, -D), (W, H, D)]
E = .004                             # keeps a picture inside its cell of the sheet
FULL = ((E, 1 - E), (1 - E, 1 - E), (1 - E, E), (E, E))
rnd = random.Random(3)
TRUSS_Z = (-6.5, 0.5, 7.5)
HEADS = [(-14 + 4 * i, 7.75, z, i, r) for r, z in enumerate(TRUSS_Z) for i in range(8)]
PILLARS = [(-9.5, -3.0), (9.5, -3.0), (-9.5, 6.0), (9.5, 6.0)]
BALL = (0.0, 7.0, 0.5)
FLAMES = [(x, 1.25, -8.15) for x in (-9.5, -5.2, 5.2, 9.5)]
SPARKS = [(x, 1.25, -8.15) for x in (-7.4, -3.2, 3.2, 7.4)]
CO2 = [(-10.6, 1.3, -8.4), (10.6, 1.3, -8.4)]


def shell():
    """Building, stage, bar, booth: everything the real lights fall on and people bump into."""
    dim = (.42, .42, .42)
    wall = Part('nc_panel.tga', name='wall', diffuse=dim)
    dark = Part('nc_dark.tga', name='dark', diffuse=dim)
    conc = Part('nc_concrete.tga', name='conc', diffuse=(.8, .8, .8))
    wood = Part('nc_boards.tga', name='boards', diffuse=dim)
    sofa = Part('nc_sofa.tga', name='sofa', diffuse=(.8, .8, .8))
    # floor and ceiling
    dark.grid((-W, .01, D), (2 * W, 0, 0), (0, 0, -2 * D), 40, 28, (4, 4))
    dark.grid((-W, H, -D), (2 * W, 0, 0), (0, 0, 2 * D), 40, 28, (4, 4))
    # inner walls; a 3 x 3 m doorway in the south one
    wall.grid((-W, 0, -D), (2 * W, 0, 0), (0, H, 0), 40, 9, (4, 4))
    wall.grid((-W, 0, D), (0, 0, -2 * D), (0, H, 0), 28, 9, (4, 4))
    wall.grid((W, 0, -D), (0, 0, 2 * D), (0, H, 0), 28, 9, (4, 4))
    wall.grid((W, 0, D), (-(W - 1.5), 0, 0), (0, H, 0), 19, 9, (4, 4))
    wall.grid((-1.5, 0, D), (-(W - 1.5), 0, 0), (0, H, 0), 19, 9, (4, 4))
    wall.grid((1.5, 3, D), (-3, 0, 0), (0, H - 3, 0), 3, 6, (4, 4))
    # outside, 0.5 m further out
    o, T, zz = .5, H + 1.2, D + .5
    X = W + o
    conc.grid((-X, 0, zz), (X - 1.5, 0, 0), (0, T, 0), 10, 5, (4, 4))
    conc.grid((1.5, 0, zz), (X - 1.5, 0, 0), (0, T, 0), 10, 5, (4, 4))
    conc.grid((-1.5, 3, zz), (3, 0, 0), (0, T - 3, 0), 2, 4, (4, 4))
    conc.grid((X, 0, -zz), (-2 * X, 0, 0), (0, T, 0), 20, 5, (4, 4))
    conc.grid((X, 0, zz), (0, 0, -2 * zz), (0, T, 0), 14, 5, (4, 4))
    conc.grid((-X, 0, -zz), (0, 0, 2 * zz), (0, T, 0), 14, 5, (4, 4))
    conc.grid((-X, T, zz), (2 * X, 0, 0), (0, 0, -2 * zz), 20, 14, (4, 4))
    conc.grid((-1.5, 0, zz), (0, 0, -o), (0, 3, 0), 1, 3, (4, 4))
    conc.grid((1.5, 0, D), (0, 0, o), (0, 3, 0), 1, 3, (4, 4))
    conc.grid((-1.5, 3, D), (3, 0, 0), (0, 0, o), 3, 1, (4, 4))
    conc.grid((-1.5, .012, zz), (3, 0, 0), (0, 0, -o), 3, 1, (4, 4))
    # stage with steps, booth, speakers
    wood.box((-11, 0, -13.9), (11, 1.2, -7.8), 1, (2, 2), 'xXYZ')
    for s in (-1, 1):
        for k in range(3):
            a, b = sorted((s * (11 + .45 * k), s * (11.45 + .45 * k)))
            wood.box((a, 0, -12), (b, .9 - .3 * k, -9), 1, (2, 2), 'xXYZz')
    dark.box((-2.6, 1.2, -9.9), (2.6, 2.25, -9.1), .5, (2, 2))
    for s in (-1, 1):
        for y0, y1, w in ((0, 1.3, .9), (1.3, 2.6, .9), (2.6, 3.6, .8), (3.6, 4.6, .8)):
            c = s * 13.6
            dark.box((c - w, y0 + .02, -9.6), (c + w, y1, -8.2), .5, (1.3, 1.3))
    for x, z in PILLARS:
        dark.box((x - .42, 0, z - .42), (x + .42, H, z + .42), 1, (2, 2), 'xXzZ')
    # bar on the east side
    wood.box((14.2, 0, -4), (15.0, 1.1, 8), .5, (1, 1))
    dark.box((14.05, 1.1, -4.15), (15.15, 1.16, 8.15), .5, (2, 2))
    dark.box((19.2, 0, -4), (19.95, 1.0, 8), 1, (2, 2), 'xzZY')
    for y in (1.9, 2.8):
        dark.box((19.55, y, -4), (19.95, y + .05, 8), 1, (2, 2), 'xzZYy')
    for k in range(6):                                              # stools
        z = -3 + 2 * k
        dark.box((13.2, .72, z - .19), (13.58, .8, z + .19), .4, (1, 1))
        dark.box((13.36, 0, z - .03), (13.42, .72, z + .03), .4, (1, 1), 'xXzZ')
    # seats on the west side, on a low platform
    wood.box((-19.95, 0, -5), (-14.2, .3, 9), 1, (2, 2), 'XzZY')
    for k in range(3):
        z = -4.4 + 4.6 * k
        sofa.box((-19.9, .3, z), (-18.9, .78, z + 3.4), .5, (1.2, 1.2), 'XzZY')
        sofa.box((-19.95, .78, z), (-19.55, 1.35, z + 3.4), .5, (1.2, 1.2), 'XzZY')
        dark.box((-17.6, .3, z + 1.1), (-16.6, .85, z + 2.3), .5, (1, 1))
    # queue posts outside
    for s in (-1, 1):
        for k in range(4):
            x, z = s * 2.1, zz + .6 + 1.6 * k
            dark.box((x - .04, 0, z - .04), (x + .04, 1.0, z + .04), 1, (1, 1), 'xXzZY')
        sofa.box((s * 2.1 - .03, .78, zz + .6), (s * 2.1 + .03, .86, zz + 5.4), 1, (.5, .5))
    return [wall, dark, conc, wood, sofa]


def rig():
    """Trusses, lamp bodies, mirror ball: lit, nobody can reach them."""
    truss = Part('nc_truss.tga', name='truss', diffuse=(.8, .8, .8))
    dark = Part('nc_dark.tga', name='lamps', diffuse=(.8, .8, .8))
    for z in TRUSS_Z:
        truss.box((-16, 8.0, z - .17), (16, 8.34, z + .17), 1, (.34, .34))
    for x in (-16, 16):
        truss.box((x - .17, 8.0, TRUSS_Z[0]), (x + .17, 8.34, TRUSS_Z[-1]), 1, (.34, .34))
    for x, y, z, _, _ in HEADS:
        dark.box((x - .16, y, z - .16), (x + .16, y + .3, z + .16), .4, (1, 1))
    for x, y, z in FLAMES + SPARKS:
        dark.box((x - .16, y - .05, z - .16), (x + .16, y, z + .16), .4, (1, 1))
    ball = Part('nc_ball.tga', name='ball', diffuse=(1, 1, 1))
    n, r = 20, .55
    P = lambda i, j: (BALL[0] + r * math.sin(math.pi * j / n) * math.cos(2 * math.pi * i / n), BALL[1] + r * math.cos(math.pi * j / n),
                      BALL[2] - r * math.sin(math.pi * j / n) * math.sin(2 * math.pi * i / n))
    for j in range(n):
        for i in range(n):
            p = [P(i, j + 1), P(i + 1, j + 1), P(i + 1, j), P(i, j)]
            m = [sum(c[k] for c in p) / 4 - BALL[k] for k in range(3)]
            l = math.sqrt(sum(c * c for c in m))
            ball.quad(p, [((i + a) * 1.6 / n * 2, (j + b) * 1.6 / n) for a, b in ((0, 1), (1, 1), (1, 0), (0, 0))], n=tuple(c / l for c in m))
    dark.box((BALL[0] - .015, BALL[1] + .5, BALL[2] - .015), (BALL[0] + .015, 8.0, BALL[2] + .015), 1, (1, 1), 'xXzZ')
    return [truss, dark, ball]


def screens():
    """The animated pictures."""
    def panel(part, x0, x1, y0, y1, z, uv2=(0, 1), s=1):
        """facing south (s = 1) or north (-1)"""
        a, b = (x0, x1) if s > 0 else (x1, x0)
        part.quad([(a, y0, z), (b, y0, z), (b, y1, z), (a, y1, z)], FULL, [uv2] * 4)
    wall = Part('nc_NOMIP_wall.dds', 'ncsc', True, 'ledwall')
    panel(wall, -8, 8, 1.7, 8.7, -13.6, (0, .5))
    side = Part('nc_NOMIP_move.dds', 'ncsc', True, 'side')
    for s in (-1, 1):                                               # flanking the wall, and the booth's front
        panel(side, s * 9.9 - 1.3, s * 9.9 + 1.3, 1.7, 8.7, -13.55, (.5, .5))
    panel(side, -2.5, 2.5, 1.27, 2.2, -9.07, (.25, .55))
    floor = Part('nc_NOMIP_floor.dds', 'ncsc', True, 'floor')
    floor.quad([(-7, .03, 6.5), (7, .03, 6.5), (7, .03, -5.5), (-7, .03, -5.5)], FULL, [(0, .42)] * 4)
    eq = Part('nc_NOMIP_eq.dds', 'ncsc', True, 'eq')
    for k, (x, z) in enumerate(PILLARS):
        d, h, y0, y1 = .43, .36, 1.0, 7.2
        u = (k / 8.0, .5)
        panel(eq, x - h, x + h, y0, y1, z + d, u)
        panel(eq, x - h, x + h, y0, y1, z - d, u, -1)
        eq.quad([(x + d, y0, z + h), (x + d, y0, z - h), (x + d, y1, z - h), (x + d, y1, z + h)], FULL, [u] * 4)
        eq.quad([(x - d, y0, z - h), (x - d, y0, z + h), (x - d, y1, z + h), (x - d, y1, z - h)], FULL, [u] * 4)
    eq.quad([(14.17, .1, -3.9), (14.17, .1, 7.9), (14.17, 1.0, 7.9), (14.17, 1.0, -3.9)], FULL, [(.4, .4)] * 4)
    return [wall, side, floor, eq]


def moving():
    """Six screens on winches in front of the stage (the shader turns and lifts them); local z 0 = their axis."""
    p = Part('nc_NOMIP_move.dds', 'ncmv', True, 'winch', bound=[(-9, 2, -1.2), (9, 9, 1.2)])
    for i in range(6):
        x = -7.0 + 2.8 * i
        for k in range(4):              # in strips: a part of 32 triangles or less is moved by the CPU, and
            a, b = k / 4, (k + 1) / 4   # the shader then gets world positions
            u, v = E + (1 - 2 * E) * a, E + (1 - 2 * E) * b
            p.quad([(x - 1.05 + 2.1 * a, 4.0, 0), (x - 1.05 + 2.1 * b, 4.0, 0), (x - 1.05 + 2.1 * b, 6.9, 0), (x - 1.05 + 2.1 * a, 6.9, 0)],
                   ((u, 1 - E), (v, 1 - E), (v, E), (u, E)), [(x * .1, (i % 3 if i < 3 else (5 - i) % 3) / 6.0)] * 4)
    return [p]


def lights():
    beam = Part('nc_beam.tga', 'ncbm', True, 'beam', bound=HALL)
    spot = Part('nc_spot.tga', 'ncsp', True, 'spot', bound=HALL)
    glow = Part('nc_glow.tga', 'ncgl', True, 'glow', bound=HALL)
    for x, y, z, i, r in HEADS:
        ph, hu = (i if r != 1 else 7 - i) / 8.0 * .5 + r * .33, r * .33 + (i % 2) * .5
        o = len(beam.v)
        beam.v += [(x, y, z)] * 4
        beam.n += [(0, 1, 0)] * 4
        beam.t += [(-1, 0), (1, 0), (1, 1), (-1, 1)]
        beam.t2 += [(ph, hu)] * 4
        beam.f += [(o, o + 1, o + 2), (o, o + 2, o + 3)]
        spot.sprite((x, y, z), (ph, hu))
        glow.sprite((x, y - .05, z), (hu, .055))
    laser = Part('nc_laser.tga', 'nclz', True, 'laser', bound=HALL)
    for k, x in enumerate((-8.6, -3.0, 3.0, 8.6)):
        for s in range(12):
            a, b = -1 + s / 6.0, -1 + (s + 1) / 6.0
            o = len(laser.v)
            laser.v += [(x, 6.0 if k in (0, 3) else 3.4, -13.3)] * 4
            laser.n += [(0, 1, 0)] * 4
            laser.t += [(a, 0), (b, 0), (b, 1), (a, 1)]
            laser.t2 += [(k * .25, .33 if k in (0, 3) else .83)] * 4
            laser.f += [(o, o + 1, o + 2), (o, o + 2, o + 3)]
    dots = Part('nc_dot.tga', 'ncmb', True, 'dots', bound=HALL)
    n = 260
    for k in range(n):
        y = 1 - 2 * (k + .5) / n
        if y > .75:
            continue
        dots.sprite(BALL, (k * .381966 % 1.0, y))
    return [beam, spot, glow, laser, dots]


def neon():
    t = Part('nc_neon.tga', 'ncne', True, 'tubes')
    def strip(p, hue0, hue1, w, br=.8):
        """tube from p[0] to p[1], w = up vector of its half width"""
        a, b = p
        q = [tuple(a[k] - w[k] for k in range(3)), tuple(b[k] - w[k] for k in range(3)),
             tuple(b[k] + w[k] for k in range(3)), tuple(a[k] + w[k] for k in range(3))]
        t.quad(q, uv2=[(hue0, br), (hue1, br), (hue1, br), (hue0, br)])
    up = (0, .16, 0)
    for y, h in ((3.6, .1), (8.6, .45)):
        for k in range(8):                                          # west and east walls, colour running along
            z0, z1 = -D + 3.5 * k, -D + 3.5 * (k + 1)
            strip([(-W + .03, y, z1), (-W + .03, y, z0)], h + (k + 1) * .08, h + k * .08, up)
            strip([(W - .03, y, z0), (W - .03, y, z1)], h + k * .08, h + (k + 1) * .08, up)
        for a, b in ((-20, -11), (11, 20)) if y < 8 else ((-20, 20),):
            strip([(b, y, D - .03), (a, y, D - .03)], h + .3, h + .7, up)
    strip([(-11, 1.12, -7.77), (11, 1.12, -7.77)], .0, .9, (0, .1, 0))                  # stage edge
    strip([(14.03, 1.13, -4.1), (14.03, 1.13, 8.1)], .5, .9, (0, .1, 0), 1.0)           # bar edge
    for y in (1.86, 2.76, 3.7):
        strip([(19.5, y, -4), (19.5, y, 8)], .55, .95, (0, .12, 0), .9)
    strip([(-14.18, .2, 9), (-14.18, .2, -5)], .8, 1.1, (0, .09, 0))
    zz = D + .53                                                    # round the entrance outside
    strip([(-1.62, 0, zz), (-1.62, 3.1, zz)], .85, .85, (-.12, 0, 0))
    strip([(1.62, 0, zz), (1.62, 3.1, zz)], .85, .85, (-.12, 0, 0))
    strip([(-1.7, 3.12, zz), (1.7, 3.12, zz)], .85, .85, (0, .12, 0))
    strip([(-20.5, 9.9, zz), (20.5, 9.9, zz)], .55, .95, (0, .2, 0))
    sign = Part('nc_sign.tga', 'ncne', True, 'sign')
    sign.quad([(-6, 4.4, zz + .04), (6, 4.4, zz + .04), (6, 7.4, zz + .04), (-6, 7.4, zz + .04)], uv2=[(.9, 1.0), (1.15, 1.0), (1.15, 1.0), (.9, 1.0)])
    bar = Part('nc_bar.tga', 'ncne', True, 'barsign')
    bar.quad([(19.94, 4.2, .6), (19.94, 4.2, 3.4), (19.94, 5.6, 3.4), (19.94, 5.6, .6)], uv2=[(.5, .9)] * 4)
    bottles = Part('nc_bottles.tga', 'ncpl', True, 'bottles')
    for y in (1.0, 1.95, 2.85):
        for k in range(6):
            z = -4 + 2 * k
            bottles.quad([(19.5, y, z), (19.5, y, z + 2), (19.5, y + .5, z + 2), (19.5, y + .5, z)], uv2=[(0, .5)] * 4)
    return [t, sign, bar, bottles]


def machines():
    def fountain(tex, sh, name, places, n):
        p = Part(tex, sh, True, name, bound=HALL)
        for c in places:
            for k in range(n):
                p.sprite(c, ((k + rnd.random()) / n, rnd.random()))
        return p
    haze = Part('nc_smoke.tga', 'ncfg', True, 'haze', bound=HALL)
    for k in range(150):
        low = k < 60
        haze.sprite((rnd.uniform(-9, 9) if low else rnd.uniform(-17, 17), rnd.uniform(.2, .7) if low else rnd.uniform(2, 7.5),
                     rnd.uniform(-7, 9) if low else rnd.uniform(-12, 12)), (rnd.random(), rnd.random()))
    return [haze, fountain('nc_smoke.tga', 'ncco', 'co2', CO2, 46), fountain('nc_flame.tga', 'ncfr', 'flame', FLAMES, 34),
            fountain('nc_spark.tga', 'ncsk', 'spark', SPARKS, 120)]


def solid():
    """What people bump into. The game fades solid objects near the camera, so the visible building is
    not solid and these unseen boxes are. The engine takes one box per object, so: one mesh per box."""
    o, T = .5, H + 1.2
    boxes = [((-W - o, -.5, -D - o), (W + o, .01, D + o)),                                     # floor
             ((-W - o, H, -D - o), (W + o, T, D + o)),                                         # roof
             ((-W - o, 0, -D - o), (W + o, H, -D)),                                            # north wall
             ((-W - o, 0, -D), (-W, H, D)), ((W, 0, -D), (W + o, H, D)),                       # west, east
             ((-W - o, 0, D), (-1.5, H, D + o)), ((1.5, 0, D), (W + o, H, D + o)), ((-1.5, 3, D), (1.5, H, D + o)),
             ((-11, 0, -13.9), (11, 1.2, -7.8)), ((-2.6, 1.2, -9.9), (2.6, 2.25, -9.1)),       # stage, booth
             ((14.05, 0, -4.15), (15.15, 1.16, 8.15)), ((19.2, 0, -4), (20, 2.9, 8)),          # bar, shelves
             ((-19.95, 0, -5), (-14.2, .3, 9))]                                                # seats' platform
    for s in (-1, 1):
        for k in range(3):
            a, b = sorted((s * (11 + .45 * k), s * (11.45 + .45 * k)))
            boxes.append(((a, 0, -12), (b, .9 - .3 * k, -9)))
        boxes.append(((s * 13.6 - .9, 0, -9.6), (s * 13.6 + .9, 4.6, -8.2)))
        boxes.append(((s * 2.1 - .05, 0, D + o + .6), (s * 2.1 + .05, 1.0, D + o + 5.4)))
    boxes += [((x - .42, 0, z - .42), (x + .42, H, z + .42)) for x, z in PILLARS]
    for k in range(3):
        z = -4.4 + 4.6 * k
        boxes += [((-19.9, .3, z), (-18.9, .78, z + 3.4)), ((-17.6, .3, z + 1.1), (-16.6, .85, z + 2.3))]
    out = []
    for lo, hi in boxes:
        q = Part('nc_dark.tga', 'ncnv', True, 'solid')
        q.box(lo, hi, 99)
        out.append(q)
    return out


MESHES = {'nc_shell': shell, 'nc_rig': rig, 'nc_screens': screens, 'nc_moving': moving, 'nc_neon': neon}
for _i, _p in enumerate(solid()):
    MESHES['nc_solid%d' % _i] = lambda _p=_p: [_p]
for _p in lights() + machines():
    _p.anchor(HALL)
    MESHES['nc_' + _p.name] = lambda _p=_p: [_p]
