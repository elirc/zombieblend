"""Pieces for the frozen musk ox: big matted plates of fur, the broken sheet of pond ice, horn, hooves, and the paints that go with them.  Blender axes, studs."""
import math
from kit import *

hx = lambda h: hexrgb(h)[None]
E = lambda *a: np.array(a, float) if len(a) > 1 else np.asarray(a[0], float)


def nrm(a): a = np.asarray(a, float); return a / max(np.linalg.norm(a), 1e-9)


def join(ms):
    out = None
    for m in ms: out = m if out is None else out + m
    return out


# ---------------------------------------------------------------- fur
class Plates:
    """Long, stiff plates of matted hair.  Each is a flat wedge with a ridge that hangs from p along d, stands off by `lift` at its end and is torn off at a slant."""
    def __init__(self, seed=0): self.q, self.g = [], np.random.default_rng(seed)

    def add(self, p, d, n, L, w, lift=.12, t=.30, tone=0.0, cut=None):
        d = nrm(d); n = nrm(n); n = nrm(n - d * (n @ d)); s = np.cross(d, n); self.q.append(dict(p=E(p), d=d, n=n, s=s, L=float(L), w=float(w), lift=float(lift), t=float(t), tone=float(tone), cut=self.g.uniform(-.7, .7) if cut is None else cut, r=self.g.uniform(-.35, .35), v=self.g.uniform(.86, 1.12, 4))); return self

    def row(self, f, pts, flow, L, w, tone=0.0, lift=.12, vary=.16, sink=.10, t=.30):
        """One plate at every point, snapped on to the surface of f and combed along flow (a direction or a function of the point)."""
        for p in pts:
            p = E(snap(f, p)); n = E(normal(f, p)); fl = nrm(flow(p) if callable(flow) else flow); fl = nrm(fl - n * (fl @ n)); k = self.g.uniform(1 - vary, 1 + vary); self.add(p - n * sink, fl + n * 0, n, L * k, w * self.g.uniform(.9, 1.1), lift, t, tone)
        return self

    def mesh(self):
        out = []
        for q in self.q:
            c = lambda u: q["p"] + q["d"] * q["L"] * u + q["n"] * q["lift"] * q["L"] * u * u; R = []; v_ = q["v"]
            for u, k, h in ((0, .80, .9), (.42, 1.0 * v_[0], 1.0), (.80, .66 * v_[1], .8)):
                up = q["n"] * q["w"] * q["t"] * h * 1.5; R.append([c(u) - q["s"] * q["w"] * k * v_[2] + q["d"] * q["cut"] * -.16 * q["w"] * (u > .5), c(u) + up + q["s"] * q["w"] * q["r"], c(u) + q["s"] * q["w"] * k * v_[3] + q["d"] * q["cut"] * .16 * q["w"] * (u > .5)])
            out.append(mesh.loft(R + [[c(1) + q["s"] * q["cut"] * q["w"] * .62]]))
        return join(out)

    def find(self, P):
        """-> place along the nearest plate 0..1, side -1..1 across it, its number, its tone"""
        A = np.array([q["p"] for q in self.q], F); D = np.array([q["d"] * q["L"] + q["n"] * q["lift"] * q["L"] for q in self.q], F); LL = (D * D).sum(1); S = np.array([q["s"] for q in self.q], F); W = np.array([q["w"] for q in self.q], F); n = len(P); T, X, I = np.empty(n, F), np.empty(n, F), np.empty(n, int)
        for a in range(0, n, 20000):
            e = P[a:a + 20000][:, None] - A[None]; u = np.clip((e * D[None]).sum(2) / LL, 0, 1); g = e - u[..., None] * D[None]; j = ((g * g).sum(2) / W[None] ** 2).argmin(1); r = np.arange(len(j)); T[a:a + 20000], X[a:a + 20000], I[a:a + 20000] = u[r, j], (g[r, j] * S[j]).sum(1) / W[j], j
        return T, X, I, np.array([q["tone"] for q in self.q], F)[I]

    def paint(self, dark="#1d1826", base="#43384a", pale="#a3937c", rime="#dcebf5", frost=.55, seed=0):
        """Hair that is dark and warm at the root, dull at the end, and white with rime along the torn tips and one edge."""
        L = np.array([q["L"] for q in self.q], F); W = np.array([q["w"] for q in self.q], F)

        def paint(P, N, c):
            t, x, i, tone = self.find(P); k = (i * .379) % 1; q = np.stack([x * W[i] * 7.5 + i * 3.7, t * L[i] * .85, i * 1.9], 1).astype(F); s = .6 * noise(q, 1.0, seed) + .4 * noise(q * np.array([2.3, 1.2, 1], F), 1.0, seed + 3)
            b = mix(np.repeat(hx(base), len(P), 0), hx(pale), np.clip(tone + .22 * (k - .5), 0, 1)); col = mix(mix(np.repeat(hx(dark), len(P), 0), b, .25 + .3 * tone), b, step(.02, .45, t + .5 * (s - .5))); col = col * (.80 + .42 * k)[:, None] * (.74 + .52 * s)[:, None]
            col = mix(col, hx(dark) * .8, step(.34, .22, s) * step(.15, .6, t) * .7); f = step(.98 - .46 * frost, 1.18 - .34 * frost, t + .46 * (s - .5) + .12 * k + .10 * np.clip(N[:, 2], -.5, 1)); col = mix(col, mix(hx("#8fb0cc"), hx(rime), step(.3, .75, s)[:, None] if 0 else step(.3, .75, s)), f * .95)
            col = mix(col, hx(rime), step(.62, .92, x + .5 * (s - .5)) * step(.1, .5, t) * .34); return mix(col, hx("#120f1c"), np.clip(.55 * (1 - c["ao"]), 0, .7))
        return paint


