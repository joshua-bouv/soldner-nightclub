"""The club's textures, all drawn by code. python tex.py  ->  Content/Art/3dObj/Textures/Misc/nc_*"""
import math, os, struct
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'Content', 'Art', '3dObj', 'Textures', 'Misc')
os.makedirs(OUT, exist_ok=True)
N = 256
rng = np.random.default_rng(7)
Y, X = np.mgrid[0:N, 0:N]
U, V = (X + .5) / N * 2 - 1, (Y + .5) / N * 2 - 1
TAU = 2 * math.pi


def tga(name, rgb, alpha=None):
    """32-bit TGA when alpha is given (the game then draws it in the see-through pass)."""
    a = np.clip(np.asarray(rgb, float), 0, 255).astype(np.uint8)
    h, w = a.shape[:2]
    bgr = a[..., ::-1]
    if alpha is not None:
        bgr = np.dstack([bgr, np.clip(alpha, 0, 255).astype(np.uint8)])
    head = struct.pack('<BBBHHBHHHHBB', 0, 0, 2, 0, 0, 0, 0, 0, w, h, 32 if alpha is not None else 24,
                       0x28 if alpha is not None else 0x20)
    open(os.path.join(OUT, name + '.tga'), 'wb').write(head + bgr.tobytes())


def dds(name, rgb):
    im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).convert('RGB')
    im.save(os.path.join(OUT, name + '.dds'), pixel_format='DXT1')


def hsv(h, s=1.0, v=1.0):
    h = np.asarray(h) % 1.0
    k = np.stack([(h * 6 + o) % 6 for o in (0, 4, 2)], -1)
    c = np.clip(np.abs(k - 3) - 1, 0, 1)
    s, v = np.asarray(s)[..., None], np.asarray(v)[..., None]
    return v * (1 - s + s * c)


