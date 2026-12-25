"""The shape of Gatefold: six thick boards hinged end to end, the painted figures cut into their edges, and the torn jaw.
Every board has its own flat coordinates.  v: to the right as you look at its printed side, a: from its lower hinge up to its peak, c: out of the printed side; c = 0 is the printed face, c = -T the red back.
The hinge at a peak lies on the back faces, the hinge at the floor on the printed faces, so the boards really can fold flat against each other."""
from kit import *
from cutlib import Card, area, inside
from mesh import Mesh

T = .42                                                                                       # thickness of a board
A_ = lambda *q: np.array(q, float)


class Board:
    def __init__(self, lo, hi, front, x=(0, 0), c=(0, -T), sq=(1, 1)):
        """lo, hi: (y, z) of the lower and upper hinge; front: does the printed side look forward; x: sideways place of the two hinges; c: depth of the two hinge lines in the board.
        sq: everything further out than v = -2 / +2 is squeezed by these two factors, artwork and outline alike, to keep the boards slim."""
        self.sq = sq
        lo, hi = A_(*lo), A_(*hi); d = hi - lo; h = c[1] - c[0]; self.L = L = float(np.sqrt(d @ d - h * h)); self.sg = -1 if front else 1; al = math.atan2(d[1], d[0]) - self.sg * math.atan2(h, L); u = A_(math.cos(al), math.sin(al)); n = A_(u[1], -u[0]) * (1 if front else -1)
        self.lo, self.hi, self.x, self.c = lo, hi, x, c; self.u, self.n = A_(0, *u), A_(0, *n); self.o = A_(x[0], *(lo - n * c[0])); self.sh = (x[1] - x[0]) / L; self.front = front

    def at(self, v_, a, c=0.0): v_, a, c = np.broadcast_arrays(*(np.asarray(q, float) for q in (v_, a, c))); return self.o + a[..., None] * self.u + c[..., None] * self.n + (a * self.sh + v_ * self.sg)[..., None] * A_(1, 0, 0)
    def raw(self, P): q = np.asarray(P, F) - self.o.astype(F); a = q @ self.u.astype(F); return (q[:, 0] - a * F(self.sh)) * self.sg, a, q @ self.n.astype(F)
    def back(self, P): v_, a, c = self.raw(P); k0, k1 = self.sq; return np.where(v_ > 2, 2 + (v_ - 2) / k1, np.where(v_ < -2, -2 + (v_ + 2) / k0, v_)).astype(F), a, c
    def slim(self, q): k0, k1 = self.sq; return [(2 + (v_ - 2) * k1 if v_ > 2 else -2 + (v_ + 2) * k0 if v_ < -2 else v_, a) for v_, a in q]

    def card(self, outline, c0, c1, holes=(), tol=0.0, put=None):
        """Flat piece between the depths c0 and c1.  outline, holes: [(v, a) ...]"""
        m = (c0 + c1) / 2; sw = lambda q: [(a, v_) for v_, a in self.slim(q)]; k = Card(sw(outline), [sw(h) for h in holes], abs(c1 - c0), put=(lambda a, b, c: self.at(b, a, c + m)) if put is None else (lambda a, b, c: put(b, a, c + m)), back=lambda P: self.raw(P)[1::-1], tol=tol); k.n = self.n; k.board = self; return k


# ------------------------------------------------------------------ where the hinges are, (y, z), rear to front
E, V2, V1, N = (-10.15, .30), (-4.45, .30), (1.30, .30), (6.95, .74)
P3, P2, P1 = (-7.45, 8.95), (-1.50, 9.62), (4.20, 9.30)
XE, X3, XV2, X2, XV1, X1, XN = -.10, .60, -.05, -.65, .10, .45, .0
B1, B2 = Board(N, P1, True, (XN, X1), (-T / 2, -T), (.98, .98)), Board(V1, P1, False, (XV1, X1))
B3, B4 = Board(V1, P2, True, (XV1, X2), sq=(.94, .78)), Board(V2, P2, False, (XV2, X2), sq=(.86, 1))
B5, B6 = Board(V2, P3, True, (XV2, X3)), Board(E, P3, False, (XE, X3), sq=(1, .94))
BOARDS = dict(Board1=B1, Board2=B2, Board3=B3, Board4=B4, Board5=B5, Board6=B6)