def hide_paint(saddle, dark="#1f1927", base="#4a3d4e", pale="#ab9a80", rime="#dcebf5", flow=(0, -.45, -1), frost=.5, seed=0):
    """Short, combed hair of the body under the plates.  saddle(P) -> 0..1: where it is pale."""
    def paint(P, N, c):
        s = .55 * stretched(P, flow, 6.5, .75, seed, 2) + .45 * stretched(P, flow, 14, 1.3, seed + 2, 1); a = np.clip(saddle(P) + .5 * (s - .5), 0, 1); b = mix(np.repeat(hx(base), len(P), 0), hx(pale), step(.25, .75, a)); col = mix(hx(dark) + b * .22, b, step(.26, .66, s)) * (.82 + .36 * fbm(P, 1.6, seed + 7, 2))[:, None]
        r = step(.98 - .5 * frost, 1.34 - .5 * frost, .50 * np.clip(N[:, 2], -.2, 1) + .85 * s + .10 * (fbm(P, .7, seed + 9, 2) - .4)); col = mix(col, mix(hx("#93b4cf"), hx(rime), step(.35, .7, s)), r * .95); col = mix(col, hx("#120f1c"), np.clip(.45 * (1 - c["ao"]) + .35 * c["cav"], 0, .75)); return mix(col, hx(rime), .22 * c["edge"])
    return paint


