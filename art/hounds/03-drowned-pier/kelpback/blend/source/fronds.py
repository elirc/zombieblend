"""Kelp fronds: broad, ruffled blades in two or three stiff pieces, hinged across their width so that no gap opens when they bend."""
from kit import *

hx = lambda h: hexrgb(h)[None]


class Frond:
    """name: joint and part (then nameMid, nameTip).  on: the body part it grows from.  base: middle of its float, where it hinges.  H: how high the tip stands over the base.  W: greatest width.
    out: sideways lean of the tip in studs (+ = right).  sweep: how far the tip streams back.  fwd: how far the lower half bows forward.  face: degrees the blade is turned out of the fore-and-aft plane; twist: further turn by the tip.
    cuts: where along its length it is hinged.  pts: its middle line, when it does not grow like the others.  wide: width along it."""
    def __init__(self, name, on, base, H, W, out=0.0, sweep=1.5, fwd=.25, face=30, twist=25, cuts=(.36, .68), seed=0, pts=None, wide=(.12, .24, .55, .86, 1.0, 1.0, .97, .92, .84, .70)):
        self.name, self.on, self.base, self.H, self.W, self.cuts, self.seed, self.wide = name, on, np.asarray(base, float), H, W, cuts, seed, wide; b = self.base; self.bent = pts is not None
        pts = pts or [(0, 0, 0), (.10 * out, fwd * .75, .22 * H), (.34 * out, fwd, .46 * H), (.66 * out, fwd * .35 - .30 * sweep, .72 * H), (.92 * out, -.72 * sweep, .92 * H), (out, -sweep, H)]
        self.path = b + spline(pts, 8); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(self.path, axis=0), axis=1))]; self.L = float(L[-1]); self.u = L / L[-1]; self.face, self.twist = face, twist
        self.names = [name, name + "Mid", name + "Tip"][:len(cuts) + 1]

    def at(self, s): return np.array([np.interp(s, self.u, self.path[:, i]) for i in range(3)])

    def along(self, s): d = self.at(min(s + .02, 1)) - self.at(max(s - .02, 0)); return d / np.linalg.norm(d)

    def across(self, s):
        a = np.radians(self.face + self.twist * s); w = np.array([np.sin(a), np.cos(a), 0]); d = self.along(s); w = w - d * (w @ d); return w / np.linalg.norm(w)

    def width(self, s):
        return self.W * float(np.interp(s, [0, .05, .11, .20, .32, .46, .62, .76, .88, 1.0], self.wide))

    def joints(self): return [self.at(s) for s in (0, *self.cuts)]

    def rig(self, rig):
        up = self.on
        for n, p, r in zip(self.names, self.joints(), (.24, .14, .13)): rig.add(n, {"Chest": "Root", "Hips": "Spine"}.get(up, up), p, limits=dict(x=(-165, 165), y=(-165, 165), z=(-165, 165)) if n == self.name else dict(x=(-120, 120), y=(-120, 120), z=(-120, 120)), r=r); up = n
        return self

    def blades(self):
        """One mesh for every piece: [(part, mesh)].  The last piece is split into two straps."""
        rnd = np.random.default_rng(self.seed); C = [0, *self.cuts, 1.0]; out = []; k_ = 0
        for i, n in enumerate(self.names):
            a, b = C[i], C[i + 1]; last = i == len(self.names) - 1; ov = .016; S = np.linspace(a, b, 6 if len(C) == 4 or i == 0 else 5); S = np.array([0, .055, .115, .19, .27, b]) if i == 0 and .31 < b < .5 else S
            if i: S = np.r_[S[0] - ov, S[1:]]
            if not last: S = np.r_[S[:-1], S[-1] + ov]
            m = None; cols = [(-1.0, -.30, .30, 1.0)] if not last else [(-1.0, -.50, -.06), (.06, .50, 1.0)]
            for z, col in enumerate(cols):
                rows = []; T = []; end = rnd.uniform(.84, 1.04) if last else 1; go = 0
                for j, s in enumerate(S):
                    s = a + (s - a) * end if last and j else s; c, w, d = self.at(min(s, 1)), self.across(min(s, 1)), self.along(min(s, 1)); c = c + d * max(s - 1, 0) * self.L; o = np.cross(w, d); h = self.width(s) / 2; edge = (i and j == 0) or (not last and j == len(S) - 1); r = 0 if edge or s < .08 else 1; f = .095 * self.W * r * math.sin(s * self.L * 2.7 + self.seed); f2 = .095 * self.W * r * math.sin(s * self.L * 2.7 + self.seed + 2.2); cup = .05 * self.W * r
                    if last: u = j / (len(S) - 1); mid = (col[0] + col[-1]) / 2; thin = (1 - .62 * u ** 3) * (1 + .13 * math.sin(s * self.L * 3.4 + z * 2 + self.seed) * r); row = [c + w * h * ((x - mid) * thin + mid * (1 + .55 * u)) + o * (((f2 if z else f) if x == col[z * 2 if z else 0] else -cup) + (.30 if z else -.22) * self.W * u * u) for x in col]
                    else: j1, j2 = (1 + .10 * r * math.sin(s * self.L * 3.1 + self.seed * 1.7 + q) for q in (0, 1.9)); row = [c + w * h * x * (j1 if x == -1 else j2 if x == 1 else 1) + o * (f if x == -1 else f2 if x == 1 else -cup) for x in col]
                    rows.append(row); T.append(.05 if i and j == 0 else .085 if not (last and j == len(S) - 1) else .045)
                m = mesh.sheet(rows, T) + m
            lo, hi = max(a - .02, 0), b if not last else a + (b - a) * .30; q = np.linspace(lo, hi, 3); r0, r1 = [(.145, .10), (.10, .092), (.092, .04)][i]; fat = 1.5 if self.bent else 1; r1 = r1 * fat if i == 0 else r1; r0 = r0 * fat if i else r0; J0, J1 = self.at(a), self.at(b); start = J0 - self.along(a) * (.13 if i == 0 else .08); q = [a, (lo + hi) / 2, hi]; stop = self.at(q[2]) + (0 if last else 1) * self.along(q[2]) * .08
            out.append((n, m + mesh.sweep([start, self.at(a + .015), self.at(q[1])] + ([] if last else [self.at(b - .015)]) + [stop], [r0, r0, (r0 + r1) / 2] + ([] if last else [r1]) + [r1], 4, ref=tuple(self.across(q[1])))))
        self.mesh = out; return out