def mirror(pts): return [(-x, y) for x, y in pts][::-1]
def both(right): """Closed outline from its right half, listed from the bottom up."""; return list(right) + mirror(right)


def torn(p, q, n, amp, seed=0, bias=.35):
    """Ragged edge from p to q: n uneven teeth, amp deep.  Leaves out both ends."""
    r = np.random.default_rng(seed); p, q = A_(*p), A_(*q); d = q - p; L = np.hypot(*d); s = A_(d[1], -d[0]) / L; k = np.cumsum(np.r_[0, r.uniform(.6, 1.4, 2 * n)]); k /= k[-1]; return [tuple(p + d * t + s * amp * (r.uniform(.45, 1) if i % 2 == 0 else -bias * r.uniform(0, 1))) for i, t in enumerate(k[1:-1])]


def tube(s0, s1, t, w): return [(s0, t - w / 2), (s1, t - w / 2), (s1, t + w / 2), (s0, t + w / 2)]


def trombone(at, deg, k=1.0, bell=.98, reach=4.9, mirror_=False):
    """Outline and hole of a slide trombone, seen flat.  s runs from the mouthpiece to the end of the slide."""
    w = .27; s0 = .25; o = [(-.05, -.16), (s0, -w / 2), (reach - .30, -w / 2), (reach, .10), (reach, .66), (reach - .30, .90), (1.95, .90), (1.95, 1.18), (2.55, 1.20), (3.15, 1.02), (3.60, 1.42 - bell), (3.78, 1.40 - bell), (3.86, 1.42), (3.78, 1.46 + bell), (3.60, 1.44 + bell), (3.15, 1.84), (2.55, 1.66), (1.2, 1.58), (-.35, 1.56), (-.80, 1.36), (-.95, 1.00), (-.82, .66), (-.35, .46), (.55, .44), (.62, .34), (s0, .20), (-.05, .18)]
    h = [(1.0, .18), (1.0, .60), (reach - .42, .60), (reach - .28, .50), (reach - .28, .26), (reach - .42, .18)]; h2 = [(-.30, .72), (.95, .72), (1.10, .80), (1.62, .92), (1.62, 1.22), (.9, 1.26), (-.30, 1.24), (-.56, 1.12), (-.62, .98), (-.52, .80)]
    a = math.radians(deg); m = -1 if mirror_ else 1; f = lambda q: [(at[0] + k * m * (x * math.cos(a) - y * math.sin(a)), at[1] + k * (x * math.sin(a) + y * math.cos(a))) for x, y in q]; return f(o), [f(h), f(h2)]


def ss(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def circle(c, r, n=18, ph=0.0, a0=0, a1=360): return [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / n + ph)), c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / n + ph))) for i in range(n)]
def star5(c, r, k=.42, tilt=0): return [(c[0] + (r if i % 2 == 0 else r * k) * math.sin(math.pi * i / 5 + math.radians(tilt)), c[1] + (r if i % 2 == 0 else r * k) * math.cos(math.pi * i / 5 + math.radians(tilt))) for i in range(10)]


# ------------------------------------------------------------------ board 1: the lead horse, seen from the front
HW = 1.42                                                                                     # half the width of the hinges at the peaks
L1 = B1.L
HORSE = both([(2.00, .02), (2.02, .55), (1.66, 1.45), (1.48, 2.55), (1.66, 3.55), (2.10, 4.35), (2.36, 5.15), (2.30, 6.05), (1.98, 6.85), (1.62, 7.60), (HW, 7.95), (HW, L1 - .02)])
MANE = [(2.05, .12), (3.35, .28), (2.62, 1.12), (3.60, 1.55), (2.70, 2.40), (3.78, 3.05), (2.72, 3.95), (3.70, 4.85), (2.75, 5.30), (3.46, 6.72), (2.45, 6.75), (2.30, 7.55), (1.25, 7.9), (1.2, 8.6),
        (-1.2, 8.6), (-1.25, 7.9), (-1.95, 7.75), (-3.10, 8.35), (-2.65, 7.35), (-4.05, 7.05), (-2.90, 6.15), (-4.42, 5.25), (-2.95, 4.75), (-4.30, 3.45), (-2.65, 3.40), (-3.75, 1.95), (-2.40, 2.15), (-3.05, .85), (-2.05, .85), (-2.05, .12)]