# ---------------------------------------------------------------- the sheet of pond ice
class Sheet:
    """Broken plate of ice.  Local axes: x across, u along (front +), z up from its hinge.  o: hinge, tilt: degrees its front is raised."""
    EDGE = [(-3.75, 9.7), (-3.2, 11.6), (-2.45, 10.1), (-1.75, 10.5), (-1.05, 12.0), (-.35, 10.6), (.35, 9.9), (.95, 11.0), (1.75, 11.75), (2.05, 9.7), (2.3, 8.1), (3.3, 7.7), (4.25, 6.7), (2.95, 5.6), (4.05, 4.4), (4.25, 1.9), (3.55, .2), (4.1, -1.4), (3.1, -2.9),
            (2.6, -4.6), (1.5, -3.5), (.35, -5.0), (-.7, -3.6), (-2.0, -4.8), (-2.9, -3.3), (-4.15, -2.1), (-3.6, -.3), (-4.25, 1.5), (-3.9, 3.4), (-4.2, 5.0), (-2.7, 6.3), (-4.1, 7.5)]
    UPPER = [(-3.0, 7.9), (-2.2, 8.9), (-1.3, 8.1), (-.4, 9.0), (.5, 8.2), (1.2, 9.3), (1.75, 7.9), (2.9, 7.0), (2.5, 5.7), (3.5, 4.3), (3.6, 2.2), (2.95, .6), (3.4, -1.0), (2.4, -2.2), (1.7, -3.7), (.6, -2.9), (-.4, -4.1), (-1.6, -3.3), (-2.4, -3.9), (-3.4, -2.2), (-2.9, -.2), (-3.55, 1.8), (-3.1, 3.6), (-3.5, 4.9), (-2.3, 6.4)]

    def __init__(self, o, tilt, seed=0, top=1.12, mid=.50, low=-.25):
        self.o, self.M, self.top, self.mid, self.low = E(o), np.asarray(rot(tilt, 0, 0), float), top, mid, low; self.seed = seed

    def put(self, x, u, z): return self.o + self.M @ E(x, u, z)
    def loc(self, P): return (P - self.o.astype(F)) @ self.M.astype(F)

    def _layer(self, B, lo, hi, g, inset=(.55, 1.15), sag=0.0):
        B = np.array(B, float); n = len(B); mid = np.stack([B[:, 0] * 0, np.clip(B[:, 1], -2.2, 7.8)], 1); inw = mid - B; inw /= np.linalg.norm(inw, axis=1, keepdims=True); j = lambda a, b: g.uniform(a, b, n)
        T = hi + j(-.07, .07); L = lo + j(-.10, .05) - sag * (np.abs(B[:, 1] - 3.2) > 6) * j(0, 1); H = T - L; k = j(0, 1) > .5
        lev = [(j(*inset), L), (np.where(k, j(.04, .16), j(.30, .62)), L + H * j(.14, .30)), (np.where(k, 0, j(.02, .30)), L + H * j(.50, .68)), (np.where(k, j(.22, .50), j(.02, .12)), T - H * j(.02, .10)), (j(.70, 1.0), T + .05)]
        return mesh.loft([[self.put(*(B[i] + inw[i] * a[i]), z[i]) for i in range(n)] for a, z in lev])

    def mesh(self):
        """Two winters of ice, one on top of the other; the lower one is wider and torn deeper."""
        g = np.random.default_rng(self.seed); return self._layer(self.EDGE, self.low, self.mid, g, sag=.16) + self._layer(self.UPPER, self.mid - .22, self.top, g, (.3, .6))

    def flake(self, x, u, r, seed, z, thick=.30, squash=1.0, n=7, tilt=(0, 0)):
        """A flat splinter frozen to the top or underside."""
        g = np.random.default_rng(seed); a = np.sort((np.arange(n) + g.uniform(-.3, .3, n)) / n * 2 * np.pi); q = r * g.uniform(.72, 1.15, n); pts = [(q[i] * np.cos(a[i]), q[i] * squash * np.sin(a[i])) for i in range(n)]; R = self.M @ np.asarray(rot(tilt[0], tilt[1], 0), float)
        ring = lambda k, h: [self.put(x, u, z) + R @ E(px * k, py * k, h) for px, py in pts]; return mesh.loft([ring(.80, -thick / 2), ring(1, -thick * .1), ring(.86, thick / 2)])


