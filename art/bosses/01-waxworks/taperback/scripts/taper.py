"""The wound taper of Taperback: where every turn lies, and the meshes of the fixed turns and of the pieces that unwind.
The coil is measured in turns u: 0 at the thick end on the dish, TOP at the last turn, then two straight pieces to the lit end."""
from kit import *

BASE = v(0, -.55, 3.45)                                                                       # where the shell turns on the snail's back
LEAN = 35.0
AX = frame((0, -math.sin(math.radians(LEAN)), math.cos(math.radians(LEAN))), (0, 1, 0)).astype(float)      # columns: right, forward and up of the shell
TOP, FREE, PER = 9.3, 6.3, 6                                                                  # turns in all, turns that stay put, loose pieces per turn
END = -48.0                                                                                   # where round the axis the last turn ends: the lit end leaves to its right and forwards
H0 = .74

thick = lambda u: .74 - .0484 * u                                                             # radius of the taper
round_ = lambda u: 1.42 - .1022 * u                                                           # how far its middle lies from the axis
height = lambda u: H0 + .97 * (2 * .74 * u - .0484 * u * u)
angle = lambda u: math.radians(END) + 2 * math.pi * (u - TOP)
wob = lambda u: .035 * math.sin(2.3 * u + .7) + .025 * math.sin(5.1 * u)                      # wound by hand


def W(x, y, h): return np.asarray(BASE, float) + AX @ np.array([x, y, h], float)
def mid(u): r = round_(u) + wob(u); a = angle(u); return W(r * math.cos(a), r * math.sin(a), height(u))


def tail():
    """The two straight pieces after the last turn: they leave along the taper, then bend up like a real candle end."""
    a = mid(TOP); d = unit(mid(TOP) - mid(TOP - .02)); d = unit(d + np.array([.25, 0, -.28])); b = a + d * 1.0; e = unit(d + np.array([.1, 0, .55])); return [b, b + e * 1.0]


JOINTS = [mid(FREE + i / PER) for i in range(int(round((TOP - FREE) * PER)) + 1)] + tail()    # joints of the loose pieces, and the free end
RAD = [thick(min(FREE + i / PER, TOP)) for i in range(len(JOINTS))]; RAD[-2] = .285; RAD[-1] = .265
N = len(JOINTS) - 1                                                                           # loose pieces: Taper1 .. TaperN


def whorls(n=14, m=5, top=.22):
    """The turns that stay put, as one closed skin with a sharp groove between them: no surface is wasted inside."""
    M = int(round(FREE * n)); V = []; rows = {}
    def ring(u, psi, o=0.0): r = round_(u) + wob(u); t = thick(u); a = angle(u); q = r + t * math.cos(psi) + o; return W(q * math.cos(a), q * math.sin(a), height(u) + t * math.sin(psi))
    def groove(u):                                                                           # between the turn at u - 1 and the one at u
        a = angle(u); lo, hi = max(u - 1, 0), u; r = (round_(u - 1) + round_(u)) / 2 + .20 * thick(u) + (wob(u) + wob(lo)) / 2; return W(r * math.cos(a), r * math.sin(a), (height(u - 1) + height(u)) / 2)
    add = lambda p: (V.append(p), len(V) - 1)[1]
    for i in range(M + 1):
        u = i / n; rows[i, 0] = add(groove(u))
        for j in range(1, m): rows[i, j] = add(ring(u, math.radians(-58 + 116 * (j - 1) / (m - 2))))
    for i in range(M + 1): rows[i, m] = rows[i + n, 0] if i + n <= M else add(ring(i / n, math.radians(98)))
    T = []
    for i in range(M):
        for j in range(m):
            a, b, c, d = rows[i, j], rows[i + 1, j], rows[i + 1, j + 1], rows[i, j + 1]; T += [(a, b, c), (a, c, d)] if np.linalg.norm(V[a] - V[c]) <= np.linalg.norm(V[b] - V[d]) else [(a, b, d), (b, c, d)]
    low = [rows[i, 0] for i in range(n + 1)] + [rows[0, j] for j in range(m - 1, 0, -1)]; c = add(W(0, 0, .02)); T += [(c, q, p) for p, q in zip(low, low[1:] + low[:1])]
    up = [rows[i, m] for i in range(M - n, M + 1)] + [rows[M, j] for j in range(m - 1, 0, -1)]
    ax = lambda p: W(0, 0, float((np.asarray(p) - BASE) @ AX[:, 2])); inn = [add(ax(V[p]) + (V[p] - ax(V[p])) * .42 - AX[:, 2] * .05) for p in up]; c = add(np.mean([V[q] for q in inn], 0))
    for k in range(len(up)): a, b = k, (k + 1) % len(up); T += [(up[a], up[b], inn[b]), (up[a], inn[b], inn[a]), (c, inn[a], inn[b])]
    return mesh.Mesh(V, T)


def piece(i, sides=8, arc=.8):
    """Loose piece i (0 is the lowest): a short length of taper with round ends, only slightly bent, so that the row looks straight when it is unwound."""
    a, b = JOINTS[i], JOINTS[i + 1]; ra, rb = RAD[i], RAD[i + 1]; m = (a + b) / 2; coil = i < N - 2
    if coil: q = mid(FREE + (i + .5) / PER); m = m + (q - m) * arc
    da, db = unit(m - a), unit(b - m)
    if coil and i: da = unit(da + unit(a - JOINTS[i - 1]) * .35)
    return mesh.sweep([a - da * ra, a - da * ra * .62, a, m, b, b + db * rb * .62, b + db * rb], [0, ra * .78, ra, (ra + rb) / 2, rb, rb * .78, 0], sides, ref=AX[:, 2])