EYE = [(.62, 4.72), (1.10, 4.55), (1.78, 4.92), (2.06, 5.48), (1.46, 5.38), (.86, 5.12)]
EAR = [(.56, 7.25), (1.62, 7.00), (2.36, 8.45), (2.46, 9.75), (2.12, 10.75), (1.40, 9.70), (.86, 8.60)]
PLUME = [(-.42, 7.70), (.40, 7.70), (.55, 8.45), (.98, 8.62), (.72, 9.20), (1.24, 9.72), (.80, 10.05), (1.12, 10.95), (.55, 10.80), (.38, 11.65), (-.12, 10.95), (-.62, 11.20), (-.55, 10.40), (-1.12, 10.30), (-.72, 9.62), (-1.22, 9.15), (-.70, 8.90), (-.86, 8.30), (-.45, 8.30)]
BLINKER = [(0, 4.05), (1.30, 4.45), (1.62, 5.35), (1.30, 6.25), (0, 6.45)]
SLIDE1 = trombone((.95, 1.30), 33, .80)
# the torn end: both halves point down from the hinge at a = 0, and are bent forward there
SNOUT = [(2.05, 0), (2.28, -.55), (2.40, -1.55)] + torn((2.40, -1.55), (1.55, -3.45), 2, .10, 4) + [(1.55, -3.45)] + torn((1.55, -3.45), (-1.40, -3.62), 4, .16, 5) + [(-1.40, -3.62)] + torn((-1.40, -3.62), (-2.42, -1.70), 2, .10, 6) + [(-2.42, -1.70), (-2.26, -.55), (-2.05, 0)]
CHIN = [(1.95, 0), (2.10, -.70), (2.16, -1.70)] + torn((2.16, -1.70), (1.25, -3.10), 2, .10, 7) + [(1.25, -3.10)] + torn((1.25, -3.10), (-1.35, -3.22), 4, .14, 8) + [(-1.35, -3.22)] + torn((-1.35, -3.22), (-2.14, -1.60), 2, .10, 9) + [(-2.14, -1.60), (-2.08, -.60), (-1.95, 0)]

# ------------------------------------------------------------------ board 2: the trombones, printed side to the back
L2 = B2.L
SCREEN2 = [(HW, .02), (1.62, .50), (1.95, 1.25), (1.72, 2.05), (2.30, 2.90), (1.92, 3.60), (2.42, 4.60), (1.98, 5.40), (2.30, 6.35), (1.80, 7.20), (1.92, 8.00), (HW, 8.35), (HW, L2), (-HW, L2), (-HW, 8.15), (-2.10, 7.55), (-1.72, 6.65), (-2.36, 5.60), (-1.90, 4.75), (-2.40, 3.75), (-1.80, 2.95), (-2.12, 2.00), (-1.62, 1.35), (-1.80, .60), (-HW, .02)]
BONES = [trombone((1.70, 5.05), 152, .98), trombone((-2.05, 1.30), 27, 1.0)]

# ------------------------------------------------------------------ board 3: two horse heads and the great drum
L3 = B3.L
DRUM = (0.0, 3.55, 1.72)                                                                      # v, a, radius
def crane(q): """Lengthens the necks of the two horses, so that their heads rise above the fold."""; return [(v_, a + 1.55 * float(ss((a - 3.0) / 1.7))) for v_, a in q]
HEAD3 = [(2.45, 2.75), (2.30, 3.6), (2.62, 3.95), (3.02, 4.85), (3.12, 5.60), (3.55, 5.32), (4.02, 4.62), (4.40, 4.72), (4.46, 5.25), (4.10, 6.10), (3.78, 7.15), (3.46, 7.75), (3.52, 8.75), (3.05, 8.12), (2.80, 8.72), (2.48, 7.98), (2.02, 7.55), (1.66, 6.85), (1.66, 6.35)]
SCREEN3 = both([(HW, .02), (1.72, .42), (2.40, .62), (2.08, 1.30), (2.62, 1.72), (3.00, 2.10)] + crane(HEAD3) + [(HW, 7.75), (HW, L3)])
STAR3 = star5((0, 7.28), .74, .45, 8)