def sheet_paint(S, seed=0):
    """Pond ice: clear, dark blue-green water ice below with bubbles and a net of white cracks, layers in the broken edge, wind-packed snow with skate tracks on top."""
    def paint(P, N, c):
        q = S.loc(P); nl = N @ S.M.astype(F); x, u, z = q.T; up, dn = step(.45, .8, nl[:, 2]), step(.45, .8, -nl[:, 2]); side = np.clip(1 - up - dn, 0, 1); f2 = np.stack([x, u, x * 0 + 1.7], 1).astype(F); big = fbm(f2, .33, seed, 3)
        # below: deep ice, lighter where it is thin near the edges and round the hump
        wob = f2 + .35 * np.stack([noise(f2, .9, seed + 1), noise(f2, .9, seed + 2), 0 * x], 1).astype(F); d, g1, cid = cells(wob * np.array([1, .62, 1], F), .42, seed + 3); _, g2, _ = cells(wob, 1.15, seed + 4); lo = mix(np.repeat(hx("#2f6d9c"), len(P), 0), hx("#74b4d6"), step(.28, .62, .7 * big + .4 * cid)); lo = mix(lo, hx("#a9d8ec"), step(2.4, 4.3, np.abs(x)) * .45 + .35 * step(8.5, 11.5, u))
        lo = mix(lo, hx("#6d5fc4"), step(4.6, 1.2, np.hypot(x, u * .8)) * .55); lo = mix(lo, hx("#eef8fd"), step(.060, .016, g1) * .95); lo = mix(lo, hx("#bfe0ef"), step(.035, .010, g2) * step(.42, .62, fbm(f2, .8, seed + 6, 2)) * .75)
        b, _, bi = cells(f2, 2.6, seed + 8); lo = mix(lo, hx("#d9eff9"), step(.17, .11, b) * (bi > .60) * step(.44, .60, fbm(f2, .55, seed + 9, 2)) * .85)
        # edge: layers of old winters
        lay = noise(np.stack([x * .25, u * .25, z * 6.5], 1).astype(F), 1.0, seed + 11); ed = mix(np.repeat(hx("#3b7fae"), len(P), 0), hx("#a5d3e8"), step(.30, .62, .55 * lay + .45 * noise(N * 2.7 + 3, 1.0, seed + 12))); ed = mix(ed, hx("#f3fbff"), step(.63, .80, lay) * .65); ed = mix(ed, hx("#24588a"), step(.36, .24, lay) * .55); ed = mix(ed, hx("#f3fbff"), step(.45, .85, z + .25 * noise(f2, 2.2, seed + 13)) * .75)
        # top: snow, blown off in places
        bare = step(.56, .70, fbm(f2 * np.array([1, .55, 1], F), .75, seed + 15, 3)); to = mix(np.repeat(hx("#c4d8e6"), len(P), 0), hx("#eff6fa"), step(.3, .7, fbm(f2, 1.7, seed + 16, 3))); ice_ = mix(np.repeat(hx("#6fa9cb"), len(P), 0), hx("#a9d2e6"), big); to = mix(to, ice_, bare * .9); to = mix(to, hx("#f6fbff"), step(.050, .015, g1) * .7)
        for a, b_, k, r in ((.35, -.4, 7.0, 6.2), (-.25, 1.3, -11.0, 9.0), (.15, -2.1, 13.0, 10.5)):                               # long, lazy curves cut by skates: never crossing in a figure
            e = np.abs(np.hypot(x - k, u - 3.5) - abs(k) - b_) * 1.0; to = mix(to, hx("#5b8fb3"), step(.075, .03, e) * .55)
        col = lo * dn[:, None] + to * up[:, None] + ed * side[:, None]; col = mix(col, hx("#17304f"), np.clip(.40 * (1 - c["ao"]), 0, .6)); return mix(col, hx("#f8fdff"), .55 * c["edge"])
    return paint


def clear_ice(base="#8cc3de", deep="#2c6a9b", pale="#e9f6fc", seed=0, snow=.8):
    """Cut faces, each its own blue."""
    def paint(P, N, c):
        t = np.clip(.60 * noise(N * 3.1 + 5, 1.0, seed + 1) + .32 * fbm(P, .8, seed, 3) + .10, 0, 1); col = mix(np.repeat(hx(deep), len(P), 0), hx(base), step(.20, .58, t)); col = mix(col, hx(pale), step(.60, .84, t) * .6); _, g, _ = cells(P, .9, seed + 7); col = mix(col, hx(pale), step(.05, .015, g) * .8)
        col = mix(col, hx("#f3f9fd"), step(.45, .8, N[:, 2]) * step(.25, .5, fbm(P, 1.4, seed + 3, 3)) * snow); col = mix(col, hx("#173a5e"), np.clip(.45 * (1 - c["ao"]) + .3 * c["cav"], 0, .7)); return mix(col, hx("#ffffff"), .7 * c["edge"])
    return paint