def sheet(name, frame):
    big = np.zeros((2048, 2048, 3))
    for i in range(64):
        big[i // 8 * N:i // 8 * N + N, i % 8 * N:i % 8 * N + N] = frame(i, i / 64.0, i / 8.0) * 255
    dds(name, big)


def sheet32(name, frame):
    big = np.zeros((4096, 4096, 3), np.uint8)
    for i in range(256):
        big[i // 16 * N:i // 16 * N + N, i % 16 * N:i % 16 * N + N] = frame(i / 8.0) * 255
    dds(name, big)


def font(px):
    for f in ('impact.ttf', 'arialbd.ttf'):
        try:
            return ImageFont.truetype('C:/Windows/Fonts/' + f, px)
        except OSError:
            pass


def words(text, w=N, h=N, px=90, sx=1.0):
    im = Image.new('L', (int(w / sx), h))
    d = ImageDraw.Draw(im)
    f = font(px)
    b = d.textbbox((0, 0), text, font=f)
    d.text(((im.width - b[2] - b[0]) / 2, (h - b[3] - b[1]) / 2), text, font=f, fill=255)
    return np.asarray(im.resize((w, h), Image.LANCZOS)) / 255.0


# ---- the big LED wall (shown 16:7, so x is squeezed here) -----------------------------------
AX = 16 / 7.0
T1, SW = words('S\u00d6LDNER', px=110, sx=.62), words('SECRET WARS', px=84, sx=.5)
R = np.hypot(U * AX, V)
A = np.arctan2(V, U * AX) / TAU
led = ((X % 4 < 3) & (Y % 4 < 3)) * .22 + .78            # faint LED grid


def wall_a(beat, extra=None):
    """32 beats: the names, (HAPPY NEW YEAR,) a tunnel, spokes and rings"""
    b, b4 = beat % 1, beat % 4
    hit = (1 - b) ** 2
    if beat < (8 if extra is None else 12):              # name slam, one bar each
        T, col = ((T1, (1, .95, .9)), (SW, (1, .30, .14)), (extra, (1, .76, .28)))[int(beat / 4)]
        s = 1 + .5 * (1 - min(1, b4 * 3)) ** 2
        yy = np.clip(((V / s + 1) / 2 * N).astype(int), 0, N - 1)
        xx = np.clip(((U / s + 1) / 2 * N).astype(int), 0, N - 1)
        T = T[yy, xx][..., None]
        c = T * np.array(col) * (.75 + .25 * hit) + max(0, 1 - b4 * 4) * .5
        c = c + (np.abs(np.sin(TAU * (V * 6 - beat / 2))) ** 8)[..., None] * np.array([1, .1, .3]) * .5 * (1 - T)
        if b4 >= 1 and b < .5: c = (1 - T) * np.array([.95, .95, 1])           # black on white on the beat, with the blinders
    elif beat < 20:                                      # tunnel
        z = .55 / (R + .08)
        g = np.sin(TAU * (z * 1.5 - beat / 2)) * np.sin(TAU * (A * 8 + .5 * np.sin(TAU * beat / 16)))
        c = hsv(.55 + .12 * z + beat / 16, 1, np.clip(g * 3, 0, 1) * np.clip(R * 1.3, 0, 1) * (.55 + .45 * hit))
    else:                                                # spokes and rings
        g = np.sin(TAU * (A * 12 + beat / 4)) > .2
        ring = np.exp(-((R - beat % 2 * 1.4) / .16) ** 2)
        c = hsv(.86 + .2 * R - beat / 16, 1, g * (.25 + .5 * hit) * np.clip(1.6 - R * .5, 0, 1)) + ring[..., None] * np.array([1, .8, .4])
    return np.clip(c, 0, 1) * led[..., None]


NY = np.maximum(np.roll(words('HAPPY', px=100, sx=.5), -56, 0), np.roll(words('NEW YEAR', px=100, sx=.5), 56, 0))


# ---- the moving screens (portrait 2.2 x 3.6) ------------------------------------------------
def tri(a, r):
    p = np.stack([np.cos(a), np.sin(a)], -1) * r
    return p


def wall_b(i, t, beat):
    im = Image.new('RGB', (N * 2, N * 2))
    d = ImageDraw.Draw(im)
    b = beat / 2 % 1
    n = 3 + int(beat / 2)
    for k in range(9):
        r = ((k + b * 2) / 9 * 1.5) % 1.5 * N
        a0 = TAU * t * (1 if k % 2 else -1) + k * .2
        pts = [(N + r * math.cos(a0 + TAU * j / n) * 1.3, N + r * math.sin(a0 + TAU * j / n) * .9) for j in range(n)]
        col = tuple(int(255 * c) for c in hsv(np.array(t + k * .06), 1.0, 1.0))
        d.polygon(pts, outline=col, width=9)
    c = np.asarray(im.resize((N, N), Image.LANCZOS)) / 255.0
    bar = np.exp(-((V + 1.2 - 2.4 * (beat % 1)) / .12) ** 2)
    return np.clip(c + bar[..., None] * np.array([.5, .9, 1]) * .8, 0, 1) * led[..., None]


# ---- the round dance floor: 7 rings of tiles --------------------------------------------------
rr = np.hypot(U, V) * 7
ring = np.minimum(rr.astype(int), 7)
count = np.array([4, 12, 12, 24, 24, 48, 48, 48])[ring]         # tiles in each ring
turn = np.arctan2(U, -V) / TAU % 1
gs = turn * count
sec = gs.astype(int)
wide = np.maximum(rr, .3) * TAU / count                         # of a tile, in rings
edge = np.minimum(np.minimum(rr % 1, 1 - rr % 1), np.minimum(gs % 1, 1 - gs % 1) * wide)
tile = np.clip((edge - .04) * 16, 0, 1) * (.72 + .28 * np.clip(edge * 2.4, 0, 1)) * (rr < 7)
rnd = rng.random((8, 8, 48))


def floor_c(i, t, beat):
    b = beat % 1
    k = int(beat)
    if k in (0, 1, 2):                                    # rings running out
        h, v = .6 + ring * .05 - t * 2, np.clip(np.sin(TAU * (ring / 5 - beat)) * 1.6, 0, 1)
    elif k == 3:                                          # chequers
        h, v = np.full(rr.shape, .93), ((ring + sec + int(b * 4)) % 2) * (1 - .4 * b)
    elif k in (4, 5):                                     # a rainbow in spiral arms
        a = (turn * 24).astype(int)
        h, v = a / 24.0 + t * 2, .3 + .7 * ((a + ring - int(beat * 8)) % 4 == 0)
    elif k == 6:                                          # six searchlights going round
        h, v = np.full(rr.shape, .5), (((turn * 24).astype(int) + int(b * 8)) % 4 == 0) * 1.0
    else:                                                 # random blinking
        q = rnd[int(b * 8)][ring, sec]
        h, v = q * 3, (q > .45) * 1.0
    return hsv(h, 1, .05 + .95 * v) * tile[..., None]


# ---- The Loading Bar's screen: never gets past 99 % -------------------------------------------
def load_e(i, t, beat, what='LOADING', tips=('TIP: DRINK WATER', 'ALMOST THERE')):
    im = Image.new('RGB', (N * 4, N * 2), (4, 9, 7))
    d = ImageDraw.Draw(im)
    b = beat % 1
    p = min(99, int(130 * t))
    for k in range(18):                                   # map lines
        d.line([(k * 64 - (i * 4) % 64, 0), (k * 64 - (i * 4) % 64, 512)], fill=(8, 34, 26), width=2)
        d.line([(0, k * 64), (1024, k * 64)], fill=(8, 34, 26), width=2)
    d.text((512, 120), what + '.' * (int(beat * 2) % 4), font=font(150), fill=(210, 255, 225), anchor='mm')
    d.rectangle([90, 235, 934, 325], outline=(120, 255, 190), width=7)
    c = (255, 90, 40) if p == 99 and int(beat * 4) % 2 else (60, 255, 150)
    for k in range(int(p * 26 / 100) + 1):
        d.rectangle([106 + k * 31.4, 250, 130 + k * 31.4, 310], fill=c)
    d.text((512, 375), '%d %%' % p, font=font(80), fill=c, anchor='mm')
    d.text((512, 460), tips[beat >= 4], font=font(62), fill=(150, 190, 170), anchor='mm')
    a = np.asarray(im.resize((N, N), Image.LANCZOS)) / 255.0
    return np.clip(a, 0, 1) * led[..., None]


# ---- equaliser pillars -----------------------------------------------------------------------
eq = rng.random((9, 8))
eq[8] = eq[0]


def eq_d(i, t, beat):
    b = beat % 1
    k = int(beat)
    col = (X * 8 // N)
    lvl = (eq[k] * (1 - b) + eq[k + 1] * b) * .55 + .45 * (1 - b) ** 1.5 * (.6 + .4 * eq[k])
    row = (N - 1 - Y) * 20 // N
    on = row < (lvl[col] * 20)
    m = ((X * 8 / N) % 1 > .14) & (((N - 1 - Y) * 20 / N) % 1 > .25)
    return hsv(.38 - row / 20 * .40, 1, (on * .95 + .05) * m)


def speaker(i, t, beat):
    """one cone with a ring of light; it jumps on the beat"""
    hit = (1 - beat % 1) ** 2
    r = np.hypot(U, V); q = r / (1 + .09 * hit)
    c = np.full(r.shape, .10) + .10 * (np.maximum(np.abs(U), np.abs(V)) > .95)
    c = np.where(r < .80, .05, c)
    c = np.where(q < .72, .20 + .16 * np.cos((q - .64) / .08 * math.pi / 2), c)          # surround
    c = np.where(q < .56, .10 + .22 * q + .06 * np.clip(-V, -1, 1) + .05 * hit, c)       # cone
    c = np.where(q < .20, .16 + .34 * np.clip(1 - np.hypot(U + .06, V + .08) / .2, 0, 1), c)
    led_ring = np.exp(-((r - .87) / .035) ** 2)[..., None] * hsv(np.full(r.shape, .52 + .5 * (int(beat) // 4)), .9, 1.0) * (.25 + .75 * hit)
    return np.clip(c[..., None] * np.array([.95, .97, 1.05]) + led_ring, 0, 1)


def glow(p):
    r = np.clip(1 - np.hypot(U, V), 0, 1)
    return r ** p


def grey(a, tint=(1, 1, 1)):
    return a[..., None] * np.array(tint) * 255


def noise(n=N, octaves=5, seed=1):
    g = np.random.default_rng(seed)
    out = np.zeros((n, n))
    for o in range(octaves):
        k = 4 * 2 ** o
        a = g.random((k, k))
        a = np.pad(a, ((0, 1), (0, 1)), mode='wrap')
        im = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize((n + n // k, n + n // k), Image.BICUBIC))[:n, :n] / 255.0
        out += im / 2 ** o
    return (out - out.min()) / (out.max() - out.min())


def main():
    sheet32('nc_NOMIP_wall', wall_a)
    sheet32('nc_NOMIP_wallny', lambda beat: wall_a(beat, NY))
    sheet('nc_NOMIP_loadny', lambda *a: load_e(*a, tips=('INSTALLING NEW YEAR', 'HAPPY NEW YEAR')))
    sheet('nc_NOMIP_move', wall_b)
    sheet('nc_NOMIP_speaker', speaker)
    sheet('nc_NOMIP_floor', floor_c)
    sheet('nc_NOMIP_load', load_e)
    sheet('nc_NOMIP_eq', eq_d)

    # light shapes; alpha is only there to put them in the see-through pass
    across, along = np.abs(U), (Y + .5) / N
    n = noise(seed=3)
    beam = np.clip(1 - across, 0, 1) ** 1.8 * (1 - along) ** 1.3 * (.75 + .5 * n) * .62
    core = np.exp(-(across / .10) ** 2) * (1 - along) ** 3 * .8
    b = np.clip(beam + core, 0, 1)
    tga('nc_beam', grey(b), b * 255)
    r = np.hypot(U, V)
    th = np.arctan2(V, U)
    gobo = np.clip((.92 - r) * 9, 0, 1) * (.35 + .65 * (np.sin(th * 6 + r * 7) > 0)) * (.6 + .4 * (r > .3))
    gobo = np.asarray(Image.fromarray((gobo * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4))) / 255.0 * .75
    tga('nc_spot', grey(gobo), gobo * 255)
    lx = np.arange(1024) + .5                       # 12 thin rays side by side
    row = sum(np.exp(-((lx - (k + .5) / 12 * 1024) / 1.5) ** 2) + .12 * np.exp(-((lx - (k + .5) / 12 * 1024) / 7) ** 2) for k in range(12))
    las = np.clip(row[None, :] * (1 - .55 * (np.arange(64)[:, None] / 63)), 0, 1)
    tga('nc_laser', grey(las), las * 255)
    d = np.clip(glow(1.0) * 2.2, 0, 1) * .8
    tga('nc_dot', grey(d), d * 255)
    g = glow(2.4) + glow(12) * .9
    tga('nc_glow', grey(np.clip(g, 0, 1)), np.clip(g, 0, 1) * 255)
    s = np.clip(noise(seed=11, octaves=6) * 1.7 - .45, 0, 1) * np.clip(glow(1.1) * 1.5, 0, 1)
    tga('nc_smoke', grey(s), s * 255)
    f = np.clip(glow(1.3) * 1.5 * (.45 + .9 * noise(seed=5)), 0, 1)
    tga('nc_flame', grey(f), f * 255)
    sp = np.clip(1 - np.abs(U), 0, 1) ** 2 * np.clip(1 - np.abs(V), 0, 1) ** .6
    tga('nc_spark', grey(sp), sp * 255)

    # neon: tube with a halo
    y = np.abs(V)
    tube = np.clip(np.exp(-(y / .10) ** 2) + .45 * np.exp(-(y / .42) ** 2) - .02, 0, 1)
    tga('nc_neon', grey(tube), tube * 255)

    def sign(name, text, w, h, px, tint=(1, 1, 1)):
        im = Image.new('L', (w, h))
        dr = ImageDraw.Draw(im)
        fo = font(px)
        bb = dr.textbbox((0, 0), text, font=fo)
        at = ((w - bb[2] - bb[0]) / 2, (h - bb[3] - bb[1]) / 2)
        small = h < 100
        dr.text(at, text, font=fo, fill=255 if small else 0, stroke_width=0 if small else 5, stroke_fill=255)
        inner = Image.new('L', (w, h))
        ImageDraw.Draw(inner).text(at, text, font=fo, fill=60)
        a = np.asarray(im) / 255.0
        halo = np.asarray(im.filter(ImageFilter.GaussianBlur(7 if small else 14))) / 255.0 * (.45 if small else .9)
        a = np.clip(np.maximum(a, np.asarray(inner) / 255.0) + halo, 0, 1)
        tga(name, a[..., None] * np.array(tint) * 255, a * 255)
    # the big one: letters apart, a tube along their edges, dark inside, so that it can be read from the road
    def outline(name, text, w, h, px, gap, thick):
        k, fo = 2, font(px * 2)
        put = [Image.new('L', (w * k, h * k)) for _ in range(2)]
        wide = [fo.getlength(c) + gap * k for c in text]
        x, bb = (w * k - sum(wide) + gap * k) / 2, fo.getbbox(text)
        y = (h * k - bb[3] - bb[1]) / 2
        for c, l in zip(text, wide):
            ImageDraw.Draw(put[0]).text((x, y), c, font=fo, fill=0, stroke_width=thick * k, stroke_fill=255)
            ImageDraw.Draw(put[1]).text((x, y), c, font=fo, fill=255)
            x += l
        line, body = [np.asarray(p.resize((w, h), Image.LANCZOS)) / 255.0 for p in put]
        soft = lambda r: np.asarray(put[0].resize((w, h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(r))) / 255.0
        a = np.clip(np.maximum(line, body * .16) + .45 * soft(5) + .22 * soft(16), 0, 1)
        tga(name, a[..., None] * np.ones(3) * 255, a * 255)
    outline('nc_sign', 'CLUB S\u00d6LDNER', 1024, 256, 148, 9, 4)
    outline('nc_sgny', 'HAPPY NEW YEAR', 1024, 128, 86, 10, 3)
    sign('nc_bar', 'BAR', 256, 128, 100)
    sign('nc_sgmain', '\u2191  MAIN STAGE  \u2191', 512, 64, 40)
    sign('nc_sgup', '\u2191  LOADING BAR + ROOF', 512, 64, 40)
    sign('nc_sgtick', 'TICKETS', 256, 64, 46)
    sign('nc_sgload', 'THE LOADING BAR', 512, 64, 50)
    sign('nc_sgbalc', '\u2191  BALCONY', 256, 64, 44)
    sign('nc_sgroof', 'ROOFTOP', 256, 64, 50)
    tga('nc_black', np.full((16, 16, 3), 34.0))

    # surfaces (lit by the real lights, so no light in them)
    n1, n2 = noise(seed=21, octaves=6), noise(seed=22, octaves=6)
    panel = (np.minimum(X % 128, 127 - X % 128) > 2) & (np.minimum(Y % 128, 127 - Y % 128) > 2)
    tga('nc_panel', grey((.34 + .10 * n1) * (.45 + .55 * panel)))
    form = (np.minimum(X % 128, 127 - X % 128) > 1) & (np.minimum(Y % 256, 255 - Y % 256) > 1)
    hole = np.hypot((X % 128) - 64, (Y % 128) - 64) > 5
    tga('nc_concrete', grey((.40 + .22 * n1) * (.7 + .3 * form) * (.6 + .4 * hole), (1, .98, .94)))
    tga('nc_dark', grey(.16 + .07 * n2))
    seam = np.minimum(X % 64, 63 - X % 64) > 0
    tga('nc_boards', grey((.28 + .12 * n1) * (.6 + .4 * seam), (.8, .72, .68)))
    tuft = .5 + .5 * np.minimum(np.abs(np.sin(X / 64 * math.pi)), np.abs(np.sin(Y / 64 * math.pi)))
    tga('nc_sofa', grey(tuft * (.8 + .2 * n2), (.62, .05, .10)))
    trussim = Image.new('RGB', (N, N), (26, 27, 30))
    dr = ImageDraw.Draw(trussim)
    for k in range(-1, 5):
        dr.line([(k * 64, 0), (k * 64 + 64, N)], fill=(120, 124, 130), width=9)
        dr.line([(k * 64 + 64, 0), (k * 64, N)], fill=(105, 109, 116), width=9)
    dr.rectangle([0, 0, N, 26], fill=(150, 154, 160))
    dr.rectangle([0, N - 27, N, N], fill=(150, 154, 160))
    tga('nc_truss', np.asarray(trussim))
    tga('nc_ball', grey(np.clip((1 - np.maximum(np.abs(U), np.abs(V))) * 14, .12, .8), (.95, .97, 1)))
    bot = Image.new('RGB', (512, 128), (9, 6, 12))
    dr = ImageDraw.Draw(bot)
    r2 = np.random.default_rng(4)
    for k in range(26):
        x = 8 + k * 19
        h = r2.integers(58, 98)
        col = tuple(int(255 * c) for c in hsv(np.array(r2.random()), .85, .55 + .45 * r2.random()))
        dr.rounded_rectangle([x, 122 - h * .68, x + 14, 122], 3, fill=col)
        dr.rectangle([x + 5, 122 - h, x + 9, 122 - h * .66], fill=col)
        dr.rectangle([x + 2, 122 - h * .42, x + 12, 122 - h * .2], fill=(235, 230, 215))
    tga('nc_bottles', np.asarray(bot).astype(float), np.full((128, 512), 255))
    print('textures done')


if __name__ == '__main__':
    main()
