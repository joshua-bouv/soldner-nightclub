"""Mesh builder for the club: metres in (x east, y up, z south), game .x file out."""
import math, os
import xfile

IDENT = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]
HEADER = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'x_header.bin'), 'rb').read()   # "xof 0303bin 0032" and the templates


class Part:
    """One material. uv2 None = one texture coordinate set."""
    def __init__(self, texture, shader=None, two=False, name='m', diffuse=(0.9, 0.9, 0.9), bound=None):
        self.texture, self.shader, self.two, self.name = texture, shader, two, name
        self.diffuse, self.bound = diffuse, bound
        self.v, self.n, self.t, self.t2, self.f = [], [], [], [], []

    def quad(self, p, uv=((0, 1), (1, 1), (1, 0), (0, 0)), uv2=((0, 0),) * 4, n=None, flip=False):
        """p = 4 corners, counter-clockwise seen from the front (bottom left first)."""
        if n is None:
            a = [p[1][i] - p[0][i] for i in range(3)]
            b = [p[3][i] - p[0][i] for i in range(3)]
            n = (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
            l = math.sqrt(sum(c * c for c in n)) or 1.0
            n = tuple(c / l for c in n)
        o = len(self.v)
        self.v += [tuple(c) for c in p]
        self.n += [n] * 4
        self.t += list(uv)
        self.t2 += list(uv2)
        self.f += [(o, o + 1, o + 2), (o, o + 2, o + 3)]

    def grid(self, p0, du, dv, nu, nv, uvscale=(1.0, 1.0)):
        """A flat wall cut into nu x nv quads (real lights are per vertex). du x dv = front normal."""
        L = lambda d: math.sqrt(sum(c * c for c in d))
        lu, lv = L(du), L(dv)
        nrm = (du[1] * dv[2] - du[2] * dv[1], du[2] * dv[0] - du[0] * dv[2], du[0] * dv[1] - du[1] * dv[0])
        ln = L(nrm)
        nrm = tuple(c / ln for c in nrm)
        o = len(self.v)
        for j in range(nv + 1):
            for i in range(nu + 1):
                a, b = i / nu, j / nv
                self.v.append(tuple(p0[k] + du[k] * a + dv[k] * b for k in range(3)))
                self.n.append(nrm)
                self.t.append((a * lu / uvscale[0], -b * lv / uvscale[1]))
                self.t2.append((0, 0))
        w = nu + 1
        for j in range(nv):
            for i in range(nu):
                q = o + j * w + i
                self.f += [(q, q + 1, q + w + 1), (q, q + w + 1, q + w)]

    def box(self, lo, hi, step=1.0, uvscale=(2.0, 2.0), faces='xXyYzZ'):
        (x0, y0, z0), (x1, y1, z1) = lo, hi
        X, Y, Z = x1 - x0, y1 - y0, z1 - z0
        k = lambda d: max(1, int(round(d / step)))
        if 'Z' in faces: self.grid((x0, y0, z1), (X, 0, 0), (0, Y, 0), k(X), k(Y), uvscale)
        if 'z' in faces: self.grid((x1, y0, z0), (-X, 0, 0), (0, Y, 0), k(X), k(Y), uvscale)
        if 'X' in faces: self.grid((x1, y0, z1), (0, 0, -Z), (0, Y, 0), k(Z), k(Y), uvscale)
        if 'x' in faces: self.grid((x0, y0, z0), (0, 0, Z), (0, Y, 0), k(Z), k(Y), uvscale)
        if 'Y' in faces: self.grid((x0, y1, z1), (X, 0, 0), (0, 0, -Z), k(X), k(Z), uvscale)
        if 'y' in faces: self.grid((x0, y0, z0), (X, 0, 0), (0, 0, Z), k(X), k(Z), uvscale)

    def sprite(self, centre, uv2):
        """4 vertices at one place; the shader spreads them (uv = corner)."""
        o = len(self.v)
        self.v += [centre] * 4
        self.n += [(0, 1, 0)] * 4
        self.t += [(-1, 1), (1, 1), (1, -1), (-1, -1)]
        self.t2 += [uv2] * 4
        self.f += [(o, o + 1, o + 2), (o, o + 2, o + 3)]


    def anchor(self, corners):
        """Quads without size at two far corners: the engine works out the culling box from the vertices,
        not from the file, and the shaders move these vertices far away from where they start."""
        for c in corners:
            self.sprite(c, (0, 0))
            self.t[-4:] = [(0, 0)] * 4


CW = False      # set by the winding test


def write_x(path, parts):
    w = xfile.Writer()
    w.open('Frame', 'Scene_Root').open('FrameTransformMatrix').floats(IDENT).close()
    for i, m in enumerate(parts):
        assert len(m.v) < 65000, (path, i, len(m.v))
        w.open('Frame', 'part%d' % i).open('FrameTransformMatrix').floats(IDENT).close()
        w.open('Frame').open('FrameTransformMatrix').floats(IDENT).close()
        pts = [[c * 100.0 for c in p] for p in m.v]
        b = [[c * 100.0 for c in p] for p in m.bound] if m.bound else pts
        lo = [min(p[k] for p in b) for k in range(3)]
        hi = [max(p[k] for p in b) for k in range(3)]
        ce = [(a + c) / 2 for a, c in zip(lo, hi)]
        ex = [max((c - a) / 2, 0.5) for a, c in zip(lo, hi)]
        fl = [len(m.f)]
        for f in m.f:
            fl += [3, f[0], f[2], f[1]] if CW else [3, f[0], f[1], f[2]]
        w.open('Mesh').ints([len(pts)]).floats([c for p in pts for c in p]).ints(fl)
        w.open('WingsMeshProperties').ints([0]).close()
        w.open('WingsAABBox').floats(ce + ex).close()
        w.open('WingsOBBox').floats(ce + ex + [1, 0, 0, 0, 1, 0, 0, 0, 1]).close()
        w.open('WingsBSphere').floats(ce + [math.sqrt(sum(e * e for e in ex))]).close()
        w.open('MeshNormals').ints([len(m.n)]).floats([c for p in m.n for c in p]).ints(fl).close()
        co = []
        for uv in ([m.t, m.t2] if m.two else [m.t]):
            for u, v in uv:
                co += [u, v, 0.0]
        s = 2 if m.two else 1
        w.open('WingsMeshTextureCoords').ints([len(m.t), s] + [2] * s).floats(co).close()
        w.open('WingsMaterialList').ints([1]).open('WingsMaterialV3')
        w.string('%s_fcc:%s' % (m.name, m.shader) if m.shader else m.name)
        w.floats([0, 0, 0, 1, 10] + list(m.diffuse) + [0, 0, 0, 1, 0, 0])
        w.ints([1, 0, 0, 1]).string(m.texture).ints([0]).close()
        w.close().close()                  # material list, mesh
        w.close().close()                  # two frames
    w.close()
    data = HEADER + bytes(w.b)
    xfile.tokens(data)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'wb').write(data)
    return sum(len(m.f) for m in parts)