def horn_paint(path, base="#a39580", dark="#2f2430", pale="#e2d8c4", seed=0):
    """Old horn: grooved and flaking at the boss, smooth and dark at the point."""
    A = np.array(path, F); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=1))]

    def paint(P, N, c):
        best = np.full(len(P), 9e9, F); s = np.zeros(len(P), F)
        for a, b, l0, l1 in zip(A, A[1:], L, L[1:]): d = b - a; t = np.clip((P - a) @ d / (d @ d), 0, 1); e = length(P - a - t[:, None] * d); m = e < best; best = np.where(m, e, best); s = np.where(m, l0 + t * (l1 - l0), s)
        k = s / L[-1]; r = noise(np.stack([s * 4.2, best * 2, s * 0], 1).astype(F), 1.0, seed); g = stretched(P, (.3, .6, .7), 7, .9, seed + 3, 2); col = mix(np.repeat(hx(base), len(P), 0), hx(pale), step(.45, .75, g)); col = mix(col, hx(dark), step(.52, .26, r) * (1 - .8 * k) * .62); col = mix(col, hx(dark), step(.40, .28, g) * .55); col = mix(col, hx(dark), step(.30, .0, s) * .5); col = mix(col, hx("#6b5a57"), step(.35, .62, k + .16 * (g - .5))); col = mix(col, hx(dark), step(.58, .92, k + .12 * (g - .5)))
        col = mix(col, hx("#e4f0f7"), step(.62, .85, .7 * N[:, 2] + .6 * (fbm(P, 2.2, seed + 9, 3) - .3)) * .75); col = mix(col, hx("#120f1c"), np.clip(.5 * (1 - c["ao"]), 0, .7)); return mix(col, hx("#fffaf0"), .55 * c["edge"])
    return paint


def hoof(c, w=.62, long=1.0, h=.80, turn=0.0):
    """Broad cloven hoof standing on the floor at c (x, y): two toes that spread, each a facetted wedge, and two dew claws."""
    R = np.asarray(rot(0, 0, turn), float); out = []; o = E(c[0], c[1], 0)
    for s in (-1, 1):
        pts = lambda k, y0, y1, z, inn=.05: [o + R @ E(s * (inn + (w - inn) * k * a), y0 + (y1 - y0) * b, z) for a, b in ((0, 0), (.85, .02), (1.0, .42), (.62, .92), (.10, 1.0), (0, .75))]
        out.append(mesh.loft([pts(1.0, -.42 * long, .82 * long, 0), pts(1.0, -.42 * long, .82 * long, .16), pts(.80, -.36 * long, .42 * long, h * .72), pts(.55, -.28 * long, .16 * long, h * 1.05)])); a = o + R @ E(s * w * .55, -.38 * long, h * .72); out.append(mesh.spike(a, a + R @ E(s * .14, -.34, -.30), .15, 4))
    return join(out)


def cloth_paint(red="#7d2c3b", cream="#b8a78f", gold="#a8843a", rime="#e3eef6", seed=0):
    """Faded circus cloth: two colours in broad stripes, a gold border, stiff with frost."""
    def paint(P, N, c):
        y = P[:, 1] + .10 * (noise(P, 1.2, seed) - .5); s = np.sin(np.pi * (y + 5.05) / .78); f = fbm(P, 1.4, seed + 1, 3); col = mix(np.repeat(hx(red), len(P), 0), hx(cream), step(-.10, .10, s)) * (.70 + .5 * f)[:, None]; b = step(1.38, 1.46, np.abs(y + 5.05)); col = mix(col, hx(gold) * (.8 + .4 * f)[:, None], b); col = mix(col, hx("#2a1a22"), step(.09, .03, np.abs(np.abs(y + 5.05) - 1.40)) * .8)
        r = step(.74, .90, .30 * np.clip(N[:, 2], -.2, 1) + .95 * fbm(P, 1.7, seed + 4, 3) + .25 * step(5.4, 4.4, P[:, 2])); col = mix(col, hx(rime), r * .85); return mix(mix(col, hx("#17121f"), np.clip(.5 * (1 - c["ao"]), 0, .7)), hx(rime), .3 * c["edge"])
    return paint
