"""Procedural strip atlases (numpy only). Each material is a full-width strip plus a thin worn-edge row.
Rows run top = lit side, bottom = shaded side. All colours sRGB 0-255."""
import math, struct, zlib
import numpy as np

def C(h): h = h.lstrip('#'); return np.array([int(h[i:i+2], 16) for i in (0, 2, 4)], float)
def lerp(a, b, t): return a + (b - a) * t
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def noise(rng, h, w, cy, cx):
    """value noise, cy x cx cells over the h x w image, 0..1"""
    cy, cx = max(int(cy), 1), max(int(cx), 1)
    g = rng.random((cy + 2, cx + 2))
    y = np.linspace(0, cy, h, endpoint=False); x = np.linspace(0, cx, w, endpoint=False)
    yi, xi = y.astype(int), x.astype(int); fy, fx = y - yi, x - xi
    fy = (fy * fy * (3 - 2 * fy))[:, None]; fx = (fx * fx * (3 - 2 * fx))[None]
    a = g[yi][:, xi]; b = g[yi][:, xi + 1]; c = g[yi + 1][:, xi]; d = g[yi + 1][:, xi + 1]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy
def fbm(rng, h, w, cy, cx, o=4):
    s = 0; amp = 0.5; tot = 0
    for i in range(o):
        s = s + amp * noise(rng, h, w, min(cy * 2**i, h), min(cx * 2**i, w)); tot += amp; amp *= 0.55
    s = s / tot; return np.clip((s - 0.5) * 1.7 + 0.5, 0, 1)

def scratches(rng, h, w, n, lmin=6, lmax=40, slope=0.25):
    m = np.zeros((h, w))
    for _ in range(n):
        x, y = rng.uniform(0, w), rng.uniform(0, h); L = rng.uniform(lmin, lmax); s = rng.uniform(-slope, slope); a = rng.uniform(0.3, 1)
        for k in range(int(L)):
            xi, yi = int(x + k), int(y + k * s)
            if 0 <= xi < w and 0 <= yi < h: m[yi, xi] = max(m[yi, xi], a * (1 - abs(2 * k / L - 1) ** 3))
    return m
def _shade(img, top, bot, band=0.0, at=0.24):
    h = img.shape[0]; t = np.linspace(0, 1, h)[:, None]
    k = top + (bot - top) * t ** 1.15 + band * np.exp(-((t - at) / 0.09) ** 2)
    return img * k[..., None]
def rgb(c, h, w): return np.broadcast_to(np.asarray(c, float), (h, w, 3)).copy()
def over(img, col, m): return img + (np.asarray(col, float) - img) * m[..., None]