# ------------------------------------------------------------------ board 4: the elephant
L4 = B4.L
SCREEN4 = both([(HW, .02), (1.95, .25), (2.05, 1.15), (1.62, 1.85), (1.78, 2.85), (2.05, 3.62), (2.75, 3.62), (3.32, 3.95), (3.48, 4.60), (4.10, 5.05), (3.72, 5.75), (3.95, 6.55), (3.35, 6.95), (3.05, 7.75), (2.35, 7.85), (1.78, 7.55), (HW, 7.85), (HW, L4)])
TRUNK = [(.62, .55), (1.10, .62), (1.38, 1.05), (1.18, 1.42), (.86, 1.12), (.62, 1.30), (.66, 2.4), (.92, 4.0), (1.30, 5.2), (1.62, 6.4), (1.50, 7.5), (1.05, 8.35), (.30, 8.60), (-.30, 8.60), (-1.05, 8.35), (-1.50, 7.5), (-1.62, 6.4), (-1.30, 5.2), (-.98, 4.0), (-.80, 2.4), (-.62, 1.2), (-.15, .62)]
TUSK = [(.85, 4.25), (1.45, 4.35), (1.75, 3.35), (2.30, 2.75), (3.20, 2.95), (2.70, 2.25), (1.75, 2.25), (1.15, 3.05)]

# ------------------------------------------------------------------ board 5: the tuba
L5 = B5.L
BELL = (-1.45, 6.95, 2.55)
HAT = lambda q, x=1.95, y=6.55, d=-7: [(x + u * math.cos(math.radians(d)) - w * math.sin(math.radians(d)), y + u * math.sin(math.radians(d)) + w * math.cos(math.radians(d))) for u, w in q]
rim_ = lambda *A: [(BELL[0] + BELL[2] * math.cos(math.radians(a)), BELL[1] + BELL[2] * math.sin(math.radians(a))) for a in A]
SCREEN5 = [(HW, .02), (1.9, .10), (3.35, .12), (3.35, .70), (2.12, 1.05), (1.98, 1.75), (2.12, 2.65), (2.62, 2.72), (3.12, 3.2), (3.42, 5.4), (2.92, 6.2), (3.05, 6.42), (3.20, 7.40), (3.28, 8.30), (3.38, 9.55), (2.10, 9.78), (1.62, 9.70), (1.58, 8.75), (HW, 8.60), (HW, L5), (-.55, L5)] + rim_(74, 88, 102, 118, 134, 150, 166, 182, 198, 214, 230, 244) + [(-1.95, 3.85), (-1.92, 3.10), (-2.20, 2.40), (-2.48, 1.45), (-2.82, .95), (-3.35, .66), (-3.38, .08), (-1.75, .10), (-HW, .02)]
GAP5 = [(-.42, .62), (.62, .62), (.42, 1.9), (.10, 3.05), (-.25, 3.05), (-.62, 2.1), (-1.10, 1.15)]

# ------------------------------------------------------------------ board 6: the last wagon
L6 = B6.L
WHEEL = (2.52, 1.72, 1.50)
SCREEN6 = both([(HW, .02), (1.56, .55)] + [(WHEEL[0] + WHEEL[2] * math.cos(math.radians(a)), WHEEL[1] + WHEEL[2] * math.sin(math.radians(a))) for a in (-112, -90, -68, -46, -24, -2, 20, 42, 64, 86)] + [(2.78, 3.40), (2.62, 3.85), (2.62, 6.25), (3.30, 6.40), (3.20, 7.02), (2.40, 7.10), (2.62, 7.70), (2.15, 8.35), (HW + .05, 8.10), (HW, L6)])
def spokes(s):
    c = (s * WHEEL[0], WHEEL[1]); out = []
    for i in range(6): a = 60 * i + 14; out.append(circle(c, 1.10, 2, 0, a, a + 68)[:1] + circle(c, 1.10, 1, 0, a + 21, 0) + circle(c, 1.10, 1, 0, a + 42, 0) + circle(c, .42, 1, 0, a + 34, 0) + circle(c, .42, 1, 0, a + 8, 0))
    return out
