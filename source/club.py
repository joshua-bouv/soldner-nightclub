"""The club's geometry: every mesh as a list of Parts. Metres; origin = middle of the main hall at floor level,
x east, y up, z south. The stage is at the north end (-z); foyer, first floor and roof terrace are south of the hall."""
import os
import math, random, sys
from lib import Part
W, D, H = 20.0, 14.0, 9.0            # inner half width, half depth, height
HALL = [(-W, 0, -D), (W, H, D)]
E = .004                             # keeps a picture inside its cell of the sheet
FULL = ((E, 1 - E), (1 - E, 1 - E), (1 - E, E), (E, E))
rnd = random.Random(3)
NEWYEAR = '--plain' not in sys.argv         # signs, confetti, fireworks
PILLARS = [(-9.5, -3.0), (9.5, -3.0), (-9.5, 6.0), (9.5, 6.0)]
BALL = (0.0, 7.0, 0.5)
TAU = 2 * math.pi


# ---- the building: levels and rooms (metres) ---------------------------------------------------
G, L1, L2 = 0.0, 5.0, 10.2           # floors: ground, first, roof terrace
ZF = 40.0                            # inner face of the street front
DOOR = (-2.25, 2.25, 0.0, 3.8)       # tunnel into the hall: x, x, y, y; what its circle leaves is closed
UPDOOR = (13.0, 16.0, L1, L1 + 2.8)  # first floor to the balcony
BARROOM = (-8.5, 11.5, 19.0, 37.0)   # x, x, z, z
BARDOOR = (26.0, 29.0, L1, L1 + 2.8)
WELL1 = (16.4, 20.0, 29.5, 38.6)     # stair wells: x, x, z, z
WELL2 = (16.4, 20.0, 18.0, 27.1)
BAR0, ROOF0 = (1.5, L1, 28.0), (0.0, L2, 28.0)      # origins of the two small rooms' lights
BLADEZ, BLADES, BLADEW = -8.3, 8, 1.75
solids = []                          # centre, size, rotation (x, y, z, w)
DIM, MID = (.42, .42, .42), (.8, .8, .8)


def solid(lo, hi):
    solids.append((tuple((a + b) / 2 for a, b in zip(lo, hi)), tuple(b - a for a, b in zip(lo, hi)), (0, 0, 0, 1)))


def rects(u0, u1, v0, v1, holes=()):
    """The rectangle without its holes, as few rectangles as possible."""
    vs = sorted({v0, v1} | {min(max(h[k], v0), v1) for h in holes for k in (2, 3)})
    out = []
    for a, b in zip(vs, vs[1:]):
        us, cur = [], u0
        for h in sorted(h for h in holes if h[2] < b and h[3] > a and h[1] > u0 and h[0] < u1):
            if h[0] > cur: us.append((cur, h[0]))
            cur = max(cur, h[1])
        if cur < u1: us.append((cur, u1))
        for u in us:
            for i, r in enumerate(out):
                if r[:2] == u and r[3] == a:
                    out[i] = (u[0], u[1], r[2], b)
                    break
            else:
                out.append((u[0], u[1], a, b))
    return out


def plane(part, axis, c, u0, u1, v0, v1, face, holes=(), step=1.0, tile=4.0):
    """A wall or floor with holes. axis x: u = z, v = y; axis y: u = x, v = z; axis z: u = x, v = y. face = +1 or -1."""
    for a, b, d, e in rects(u0, u1, v0, v1, holes):
        U, V = b - a, e - d
        n = [max(1, int(round(q / step))) for q in (U, V)]
        o = len(part.v)
        if axis == 'z':
            part.grid((a, d, c), (U, 0, 0), (0, V, 0), *n) if face > 0 else part.grid((b, d, c), (-U, 0, 0), (0, V, 0), *n)
        elif axis == 'x':
            part.grid((c, d, b), (0, 0, -U), (0, V, 0), *n) if face > 0 else part.grid((c, d, a), (0, 0, U), (0, V, 0), *n)
        else:
            part.grid((a, c, e), (U, 0, 0), (0, 0, -V), *n) if face > 0 else part.grid((a, c, d), (U, 0, 0), (0, 0, V), *n)
        k = {'z': (0, 1), 'x': (2, 1), 'y': (0, 2)}[axis]
        part.t[o:] = [(v[k[0]] / tile, -v[k[1]] / tile) for v in part.v[o:]]


def slab(axis, c0, c1, u0, u1, v0, v1, holes=()):
    """The solid boxes of such a wall or floor, c0 to c1 thick."""
    for a, b, d, e in rects(u0, u1, v0, v1, holes):
        if axis == 'z': solid((a, d, c0), (b, e, c1))
        elif axis == 'x': solid((c0, d, a), (c1, e, b))
        else: solid((a, c0, d), (b, c1, e))


def stairs(tread, rail, foot, way, width, run, rise, sides=(1, 1), tubes=None):
    """Steps from foot (middle of the lowest edge) in the direction way ('+x', '-x', '+z', '-z').
    People walk on a smooth ramp just under the noses of the steps."""
    ax, s = (0 if way[1] == 'x' else 2), (1 if way[0] == '+' else -1)
    n = max(2, int(math.ceil(rise / .17)))
    def at(d, y, w):
        p = [foot[0], foot[1] + y, foot[2]]
        p[ax] += s * d
        p[2 - ax] += w
        return p
    def box(d0, d1, y0, y1, w0, w1):
        p, q = at(d0, y0, w0), at(d1, y1, w1)
        return [min(a, b) for a, b in zip(p, q)], [max(a, b) for a, b in zip(p, q)]
    h, r = width / 2, run / n
    for k in range(n):
        lo, hi = box(k * r, (k + 1) * r, 0, (k + 1) * rise / n, -h, h)
        tread.box(lo, hi, 1.5, (2, 2), 'xXYzZ')
        if tubes is not None:           # light on the edge of each step
            p, q = at(k * r - .012, (k + 1) * rise / n - .05, -h), at(k * r - .012, (k + 1) * rise / n - .05, h)
            tubes([p, q], .5 + .6 * k / n, .5 + .6 * k / n, (0, .035, 0), .5)
    t, L = math.atan2(rise, run), math.hypot(rise, run)
    sn = math.sin(t / 2) * (s if ax == 0 else -s)
    rot = (0, 0, sn, math.cos(t / 2)) if ax == 0 else (sn, 0, 0, math.cos(t / 2))
    size = lambda y, w: (L, y, w) if ax == 0 else (w, y, L)
    solids.append((tuple(at(run / 2 + .1 * math.sin(t), rise / 2 - .1 * math.cos(t), 0)), size(.2, width), rot))
    for k in range(1, int(run)):        # filled underneath
        lo, hi = box(k, k + 1, 0, k * rise / run - .25, -h, h)
        if hi[1] > lo[1] + .3: solid(lo, hi)
    for side, on in zip((-1, 1), sides):
        if not on: continue
        w = side * (h - .04)
        solids.append((tuple(at(run / 2, rise / 2 + .55, w)), size(1.1, .06), rot))
        for k in range(int(run / .9) + 1):
            d = min(k * .9 + .1, run - .1)
            lo, hi = box(d - .025, d + .025, d * rise / run, d * rise / run + 1.0, w - .025, w + .025)
            rail.box(lo, hi, 2, (1, 1), 'xXzZ')
        a, b = at(0, 1.0, w), at(run, rise + 1.0, w)
        for up in (0, .06):
            q = [list(a), list(b)]
            c = [x for x in (.035, 0, 0)] if ax == 2 else [0, 0, .035]
            rail.quad([[q[0][i] - c[i] + (0, up, 0)[i] for i in range(3)], [q[1][i] - c[i] + (0, up, 0)[i] for i in range(3)],
                       [q[1][i] + c[i] + (0, up, 0)[i] for i in range(3)], [q[0][i] + c[i] + (0, up, 0)[i] for i in range(3)]], n=(0, 1, 0))
        if tubes is not None:
            tubes([at(0, .96, w - side * .04), at(run, rise + .96, w - side * .04)], .55, .95, (0, .05, 0), .8)


def railing(rail, tubes, axis, c, u0, u1, y, holes=()):
    """A balustrade along x (axis z) or z (axis x) with gaps."""
    for a, b, _, _ in rects(u0, u1, 0, 1, [(p, q, 0, 1) for p, q in holes]):
        P = (lambda u, h, d=0: (u, y + h, c + d)) if axis == 'z' else (lambda u, h, d=0: (c + d, y + h, u))
        n = max(1, int(round((b - a) / 1.5)))
        for k in range(n + 1):
            u = a + (b - a) * k / n
            lo, hi = P(u - .025, 0, -.025), P(u + .025, 1.0, .025)
            rail.box([min(p) for p in zip(lo, hi)], [max(p) for p in zip(lo, hi)], 2, (1, 1), 'xXzZ')
        lo, hi = P(a, 1.0, -.04), P(b, 1.07, .04)
        rail.box([min(p) for p in zip(lo, hi)], [max(p) for p in zip(lo, hi)], 1.5, (1, 1))
        for d in (-.045, .045):
            tubes([P(a, .94, d), P(b, .94, d)], .8, 1.2, (0, .05, 0), .8)
        lo, hi = P(a, 0, -.05), P(b, 1.15, .05)
        solid([min(p) for p in zip(lo, hi)], [max(p) for p in zip(lo, hi)])


def glowing(parts, layers, room=None):
    """Light painted on the walls, on top of the real lights: any number of lamps, and there from every room.
    layers: (hue, [(x, y, z, reach, strength)])."""
    out = []
    for p in parts:
        for i, (hue, lamps) in enumerate(layers):
            q = Part(p.texture, 'ncne', True, '%s_l%d' % (p.name, i))
            q.v = [tuple(v[k] + n[k] * .006 for k in range(3)) for v, n in zip(p.v, p.n)]
            q.n, q.t = p.n, p.t
            for v, n in zip(p.v, p.n):
                b = 0
                if room is None or all(room[0][k] - .05 <= v[k] <= room[1][k] + .05 for k in range(3)):
                    for x, y, z, r, s in lamps:
                        d = (x - v[0], y - v[1], z - v[2])
                        l2 = sum(c * c for c in d)
                        f = max(0, 1 - l2 / (r * r))
                        if f: b += s * f * f * max(.15, sum(c * m for c, m in zip(d, n)) / math.sqrt(l2 + .01))
                q.t2.append((hue, min(b, 1.0)))
            q.f = [f for f in p.f if any(q.t2[k][1] > .015 for k in f)]
            used = sorted({k for f in q.f for k in f}); new = {k: j for j, k in enumerate(used)}
            q.v, q.n, q.t, q.t2 = [[a[k] for k in used] for a in (q.v, q.n, q.t, q.t2)]
            q.f = [tuple(new[k] for k in f) for f in q.f]
            if len(q.f) > 32: out.append(q)
    return out


tubes_hall, tubes_front, tubes_roof = [Part('nc_neon.tga', 'ncne', True, 'tubes') for _ in range(3)]


def tube(part):
    def strip(p, hue0, hue1, w, br=.8):
        """tube from p[0] to p[1], w = up vector of its half width"""
        a, b = p
        q = [tuple(a[k] - w[k] for k in range(3)), tuple(b[k] - w[k] for k in range(3)),
             tuple(b[k] + w[k] for k in range(3)), tuple(a[k] + w[k] for k in range(3))]
        part.quad(q, uv2=[(hue0, br), (hue1, br), (hue1, br), (hue0, br)])
    return strip


# ---- curves: a path is a list of (x, z); what is built on it faces the right-hand side of the way along it
def arc(cx, cz, r, a0, a1, n):
    """degrees, 0 north, 90 east; growing angles face the middle, falling ones face out. r may be (rx, rz)."""
    rx, rz = r if isinstance(r, tuple) else (r, r)
    a = [math.radians(a0 + (a1 - a0) * k / n) for k in range(n + 1)]
    return [(cx + rx * math.sin(q), cz - rz * math.cos(q)) for q in a]