# ---- strip painters: f(rng, h, w) -> h x w x 3
def steel(base='4a4f58', scr=26, rust=0.0, band=0.20, top=1.22, bot=0.60, worn='a4abb4', blotch=0.32):
    b, wn = C(base), C(worn)
    def f(r, h, w):
        n = fbm(r, h, w, 3, 22); s = noise(r, h, w, h, 14)
        img = rgb(b, h, w) * (1 + blotch * (n - 0.5) * 2 + 0.14 * (s - 0.5) * 2)[..., None]
        img = over(img, b * 0.42, 0.55 * smooth(0.55, 0.95, fbm(r, h, w, 3, 16)))
        img = over(img, wn, 0.75 * scratches(r, h, w, scr)); img = over(img, b * 0.35, 0.6 * scratches(r, h, w, scr // 2))
        img = over(img, wn, 0.50 * smooth(0.64, 0.86, fbm(r, h, w, 4, 30)))
        if rust > 0:
            m = smooth(1 - rust, 1 - rust * 0.45, fbm(r, h, w, 4, 26)); img = over(img, lerp(C('54301c'), C('86522c'), noise(r, h, w, h // 2, 90)[..., None]), 0.85 * m)
        return _shade(img, top, bot, band)
    return f
def wood(dark='3f2413', light='8a5a30', freq=3.2, wear=0.4, top=1.2, bot=0.6, gloss=0.12):
    d, l = C(dark), C(light)
    def f(r, h, w):
        y = np.linspace(0, 1, h)[:, None]; warp = fbm(r, h, w, 2, 5, 3)
        g = 0.5 + 0.5 * np.sin(2 * math.pi * (y * freq + warp * 2.6)); st = noise(r, h, w, h, 12); st2 = noise(r, h, w, h, 40)
        t = np.clip(0.52 * g + 0.30 * st + 0.28 * st2 - 0.08, 0, 1)
        img = d + (l - d) * t[..., None]
        img = img * (1 - 0.35 * smooth(0.80, 0.97, noise(r, h, w, h, 26)))[..., None]
        img = over(img, l * 1.25, wear * smooth(0.60, 0.95, fbm(r, h, w, 2, 9)) * 0.7)
        img = over(img, d * 0.45, 0.75 * scratches(r, h, w, 16, 4, 22, 0.3)); img = over(img, l * 1.35, 0.5 * scratches(r, h, w, 10, 4, 18, 0.4))
        return _shade(img, top, bot, gloss)
    return f
def paint(base='a3261f', under='6b6660', chips=0.30, grime=0.35, fade=0.16, top=1.16, bot=0.62, band=0.12, scr=18, primer=None):
    b, u = C(base), C(under)
    def f(r, h, w):
        img = rgb(b, h, w) * (1 + 2 * fade * (fbm(r, h, w, 2, 10) - 0.5))[..., None]
        img = over(img, b * 0.28 + 14, grime * smooth(0.45, 0.95, fbm(r, h, w, 3, 14)))
        y = np.linspace(0, 1, h)[:, None]; rim = np.abs(2 * y - 1) ** 6 * 0.16
        c = fbm(r, h, w, 5, 44, 3) + rim; e = 1 - chips * 0.62
        if primer is not None: img = over(img, C(primer), smooth(e - 0.07, e - 0.03, c))
        img = over(img, u * (0.8 + 0.4 * noise(r, h, w, h, 60))[..., None], smooth(e, e + 0.03, c))
        img = over(img, u * 1.25, 0.6 * scratches(r, h, w, scr, 4, 30, 0.5))
        return _shade(img, top, bot, band)
    return f
def stripes(a='b52a22', b='d9c9a0', period=32, slant=1.0, duty=0.5, **kw):
    pa = paint(a, **kw); pb = paint(b, **kw)
    def f(r, h, w):
        A, B = pa(r, h, w), pb(r, h, w); y, x = np.mgrid[0:h, 0:w]
        t = ((x + y * slant) / period) % 1.0; m = smooth(0, 1.5 / period, t) * (1 - smooth(duty, duty + 1.5 / period, t))
        return B + (A - B) * m[..., None]
    return f
def diamonds(a='6f7a2a', b='2c3018', c='cfc38a', period=40, **kw):
    pa = paint(a, **kw)
    def f(r, h, w):
        A = pa(r, h, w); y, x = np.mgrid[0:h, 0:w]; y = np.abs((y + 0.5) / h * 2 - 1)
        d = np.abs(((x / period) % 1.0) * 2 - 1) + y * 0.95 + 0.10 * (noise(r, h, w, 6, 60) - 0.5)
        img = over(A, C(c) * (A.mean(-1, keepdims=True) / 110), smooth(0.98, 0.93, d)); img = over(img, C(b), smooth(0.80, 0.74, d)); img = over(img, C(a) * 1.25, smooth(0.36, 0.30, d))
        return img
    return f
def brass(base='9c7633', bright='e0c078', tarn='43361c', amount=0.60, top=1.18, bot=0.52, band=0.36):
    b = C(base)
    def f(r, h, w):
        img = rgb(b, h, w) * (0.9 + 0.2 * noise(r, h, w, h, 18))[..., None]
        img = over(img, C(tarn), amount * smooth(0.45, 0.9, fbm(r, h, w, 3, 20))); img = over(img, C(bright), 0.55 * scratches(r, h, w, 22))
        return np.minimum(_shade(img, top, bot, band), 252)
    return f
def rubber(base='2b2c30', top=1.35, bot=0.7, speck=0.25):
    b = C(base)
    def f(r, h, w):
        img = rgb(b, h, w) * (1 + speck * (r.random((h, w)) - 0.5) + 0.25 * (fbm(r, h, w, 3, 18) - 0.5))[..., None]
        img = over(img, b * 2.0, 0.45 * smooth(0.62, 0.95, fbm(r, h, w, 3, 24)))
        return _shade(img, top, bot, 0.05)
    return f
def flat(c, var=0.1, top=1.0, bot=1.0):
    b = C(c)
    def f(r, h, w): return _shade(rgb(b, h, w) * (1 + var * (fbm(r, h, w, 2, 20) - 0.5) * 2)[..., None], top, bot)
    return f
def glow(a='ffe9a8', b='ff9a2e', bulbs=0):
    A, B = C(a), C(b)
    def f(r, h, w):
        y = np.abs(np.linspace(-1, 1, h))[:, None] * np.ones((1, w)); img = A + (B - A) * (y ** 1.6)[..., None]
        return img * (0.95 + 0.08 * noise(r, h, w, 2, 30))[..., None]
    return f

def edge(bright, base, wear=0.5):
    """worn-edge row: bright bare material broken up with the base colour"""
    a, b = C(bright), C(base)
    def f(r, h, w):
        n = 0.55 * noise(r, 1, w, 1, 40) + 0.45 * noise(r, 1, w, 1, 100); m = 0.12 + 0.88 * smooth(1 - wear - 0.10, 1 - wear + 0.28, n)
        return np.repeat((b * 1.10 + (a - b * 1.10) * m[..., None]), h, 0)
    return f

class Atlas:
    """strips: [(name, painter, body_px, edge_painter|None)], cells: [(name, painter, w, h)] packed underneath."""
    def __init__(self, name, strips, cells=(), size=256, seed=1, edge_px=5):
        sw, sh = size if isinstance(size, tuple) else (size, size); self.name = name; self.w = sw; self.h = sh; self.strips = {}; self.cells = {}; self.colors = {}
        r = np.random.default_rng(seed); img = np.zeros((sh, sw, 3)); y = 0
        for nm, p, bh, ep in strips:
            body = p(r, bh, sw); img[y:y+bh] = body; self.colors[nm] = body.reshape(-1, 3).mean(0); e0 = y + bh; e1 = e0
            if ep is not None: e1 = e0 + edge_px; img[e0:e1] = ep(r, edge_px, sw)
            self.strips[nm] = (y, e0, e0, e1); y = e1
        x = 0; rowh = 0
        for nm, p, cw, ch in cells:
            if x + cw > sw: x = 0; y += rowh; rowh = 0
            if y + ch > sh: raise ValueError(f"atlas {name} overflow at {nm}")
            img[y:y+ch, x:x+cw] = p(r, ch, cw); self.cells[nm] = (x, y, x + cw, y + ch); x += cw; rowh = max(rowh, ch)
        y += rowh
        if y > sh: raise ValueError(f"atlas {name} overflow: {y} rows")
        self.used = y; self.img = np.clip(img, 0, 255).astype(np.uint8)
    def px(self, x, y): return (x / self.w, 1 - y / self.h)
    def save(self, path):
        h, w = self.img.shape[:2]; raw = b"".join(b"\0" + self.img[i].tobytes() for i in range(h))
        def ck(t, d): return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
        with open(path, "wb") as f:
            f.write(b"\x89PNG\r\n\x1a\n" + ck(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + ck(b"IDAT", zlib.compress(raw, 9)) + ck(b"IEND", b""))
    def hexcolors(self): return {k: "#%02x%02x%02x" % tuple(int(round(min(max(c, 0), 255))) for c in v) for k, v in self.colors.items()}

# ---- decal cell painters
def _poly_mask(h, w, pts, ss=3):
    """anti-aliased polygon mask; pts in 0..1 (x right, y down)"""
    H, W = h * ss, w * ss; yy, xx = np.mgrid[0:H, 0:W]; xx = (xx + 0.5) / W; yy = (yy + 0.5) / H
    ins = np.zeros((H, W), bool); n = len(pts)
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
        if y0 == y1: continue
        c = ((y0 > yy) != (y1 > yy)) & (xx < (x1 - x0) * (yy - y0) / (y1 - y0) + x0); ins ^= c
    return ins.reshape(h, ss, w, ss).mean((1, 3))
def star_pts(cx, cy, R, r, n=5, asp=1.0):
    return [(cx + (R if i % 2 == 0 else r) * math.sin(math.pi * i / n) / asp, cy - (R if i % 2 == 0 else r) * math.cos(math.pi * i / n)) for i in range(2 * n)]
def circ_pts(cx, cy, R, asp=1.0, n=28): return [(cx + R * math.cos(2*math.pi*i/n) / asp, cy + R * math.sin(2*math.pi*i/n)) for i in range(n)]