def leaflet(a, b, w, face, bow=.2, seed=0, n=4):
    """Short young blade from a to b, not hinged.  face: its width direction."""
    a, b, f = np.asarray(a, float), np.asarray(b, float), np.asarray(face, float); d = b - a; f = f - d * (f @ d) / (d @ d); f /= np.linalg.norm(f); o = np.cross(f, d / np.linalg.norm(d)); rows = []
    for i in range(n): t = i / (n - 1); c = a + d * t + o * bow * math.sin(math.pi * t * .9); h = w / 2 * [.35, 1.0, .85, .12][i] if n == 4 else w / 2 * [.55, 1, .30][i]; r = .10 * w * (1 if (i + seed) % 2 else -1) * (0 < i < n - 1); rows.append([c - f * h + o * r, c - o * .05 * w, c + f * h - o * r])
    return mesh.sheet(rows, [.08] * (n - 1) + [.04])


def kelp_paint(fr, tint=0.0, dark="#10150a", base="#262c0f", mid="#4a4c17", light="#8f7428", rib="#1d140a", seed=0):
    """Wet kelp with the light behind it: dark along the midrib, amber towards the ruffled margin, which is painted in folds; a few holes and pale crusts."""
    s = np.linspace(0, 1, 26); A = np.array([fr.at(x) for x in s], F); Wd = np.array([fr.across(x) for x in s], F); H_ = np.array([fr.width(x) / 2 for x in s], F); D = np.array([fr.along(x) for x in s], F)

    def paint(P, N, c):
        d = ((P[:, None] - A[None]) ** 2).sum(2); i = d.argmin(1); q = P - A[i]; x = (q * Wd[i]).sum(1) / H_[i]; t = s[i] + (q * D[i]).sum(1) / fr.L; e = np.clip(np.abs(x), 0, 1.2); y = t * fr.L; sd = np.sign(x)
        run = noise(np.stack([x * 4 + fr.seed, y * .8, x * 0], 1).astype(F), 1.0, seed + 1); col = mix(fillcol(P, base), hx(mid), step(.22, .72, e + .40 * (run - .5))); col = mix(col, hx(light), step(.66, 1.0, e + .34 * (run - .5) + .10 * t) * .85)
        fold = np.sin(y * 8.5 + 2.2 * np.sin(y * 1.9 + fr.seed + sd) + 3.0 * e + sd); col = col * (1 + .34 * fold * step(.38, .80, e))[:, None]; quilt = np.sin(y * 13 - 5 * e + fr.seed) * step(.10, .3, e) * step(.75, .5, e); col = col * (1 + .15 * quilt)[:, None]
        col = mix(col, hx(dark), step(.34, .0, t) * .60); col = mix(col, col * F([1.30, .86, .60]), tint) if tint > 0 else mix(col, col * F([.72, 1.06, .85]), -tint); col = mix(col, hx(dark), step(.58, .70, fbm(P, 1.1, seed + fr.seed, 3)) * .60)
        d1, _, cid = cells(P, 1.9, seed + fr.seed + 5); r1 = .07 + .12 * ((cid * 7.3) % 1); col = mix(col, hx("#cfc7a4"), step(r1, r1 - .04, d1) * (cid > .66) * .85); col = mix(col, hx("#3a3626"), step(r1 * .45, r1 * .3, d1) * (cid > .66) * .8); col = mix(col, hx("#0b0d06"), step(.22, .17, d1) * (cid < .12) * .9)
        col = mix(col, hx(rib), step(.13, .07, e * H_[i]) * .9); g = step(.60, .78, fbm(P, (1.4, 1.4, 3.0), seed + 9, 2)) * step(.2, .5, e); return mix(mix(col, hx(dark), .5 * c["cav"]), hx("#c9c08a"), np.clip(.30 * c["edge"] + .22 * g, 0, .6))
    return paint