def bow(p, q, s, n):
    """from p to q, the middle pushed s to the right (s < 0: to the left)"""
    dx, dz = q[0] - p[0], q[1] - p[1]
    c = math.hypot(dx, dz); h, a = c / 2, abs(s)
    r = (h * h + a * a) / (2 * a); g = 1 if s > 0 else -1
    out = []
    for k in range(n + 1):
        t = math.asin(h / r) * (2 * k / n - 1)
        u, v = r * math.sin(t) + h, g * (r * math.cos(t) - (r - a))
        out.append((p[0] + (dx * u - dz * v) / c, p[1] + (dz * u + dx * v) / c))
    return out


def dense(path, step=1.0):
    out = [path[0]]
    for a, b in zip(path, path[1:]):
        n = max(1, int(round(math.hypot(b[0] - a[0], b[1] - a[1]) / step)))
        out += [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(1, n + 1)]
    return out


def sides(path):
    """the direction to the right at every point"""
    closed = math.hypot(path[0][0] - path[-1][0], path[0][1] - path[-1][1]) < 1e-6
    d = []
    for a, b in zip(path, path[1:]):
        l = math.hypot(b[0] - a[0], b[1] - a[1]); d.append((-(b[1] - a[1]) / l, (b[0] - a[0]) / l) if l > 1e-6 else d[-1])
    out = []
    for k in range(len(path)):
        a = d[k - 1] if k else (d[-1] if closed else d[0])
        b = d[k] if k < len(d) else (d[0] if closed else d[-1])
        l = math.hypot(a[0] + b[0], a[1] + b[1]); m = 2 / (l * l)       # longer in a corner
        out.append(((a[0] + b[0]) * m, (a[1] + b[1]) * m))
    return out


def shift(path, d):
    return [(p[0] + n[0] * d, p[1] + n[1] * d) for p, n in zip(path, sides(path))]


def lengths(path):
    l = [0.0]
    for a, b in zip(path, path[1:]): l.append(l[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    return l


def loft(part, a, b, n, want, tile=4.0, uv=None):
    """surface between two rows of (x, y, z); want = its normal, or one for every point of the row"""
    m = len(a); o = len(part.v)
    w = want if isinstance(want, list) else [want] * m
    for j in range(n + 1):
        t = j / n
        for k in range(m):
            p = tuple(a[k][i] + (b[k][i] - a[k][i]) * t for i in range(3))
            part.v.append(p); part.n.append(w[k]); part.t2.append((0, 0))
            q = w[k]
            part.t.append(uv(k, t) if uv else (p[0] / tile, p[2] / tile) if abs(q[1]) > .7 else ((p[0] if abs(q[2]) > .7 else p[2]) / tile, -p[1] / tile))
    for j in range(n):
        for k in range(m - 1):
            c = [o + j * m + k, o + j * m + k + 1, o + (j + 1) * m + k + 1, o + (j + 1) * m + k]
            for f in ((c[0], c[1], c[2]), (c[0], c[2], c[3])):
                A, B, C = [part.v[i] for i in f]
                u, v = [B[i] - A[i] for i in range(3)], [C[i] - A[i] for i in range(3)]
                x = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
                if sum(e * e for e in x) < 1e-12: continue
                part.f.append(f if sum(e * g for e, g in zip(x, w[k])) > 0 else (f[0], f[2], f[1]))


def at(path, y):
    return [(x, y, z) for x, z in path]


def wall(part, path, y0, y1, step=1.0, tile=4.0):
    n = [(x, 0, z) for x, z in sides(path)]; l = lengths(path)
    loft(part, at(path, y0), at(path, y1), max(1, int(round((y1 - y0) / step))), n, uv=lambda k, t: (l[k] / tile, -(y0 + (y1 - y0) * t) / tile))


def flat(part, a, b, y, face=1, step=1.0, tile=4.0):
    """floor (face 1) or ceiling (-1) between two paths with as many points"""
    w = max(math.hypot(p[0] - q[0], p[1] - q[1]) for p, q in zip(a, b))
    loft(part, at(a, y), at(b, y), max(1, int(round(w / step))), (0, face, 0), tile)


def sweep(part, path, d0, d1, y0, y1, step=1.0, tile=2.0, faces='rlud'):
    """a bar with a square section along the path, d0 to d1 to the right of it"""
    a, b = shift(path, d0), shift(path, d1)
    if 'r' in faces: wall(part, b, y0, y1, step, tile)
    if 'l' in faces: wall(part, a[::-1], y0, y1, step, tile)
    if 'u' in faces: flat(part, a, b, y1, 1, step, tile)
    if 'd' in faces: flat(part, a, b, y0, -1, step, tile)
    if math.hypot(path[0][0] - path[-1][0], path[0][1] - path[-1][1]) > 1e-6:
        wall(part, [a[0], b[0]], y0, y1, step, tile); wall(part, [b[-1], a[-1]], y0, y1, step, tile)


def block(path, d0, d1, y0, y1, pieces=0):
    """the solid boxes of such a bar"""
    if pieces: path = [path[int(round(k * (len(path) - 1) / pieces))] for k in range(pieces + 1)]
    for a, b in zip(path, path[1:]):
        dx, dz = b[0] - a[0], b[1] - a[1]; l = math.hypot(dx, dz); q = math.atan2(-dz, dx); m = (d0 + d1) / 2
        solids.append((((a[0] + b[0]) / 2 - dz / l * m, (y0 + y1) / 2, (a[1] + b[1]) / 2 + dx / l * m), (l + .02, y1 - y0, d1 - d0), (0, math.sin(q / 2), 0, math.cos(q / 2))))


def pole(part, x, z, r, y0, y1, n=16, step=1.0, tile=2.0, top=False):
    wall(part, arc(x, z, r, 360, 0, n), y0, y1, step, tile)
    if top: flat(part, [(x, z)] * (n + 1), arc(x, z, r, 360, 0, n), y1, 1, 1.0, tile)


def table(part, x, z, r, y, h):
    pole(part, x, z, r, y + h - .06, y + h, 20, 1, 1, True); pole(part, x, z, .09, y, y + h - .06, 8)
    solid((x - r * .8, y, z - r * .8), (x + r * .8, y + h, z + r * .8))


def ribbon(part, path, y, h, hue0, hue1, br=.8, off=.03):
    """a neon tube along the path, 2 h high (h < 0: lying flat)"""
    p = shift(path, off); l = lengths(p)
    lo, hi = (at(p, y - h), at(p, y + h)) if h > 0 else (at(shift(p, h), y), at(shift(p, -h), y))
    for k in range(len(p) - 1):
        a, b = [hue0 + (hue1 - hue0) * l[i] / l[-1] for i in (k, k + 1)]
        part.quad([lo[k], lo[k + 1], hi[k + 1], hi[k]], uv2=[(a, br), (b, br), (b, br), (a, br)])


def picture(part, path, y0, y1, uv2=(0, 1), off=0.0):
    """an animated picture bent along the path"""
    p = shift(path, off); l = lengths(p)
    for k in range(len(p) - 1):
        a, b = [E + (1 - 2 * E) * l[i] / l[-1] for i in (k, k + 1)]
        part.quad([(p[k][0], y0, p[k][1]), (p[k + 1][0], y0, p[k + 1][1]), (p[k + 1][0], y1, p[k + 1][1]), (p[k][0], y1, p[k][1])], ((a, 1 - E), (b, 1 - E), (b, E), (a, E)), [uv2] * 4)


def disc(part, x, z, r, y, uv2, n=48):
    """a round animated floor"""
    c = arc(x, z, r, 0, 360, n)
    t = lambda p: (.5 + (p[0] - x) / r * (.5 - E), .5 + (p[1] - z) / r * (.5 - E))
    for a, b in zip(c, c[1:]):
        m = (x + (a[0] + b[0] - 2 * x) / 4, z + (a[1] + b[1] - 2 * z) / 4)
        part.quad([(x, y, z), (b[0], y, b[1]), (m[0] * 2 - x, y, m[1] * 2 - z), (a[0], y, a[1])], (t((x, z)), t(b), t((m[0] * 2 - x, m[1] * 2 - z)), t(a)), [uv2] * 4)


def deck(top, front, path, back, y0, y1, depth=1.0, under=False, column=True):
    """a stage or balcony: its front along the path, its back the straight line z = back"""
    line = [(x, back) for x, _ in path]
    flat(top, path, line, y1, 1)
    wall(front, path, y0, y1)
    if under: flat(front, path, line, y0, -1)
    block(path, -depth, 0, y0, y1)
    if column:
        for a, b in zip(path, path[1:]):
            z = max(a[1], b[1]) if back > a[1] else min(a[1], b[1])
            solid((min(a[0], b[0]), y0, min(z, back)), (max(a[0], b[0]), y1, max(z, back)))


def to_edge(path, cx, cz, n):
    """points of a closed path seen from (cx, cz) at n even angles, starting north, turning east"""
    out = []
    for k in range(n + 1):
        a = TAU * (k % n) / n + 1e-7; u, v = math.sin(a), -math.cos(a)
        for p, q in zip(path, path[1:]):
            ex, ez = q[0] - p[0], q[1] - p[1]; d = u * ez - v * ex
            if abs(d) < 1e-12: continue
            t = ((p[0] - cx) * ez - (p[1] - cz) * ex) / d; s = ((p[0] - cx) * v - (p[1] - cz) * u) / d
            if t > 0 and -1e-9 <= s <= 1 + 1e-9:
                out.append((cx + u * t, cz + v * t)); break
    return out


def rounded(x0, x1, z0, z1, r, n=8):
    """a room with round corners, clockwise from the north-west; r = radius NW, NE, SE, SW"""
    p = arc(x0 + r[0], z0 + r[0], r[0], 270, 360, n) + arc(x1 - r[1], z0 + r[1], r[1], 0, 90, n) \
        + arc(x1 - r[2], z1 - r[2], r[2], 90, 180, n) + arc(x0 + r[3], z1 - r[3], r[3], 180, 270, n)
    return p + [p[0]]


def corners(part, x0, x1, z0, z1, r, y0, y1, n=8):
    """the round corners of such a room, and what is solid of them"""
    for (cx, cz, a), q in zip(((x0 + r[0], z0 + r[0], 270), (x1 - r[1], z0 + r[1], 0), (x1 - r[2], z1 - r[2], 90), (x0 + r[3], z1 - r[3], 180)), r):
        if q:
            p = arc(cx, cz, q, a, a + 90, n); wall(part, p, y0, y1); block(p, -.4, 0, y0, y1)


def coffer(part, tubes, outline, cx, cz, rings, y, dy, n=64, hue=0.0):
    """a ceiling stepping up in ovals, a tube of light round every step"""
    prev = to_edge(shift(outline, -.06), cx, cz, n)             # over the top of the wall
    for i, r in enumerate(rings):
        e = arc(cx, cz, r, 0, 360, n)
        flat(part, prev, e, y, -1); wall(part, e, y, y + dy)
        ribbon(tubes, e, y + dy * .5, .09, hue + .17 * i, hue + .17 * i + 1, 1.0)
        prev, y = e, y + dy
    flat(part, prev, [(cx, cz)] * (n + 1), y, -1)


# the round doors and the tunnel: a circle standing on the floor
TR, TY = 2.05, 1.5
TA = math.degrees(math.acos(-TY / TR))                  # where it meets the floor, degrees from the top
TW = math.sqrt(TR * TR - TY * TY)                       # half as wide as its floor
def circle(z, r=TR, n=28):
    out = [(math.radians(-TA + 2 * TA * k / n)) for k in range(n + 1)]
    return [(r * math.sin(a), max(0, TY + r * math.cos(a)), z) for a in out]


def tube_wall(part, z0, z1, step=1.0):
    n = [(-x / TR, -(y - TY) / TR, 0) for x, y, _ in circle(0)]
    l = [TR * math.radians(2 * TA * k / 28) for k in range(29)]
    loft(part, circle(z0), circle(z1), max(1, int(round((z1 - z0) / step))), n, uv=lambda k, t: ((z0 + (z1 - z0) * t) / 4, l[k] / 4))


def round_door(part, z, face, hole):
    """what is left of the rectangular hole round the circle"""
    a = circle(z); b = []
    for x, y, _ in a:
        u, v = x, y - TY
        t = min([99] + [q / u for q in hole[:2] if q * u > 0] + [(q - TY) / v for q in hole[2:] if (q - TY) * v > 0])
        b.append((u * t, TY + v * t, z))
    for x in hole[:2]:
        for y in hole[2:]:                  # the ray next to a corner goes into it
            turn = lambda p: math.atan2(p[0], p[1] - TY)
            k = min(range(len(a)), key=lambda k: abs(turn(a[k]) - turn((x, y))))
            b[k] = (x, y, z)
    loft(part, a, b, 1, (0, 0, face))


def hoop(dark, part, z, hue, br=1.0, deep=.14):
    """an arch of light in the tunnel"""
    r = TR - deep
    a, b = circle(z - .12, r), circle(z + .12, r); n = [(-x / r, -(y - TY) / r, 0) for x, y, _ in a]
    loft(dark, a, b, 1, n, 1.0)
    for q, f in ((z - .12, -1), (z + .12, 1)): loft(dark, circle(q, r), circle(q), 1, (0, 0, f), 1.0)
    a, b = circle(z - .09, r - .01), circle(z + .09, r - .01)
    for k in range(len(a) - 1): part.quad([a[k], a[k + 1], b[k + 1], b[k]], uv2=[(hue, br)] * 4)
    part.quad([(-TW, .02, z - .04), (TW, .02, z - .04), (TW, .02, z + .04), (-TW, .02, z + .04)], uv2=[(hue, .5)] * 4)


def sofa_on(sofa, path, y=0.0, pieces=3):
    """a sofa along the path, looking to its right"""
    sweep(sofa, path, 0, .9, y, y + .45, .5, 1.2, 'rlu'); sweep(sofa, path, 0, .32, y + .45, y + 1.0, .5, 1.2, 'rlu')
    block(path, 0, .9, y, y + .45, pieces); block(path, 0, .32, y + .45, y + 1.0, pieces)


def seat(sofa, dark, x, z, way, w=2.4, y=0.0):
    """a bent sofa whose back is at x (way = +1: it looks east, -1: west), with a round table in front"""
    s = .28 * w
    p, q = (x + way * s, z), (x + way * s, z + w)
    sofa_on(sofa, bow(q, p, -s, 8) if way > 0 else bow(p, q, -s, 8), y)
    table(dark, x + way * (s + 1.0), z + w / 2, .38, y, .5)


def railing_on(rail, tubes, path, y, hue=.8):
    """a balustrade along a path"""
    for k, (x, z) in enumerate(dense(path, 1.4)):
        pole(rail, x, z, .028, y, y + 1.0, 6, 2)
    sweep(rail, path, -.04, .04, y + 1.0, y + 1.07, 1.5, 1.5)
    for d in (-.045, .045): ribbon(tubes, path, y + .94, .05, hue, hue + .4, .8, d)
    block(path, -.05, .05, y, y + 1.15)


def counter(body, top, tubes, path, y=0.0, w=.75, h=1.1, hue=.5):
    """a bar: the guests stand on the right of the path"""
    sweep(body, path, -w, 0, y, y + h, .5, 1, 'rlu'); sweep(top, path, -w - .1, .12, y + h, y + h + .06, .5, 2)
    ribbon(tubes, path, y + h + .03, .1, hue, hue + .4, 1.0, .14)
    block(path, -w - .1, .12, y, y + h + .06, max(3, len(path) // 3))


def booth(dark, side, x, z, r, y, uv2, h=1.05, half=62):
    """a DJ's desk round the middle (x, z), open to the north"""
    p = arc(x, z, r, 180 + half, 180 - half, 14)
    sweep(dark, p, -.5, 0, y, y + h, .5, 2, 'rl'); sweep(dark, p, -.58, .06, y + h, y + h + .06, .5, 2)
    block(p, -.58, .06, y, y + h + .06, 7)
    return p


# ---- the curved lines of the club
RINGS = ((14.0, 6.2), (5.2, 5.2))                           # the two lamp trusses of the hall, round the mirror ball
HEADS = [(BALL[0] + rx * math.sin(TAU * i / n), 7.75, BALL[2] - rz * math.cos(TAU * i / n), i, r)
         for r, ((rx, rz), n) in enumerate(zip(RINGS, (16, 8))) for i in range(n)]
HALLR = (6.0, 6.0, 4.0, 4.0)
HALLP = rounded(-W, W, -D, D, HALLR)
STAGE = bow((-11, -7.8), (11, -7.8), 2.8, 22)               # its front edge
LEDWALL = bow((-10.4, -12.0), (10.4, -12.0), -1.5, 26)
BALCONY = bow((W, 5.5), (-W, 5.5), -4.7, 32)
HALLBAR = bow((14.9, -4.6), (14.9, 8.2), 1.9, 16)
FACADE = bow((-W - .5, ZF + .5), (W + .5, ZF + .5), 4.0, 40)
FLOOR = (0.0, 1.6, 6.3)                                     # the dancefloor: x, z, radius
BARR = (5.0, 5.0, 5.0, 5.0)
BARP = rounded(*BARROOM, BARR)
BARSTAGE = bow((-3.0, 21.7), (6.0, 21.7), 1.5, 12)
LOADBAR = bow((-6.2, 32.0), (-6.2, 24.0), 1.1, 10)
ROOFSTAGE = bow((-6, 17.2), (6, 17.2), 2.0, 14)
ROOFBAR = bow((-16.0, 34), (-16.0, 24), 1.5, 12)


def on(path, x, d=0.0):
    """z of a path that runs along x, d metres to its right"""
    p = sorted(shift(path, d))
    for a, b in zip(p, p[1:]):
        if a[0] <= x <= b[0]: return a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0])


FLAMES = [(x, 1.25, on(STAGE, x) - .35) for x in (-9.5, -5.2, 5.2, 9.5)]
SPARKS = [(x, 1.25, on(STAGE, x) - .35) for x in (-6.3, -3.2, 3.2, 6.3)]
CO2 = [(-10.6, 1.3, -8.4), (10.6, 1.3, -8.4)]
WALLPIC = 'nc_NOMIP_wallny.dds' if NEWYEAR else 'nc_NOMIP_wall.dds'
BEND = .025                                                 # the LED blades hang in a curve: z = BEND * x * x (ncmv does the same)
BLINDERS = [(x, 8.55, BLADEZ + BEND * x * x + .42) for x in (-6.4, -3.8, -1.25, 1.25, 3.8, 6.4)]     # on the front of the stage's truss
BLINDERS += [(s * 7.45, y, -6.45) for s in (-1, 1) for y in (3.0, 4.7, 6.4)]        # and of its towers
# loudspeakers: middle x, bottom y, front z, width, height, depth, cones side by side, tilt in degrees
SPEAKERS = {'hall': [], 'front': []}
for _s in (-1, 1):
    for _x in (12.85, 14.35):
        for _y, _h, _n in ((.02, 1.26, 1), (1.3, 1.26, 1), (2.58, 1.1, 1), (3.7, .7, 2)): SPEAKERS['hall'].append((_s * _x, _y, -8.1, 1.46, _h, 1.5, _n, 0))
    _y, _z = 8.1, -7.0
    for _k in range(9):                                     # hung from the ceiling, in a curve
        _a = math.radians(3.5 * _k); _y -= .38 * math.cos(_a); _z -= .38 * math.sin(_a)
        SPEAKERS['hall'].append((_s * 11.7, _y, _z, 1.3, .36, .6, 3, 3.5 * _k))
    for _x, _y, _z in ((BAR0[0] + _s * 5.2, L1, 22.6), (_s * 6.9, L2, 18.3)):
        for _o, _h, _n in ((.02, 1.0, 1), (1.04, 1.0, 1), (2.06, .52, 2)): SPEAKERS['front'].append((_x, _y + _o, _z, 1.06, _h, .95, _n, 0))
FRONT = on(FACADE, 2.4)                                     # the flat piece with the door


def cabinets(part, speakers):
    """boxes facing south; tilted ones look down"""
    for x, y, z, w, h, d, n, tilt in speakers:
        if not tilt: part.box((x - w / 2, y, z - d), (x + w / 2, y + h, z), .7, (1.3, 1.3)); continue
        c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
        P = lambda u, back: (y + u * c + back * s, z + u * s - back * c)
        q = [P(0, 0), P(h, 0), P(h, d), P(0, d)]; a, b = x - w / 2, x + w / 2
        for i in range(4): part.quad([(a, *q[i]), (b, *q[i]), (b, *q[(i + 1) % 4]), (a, *q[(i + 1) % 4])])
        for e in (a, b): part.quad([(e, *p) for p in q])


def shell():
    """The main hall: building, stage, bar, booth, balcony."""
    wall_ = Part('nc_panel.tga', name='wall', diffuse=DIM)
    dark = Part('nc_dark.tga', name='dark', diffuse=DIM)
    conc = Part('nc_concrete.tga', name='conc', diffuse=MID)
    wood = Part('nc_boards.tga', name='boards', diffuse=DIM)
    sofa = Part('nc_sofa.tga', name='sofa', diffuse=MID)
    neon_ = tube(tubes_hall)
    o, T = .5, L2
    X, zz = W + o, D + o
    # floor, ceiling, inner walls with round corners
    plane(dark, 'y', .01, -W, W, -D, D, 1)
    coffer(dark, tubes_hall, HALLP, BALL[0], BALL[2], ((13.5, 9.5), (10.5, 7.3), (7.5, 5.1)), H, .35)
    plane(wall_, 'z', -D, -W + 6, W - 6, 0, H, 1)
    plane(wall_, 'x', -W, -D + 6, D - 4, 0, H, 1)
    plane(wall_, 'x', W, -D + 6, D - 4, 0, H, -1)
    plane(wall_, 'z', D, -W + 4, W - 4, 0, H, -1, (DOOR, UPDOOR))
    corners(wall_, -W, W, -D, D, HALLR, 0, H)
    round_door(wall_, D, -1, DOOR)
    slab('y', -.5, .01, -X, X, -zz, zz)
    slab('y', H, T, -X, X, -zz, zz)
    slab('z', -zz, -D, -X, X, 0, H)
    slab('x', -X, -W, -D, D, 0, H)
    slab('x', W, X, -D, D, 0, H)
    slab('z', D, zz, -X, X, 0, H, (DOOR, UPDOOR))
    # the doorway to the balcony
    x0, x1, y0, y1 = UPDOOR
    plane(dark, 'x', x0, D, zz, y0, y1, 1, step=.5)
    plane(dark, 'x', x1, D, zz, y0, y1, -1, step=.5)
    plane(dark, 'y', y1, x0, x1, D, zz, -1, step=.5)
    plane(dark, 'y', y0 + .012, x0, x1, D - .06, zz + .06, 1, step=.5)
    # outside
    plane(conc, 'z', -zz, -X, X, 0, T + 1.1, -1, step=2)
    plane(conc, 'x', X, -zz, zz, 0, T, 1, step=2)
    plane(conc, 'x', -X, -zz, zz, 0, T, -1, step=2)
    plane(conc, 'y', T, -X, X, -zz, zz, 1, step=2)
    # stage, its steps, booth, speakers
    deck(wood, wood, STAGE, -13.9, 0, 1.2)
    for s, way in ((-1, '+x'), (1, '-x')):
        plane(wood, 'x', s * 11, -13.9, -7.8, 0, 1.2, s)
        stairs(wood, dark, (s * 13.6, 0, -11.4), way, 2.2, 2.6, 1.2, (0, 0), neon_)
    solid((-3, 0, -13.9), (3, 1.2, -8))                               # no seam under the DJ
    booth(dark, None, 0, -11.7, 2.55, 1.2, None)
    cabinets(dark, SPEAKERS['hall'])
    for s in (-1, 1):
        solid((s * 13.6 - 1.5, 0, -9.6), (s * 13.6 + 1.5, 4.4, -8.1)); pole(dark, s * 11.7, -7.3, .03, 8.0, H + .3, 6, 2)
        dark.box((s * 1.7 - .32, 1.2, on(STAGE, 1.7) - .75), (s * 1.7 + .32, 1.5, on(STAGE, 1.7) - .35), 1, (1, 1))     # monitors
    for x, z in PILLARS:
        pole(dark, x, z, .5, 0, H + .4, 20); solid((x - .42, 0, z - .42), (x + .42, H, z + .42))
    # bar on the east side
    counter(wood, dark, tubes_hall, HALLBAR)
    dark.box((19.2, 0, -4), (19.95, 1.0, 8), 1, (2, 2), 'xzZY'); solid((19.2, 0, -4), (20, 2.9, 8))
    for y in (1.9, 2.8):
        dark.box((19.55, y, -4), (19.95, y + .05, 8), 1, (2, 2), 'xzZYy')
    for x, z in shift(HALLBAR, .75)[2:-1:2]:                          # stools
        pole(dark, x, z, .2, .72, .8, 12, 1, 1, True); pole(dark, x, z, .035, 0, .72, 6)
    # round sofas on the west side, on a low platform
    p = [(-19.95, 9)] + arc(-16.7, 6.5, 2.5, 180, 90, 6) + arc(-16.7, -3.0, 2.5, 90, 0, 6) + [(-19.95, -5.5)]
    p = dense(p); wall(wood, p, 0, .3); flat(wood, p, [(-19.95, z) for _, z in p], .3, 1)
    solid((-19.95, 0, -5.2), (-14.2, .3, 8.7))
    ribbon(tubes_hall, p, .2, .06, .8, 1.3, 1.0)
    for z in (-2.9, 1.75, 6.4):
        sofa_on(sofa, arc(-17.5, z, 2.1, 195, 345, 14), .3, 5); table(dark, -17.3, z, .5, .3, .55)
    # balcony along the south wall, with a stair up from the dance floor
    deck(wood, dark, BALCONY, D, L1 - .35, L1, .8, True)
    for x in (-12.5, -5.5, 5.5, 12.5):
        z = on(BALCONY, x) + .4; pole(dark, x, z, .16, 0, L1 - .35, 12); solid((x - .15, 0, z - .15), (x + .15, L1 - .35, z + .15))
    stairs(wood, dark, (-4.6, 0, 7.45), '-x', 1.4, 9.0, L1, (1, 1), neon_)
    wood.box((-15.4, L1 - .35, 6.7), (-13.6, L1 - .002, 8.9), 1, (2, 2)); solid((-15.4, L1 - .35, 6.7), (-13.6, L1, 8.9))
    i, j = [min(range(len(BALCONY)), key=lambda k: abs(BALCONY[k][0] - x)) for x in (-13.6, -15.4)]
    inner = shift(BALCONY, -.08)
    railing_on(dark, tubes_hall, inner[:i + 1], L1); railing_on(dark, tubes_hall, inner[j:], L1)
    railing(dark, neon_, 'z', 6.76, -15.4, -13.6, L1)
    railing(dark, neon_, 'x', -15.34, 6.7, on(BALCONY, -15.4), L1)
    for x in (-15.8, -9.5, -1.2, 5.5):
        seat(sofa, dark, x, 11.85, 1, 2.1, L1)
    ribbon(tubes_hall, BALCONY, L1 - .18, .12, .0, .9, 1.0)
    # frames of the screens
    for a, b in ((0, 3), (3, 23), (23, 26)):
        p = LEDWALL[a:b + 1]
        for y0, y1 in ((1.52, 1.7), (8.7, 8.88)): sweep(dark, p, -.25, .08, y0, y1)
        sweep(dark, p, -.25, -.03, 1.7, 8.7, 2, 2, 'l')
        for x, z in (p[0], p[-1]): dark.box((x - .1, 1.2, z - .12), (x + .1, 8.88, z + .12), 1, (2, 2))
    block(LEDWALL, -.25, 0, 1.2, 8.8, 13)
    parts = [wall_, dark, wood, sofa]
    room = ((-W, 0, -D), (W, H + 1.2, D))
    glow = glowing(parts, [(.72, [(-14, 7, -9, 15, .55), (14, 7, -9, 15, .55), (0, 7.5, 10, 13, .4), (-18, 3, 3, 9, .35)]),
                           (.02, [(0, 6, -11, 13, .5), (17, 4, 2, 10, .5), (-16, 7, 12, 12, .4), (16, 7, 12, 11, .4), (0, 3, 12, 9, .3)])], room)
    return parts + [conc] + glow


# the street front: upright fins with a tube of light on their edges; between them the bars of an equaliser, over the door the sign on a black board
MARQUEE = [q for q in dense(FACADE, .4) if abs(q[0]) < 9.2]
FINS = [(s * (5.45 + 1.55 * k), (.9, 4.3) if k < 3 else (.75 + .4 * math.cos((k - 3) * 1.25), L2 + 1.6 + .9 * math.cos((k - 3) * 1.25))) for s in (-1, 1) for k in range(10)]


def facade(dark):
    for x, (d, h) in FINS:
        z = on(FACADE, x)
        dark.box((x - .1, 0, z - .15), (x + .1, h, z + d), 1.5, (2, 2), 'xXYZ')
        solid((x - .1, -.2, z - .15), (x + .1, h, z + d))
        n = max(2, int(h / 1.2)); f = abs(x) / 9.0
        for k in range(n):
            y0, y1 = h * k / n, h * (k + 1) / n
            t = [(f + .035 * y, 1.0) for y in (y0, y0, y1, y1)]; e = z + d + .015
            tubes_front.quad([(x - .13, y0, e), (x + .13, y0, e), (x + .13, y1, e), (x - .13, y1, e)], ((0, 0), (0, 1), (1, 1), (1, 0)), t)
            for s in (-1, 1):                                       # seen from the side as well
                q = [(x + s * .115, y0, e - .26), (x + s * .115, y0, e), (x + s * .115, y1, e), (x + s * .115, y1, e - .26)]
                tubes_front.quad(q if s < 0 else [q[1], q[0], q[3], q[2]], ((0, 0), (0, 1), (1, 1), (1, 0)), t)
    # the board and its frame
    sweep(dark, MARQUEE, 0, .5, 4.75, 9.98); block(MARQUEE, 0, .5, 4.75, 9.98, 8)
    top = [q for q in MARQUEE if abs(q[0]) < 6.5]
    if NEWYEAR: sweep(dark, top, 0, .5, 9.98, 11.62); block(top, 0, .5, 9.98, 11.62, 6)
    for y, h0 in ((4.87, .0), (9.86, .5)): ribbon(tubes_front, MARQUEE, y, .1, h0, h0 + 1, 1.0, .53)
    if NEWYEAR: ribbon(tubes_front, top, 11.52, .09, .75, 1.75, 1.0, .53)
    for x, h0 in ((MARQUEE[0][0] + .1, .0), (MARQUEE[-1][0] - .1, 1.0)):
        z = on(FACADE, x, .5) + .03
        tubes_front.quad([(x - .1, 4.8, z), (x + .1, 4.8, z), (x + .1, 9.93, z), (x - .1, 9.93, z)], ((0, 0), (0, 1), (1, 1), (1, 0)), [(h0, 1), (h0, 1), (h0 + .5, 1), (h0 + .5, 1)])
    # lines of light along the carpet, running to the door
    for s in (-1, 1):
        ribbon(tubes_front, [(s * 2.3, FRONT + .2 + .55 * k) for k in range(17)], -.075, -.09, 0, 3.0, 1.0, 0)
        x, z = s * 4.5 * math.sin(math.radians(45)), FRONT + 4.5 * math.cos(math.radians(45))
        for k in range(5): ribbon(tubes_front, arc(x, z, .12, 360, 0, 12), .5 + .7 * k, .07, .2 * k, .2 * k + .4, 1.0)
    ribbon(tubes_front, arc(0, FRONT + 9, 2.3, 270, 90, 20), -.075, -.09, 3.0, 4.0, 1.0, 0)
    # rings round the door
    for k in range(3):
        r = TR + .12 + .26 * k; q = math.acos(max(-1, -TY / r)); n = 40
        a = [-q + 2 * q * i / n for i in range(n + 1)]
        for i in range(n):
            P = lambda t, e: ((r + e) * math.sin(t), TY + (r + e) * math.cos(t), FRONT + .03)
            h0, h1 = [.18 * k + abs(2 * j / n - 1) for j in (i, i + 1)]
            tubes_front.quad([P(a[i], -.07), P(a[i + 1], -.07), P(a[i + 1], .07), P(a[i], .07)], ((0, 0), (0, 0), (0, 1), (0, 1)), [(h0, 1), (h1, 1), (h1, 1), (h0, 1)])


def front():
    """Street front, foyer, tunnel, first floor, roof terrace."""
    wall_ = Part('nc_panel.tga', name='wall', diffuse=DIM)
    dark = Part('nc_dark.tga', name='dark', diffuse=DIM)
    conc = Part('nc_concrete.tga', name='conc', diffuse=MID)
    wood = Part('nc_boards.tga', name='boards', diffuse=DIM)
    sofa = Part('nc_sofa.tga', name='sofa', diffuse=MID)
    strip = tube(tubes_front)
    X, z0, z1 = W + .5, D + .5, ZF + .5
    door = (DOOR[0], DOOR[1], 0, DOOR[3])
    # ---- street front, bent outwards, with a round door
    top = L2 + 1.1
    i, j = [min(range(len(FACADE)), key=lambda k: abs(FACADE[k][0] - x)) for x in (-2.4, 2.4)]
    west, east = FACADE[:i] + [(-2.4, FRONT)], [(2.4, FRONT)] + FACADE[j + 1:]
    for p in (west, east):
        wall(wall_, p, 0, top, 1.0); block(p, -.5, 0, 0, top, 10)
    plane(wall_, 'z', FRONT, -2.4, 2.4, 0, top, 1, (door,), 1.0)
    round_door(wall_, FRONT, 1, door)
    solid((-2.4, 3.6, FRONT - .5), (2.4, top, FRONT))
    plane(conc, 'x', X, z0, z1, 0, L2, 1, step=2)
    plane(conc, 'x', -X, z0, z1, 0, L2, -1, step=2)
    slab('z', ZF, z1, -X, X, 0, L2, (door,))
    slab('x', W, X, z0, ZF, 0, L2)
    slab('x', -X, -W, z0, ZF, 0, L2)
    slab('y', -.5, .01, -X, X, z0, z1 + .01)
    solid((-2.4, -.5, z1), (2.4, .01, FRONT))
    tube_wall(dark, ZF, FRONT)
    plane(dark, 'y', .01, -TW, TW, ZF, FRONT, 1)
    for s in (-1, 1):
        slab('x', *sorted((s * (TW + .35), s * (TW + .9))), ZF, FRONT, 0, 3.8)
    for k in range(4): hoop(dark, tubes_front, ZF + .5 + 1.15 * k, 1.1 + .075 * k)
    # round canopy, red carpet, ropes
    half = arc(0, FRONT, 5.0, 270, 90, 24)
    line = [(x, FRONT) for x, _ in half]
    wall(dark, half, 3.75, 4.15); flat(dark, half, line, 4.15, 1); flat(dark, half, line, 3.75, -1)
    solid((-4.2, 3.75, FRONT), (4.2, 4.15, FRONT + 3.6))
    ribbon(tubes_front, half, 3.95, .17, .85, 1.85, 1.0)
    for k in range(4): ribbon(tubes_front, arc(0, FRONT, 1.2 + k, 270, 90, 20), 3.73, -.05, .1 * k, .1 * k + .5, .9, 0)
    for s in (-1, 1):
        x, z = s * 4.5 * math.sin(math.radians(45)), FRONT + 4.5 * math.cos(math.radians(45))
        pole(dark, x, z, .12, -.12, 3.75, 12); solid((x - .11, 0, z - .11), (x + .11, 3.6, z + .11))
        for k in range(6):
            pole(dark, s * 2.6, FRONT + 1.6 + 1.6 * k, .04, -.12, 1.0, 8, 2)
        a, b = FRONT + 1.6, FRONT + 9.6
        sofa.box((s * 2.6 - .03, .78, a), (s * 2.6 + .03, .86, b), 1, (.5, .5)); solid((s * 2.6 - .05, 0, a), (s * 2.6 + .05, 1.0, b))
    plane(sofa, 'y', -.09, -2.1, 2.1, FRONT, FRONT + 9, 1, step=.7, tile=1.2)
    p = arc(0, FRONT + 9, 2.1, 270, 90, 16); flat(sofa, p, [(x, FRONT + 9) for x, _ in p], -.09, 1, .7, 1.2)
    plane(sofa, 'y', .025, -1.2, 1.2, 28.5, FRONT, 1, step=.7, tile=1.2)
    facade(dark)
    # ---- foyer
    fx0 = -12.0
    ceil = 4.4
    plane(dark, 'y', .01, fx0, W, 28.5, ZF, 1)
    plane(dark, 'y', ceil, fx0, W, 28.5, ZF, -1, (WELL1,))
    cr = 3.5
    plane(wall_, 'z', ZF, fx0 + cr, W, 0, ceil, -1, (door,))
    plane(wall_, 'z', 28.5, fx0 + cr, W, 0, ceil, 1, (DOOR,))
    round_door(wall_, ZF, -1, door); round_door(wall_, 28.5, 1, DOOR)
    plane(wall_, 'x', fx0, 28.5 + cr, ZF - cr, 0, ceil, 1)
    corners(wall_, fx0, W, 28.5, ZF, (cr, 0, 0, cr), 0, ceil)
    plane(wall_, 'x', W, 28.5, ZF, 0, L1, -1)
    slab('z', 28.0, 28.5, fx0, W, 0, ceil, (DOOR,))
    slab('x', fx0 - .5, fx0, 28.5, ZF, 0, ceil)
    # ticket desk
    counter(wood, dark, tubes_front, arc(-10.6, 34.25, 3.3, 158, 22, 16))
    seat(sofa, dark, 13.4, 34.3, -1, 3.6)
    for x in (-3.6, 3.6):
        pole(dark, x, 34, .32, 0, ceil, 20); solid((x - .28, 0, 33.72), (x + .28, ceil, 34.28))
        for k in range(5): ribbon(tubes_front, arc(x, 34, .32, 360, 0, 20), .5 + .85 * k, .06, .15 * k, .15 * k + 1, 1.0)
    loop = [(-2.4, ZF), (fx0 + cr, ZF)] + arc(fx0 + cr, ZF - cr, cr, 180, 270, 8) + arc(fx0 + cr, 28.5 + cr, cr, 270, 360, 8) + [(-2.4, 28.5)]
    for p in (loop, [(2.4, 28.5), (W, 28.5)], [(W, ZF), (2.4, ZF)]):
        ribbon(tubes_front, p, 4.15, .12, .7, 1.7, .7)
    for r in range(4):                                              # light rings on the ceiling
        a = [2.2 * (r + 1) / 4 * f for f in (-1, 1)]
        for k in range(24):
            p, q = [(math.cos(2 * math.pi * (k + j) / 24), math.sin(2 * math.pi * (k + j) / 24)) for j in (0, 1)]
            R = .55 * (r + 1)
            tubes_front.quad([(R * p[0], ceil - .03, 37 - .6 + R * p[1]), (R * q[0], ceil - .03, 37 - .6 + R * q[1]),
                              ((R + .1) * q[0], ceil - .03, 37 - .6 + (R + .1) * q[1]), ((R + .1) * p[0], ceil - .03, 37 - .6 + (R + .1) * p[1])],
                             ((0, .3), (1, .3), (1, .7), (0, .7)), [(.2 * r, .9)] * 4)
    # ---- tunnel into the hall: arches of light, the colours run towards the stage
    hh = 3.6
    plane(dark, 'y', .01, -TW, TW, D, 28.5, 1)
    tube_wall(dark, D, 28.5)
    for s in (-1, 1): slab('x', *sorted((s * (TW + .35), s * (TW + .9))), D, 28.5, 0, hh)
    slab('y', hh, hh + .2, -2.3, 2.3, D, 28.5)
    for k in range(14):
        hoop(dark, tubes_front, z0 + .55 + .97 * k, .075 * k)
    # ---- first floor: landing, stairs, The Loading Bar
    x0, x1, b0, b1 = BARROOM
    ch = L2 - .6
    stairs(wood, dark, (18.2, 0, 38.5), '-z', 3.2, 9.0, L1, (1, 0), strip)
    stairs(wood, dark, (18.2, L1, 27.0), '-z', 3.2, 9.0, L2 - L1, (1, 0), strip)
    lx = x1 + .5
    slab('y', ceil, L1, -W, W, z0, ZF, (WELL1,))
    slab('y', ch, L2, -W, W, z0, ZF, (WELL2,))
    plane(dark, 'y', L1, lx, W, z0, ZF, 1, (WELL1,))
    plane(dark, 'y', ch, lx, W, z0, ZF, -1, (WELL2,))
    for w, y0, y1 in ((WELL1, ceil, L1), (WELL2, ch, L2)):          # edges of the wells
        plane(dark, 'x', w[0], w[2], w[3], y0, y1, 1, step=.6)
        plane(dark, 'z', w[2], w[0], w[1], y0, y1, 1, step=.6)
        plane(dark, 'z', w[3], w[0], w[1], y0, y1, -1, step=.6)
    plane(wall_, 'x', lx, z0, ZF, L1, ch, 1, (BARDOOR,))
    plane(wall_, 'x', W, z0, ZF, L1, L2, -1)
    plane(wall_, 'z', z0, lx, W, L1, ch, 1, (UPDOOR,))
    plane(wall_, 'z', ZF, lx, W, L1, ch, -1)
    slab('x', x1, lx, z0, ZF, L1, ch, (BARDOOR,))
    slab('x', x0 - .5, x0, b0, b1, L1, ch)
    slab('z', b0 - .5, b0, x0, x1, L1, ch)
    slab('z', b1, b1 + .5, x0, x1, L1, ch)
    railing(dark, strip, 'x', WELL1[0] - .06, WELL1[2], WELL1[3] + .1, L1)
    railing(dark, strip, 'z', WELL1[3] + .06, WELL1[0], W, L1)
    for z in (17, 23.5, 33, 37):
        strip([(lx + .03, L1 + .2, z), (lx + .03, L1 + 4.3, z)], .5, 1.0, (0, 0, .12))
    plane(dark, 'y', L1, x0, x1, b0, b1, 1)
    coffer(dark, tubes_front, BARP, BAR0[0], BAR0[2] + .5, (7.6, 5.2), ch, .24, 48, .3)
    r = BARR[0]
    plane(wall_, 'z', b0, x0 + r, x1 - r, L1, ch, 1)
    plane(wall_, 'z', b1, x0 + r, x1 - r, L1, ch, -1)
    plane(wall_, 'x', x0, b0 + r, b1 - r, L1, ch, 1)
    plane(wall_, 'x', x1, b0 + r, b1 - r, L1, ch, -1, (BARDOOR,))
    corners(wall_, x0, x1, b0, b1, BARR, L1, ch)
    plane(dark, 'y', L1 + .012, x1 - .06, lx + .06, BARDOOR[0], BARDOOR[1], 1, step=.5)
    plane(dark, 'y', BARDOOR[3], x1, lx, BARDOOR[0], BARDOOR[1], -1, step=.5)
    plane(dark, 'z', BARDOOR[0], x1, lx, L1, BARDOOR[3], 1, step=.5)
    plane(dark, 'z', BARDOOR[1], x1, lx, L1, BARDOOR[3], -1, step=.5)
    bx, by, bz = BAR0
    deck(wood, wood, BARSTAGE, b0 + .02, by, by + .5)
    for x, s in ((-3.0, -1), (6.0, 1)): plane(wood, 'x', x, b0, 21.7, by, by + .5, s)
    booth(dark, None, bx, b0 + 1.4, 1.75, by + .5, None)
    cabinets(dark, SPEAKERS['front'])
    for s in (-1, 1):
        solid((bx + s * 5.2 - .53, by, 21.65), (bx + s * 5.2 + .53, by + 2.6, 22.6)); solid((s * 6.9 - .53, L2, 17.35), (s * 6.9 + .53, L2 + 2.6, 18.3))
    dark.box((16.6, by + 3.55, 27.12), (19.8, by + 4.5, 27.22), 1, (1, 1))                  # board of the ROOFTOP sign
    stairs(wood, dark, (bx + 5.7, by, b0 + 1.3), '-x', 1.8, 1.2, .5, (0, 0), strip)
    counter(wood, dark, tubes_front, LOADBAR, by)
    dark.box((x0, by, bz - 3.8), (x0 + .6, by + 1.0, bz + 3.8), 1, (2, 2), 'XzZY'); solid((x0, by, bz - 3.8), (x0 + .6, by + 2.5, bz + 3.8))
    for y in (1.9,):
        dark.box((x0, by + y, bz - 3.8), (x0 + .4, by + y + .05, bz + 3.8), 1, (2, 2), 'XzZYy')
    for y in (1.86, 3.0):
        strip([(x0 + .45, by + y, bz + 3.8), (x0 + .45, by + y, bz - 3.8)], .55, .95, (0, .12, 0), .9)
    sofa_on(sofa, arc(x1 - r, b1 - r, r - .06, 92, 178, 14), by, 6); table(dark, x1 - 2.9, b1 - 2.9, .5, by, .55)
    sofa_on(sofa, arc(x0 + r, b1 - r, r - .06, 182, 235, 10), by, 4)
    ribbon(tubes_front, BARP, by + 4.3, .13, .3, 2.3)
    # ---- roof terrace
    n0 = 14.0
    strip = tube(tubes_roof)
    plane(wood, 'y', L2 + .012, -X, X, n0, z1, 1, (WELL2,), 1.3)
    line = [(x, z1) for x, _ in FACADE]
    flat(wood, FACADE, line, L2 + .012, 1, 1.3)
    for a, b in zip(FACADE, FACADE[1:]): solid((a[0], L2 - .5, ZF), (b[0], L2, max(a[1], b[1])))
    wall(conc, shift(FACADE, -.3)[::-1], L2, top); flat(conc, shift(FACADE, -.3), FACADE, top, 1)
    for lo, hi in (((-X, L2, n0), (-X + .3, top, z1)), ((X - .3, L2, n0), (X, top, z1)), ((-X, L2, n0 - .3), (X, top, n0))):
        conc.box(lo, hi, 1.5, (4, 4)); solid(lo, hi)
    railing(dark, strip, 'x', WELL2[0] - .06, WELL2[2], WELL2[3] + .1, L2)
    railing(dark, strip, 'z', WELL2[3] + .06, WELL2[0], W, L2)
    rs = n0 + .3
    deck(wood, wood, ROOFSTAGE, rs, L2, L2 + .5)
    for s in (-1, 1): plane(wood, 'x', s * 6, rs, 17.2, L2, L2 + .5, s)
    booth(dark, None, 0, 15.7, 2.0, L2 + .5, None)
    stairs(wood, dark, (7.2, L2, rs + 1.6), '-x', 1.8, 1.2, .5, (0, 0), strip)
    stairs(wood, dark, (-7.2, L2, rs + 1.6), '+x', 1.8, 1.2, .5, (0, 0), strip)
    for lo, hi in (((-5.3, L2 + .5, rs + .1), (-5.0, L2 + 5.4, rs + .4)), ((5.0, L2 + .5, rs + .1), (5.3, L2 + 5.4, rs + .4)), ((-5.3, L2 + 5.1, rs + .1), (5.3, L2 + 5.4, rs + .4)), ((-5.0, L2 + 1.2, rs + .1), (5.0, L2 + 5.1, rs + .3))):
        dark.box(lo, hi, 1, (2, 2)); solid(lo, hi)
    counter(wood, dark, tubes_roof, ROOFBAR, L2)
    for x, z in (ROOFBAR[1], ROOFBAR[-2]): pole(dark, x - .3, z, .07, L2 + 1.1, L2 + 2.9, 8)
    p = shift(ROOFBAR, .5); line = [(-19.4, z) for _, z in p]
    wall(dark, p, L2 + 2.9, L2 + 3.05); flat(dark, p, line, L2 + 3.05, 1); flat(dark, p, line, L2 + 2.9, -1)
    ribbon(tubes_roof, p, L2 + 2.97, .1, .0, .5, 1.0)
    for x, z in ((-9, 34), (-4, 36), (6, 35), (11, 33)):
        seat(sofa, dark, x, z, 1 if x < 0 else -1, 2.6, L2)
    for x, z in FAIRY:
        pole(dark, x, z, .05, L2, L2 + 4.2, 8, 2); solid((x - .06, L2, z - .06), (x + .06, L2 + 4.2, z + .06))
    for a, b in FAIRYLINES:
        for k in range(10):
            p, q = fairy(a, b, k / 10), fairy(a, b, (k + 1) / 10)
            dark.quad([(p[0], p[1], p[2]), (q[0], q[1], q[2]), (q[0], q[1] + .025, q[2]), (p[0], p[1] + .025, p[2])], n=(0, 1, 0))
    parts = [wall_, dark, wood, sofa]
    lay = lambda room, *l: glowing(parts, l, room)
    return parts + [conc] + lay(((-2.5, 0, D), (2.5, hh + .3, 28.5)), (.6, [(0, 2, 17, 6, .4), (0, 2, 25, 6, .4)])) \
        + lay(((fx0, 0, 28.5), (W, L1, ZF)), (.78, [(-8, 3.6, 34, 9, .55), (8, 3.6, 31, 9, .5), (16, 3, 38, 8, .4)]), (.05, [(0, 3.5, 36, 9, .5), (14, 3.6, 32, 8, .4)])) \
        + lay(((lx, L1, z0), (W, L2, ZF)), (.62, [(15, L1 + 3.8, 18, 9, .5), (15, L1 + 3.8, 36, 9, .5)]), (.9, [(14, L1 + 3.8, 27.5, 8, .55)])) \
        + lay(((x0, L1, b0), (x1, ch, b1)), (.55, [(bx - 7, by + 4, bz - 5, 9, .5), (bx + 7, by + 4, bz + 5, 9, .5)]), (.95, [(bx + 7, by + 4, bz - 6, 9, .5), (bx - 7, by + 4, bz + 6, 9, .5), (bx, by + 3, bz - 6, 7, .4)])) \
        + glowing([conc, wall_], [(.75, [(s * x, .5, on(FACADE, x) + 1.2, 8, .9) for s in (-1, 1) for x in (7, 12.5, 18)])], ((-X, 0, z1 - .1), (X, top, FRONT + .1)))


FAIRY = [(-12, 20), (12, 20), (-12, 38.5), (12, 38.5)]
FAIRYLINES = [(0, 1), (0, 2), (1, 3), (2, 3), (0, 3), (1, 2)]


def fairy(a, b, t):
    """a point on a string of lights between two posts"""
    (x0, z0), (x1, z1) = FAIRY[a], FAIRY[b]
    return x0 + (x1 - x0) * t, L2 + 4.15 - 4 * .9 * t * (1 - t), z0 + (z1 - z0) * t


def rig():
    """Trusses, lamp bodies, mirror ball: lit, nobody can reach them."""
    truss = Part('nc_truss.tga', name='truss', diffuse=(.8, .8, .8))
    dark = Part('nc_dark.tga', name='lamps', diffuse=(.8, .8, .8))
    for rx, rz in RINGS:
        sweep(truss, arc(BALL[0], BALL[2], (rx, rz), 0, 360, 48), -.17, .17, 8.0, 8.34, .5, .34)
        for x, z in arc(BALL[0], BALL[2], (rx, rz), 22.5, 337.5, 7): pole(dark, x, z, .02, 8.3, 9.8, 6, 2)
    for x, y, z, _, _ in HEADS:
        dark.box((x - .16, y, z - .16), (x + .16, y + .3, z + .16), .4, (1, 1))
    for x, y, z in FLAMES + SPARKS:
        dark.box((x - .16, y - .05, z - .16), (x + .16, y, z + .16), .4, (1, 1))
    pole(dark, BALL[0], BALL[2], .015, BALL[1] + .5, 10.05, 6, 1)
    # the frame round the blades: two towers, a truss across, a winch over every blade
    w = BLADES * BLADEW / 2 + .45
    bend = [(x / 10, BLADEZ + BEND * (x / 10) ** 2) for x in range(int(-w * 10) - 2, int(w * 10) + 3, 6)]
    for s in (-1, 1):
        z = BLADEZ + BEND * w * w
        truss.box((s * w - .2, 1.2, z - .2), (s * w + .2, 8.6, z + .2), 1, (.4, .4), 'xXzZ')
        solid((s * w - .2, 1.2, z - .2), (s * w + .2, 8.6, z + .2))
        dark.box((s * w - .45, 1.21, z - .45), (s * w + .45, 1.32, z + .45), 1, (1, 1))
    sweep(truss, bend, -.2, .2, 8.35, 8.75, .5, .4)
    for i in range(BLADES):
        x = (i - (BLADES - 1) / 2) * BLADEW; z = BLADEZ + BEND * x * x
        dark.box((x - .22, 8.1, z - .26), (x + .22, 8.5, z + .26), .5, (1, 1))
    for x, y, z in BLINDERS:
        dark.box((x - .45, y - .24, z - .2), (x + .45, y + .24, z), .5, (1, 1))
    bx, by, bz = BAR0
    sweep(truss, arc(bx, bz + .5, 6.2, 0, 360, 40), -.13, .13, by + 4.15, by + 4.4, .5, .26)
    for x, z in arc(bx, bz + .5, 6.2, 30, 330, 5): pole(dark, x, z, .02, by + 4.4, by + 4.9, 6, 2)
    for x, y, z, _, _ in BARHEADS:
        dark.box((bx + x - .13, by + y, bz + z - .13), (bx + x + .13, by + y + .26, bz + z + .13), .4, (1, 1))
    return [truss, dark]


def ball():
    """Mirror ball round its own middle: small mirrors, each tilted a little differently, so that they flash one by one."""
    p = Part('nc_ball.tga', 'ncbl', True, 'ball')
    n, m, r = 32, 20, .62
    P = lambda i, j: (r * math.sin(math.pi * j / m) * math.cos(TAU * i / n), r * math.cos(math.pi * j / m), -r * math.sin(math.pi * j / m) * math.sin(TAU * i / n))
    for j in range(m):
        for i in range(n):
            q = [P(i, j + 1), P(i + 1, j + 1), P(i + 1, j), P(i, j)]
            c = [sum(a[k] for a in q) / 4 / r + rnd.uniform(-.16, .16) for k in range(3)]
            l = math.sqrt(sum(a * a for a in c))
            p.quad(q, FULL, [(rnd.random(), .5)] * 4, n=tuple(a / l for a in c))
    return [p]


def screens():
    """The animated pictures."""
    def panel(part, x0, x1, y0, y1, z, uv2=(0, 1), s=1):
        """facing south (s = 1) or north (-1)"""
        a, b = (x0, x1) if s > 0 else (x1, x0)
        part.quad([(a, y0, z), (b, y0, z), (b, y1, z), (a, y1, z)], FULL, [uv2] * 4)
    led = Part(WALLPIC, 'ncsx', True, 'ledwall')
    picture(led, LEDWALL[3:24], 1.7, 8.7, (.5, .36))
    side = Part('nc_NOMIP_move.dds', 'ncsc', True, 'side')          # flanking the wall, and the booths' fronts
    for p in (LEDWALL[:4], LEDWALL[23:]): picture(side, p, 1.7, 8.7, (.5, .5))
    picture(side, arc(0, -11.7, 2.55, 236, 124, 14), 1.28, 2.2, (.25, .55), .03)
    floor = Part('nc_NOMIP_floor.dds', 'ncsc', True, 'floor')
    disc(floor, *FLOOR[:2], FLOOR[2], .03, (0, .42))
    bx, by, bz = BAR0
    disc(floor, bx, bz + .9, 4.2, by + .03, (.4, .42), 40)
    load = Part('nc_NOMIP_loadny.dds' if NEWYEAR else 'nc_NOMIP_load.dds', 'ncsc', True, 'load')              # The Loading Bar's screen and booth
    panel(load, bx - 4.2, bx + 4.2, by + 1.75, by + 4.4, BARROOM[2] + .06, (0, .5))
    picture(side, arc(bx, BARROOM[2] + 1.4, 1.75, 236, 124, 12), by + .58, by + 1.5, (.1, .5), .03)
    panel(led, -4.9, 4.9, L2 + 1.3, L2 + 5.0, 14.62, (.5, .4))         # roof stage
    picture(side, arc(0, 15.7, 2.0, 236, 124, 12), L2 + .58, L2 + 1.5, (.6, .5), .03)
    panel(side, -8.4, -3.9, .6, 3.8, 28.55, (.3, .45))                  # foyer
    panel(side, 5.0, 9.5, .6, 3.8, 28.55, (.3, .45))
    eq = Part('nc_NOMIP_eq.dds', 'ncsc', True, 'eq')
    for k, (x, z) in enumerate(PILLARS):
        for q in range(4): picture(eq, arc(x, z, .5, 45 + 90 * (q + 1), 45 + 90 * q, 6), 1.0, 7.2, (k / 8.0, .5), .012)
    for k, (a, b) in enumerate(zip(FINS, FINS[1:])):                      # street front
        if k == 9: continue                                         # the door
        x = (a[0] + b[0]) / 2
        picture(eq, [(x - .62, on(FACADE, x - .62)), (x + .62, on(FACADE, x + .62))], .25, 4.3 if abs(x) < 9.5 else 10.9, (k * .37 % 1, .5), .05)
    panel(eq, bx - 5.6, bx - 4.6, by + .1, by + 4.2, BARROOM[2] + .06, (.2, .5))
    panel(eq, bx + 4.6, bx + 5.6, by + .1, by + 4.2, BARROOM[2] + .06, (.6, .5))
    picture(eq, HALLBAR, .1, 1.0, (.4, .4), .02)
    cone = Part('nc_NOMIP_speaker.dds', 'ncsc', True, 'speakers')
    for x, y, z, w, h, d, n, tilt in SPEAKERS['hall'] + SPEAKERS['front']:
        c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
        for k in range(n):
            a, b = x - w / 2 + w * k / n + .02, x - w / 2 + w * (k + 1) / n - .02
            lo, hi = (y + .02 * c, z + .012 + .02 * s), (y + (h - .02) * c, z + .012 + (h - .02) * s)
            cone.quad([(a, *lo), (b, *lo), (b, *hi), (a, *hi)], FULL, [(0, .5)] * 4)
    for k in range(len(STAGE) - 1): picture(cone, STAGE[k:k + 2], .1, 1.02, (0, .5), .03)       # along the front of the stage
    for p in (side, floor, eq, cone): speed(p, 1)
    speed(load, .25)
    return [led, side, floor, eq, load, cone]


def speed(part, v):
    """of its pictures; 1 = the sheet takes 8 beats"""
    part.n = [(v, math.sqrt(1 - v * v), 0)] * len(part.v)            # one long


def moving():
    """The LED blades on winches in front of the stage: one picture over all of them, on both sides. The shader
    turns them and winches them up and down (uv2 = the blade's middle, its place in the wave); local z 0 = their axis."""
    led = Part(WALLPIC, 'ncmv', True, 'blades', bound=[(-9, 2, -1.2), (9, 10.2, 2.6)])
    body = Part('nc_black.tga', 'ncmv', True, 'frames', bound=[(-9, 2, -1.2), (9, 10.2, 2.6)])
    y0, y1, h, d = 4.1, 7.4, BLADEW / 2 - .03, .07
    for i in range(BLADES):
        x = (i - (BLADES - 1) / 2) * BLADEW
        t2 = [(x * .1, .808 + i * .028)] * 4             # flat around beat 6 of the picture sheet
        u0, u1 = E + (1 - 2 * E) * i / BLADES, E + (1 - 2 * E) * (i + 1) / BLADES
        for k in range(2):                  # in halves: parts of 32 triangles or less are moved by the CPU
            a, b = y0 + .05 + (y1 - y0 - .1) * k / 2, y0 + .05 + (y1 - y0 - .1) * (k + 1) / 2
            va, vb = .8 - .6 * k / 2, .8 - .6 * (k + 1) / 2
            led.quad([(x - h + .05, a, d + .004), (x + h - .05, a, d + .004), (x + h - .05, b, d + .004), (x - h + .05, b, d + .004)], ((u0, va), (u1, va), (u1, vb), (u0, vb)), t2)
            # the back shows the same piece, so that the picture is whole again once all of them have turned round
            led.quad([(x + h - .05, a, -d - .004), (x - h + .05, a, -d - .004), (x - h + .05, b, -d - .004), (x + h - .05, b, -d - .004)], ((u0, va), (u1, va), (u1, vb), (u0, vb)), t2)
        for lo, hi, f in (((x - h, y0, -d), (x + h, y1, d), 'xXyYzZ'), ((x - .03, y1, -.03), (x + .03, 10.0, .03), 'xXzZ')):
            o = len(body.v)
            body.box(lo, hi, 99, (1, 1), f)
            body.t[o:] = [(.5, .5)] * (len(body.v) - o)
            body.t2[o:] = [t2[0]] * (len(body.v) - o)
    return [led, body]


BARHEADS = [(6.2 * math.sin(TAU * (i + .5) / 16), 3.9, .5 - 6.2 * math.cos(TAU * (i + .5) / 16), i % 8, i // 8) for i in range(16)]
ROOFHEADS = [(-4.8 + 1.92 * i, 5.3, -13.2, i, 0) for i in range(6)]


FEED = os.environ.get('NCFEED', '1') == '1'         # the script sends the lamps their level and their hits (shaders.py)


def unit(x, y):
    """two numbers in a normal, one long"""
    return (x, y, math.sqrt(1 - x * x - y * y))


def moving_heads(pre, heads, room, length=1.0, group=''):
    """beams, their spots on the floor and the glow of the lamps"""
    beam = Part('nc_beam.tga', 'ncbm', True, pre + 'beam' + group, bound=room)
    spot = Part('nc_spot.tga', 'ncsp', True, pre + 'spot' + group, bound=room)
    glow = Part('nc_glow.tga', 'ncgl', True, pre + 'glow' + group, bound=room)
    seen, ring = {}, {}
    for h in heads: ring[h[4]] = ring.get(h[4], 0) + 1
    for x, y, z, i, r in heads:
        ph, hu = (i if r != 1 else 7 - i) / 8.0 * .5 + r * .33, r * .33 + (i % 2) * .5
        o = len(beam.v)
        beam.v += [(x, y, z)] * 4
        beam.n += [(0, 1, 0)] * 4
        beam.t += [(-1, 0), (1, 0), (1, length), (-1, length)]
        beam.t2 += [(ph, hu)] * 4
        beam.f += [(o, o + 1, o + 2), (o, o + 2, o + 3)]
        spot.sprite((x, y, z), (ph, hu))
        glow.sprite((x, y - .05, z), (hu, .055))
        if FEED:                            # two groups, a colour each: the kick's and the snare's. The first ones burn from the calm parts on
            g = i % 2; k = seen[g] = seen.get(g, -1) + 1
            place = .04 + g * .1 + .66 * (k * 5 % 12) / 12
            if group: g = group[1] in 'lrj'                        # a group: one colour, y below 0: all its lamps together
            ph = i / ((16, 8)[r] if group else ring[r])                                        # its place in the ring
            beam.t2[-4:] = spot.t2[-4:] = [(ph, g * .5)] * 4; glow.t2[-4:] = [(g * .5, .055)] * 4
            beam.n[-4:] = spot.n[-4:] = glow.n[-4:] = [unit(ph, 0)] * 4
    return beam, spot, glow


def lasers(pre, sources, room, length=1.0, group=''):
    laser = Part('nc_laser.tga', 'nclz', True, pre + 'laser' + group, bound=room)
    for x, y, z, ph, hu in sources:
        for s in range(12):
            a, b = -1 + s / 6.0, -1 + (s + 1) / 6.0
            o = len(laser.v)
            laser.v += [(x, y, z)] * 4
            laser.n += [(0, 1, 0)] * 4
            laser.t += [(a, 0), (b, 0), (b, length), (a, length)]
            laser.t2 += [(ph, hu)] * 4
            laser.f += [(o, o + 1, o + 2), (o, o + 2, o + 3)]
    return laser


BARBOX = [(-10, 0, -9), (10, 4.6, 9)]
ROOFBOX = [(-20.5, 0, -14), (20.5, 7, 12.5)]


def lights():
    def side(h):                                             # the group of a head (score.py)
        x, i, r = h[0], h[3], h[4]
        return 'ij'[i % 2] if r else 'f' if min(i, 16 - i) < 3 else 'k' if min(i, 16 - i) > 5 else 'lr'[x > 0]
    out = [p for g in 'flrkij' for p in moving_heads('', [h for h in HEADS if side(h) == g], HALL, group='_' + g)] if FEED else list(moving_heads('', HEADS, HALL))
    fans = [(x, 6.0 if k in (0, 3) else 3.4, on(LEDWALL, x) + .3, k * .25, 0 if k in (0, 3) else .7) for k, x in enumerate((-8.6, -3.0, 3.0, 8.6))]
    out += [lasers('', fans[::3], HALL, group='_u'), lasers('', fans[1:3], HALL, group='_v')] if FEED else [lasers('', fans, HALL)]
    if FEED:                                                 # every blinder on its own; of the truss the two that mirror each other
        for name, spots in [('lr'[s] + str(k), [BLINDERS[6 + 3 * s + k]]) for s in (0, 1) for k in range(3)] + [('t%d' % k, [BLINDERS[k], BLINDERS[5 - k]]) for k in range(3)]:
            lamp = Part('nc_glow.tga', 'ncgl', True, 'blinder_' + name, bound=HALL)
            for x, y, z in spots:
                for s in (-.21, .21):
                    for size in (.03, .27): lamp.sprite((x + s, y, z + .03), (0, size)); lamp.n[-4:] = [(0, 0, -1)] * 4
            out.append(lamp)
    blind = Part('nc_glow.tga', 'ncgl', True, 'blinder', bound=HALL)
    for k, (x, y, z) in enumerate(BLINDERS):                 # every other one half a beat later
        for s in (-.21, .21):
            for size in (.03, .27): blind.sprite((x + s, y, z + .03), (0, size)); blind.n[-4:] = [(0, 0, -1) if FEED else (1, 0, k % 2 * .5)] * 4
    if not FEED: out.append(blind)
    rush = Part('nc_glow.tga', 'ncgl', True, 'rush', bound=HALL)     # the same lamps in turn, a quarter of a beat apart
    for k, (x, y, z) in enumerate(BLINDERS):
        for s in (-.21, .21):
            for size in (.03, .27): rush.sprite((x + s, y, z + .03), ((0, .5, .25, .75)[k % 4] if FEED else 0, size)); rush.n[-4:] = [(0, -1, 0) if FEED else (1, 0, (0, .5, .25, .75)[k % 4])] * 4
    if not FEED: out.append(rush)
    dots = Part('nc_dot.tga', 'ncmb', True, 'dots', bound=HALL)
    n = 260
    for k in range(n):
        y = 1 - 2 * (k + .5) / n
        if y > .75:
            continue
        dots.sprite(BALL, (k * .381966 % 1.0, y))
    out.append(dots)
    for p in out: p.anchor(HALL)
    small = list(moving_heads('b_', BARHEADS, BARBOX, .4)) + [lasers('b_', [(-3.6, 3.9, -8.8, .1, .5), (3.6, 3.9, -8.8, .6, .0)], BARBOX, .76)]
    for p in small: p.anchor(BARBOX)
    roof = list(moving_heads('r_', ROOFHEADS, ROOFBOX, .5))
    for a, b in FAIRYLINES:
        for k in range(1, 12):
            x, y, z = fairy(a, b, k / 12)
            roof[2].sprite((x, y - L2 - .04, z - ROOF0[2]), (.13 * k % 1, .016))
            if FEED: roof[2].n[-4:] = [unit(-.7, 0)] * 4
    for k, x in enumerate((-19.4, -11.8, 11.8, 19.4)):       # searchlights in front of the roof, up into the sky
        p = roof[0]; o = len(p.v)
        p.v += [(x, 1.3, on(FACADE, x) - ROOF0[2])] * 4; p.n += [unit(-.7, 0)] * 4
        p.t += [(-1, 0), (1, 0), (1, -4), (-1, -4)]; p.t2 += [(k * .29, k % 2 * .5)] * 4
        p.f += [(o, o + 1, o + 2), (o, o + 2, o + 3)]
    roof[0].anchor([(-35, 45, 40), (35, 0, -10)])
    for p in small + roof:                      # more than 32 triangles, or the CPU moves them (see moving)
        while len(p.f) <= 34: p.anchor(ROOFBOX if p in roof else BARBOX)
    return out + small + roof


def neon():
    t = tubes_hall
    strip = tube(t)
    p = HALLP
    ribbon(t, p, 8.6, .16, .45, 3.45)
    n = next(k for k, q in enumerate(p) if q[0] > 0 and q[1] == -D)                     # not behind the stage, not over the doors
    ribbon(t, [(12, -D)] + p[n:n + 18] + ([(8, D)] if p[n + 17][0] > 8 else []), 3.6, .16, .1, 1.2)
    ribbon(t, [(-8, D)] + p[n + 18:n + 27] + p[1:9] + [(-12, -D)], 3.6, .16, .4, 1.5)
    ribbon(t, STAGE, 1.12, .1, .0, .9)
    ribbon(t, arc(*FLOOR[:2], FLOOR[2] + .1, 360, 0, 48), .04, -.06, 0, 2, 1.0, 0)
    for y in (1.86, 2.76, 3.7):
        strip([(19.5, y, -4), (19.5, y, 8)], .55, .95, (0, .12, 0), .9)
    bar = Part('nc_bar.tga', 'ncne', True, 'barsign')
    bar.quad([(19.94, 4.2, .6), (19.94, 4.2, 3.4), (19.94, 5.6, 3.4), (19.94, 5.6, .6)], uv2=[(.5, .9)] * 4)
    bottles = Part('nc_bottles.tga', 'ncne', True, 'bottles')
    for y in (1.0, 1.95, 2.85):
        for k in range(6):
            z = -4 + 2 * k
            bottles.quad([(19.5, y, z), (19.5, y, z + 2), (19.5, y + .5, z + 2), (19.5, y + .5, z)], ((-2, 1), (-1, 1), (-1, 0), (-2, 0)), uv2=[(0, .5)] * 4)
    if not NEWYEAR: return [t, bar, bottles]
    ny = Part('nc_sgny.tga', 'ncne', True, 'newyear')
    for s in (-1, 1):                                   # on both side walls
        for k in range(18):
            z0, z1 = [-1.2 + s * (-5.8 + 11.6 * q / 18) for q in (k, k + 1)]
            u0, u1 = k / 18, (k + 1) / 18
            x = s * 19.93
            ny.quad([(x, 6.3, z0), (x, 6.3, z1), (x, 7.75, z1), (x, 7.75, z0)], ((u0, 1), (u1, 1), (u1, 0), (u0, 0)), [(.05 + .3 * u0, 1), (.05 + .3 * u1, 1), (.05 + .3 * u1, 1), (.05 + .3 * u0, 1)])
    return [t, bar, bottles, ny]


def signs():
    out = [tubes_front]
    bx, by, bz = BAR0
    def sign(tex, a, b, y0, y1, hue, br=1.0, bend=None):
        """from a to b (x, z) as seen by the reader, left to right"""
        p = Part(tex, 'ncne', True, tex[3:-4])
        n = 6                                   # in columns: more than 32 triangles, and the colour runs along
        for k in range(18):
            s, t = k / 18, (k + 1) / 18
            P = lambda q, y: (a[0] + (b[0] - a[0]) * q, y, bend(a[0] + (b[0] - a[0]) * q) if bend else a[1] + (b[1] - a[1]) * q)
            p.quad([P(s, y0), P(t, y0), P(t, y1), P(s, y1)], ((s, 1), (t, 1), (t, 0), (s, 0)), [(hue + .25 * s, br), (hue + .25 * t, br), (hue + .25 * t, br), (hue + .25 * s, br)])
        out.append(p)
    sign('nc_sign.tga', (-8.9, 0), (8.9, 0), 5.12, 9.57, .9, 1.0, lambda x: on(FACADE, x, .5) + .05)
    if NEWYEAR: sign('nc_sgny.tga', (-6, 0), (6, 0), 10.1, 11.4, .1, 1.0, lambda x: on(FACADE, x, .5) + .05)
    sign('nc_sgmain.tga', (-2.3, 28.56), (2.3, 28.56), 3.6, 4.25, .55)
    sign('nc_sgup.tga', (19.9, 33.6), (19.9, 39.6), 3.2, 4.3, .8)
    sign('nc_sgtick.tga', (-11.95, 36.5), (-11.95, 32.0), 2.4, 3.6, .1)
    sign('nc_sgload.tga', (12.05, 31.0), (12.05, 24.0), by + 2.9, by + 4.2, .5)
    sign('nc_sgload.tga', (BARROOM[0] + .05, bz + 3.8), (BARROOM[0] + .05, bz - 3.8), by + 3.15, by + 4.2, .5)
    sign('nc_sgbalc.tga', (12.2, 14.56), (16.8, 14.56), by + 2.85, by + 3.8, .85)
    sign('nc_sgroof.tga', (16.65, 27.25), (19.75, 27.25), by + 3.6, by + 4.45, .1)          # over the foot of the stairs
    bottles = Part('nc_bottles.tga', 'ncne', True, 'bottles2')
    for y in (by + 1.0, by + 1.95):
        for k in range(8):
            q = bz - 3.8 + .95 * k
            bottles.quad([(BARROOM[0] + .5, y, q + 1), (BARROOM[0] + .5, y, q), (BARROOM[0] + .5, y + .5, q), (BARROOM[0] + .5, y + .5, q + 1)], ((-2, 1), (-1.5, 1), (-1.5, 0), (-2, 0)), uv2=[(0, .5)] * 4)
    return out + [bottles]


def night():
    """Black outside the openings. Shown while the player is deep inside, where the game's sky is switched off."""
    p = Part('nc_dark.tga', name='night', diffuse=(0, 0, 0))
    plane(p, 'z', FRONT + 14, -30, 30, -1, 18, -1, step=6)
    x0, x1, z0, z1, y0, y1 = 14.0, 21.5, 14.6, 30.0, L2 + 1.2, L2 + 4.0
    plane(p, 'y', y1, x0, x1, z0, z1, -1, step=4)
    plane(p, 'x', x0, z0, z1, L2 + .02, y1, 1, step=4)
    plane(p, 'x', x1, z0, z1, y0 - .2, y1, -1, step=4)
    plane(p, 'z', z0, x0, x1, L2 + .02, y1, 1, step=4)
    plane(p, 'z', z1, x0, x1, L2 + .02, y1, -1, step=4)
    return [p]


def signs_roof():
    p = Part('nc_sgroof.tga', 'ncne', True, 'roofbar')
    for k in range(18):
        z0, z1 = 33.5 - 9 * k / 18, 33.5 - 9 * (k + 1) / 18
        x0, x1 = [on([(b, a) for a, b in shift(ROOFBAR, .55)], z) for z in (z0, z1)]
        p.quad([(x0, L2 + 3.1, z0), (x1, L2 + 3.1, z1), (x1, L2 + 4.6, z1), (x0, L2 + 4.6, z0)], ((k / 18, 1), ((k + 1) / 18, 1), ((k + 1) / 18, 0), (k / 18, 0)), [(.9, 1)] * 4)
    return [tubes_roof, p]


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
                     rnd.uniform(-7, 8) if low else rnd.uniform(-12, 12)), (rnd.random(), rnd.random()))
    out = [haze, fountain('nc_smoke.tga', 'ncco', 'co2', CO2, 46), fountain('nc_flame.tga', 'ncfr', 'flame', FLAMES, 34),
           fountain('nc_spark.tga', 'ncsk', 'spark', SPARKS, 120)]
    for p in out: p.anchor(HALL)
    fog = Part('nc_smoke.tga', 'ncfg', True, 'b_haze', bound=BARBOX)
    for k in range(50):
        fog.sprite((rnd.uniform(-8, 8), rnd.uniform(.3, 3), rnd.uniform(-7, 7)), (rnd.random(), rnd.random()))
    fog.anchor(BARBOX)
    fire = Part('nc_flame.tga', 'ncfr', True, 'r_flame', bound=ROOFBOX)
    for c in ROOFFIRE:
        for k in range(34):
            fire.sprite(c, ((k + rnd.random()) / 34, rnd.random()))
    fire.anchor(ROOFBOX)
    out += [fog, fire]
    if NEWYEAR:
        # the normal of a sprite is its colour
        def burst(p, c, colour, uv2):
            p.sprite(c, uv2); p.n[-4:] = [colour] * 4
        gold, pink, blue, white, green = (1, .75, .25), (1, .3, .7), (.3, .6, 1), (1, .95, .85), (.4, 1, .5)
        p = Part('nc_dot.tga', 'ncfw', True, 'confetti', bound=HALL)            # over the dance floor, from the ceiling
        for k in range(420): burst(p, (rnd.uniform(-10, 10), 8.9, rnd.uniform(-6.5, 9)), (gold, gold, pink, blue, white)[k % 5], (rnd.random(), rnd.random())); p.t[-4:] = [(.1 * a, .1 * b) for a, b in p.t[-4:]]
        p.anchor(HALL); out.append(p)
        sky = [(-110, 0, -120), (110, 90, -16)]
        p = Part('nc_dot.tga', 'ncfw', True, 'fireworks', bound=sky)            # behind the club, as seen from the street
        for j, (x, y, z, colour) in enumerate(((-38, 44, -45, gold), (22, 52, -55, pink), (-10, 60, -60, blue), (46, 42, -48, green), (4, 46, -50, white))):
            for k in range(128): burst(p, (x, y, z), colour, (.08 + .19 * ((j * 2) % 5), (k * 2 + .5) / 255))
        p.anchor(sky); out.append(p)
    return out


ROOFFIRE = [(x, 1.15, 12.2) for x in (-17, -10.5, 10.5, 17)] + [(x, .55, -11) for x in (-5.4, 5.4)]


# ---- people: place, way they look (0 north, turning east), what they do
def guests():
    r = random.Random(11)
    out = []
    def group(n, x0, x1, y, z0, z1, way, turn=.6, gap=1.7, round_=None):
        spots = []
        for _ in range(4000):
            x, z = r.uniform(x0, x1), r.uniform(z0, z1)
            if min([99] + [(x - a) ** 2 + (z - b) ** 2 for a, b in spots]) > gap and (not round_ or math.hypot(x - round_[0], z - round_[1]) < round_[2]):
                spots.append((x, z))
            if len(spots) == n: break
        for x, z in spots: out.append((x, y, z, way + r.uniform(-turn, turn), ''))
    pi = math.pi
    bx, by, bz = BAR0
    group(20, -6, 6, 0, -4.4, 7.6, 0, .9, 1.7, (0, 1.6, 5.8))
    out.append((0, 1.2, -10.6, pi, 'DJ'))
    out.append((16.6, 0, 2, -pi / 2, 'BAR'))
    for x in (-10.5, -3.4, 2.6, 9.0): out.append((x, L1, on(BALCONY, x) + .6, r.uniform(-.3, .3), ''))        # balcony
    group(8, bx - 4, bx + 4, by, bz - 3, bz + 5, 0, .8, 1.7, (bx, bz + .9, 3.7))
    out.append((bx, by + .5, BARROOM[2] + 1.6, pi, 'DJ'))
    out.append((BARROOM[0] + 1.5, by, bz + 1, pi / 2, 'BAR'))
    group(6, -4.5, 4.5, L2, 20, 26, 0, .8)
    out.append((0, L2 + .5, 16.3, pi, 'DJ'))
    out.append((-17.6, L2, 29, pi / 2, 'BAR'))
    out.append((-9.2, 0, 34.3, pi / 2, 'STAFF'))
    for x in (-3.5, 3.5): out.append((x, -.1, FRONT + 1.2, pi, 'STAFF'))
    for k in range(4): out.append((3.5 + .1 * (k % 2), -.1, FRONT + 4.4 + 1.4 * k, 0, 'QUEUE'))
    return out


MESHES = {'nc_shell': shell, 'nc_front': front, 'nc_rig': rig, 'nc_screens': lambda: [p for p in screens() if p.name not in ('floor', 'speakers')], 'nc_floor': lambda: [p for p in screens() if p.name in ('floor', 'speakers')], 'nc_moving': moving, 'nc_ball': ball,
          'nc_neon': neon, 'nc_signs': signs, 'nc_roof': signs_roof, 'nc_night': night}


def box():
    """The unseen box people bump into; the script gives every copy its size, place and tilt."""
    q = Part('nc_dark.tga', 'ncnv', True, 'box')
    q.box((-.5, -.5, -.5), (.5, .5, .5), 99)
    return [q]


MESHES['nc_box'] = box
for _p in lights() + machines():
    MESHES['nc_' + _p.name] = lambda _p=_p: [_p]
# where the meshes with an origin of their own stand
PLACES = {'nc_moving': (0, 0, BLADEZ), 'nc_ball': BALL}
PLACES.update({k: BAR0 for k in MESHES if k.startswith('nc_b_')})
PLACES.update({k: ROOF0 for k in MESHES if k.startswith('nc_r_')})
if FEED:
    # what the script feeds is in meshes of its own
    for _n in ('nc_shell', 'nc_front'):
        def _split(make=MESHES[_n], cache={}):
            if not cache: cache[0] = make()
            return cache[0]
        MESHES[_n], MESHES[_n + '_l'] = (lambda f=_split: [p for p in f() if not p.shader]), (lambda f=_split: [p for p in f() if p.shader])


def padded(parts):
    """more than 32 triangles in every part"""
    for p in parts:
        while p.shader and len(p.f) <= 34: p.anchor([p.v[0]])
    return parts


# what an object is fed: 1 level and hits, 2 the blinders' hits, 3 its own times (the machines), 4 a constant (the fireworks), 6 the screens, 7 a group of lamps: its own level and hits
KIND = {**{'nc_blinder_' + k: 2 for k in ('l0', 'l1', 'l2', 'r0', 'r1', 'r2', 't0', 't1', 't2')}, **{'nc_%s_%s' % (p, g): 7 for p in ('beam', 'spot', 'glow') for g in 'flrkij'}, 'nc_laser_u': 7, 'nc_laser_v': 7, 'nc_flame': 3, 'nc_co2': 3, 'nc_spark': 3, 'nc_confetti': 3, 'nc_r_flame': 3, 'nc_fireworks': 4, 'nc_screens': 6, 'nc_moving': 6}
