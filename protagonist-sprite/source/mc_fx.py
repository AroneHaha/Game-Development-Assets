"""Adult attack effects (helpers shared with the teen set, attacks re-designed bigger and layered): slashes, impacts, arrows and magic, drawn in 2D from world-space shapes projected with the
Blender camera affine (meta.json), so every direction shows the same effect from its own angle.

Shapes are drawn 4x supersampled, then box-downsampled, snapped to the effect palette and to a few alpha steps,
so they read as pixel art. Each shape goes on a behind-the-body or in-front layer by its depth against the chest.
Character space: r = her right, f = forward (facing), u = up, in metres; the origin is her feet anchor.
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw

S = 4                    # supersampling
CELL, BODY, OFF = 256, 256, 0      # adult attacks render the full cell
TAU = 2 * math.pi

PAL = {
    "slash": [(255, 255, 255), (214, 244, 255), (140, 214, 255), (80, 150, 230)],
    "wind": [(240, 255, 250), (180, 245, 222), (110, 210, 180), (60, 150, 135)],
    "fire": [(255, 252, 214), (255, 226, 100), (255, 160, 48), (234, 90, 34), (170, 44, 34)],
    "smoke": [(120, 110, 118), (88, 80, 92), (62, 56, 70)],
    "ice": [(246, 252, 255), (196, 236, 255), (128, 196, 246), (72, 134, 214)],
    "crack": [(36, 62, 120)],
    "arrow": [(252, 240, 255), (208, 160, 255), (156, 86, 244), (96, 36, 176)],
    "dust": [(214, 204, 184), (164, 152, 134), (112, 104, 96)],
    "spark": [(255, 255, 236), (255, 236, 150)],
}
ALL = np.array(sorted({c for v in PAL.values() for c in v}), np.float32)
W_, F_, I_, A_, SL, DU, SM, SP = PAL["wind"], PAL["fire"], PAL["ice"], PAL["arrow"], PAL["slash"], PAL["dust"], PAL["smoke"], PAL["spark"]
CRACK = PAL["crack"][0]


def clamp01(x): return max(0.0, min(1.0, x))
def env(t, a, b): return clamp01((t - a) / (b - a)) if b != a else float(t >= a)     # 0 -> 1 ramp over [a, b]
def bell(t, a, m, b): return env(t, a, m) * (1 - env(t, m, b))                         # 0 -> 1 -> 0


class FX:
    def __init__(self, meta, d):
        self.o = np.array(meta["origin"]); self.E = np.array([meta["ex"], meta["ey"], meta["ez"]])
        th = math.radians(d["face"]); self.d = d
        self.F = np.array([math.sin(th), -math.cos(th), 0.0]); self.R = np.array([-math.cos(th), -math.sin(th), 0.0])
        self.U = np.array([0.0, 0.0, 1.0]); self.zc = d["chest"][2]
        n = CELL * S
        self.lay = {False: np.zeros((n, n, 4), np.float32), True: np.zeros((n, n, 4), np.float32)}

    # ---- projection ----
    def world(self, r, f, u): return r * self.R + f * self.F + u * self.U

    def nproj(self, w):                       # world -> normalised camera (x, y, depth)
        return self.o + w @ self.E

    def cv(self, v):                          # normalised camera -> supersampled canvas (X, Y, depth)
        return ((OFF + v[0] * BODY) * S, (OFF + (1 - v[1]) * BODY) * S, v[2])

    def P(self, r, f, u): return self.cv(self.nproj(self.world(r, f, u)))
    def pt(self, name): return self.cv(self.d[name])
    def front(self, z): return z < self.zc
    def px(self, metres): return metres * 58.18 * S        # world size -> supersampled px (screen-facing sizes)

    def along(self, name, t, u_off=0.0):       # point t metres along the bow's aim from a projected point
        a = np.array(self.d["aim"]); v = np.array(self.d[name]) + (a * t + self.U * u_off) @ self.E
        return self.cv(v)

    # ---- raster primitives (supersampled canvas coords) ----
    def _comp(self, im, x0, y0, col, a, front):
        if a <= 0.01: return
        m = np.asarray(im, np.float32) / 255.0 * a
        L = self.lay[front]; H, W = L.shape[:2]; h, w = m.shape
        xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
        if xa >= xb or ya >= yb: return
        m = m[ya - y0:yb - y0, xa - x0:xb - x0][..., None]; sub = L[ya:yb, xa:xb]
        sub[..., :3] = sub[..., :3] * (1 - m) + np.array(col, np.float32) / 255 * m
        sub[..., 3:] = sub[..., 3:] * (1 - m) + m

    def poly(self, pts, col, a=1.0, front=True):
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        x0, y0 = int(math.floor(min(xs))) - 1, int(math.floor(min(ys))) - 1
        x1, y1 = int(math.ceil(max(xs))) + 2, int(math.ceil(max(ys))) + 2
        n = CELL * S
        x0, y0, x1, y1 = max(x0, -8), max(y0, -8), min(x1, n + 8), min(y1, n + 8)
        if x1 <= x0 or y1 <= y0: return
        im = Image.new("L", (x1 - x0, y1 - y0), 0)
        ImageDraw.Draw(im).polygon([(p[0] - x0, p[1] - y0) for p in pts], fill=255)
        self._comp(im, x0, y0, col, a, front)

    def disc(self, p, r, col, a=1.0, front=None, sy=1.0):
        if r <= 0.3: return
        fr = self.front(p[2]) if front is None else front
        self.poly([(p[0] + r * math.cos(t), p[1] + r * sy * math.sin(t)) for t in np.linspace(0, TAU, 20, endpoint=False)], col, a, fr)

    def seg(self, p0, p1, w0, w1, col, a=1.0, front=None, cap=True):
        fr = self.front((p0[2] + p1[2]) / 2) if front is None else front
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1]) or 1e-6
        nx, ny = -(p1[1] - p0[1]) / L, (p1[0] - p0[0]) / L
        self.poly([(p0[0] + nx * w0, p0[1] + ny * w0), (p1[0] + nx * w1, p1[1] + ny * w1),
                   (p1[0] - nx * w1, p1[1] - ny * w1), (p0[0] - nx * w0, p0[1] - ny * w0)], col, a, fr)
        if cap: self.disc(p1, w1, col, a, fr)

    def stroke(self, pts, w, col, a=1.0, taper=(0.3, 1.0, 0.3), front=None):
        """Polyline with a width profile (start, middle, end) in supersampled px."""
        m = len(pts)
        for i in range(m - 1):
            u0, u1 = i / (m - 1), (i + 1) / (m - 1)
            wf = lambda u: w * (taper[0] + (taper[1] - taper[0]) * min(1, u * 2) if u < 0.5 else taper[1] + (taper[2] - taper[1]) * (u * 2 - 1))
            self.seg(pts[i], pts[i + 1], wf(u0), wf(u1), col, a, front)

    def star(self, p, r, col, a=1.0, front=None, rot=0.0):       # 4-point glint
        fr = self.front(p[2]) if front is None else front
        pts = []
        for k in range(8):
            rr = r if k % 2 == 0 else r * 0.22; t = rot + k * TAU / 8
            pts.append((p[0] + rr * math.cos(t), p[1] + rr * math.sin(t)))
        self.poly(pts, col, a, fr)

    def flame(self, p, h, col, a=1.0, front=None, lean=0.0):      # teardrop tongue, tip up
        fr = self.front(p[2]) if front is None else front
        w = h * 0.42; pts = []
        for k in range(14):
            t = k / 13 * TAU
            x = math.sin(t) * w * (0.5 + 0.5 * math.cos(t / 2) ** 2) * (1 if t < math.pi else 1)
            y = -h * (1 - math.cos(t / 2) ** 0.6) if t < TAU else 0
            pts.append((p[0] + x + lean * (-y), p[1] + (y if t <= math.pi else -h * (1 - abs(math.cos(t / 2)) ** 0.6))))
        top = (p[0] + lean * h, p[1] - h)
        body = [(p[0] + w * math.cos(t), p[1] + w * 0.8 * math.sin(t)) for t in np.linspace(0, math.pi, 8)]
        self.poly([top] + [(p[0] + w, p[1])] + body + [(p[0] - w, p[1])], col, a, fr)

    def shard(self, p, length, width, ang, col, a=1.0, front=None):   # elongated diamond, ang in screen radians
        fr = self.front(p[2]) if front is None else front
        c, s = math.cos(ang), math.sin(ang)
        pts = [(0, -length * 0.6), (width, 0), (0, length * 0.4), (-width, 0)]
        self.poly([(p[0] + x * c - y * s, p[1] + x * s + y * c) for x, y in pts], col, a, fr)

    # ---- world-space helpers ----
    def ring(self, c, rad, e1=(1, 0, 0), e2=(0, 1, 0), a0=0.0, a1=TAU, n=28):
        """Points of a circle arc in the character-space plane spanned by e1, e2 (each (r, f, u))."""
        out = []
        for t in np.linspace(a0, a1, n):
            q = [c[i] + rad * (math.cos(t) * e1[i] + math.sin(t) * e2[i]) for i in range(3)]
            out.append(self.P(*q))
        return out

    def fill_ring(self, c, rad, col, a=1.0, e1=(1, 0, 0), e2=(0, 1, 0), front=None, inner=0.0):
        pts = self.ring(c, rad, e1, e2, n=32)
        fr = self.front(sum(p[2] for p in pts) / len(pts)) if front is None else front
        if inner <= 0:
            self.poly(pts, col, a, fr)
        else:  # annulus as quads
            pin = self.ring(c, inner, e1, e2, n=32)
            for i in range(31):
                q = [pts[i], pts[i + 1], pin[i + 1], pin[i]]
                self.poly(q, col, a, self.front(q[0][2]) if front is None else front)

    # ---- output ----
    def layers(self):
        out = []
        n = CELL
        for fr in (False, True):
            L = self.lay[fr]
            b = L.reshape(n, S, n, S, 4).mean((1, 3)); a = b[..., 3]
            c = b[..., :3] / np.maximum(a[..., None], 1e-4) * 255
            idx = ((c[..., None, :] - ALL[None, None]) ** 2).sum(-1).argmin(-1)
            rgba = np.zeros((n, n, 4), np.uint8); rgba[..., :3] = ALL[idx]
            rgba[..., 3] = np.select([a < 0.22, a < 0.55, a < 0.85], [0, 128, 192], 255)
            out.append(Image.fromarray(rgba, "RGBA"))
        return out


def rng(anim, f, salt=0): return random.Random(hash((anim, salt)) & 0xffffffff)    # same particles in every direction


# ======================= sword =======================
def sword_trail(c, halo=False):
    tr = c.d.get("trail")
    if not tr: return
    pts = [(c.cv(h), c.cv(t)) for h, t in tr["pts"]]; m = len(pts); fade = tr["fade"]
    w = tr["w"] * S
    for k, (frac, col, aa) in enumerate(((0.55, SL[3], 0.55), (0.78, SL[2], 0.7))):     # inner speed lines along the blade
        line = [tuple(h[j] + (t[j] - h[j]) * frac for j in range(3)) for h, t in pts]
        c.stroke(line[m // 3:], w * 0.45, col, aa * fade, (0.1, 1.0, 0.3))
    tips = [t for _, t in pts]
    if halo: c.stroke(tips, w * 1.9, SL[2], 0.45 * fade, (0.1, 1.0, 0.6))
    c.stroke(tips, w, SL[1], 0.9 * fade, (0.1, 1.0, 0.45))
    c.stroke(tips, w * 0.45, SL[0], fade, (0.1, 1.0, 0.3))


def sparks(c, R, origin, n, t, speed, spread_dir, col=SP, grav=0.25, size=1.2, life=1.0):
    """Particles flung from a character-space origin; spread_dir (r, f, u) is the mean direction."""
    for i in range(n):
        d = [spread_dir[k] + R.uniform(-0.55, 0.55) for k in range(3)]
        ln = math.sqrt(sum(x * x for x in d)) or 1; v = speed * R.uniform(0.6, 1.2)
        tt = t * R.uniform(0.8, 1.1)
        if tt <= 0 or tt > life: continue
        q = [origin[k] + d[k] / ln * v * tt for k in range(3)]; q[2] -= grav * tt * tt
        qb = [origin[k] + d[k] / ln * v * max(0, tt - 0.18) for k in range(3)]; qb[2] -= grav * max(0, tt - 0.18) ** 2
        a = 1 - tt / life
        c.seg(c.P(*qb), c.P(*q), 0.3 * S, size * S * (0.6 + 0.4 * a), col[i % len(col)], 0.6 + 0.4 * a)


# ======================= bow =======================
def glint(c, f, a0, a1, size=0.10):
    if a0 <= f <= a1 and "arrow_tip" in c.d:
        k = (f - a0) / max(1, a1 - a0)
        c.star(c.pt("arrow_tip"), c.px(size) * (0.5 + 0.7 * k), A_[0], 0.7 + 0.3 * k, rot=f * 0.4)


def arrow_flight(c, t, length=0.7, w=1.2, col=A_, spiral=False, speed=1.3):
    """Flying arrow t frames after release, from the bow along the aim, with a purple streak behind it."""
    head = 0.45 + speed * t; tail = max(0.1, head - length - 0.4 * t)
    pts = [c.along("bow", tail + (head - tail) * i / 10) for i in range(11)]
    c.stroke(pts, w * 2.2 * S, col[2], 0.55, (0.1, 1.0, 1.0))
    c.stroke(pts, w * S, col[0], 1.0, (0.1, 0.8, 1.0))
    if spiral:
        for k in range(2):
            sp = [c.along("bow", tail + (head - tail) * i / 16, 0.07 * math.sin(i * 1.1 + k * math.pi + t * 2)) for i in range(17)]
            c.stroke(sp, 0.9 * S, col[1], 0.9, (0.2, 1, 1))
    hp = c.along("bow", head)
    c.disc(hp, 1.6 * S, col[0], 1.0)


def release_ring(c, t, rad0=0.10, grow=0.12, col=A_, w=1.2):
    if t > 3: return
    bow = c.d["bow"]; a = np.array(c.d["aim"])
    side = np.cross(a, [0, 0, 1.0]); side /= (np.linalg.norm(side) or 1); up = np.cross(side, a)
    rad = rad0 + grow * t; pts = []
    for th in np.linspace(0, TAU, 26):
        wv = (side * math.cos(th) + up * math.sin(th)) * rad + a * (0.12 + 0.1 * t)
        pts.append(c.cv(np.array(bow) + wv @ c.E))
    c.stroke(pts, w * S * (1 - t / 4), col[1], 1 - t / 3.5, (1, 1, 1))


# ======================= wind =======================
def swirl(c, C, rad, rot, arms=3, rise=0.0, col=W_, a=1.0, w=1.4, turns=1.5):
    for k in range(arms):
        pts = []
        for i in range(18):
            u = i / 17; ang = rot + k * TAU / arms + u * turns * math.pi
            rr = rad * (1 - 0.65 * u)
            pts.append(c.P(C[0] + math.cos(ang) * rr, C[1] + math.sin(ang) * rr, C[2] + rise * u))
        c.stroke(pts, w * S, col[k % 2 + 1], a, (0.2, 1.0, 0.4))
        c.stroke(pts, w * 0.45 * S, col[0], a, (0.1, 1.0, 0.2))


def blade(c, C, rad, span, tilt, a, w=2.0):
    """Wind crescent centred at C, flying forward; tilt rolls it about the forward axis (radians)."""
    e1 = (math.cos(tilt), 0, math.sin(tilt)); e2 = (0, 1, 0)
    pts = c.ring(C, rad, e1, e2, a0=math.pi / 2 - span, a1=math.pi / 2 + span, n=16)
    c.stroke(pts, 2.8 * S, W_[2], 0.7 * a, (0.1, 1, 0.1))
    c.stroke(pts, 1.5 * S, W_[1], a, (0.1, 1, 0.1))
    c.stroke(pts, 0.6 * S, W_[0], a, (0.1, 1, 0.1))


# ======================= fire =======================
def fireball(c, p, rad, f, a=1.0):
    R = rng("fb", f)
    c.disc(p, rad * 1.35, F_[3], 0.55 * a)
    for i in range(5):                                       # licking flames around the ball
        ang = TAU * i / 5 + f * 0.7
        q = (p[0] + rad * 0.7 * math.cos(ang), p[1] + rad * 0.5 * math.sin(ang), p[2])
        c.flame(q, rad * R.uniform(1.1, 1.6), F_[2], a, lean=0.2 * math.cos(ang))
    c.disc(p, rad, F_[2], a); c.disc(p, rad * 0.72, F_[1], a); c.disc(p, rad * 0.4, F_[0], a)


def explosion(c, p, t, scale=1.0, front=None):
    """Fire burst at canvas point p, t frames after impact (0..4), then smoke."""
    R = rng("ex", 7)
    if t <= 3:
        k = t / 3
        c.disc(p, c.px(0.32 * scale) * (0.5 + 0.7 * k), F_[4], 0.8 * (1 - k), front)
        c.disc(p, c.px(0.26 * scale) * (0.5 + 0.6 * k), F_[3], 1 - k * 0.6, front)
        c.disc(p, c.px(0.18 * scale) * (0.6 + 0.5 * k), F_[2], 1 - k * 0.5, front)
        if t < 2: c.disc(p, c.px(0.10 * scale) * (1 - 0.3 * t), F_[0], 1, front)
        for i in range(8):
            ang = TAU * i / 8 + R.uniform(-0.2, 0.2); d0 = c.px(0.2 * scale) * (0.6 + 0.9 * k)
            q = (p[0] + d0 * math.cos(ang), p[1] + d0 * 0.75 * math.sin(ang), p[2])
            c.flame(q, c.px(0.12 * scale) * (1 - 0.5 * k), F_[1 + i % 3], 1 - k * 0.7, front, lean=0.3 * math.cos(ang))
    if t >= 1.5:
        tt = t - 1.5
        for i in range(5):
            ang = TAU * i / 5 + 0.5
            q = (p[0] + c.px(0.18 * scale) * math.cos(ang), p[1] - c.px(0.10 * scale) * (1 + tt) + c.px(0.08) * math.sin(ang), p[2])
            c.disc(q, c.px(0.08 * scale) * (1 + 0.4 * tt), SM[i % 3], 0.75 * (1 - env(tt, 1.5, 3.5)), front)
    for i in range(7):                                        # embers
        ang = R.uniform(0, TAU); d0 = c.px(0.25 * scale) * (0.5 + 0.5 * t)
        q = (p[0] + d0 * math.cos(ang), p[1] + d0 * 0.7 * math.sin(ang) - c.px(0.05) * t * t, p[2])
        if t <= 4: c.disc(q, 1.0 * S, F_[1], 1 - t / 4.5, front)


# ======================= ice =======================
def frost_patch(c, C, rad, k, seed, spikes=10, a=1.0):
    """Ground ice spreading forward from C: a fan of frosted ground with small upright crystals."""
    R = rng("fp", seed)
    pts = [c.P(*C)]
    for i in range(17):
        ang = -0.9 + 1.8 * i / 16; rr = rad * (0.8 + 0.2 * math.sin(i * 1.7)) * k
        pts.append(c.P(C[0] + math.sin(ang) * rr, C[1] + math.cos(ang) * rr, 0.0))
    fr = c.front(sum(p[2] for p in pts) / len(pts))
    c.poly(pts, I_[3], 0.55 * a, fr)
    inner = [pts[0]] + [(pts[0][0] + (p[0] - pts[0][0]) * 0.75, pts[0][1] + (p[1] - pts[0][1]) * 0.75, p[2]) for p in pts[1:]]
    c.poly(inner, I_[2], 0.55 * a, fr)
    out = []
    for i in range(spikes):
        ang = R.uniform(-0.85, 0.85); rr = rad * R.uniform(0.15, 0.95)
        if rr > rad * k: continue
        base = (C[0] + math.sin(ang) * rr, C[1] + math.cos(ang) * rr)
        h = R.uniform(0.08, 0.2) * min(1, (rad * k - rr) / 0.2 + 0.3)
        p0, p1 = c.P(base[0], base[1], 0), c.P(base[0], base[1], h)
        out.append((p0, p1, h))
        c.poly([(p0[0] - 1.6 * S, p0[1]), (p1[0], p1[1]), (p0[0] + 1.6 * S, p0[1])], I_[1], a, c.front(p0[2]))
        c.poly([(p0[0], p0[1]), (p1[0], p1[1]), (p0[0] + 1.6 * S, p0[1])], I_[0], a, c.front(p0[2]))
    return out


def cracks(c, C, rad, seed, n=7, a=1.0, spread=0.85):
    R = rng("cr", seed)
    for i in range(n):
        ang = -spread + 2 * spread * i / max(1, n - 1) + R.uniform(-0.1, 0.1); x = y = 0.0; pts = [c.P(*C)]
        for j in range(6):
            x += math.sin(ang) * rad / 6 + R.uniform(-0.03, 0.03); y += math.cos(ang) * rad / 6
            pts.append(c.P(C[0] + x, C[1] + y, 0.005))
        c.stroke(pts, 0.9 * S, CRACK, a, (1, 0.9, 0.4))


def shatter(c, C, t, seed, n=14, rad=0.6, up=1.2, a=1.0, spread=0.9):
    R = rng("sh", seed)
    for i in range(n):
        ang = R.uniform(-spread, spread); rr = R.uniform(0.1, rad)
        base = (C[0] + math.sin(ang) * rr, C[1] + math.cos(ang) * rr)
        v = R.uniform(0.5, 1.0) * up
        h = v * t * 0.25 - 0.5 * t * t * 0.05; dr = 0.06 * t
        p = c.P(base[0] + math.sin(ang) * dr, base[1] + math.cos(ang) * dr, max(0.02, 0.1 + h))
        c.shard(p, c.px(R.uniform(0.07, 0.14)), c.px(0.035), R.uniform(0, TAU) + t * 0.8, I_[i % 3], a)
    for i in range(6):
        p = c.P(C[0] + R.uniform(-rad, rad) * 0.7, C[1] + R.uniform(0, rad), R.uniform(0.05, 0.6) + 0.05 * t)
        c.star(p, c.px(0.06), I_[0], a * (0.5 + 0.5 * ((i + t) % 2)))


def spike(c, base, h, w, a=1.0, crack=False):
    p0, pl, pr, pt = c.P(base[0], base[1], 0), c.P(base[0] - w, base[1], 0), c.P(base[0] + w, base[1], 0), c.P(base[0] + 0.02, base[1], h)
    fr = c.front(p0[2])
    c.poly([pl, pt, pr], I_[2], a, fr)
    c.poly([p0, pt, pr], I_[1], a, fr)
    c.poly([(p0[0] + (pt[0] - p0[0]) * 0.2, p0[1] + (pt[1] - p0[1]) * 0.2), pt, (p0[0] + (pr[0] - p0[0]) * 0.5, p0[1])], I_[0], a, fr)
    if crack:
        m = c.P(base[0], base[1], h * 0.5)
        c.stroke([c.P(base[0] - w * 0.4, base[1], h * 0.15), m, c.P(base[0] + w * 0.3, base[1], h * 0.75)], 0.8 * S, CRACK, a, (1, 1, 0.5))


def lance(c, tail, head, w, a=1.0):
    """Ice crystal spear from tail to head (canvas points)."""
    fr = c.front((tail[2] + head[2]) / 2)
    dx, dy = head[0] - tail[0], head[1] - tail[1]; L = math.hypot(dx, dy) or 1e-6; nx, ny = -dy / L * w, dx / L * w
    mid = (tail[0] + dx * 0.7, tail[1] + dy * 0.7)
    c.poly([tail, (mid[0] + nx, mid[1] + ny), head, (mid[0] - nx, mid[1] - ny)], I_[2], a, fr)
    c.poly([tail, (mid[0] + nx, mid[1] + ny), head], I_[1], a, fr)
    c.poly([(tail[0] + dx * 0.45, tail[1] + dy * 0.45), (mid[0] + nx * 0.4, mid[1] + ny * 0.4), head], I_[0], a, fr)


# ======================= adult helpers =======================
def adult_trail(c):
    """Sword smear from the trail data; the halo and width come from the strike window (mc_attacks.TRAIL)."""
    tr = c.d.get("trail")
    if not tr: return
    pts = [(c.cv(h), c.cv(t)) for h, t in tr["pts"]]; m = len(pts); fade = tr["fade"]; w = tr["w"] * S
    for frac, col, aa in ((0.5, SL[3], 0.55), (0.75, SL[2], 0.7)):
        line = [tuple(h[j] + (t[j] - h[j]) * frac for j in range(3)) for h, t in pts]
        c.stroke(line[m // 3:], w * 0.45, col, aa * fade, (0.1, 1.0, 0.3))
    tips = [t for _, t in pts]
    if tr.get("halo"): c.stroke(tips, w * 2.0, SL[2], 0.5 * fade, (0.1, 1.0, 0.6))
    c.stroke(tips, w * 1.25, SL[3], 0.6 * fade, (0.1, 1.0, 0.5))
    c.stroke(tips, w, SL[1], 0.95 * fade, (0.1, 1.0, 0.45))
    c.stroke(tips, w * 0.45, SL[0], fade, (0.1, 1.0, 0.3))


def crescent(c, C, rad, span, e1, e2, a, w=2.2, pal=SL, bright=True):
    """Flying crescent wave: arc of radius rad around C in the plane (e1, e2), leading edge along e2."""
    pts = c.ring(C, rad, e1, e2, a0=math.pi / 2 - span, a1=math.pi / 2 + span, n=22)
    c.stroke(pts, w * 2.1 * S, pal[3], 0.55 * a, (0.05, 1, 0.05))
    c.stroke(pts, w * 1.3 * S, pal[2], 0.85 * a, (0.05, 1, 0.05))
    c.stroke(pts, w * 0.7 * S, pal[1], a, (0.05, 1, 0.05))
    if bright: c.stroke(pts, w * 0.3 * S, pal[0], a, (0.05, 1, 0.05))


def burst(c, p, r, col, a, n=8, rot=0.0, inner=0.45, w=1.2):
    """Radial lines flung out from canvas point p (r in supersampled px)."""
    for i in range(n):
        ang = rot + TAU * i / n
        c.seg((p[0] + r * inner * math.cos(ang), p[1] + r * inner * math.sin(ang), p[2]),
              (p[0] + r * math.cos(ang), p[1] + r * math.sin(ang), p[2]), w * S, 0.3 * S, col[i % len(col)], a)


def aim_ring(c, base, dist, rad, col, a, w=1.4, yaw=0.0):
    """Ring perpendicular to the bow's aim, dist metres down range from a projected point (sonic boom)."""
    av = np.array(c.d["aim"]); cy, sy = math.cos(yaw), math.sin(yaw)
    av = np.array([av[0] * cy - av[1] * sy, av[0] * sy + av[1] * cy, av[2]])
    side = np.cross(av, [0, 0, 1.0]); side /= (np.linalg.norm(side) or 1); up = np.cross(side, av)
    pts = [c.cv(np.array(c.d[base]) + (av * dist + (side * math.cos(t) + up * math.sin(t)) * rad) @ c.E) for t in np.linspace(0, TAU, 26)]
    c.stroke(pts, w * S, col, a, (1, 1, 1))


def along_yaw(c, name, t, yaw, u_off=0.0):
    """Like c.along but with the aim turned by yaw radians about the vertical (fan shots)."""
    av = np.array(c.d["aim"]); cy, sy = math.cos(yaw), math.sin(yaw)
    av = np.array([av[0] * cy - av[1] * sy, av[0] * sy + av[1] * cy, av[2]])
    return c.cv(np.array(c.d[name]) + (av * t + c.U * u_off) @ c.E)


def dust_ring(c, C, rad, t, n=8, a=1.0, seed=0):
    R = rng("dr", seed)
    for i in range(n):
        ang = TAU * i / n + R.uniform(-0.2, 0.2); rr = rad * R.uniform(0.85, 1.1)
        c.disc(c.P(C[0] + math.cos(ang) * rr, C[1] + math.sin(ang) * rr, 0.04 + 0.04 * t), c.px(0.07 + 0.03 * t), DU[1 + i % 2], a)


def fissure(c, C, length, k, seed, a=1.0, glow=SL, width=1.0):
    """Crack running forward from C, glowing inside: dark lips, bright core, k = how far it has run (0..1)."""
    R = rng("fi", seed); pts = [c.P(*C)]; x = 0.0
    for j in range(12):
        if (j + 1) / 12 > k: break
        x += R.uniform(-0.05, 0.05)
        pts.append(c.P(C[0] + x, C[1] + length * (j + 1) / 12, 0.005))
    if len(pts) < 2: return
    c.stroke(pts, 2.4 * width * S, CRACK, a, (1, 0.9, 0.4))
    c.stroke(pts, 1.3 * width * S, glow[1], a, (1, 0.9, 0.3))
    c.stroke(pts, 0.6 * width * S, glow[0], a, (1, 0.9, 0.2))
    for i in range(1, len(pts) - 1, 2):                          # side branches
        p = pts[i]; side = 1 if i % 4 == 1 else -1
        q = c.P(C[0] + side * R.uniform(0.12, 0.22), C[1] + length * (i + 0.5) / 12, 0.005)
        c.stroke([p, q], 1.2 * width * S, CRACK, a, (1, 0.6, 0.2))


def debris(c, C, t, seed, n=8, spread=0.35, up=1.2, a=1.0):
    R = rng("db", seed)
    for i in range(n):
        dx, dy = R.uniform(-spread, spread), R.uniform(-spread, spread); v = R.uniform(0.6, 1.0) * up
        tt = t * 0.1
        h = v * tt * 1.4 - 4.9 * tt * tt
        if h < 0: continue
        c.disc(c.P(C[0] + dx * (1 + t * 0.3), C[1] + dy * (1 + t * 0.3), h), c.px(R.uniform(0.025, 0.045)), DU[2 - i % 2], a)


# ======================= sword (adult) =======================
def fx_sword1(c, f):        # twin crescent: rising diagonal cut, then a horizontal return cut; both cuts fly forward
    adult_trail(c)
    t = f - 5
    if 0 <= t <= 3:                                          # first crescent: tilted, climbing from her right to left
        a = 1 - env(t, 1.5, 3.5); tilt = 0.55
        crescent(c, (0, 0.30 + 0.34 * t, 1.05 + 0.08 * t), 0.62, 0.95, (math.cos(tilt), 0, math.sin(tilt)), (0, 1, 0), a, 1.7)
    t = f - 9
    if 0 <= t <= 4:                                          # second crescent: wide and flat, heavier
        a = 1 - env(t, 2, 4.5)
        crescent(c, (0, 0.28 + 0.36 * t, 1.0), 0.78, 1.15, (1, 0, 0), (0, 1, 0), a, 2.3)
        if t <= 1:
            c.star(c.P(0.55, 0.75, 1.0), c.px(0.30) * (1 - t / 2), SL[0], 1 - t / 2)
        sparks(c, rng("s1", 1), (0.5, 0.6, 1.0), 12, t * 0.3 + 0.05, 1.7, (1, 0.5, 0.1), SP + SL[:1], grav=0.4)
    if 9 <= f <= 12:                                         # pivot dust under her feet
        t = f - 9
        for i in range(5):
            ang = 2.4 + 0.5 * i
            c.disc(c.P(math.cos(ang) * (0.25 + 0.12 * t), 0.25 + math.sin(ang) * (0.25 + 0.12 * t), 0.04 + 0.03 * t),
                   c.px(0.06 + 0.025 * t), DU[1 + i % 2], 0.8 * (1 - t / 4))


def fx_sword2(c, f):        # earthsplitter: blade charges at the apex, slams down, a glowing fissure runs forward
    adult_trail(c)
    if 4 <= f <= 7 and "tip" in c.d:                         # energy gathering on the raised blade
        k = env(f, 4, 6.5); tip = c.pt("tip"); hilt = c.pt("hilt")
        c.seg(hilt, tip, c.px(0.03) * (0.6 + k), c.px(0.04) * (0.6 + k), SL[2], 0.6 * k)
        c.star(tip, c.px(0.14 + 0.12 * k), SL[0], 0.6 + 0.4 * k, rot=f * 0.5)
    C = (0.0, 1.0, 0.0)
    t = f - 8
    if t >= 0:
        fissure(c, (0, C[1] - 0.1, 0), 1.25, env(t, 0, 2.5), 3, 1 - env(t, 5, 7.5), width=1.2)
        for k, (col, rad0, gr, ww) in enumerate(((SL[0], 0.2, 0.30, 2.2), (SL[2], 0.12, 0.40, 1.6), (DU[0], 0.1, 0.48, 1.3))):
            tt = t - 0.5 * k
            if 0 <= tt < 4: c.stroke(c.ring(C, rad0 + gr * tt, n=32), ww * S * (1 - tt / 5), col, 0.95 * (1 - tt / 4), (1, 1, 1))
        if t <= 2:
            c.fill_ring(C, 0.16 * (1 - t / 3) + 0.03, SP[0], 1 - t / 3)
            burst(c, c.P(C[0], C[1], 0.15), c.px(0.55) * (0.6 + 0.3 * t), SL[:2], 1 - t / 3, 10, 0.2, 0.4, 1.6)
        for j in range(4):                                   # rocks thrown up along the fissure as it runs
            tj = t - j * 0.6
            if 0 <= tj <= 5: debris(c, (0, C[1] + 0.15 + 0.3 * j, 0), tj * 1.4, 30 + j, 5, 0.18, 1.0)
        if t < 6: dust_ring(c, C, 0.3 + 0.2 * t, t, 9, 0.85 * (1 - t / 6), 3)


def fx_sword3(c, f):        # piercing tempest: thrust with a spiral piercing cone, haloed spin, crescent shock wave
    adult_trail(c)
    if 4 <= f <= 7 and "tip" in c.d:
        t = f - 4; tip = c.pt("tip"); a = 1 - env(t, 1.5, 3.5)
        pts = [c.P(0.0, 0.95 + 0.11 * i, 1.12) for i in range(10)]
        c.stroke(pts, 3.2 * S, SL[2], 0.7 * a, (1.0, 0.6, 0.05))
        c.stroke(pts, 1.4 * S, SL[0], a, (1.0, 0.6, 0.05))
        for k in range(2):                                   # spiral wrapping the piercing line
            sp = [c.P(0.09 * (1 - i / 16) * math.cos(i * 0.9 + k * math.pi + t * 2), 0.9 + 1.0 * i / 16,
                      1.12 + 0.09 * (1 - i / 16) * math.sin(i * 0.9 + k * math.pi + t * 2)) for i in range(17)]
            c.stroke(sp, 0.9 * S, SL[1], a, (0.4, 1, 0.1))
        for j in range(2):                                   # sonic rings along the thrust
            tt = t - 0.5 * j
            if 0 <= tt < 3:
                c.stroke(c.ring((0, 1.05 + 0.25 * tt + 0.3 * j, 1.12), 0.12 + 0.08 * tt, (1, 0, 0), (0, 0, 1), n=22),
                         1.4 * S * (1 - tt / 3.5), SL[1], 1 - tt / 3)
        if t <= 1: c.star(tip, c.px(0.22) * (1 - t / 2.5), SL[0], 1 - t / 2)
    if 7 <= f <= 12:                                          # spin: dust ring and a wind ring around her
        t = f - 7; a = bell(t, 0, 1.5, 6)
        c.stroke(c.ring((0, 0.37, 0.03), 0.62 + 0.03 * t, a0=t * 1.4, a1=t * 1.4 + 4.2, n=24), 1.8 * S, DU[0], 0.75 * a, (0.1, 1, 0.1))
        c.stroke(c.ring((0, 0.37, 0.55), 0.70, a0=t * 1.4 + 1.0, a1=t * 1.4 + 3.8, n=22), 1.3 * S, SL[1], 0.6 * a, (0.1, 1, 0.1))
    t = f - 12
    if 0 <= t <= 5:                                          # finisher: a huge flat crescent flying forward
        a = 1 - env(t, 2.5, 5)
        crescent(c, (0, 0.50 + 0.21 * t, 0.95), 0.85, 1.2, (1, 0, 0), (0, 1, 0), a, 2.8)
        crescent(c, (0, 0.36 + 0.21 * t, 0.95), 0.62, 1.0, (1, 0, 0), (0, 1, 0), 0.7 * a, 1.4, bright=False)
        if t <= 1.5: c.star(c.P(-0.6, 0.95, 0.95), c.px(0.4) * (1 - t / 2), SL[0], 1 - t / 2)
        if t < 5: dust_ring(c, (0, 0.4, 0), 0.35 + 0.22 * t, t, 10, 0.8 * (1 - t / 5), 5)
        sparks(c, rng("s3", 2), (-0.55, 0.8, 1.0), 12, t * 0.3 + 0.05, 1.6, (-1.0, 0.6, 0.1), SL[:2] + SP, grav=0.4)


# ======================= bow (adult) =======================
def fx_bow1(c, f):          # normal shot, harder: tip glint, twin release rings, sonic cone, long streak, impact spark
    glint(c, f, 4, 7, 0.12)
    if f >= 8:
        t = f - 8
        release_ring(c, t, 0.12, 0.15, w=1.5); release_ring(c, t - 0.7, 0.08, 0.12, w=1.0)
        if t <= 1:
            arrow_flight(c, t * 1.3, length=0.9, w=1.4, speed=1.3)
            aim_ring(c, "bow", 0.55 + 0.6 * t, 0.10 + 0.05 * t, A_[1], 1 - t / 2, 1.3)
        if 1 <= t <= 3:
            tt = t - 1; p = c.along("bow", 1.4)
            c.star(p, c.px(0.20) * (1 - tt / 3) + 2 * S, A_[0], 1 - tt / 3)
            burst(c, p, c.px(0.25 + 0.1 * tt), A_[:2], 1 - tt / 3, 7, 0.4)


def fx_bow2(c, f):          # spin-slide volley: turn rings, skid dust, orbiting charge, three-arrow fan
    if 1 <= f <= 5:
        t = f - 1; a = bell(t, 0, 1, 5)
        c.stroke(c.ring((0, 0, 0.05), 0.55, a0=-t * 1.5, a1=-t * 1.5 - 3.8, n=22), 1.7 * S, A_[1], 0.8 * a, (0.1, 1, 0.2))
        c.stroke(c.ring((0, 0, 0.55), 0.48, a0=-t * 1.5 + 0.8, a1=-t * 1.5 - 2.4, n=18), 1.1 * S, A_[2], 0.7 * a, (0.1, 1, 0.2))
    if 5 <= f <= 10:                                          # skid: dust streaks along the slide path, puffs behind
        t = f - 5; a = 1 - env(t, 2, 5.5)
        for sd in (-0.12, 0.12):
            pts = [c.P(sd, 0.05 - 0.30 * i / 8 * min(1, (t + 1) / 2), 0.01) for i in range(9)]
            c.stroke(pts, 1.6 * S, DU[1], 0.8 * a, (0.6, 1, 0.3))
        for i in range(6):
            c.disc(c.P(-0.25 + 0.1 * i, -0.30 - 0.05 * t + 0.04 * (i % 2), 0.04 + 0.04 * t), c.px(0.06 + 0.03 * t), DU[1 + i % 2], 0.85 * a)
    if 8 <= f <= 11 and "arrow_tip" in c.d:
        t = f - 8; tip = c.pt("arrow_tip"); rad = c.px(0.18 - 0.03 * t)
        for k in range(3):
            ang = f * 1.3 + k * TAU / 3
            p = (tip[0] + rad * math.cos(ang), tip[1] + rad * 0.6 * math.sin(ang), tip[2])
            c.seg(tip if t > 2 else p, p, 0.4 * S, 1.3 * S, A_[1], 0.9); c.disc(p, 1.4 * S, A_[0], 1)
        c.disc(tip, c.px(0.04 + 0.015 * t), A_[0], 1.0)
    if f >= 12:
        t = f - 12; release_ring(c, t, 0.14, 0.16, w=1.5)
        if t <= 2:
            for yaw in (-0.24, 0.0, 0.24):                    # three arrows spreading
                head = 0.45 + 0.85 * t; tail = max(0.1, head - 0.75 - 0.3 * t)
                pts = [along_yaw(c, "bow", tail + (head - tail) * i / 10, yaw) for i in range(11)]
                c.stroke(pts, 2.6 * S, A_[2], 0.6, (0.1, 1.0, 1.0)); c.stroke(pts, 1.1 * S, A_[0], 1.0, (0.1, 0.8, 1.0))
                c.disc(along_yaw(c, "bow", head, yaw), 1.6 * S, A_[0], 1.0)


def fx_bow3(c, f):          # charged heavy shot: energy coils onto the arrow, the ground is pulled in, then a beam
    tipok = "arrow_tip" in c.d
    if 2 <= f <= 9 and tipok:
        k = env(f, 2, 9); tip = c.pt("arrow_tip"); nk = c.pt("nock")
        for s in range(2):                                    # spiral strands running up the shaft to the tip
            pts = []
            for i in range(14):
                u = i / 13; r = c.px(0.07) * (1 - u) * (0.4 + 0.6 * k)
                ang = u * 9 + s * math.pi - f * 1.6
                pts.append((nk[0] + (tip[0] - nk[0]) * u + r * math.cos(ang), nk[1] + (tip[1] - nk[1]) * u + r * math.sin(ang), tip[2]))
            c.stroke(pts, 0.9 * S, A_[1 + s], 0.6 + 0.4 * k, (0.3, 1, 0.6))
        c.disc(tip, c.px(0.08 + 0.13 * k), A_[3], 0.55)
        c.disc(tip, c.px(0.06 + 0.09 * k), A_[2], 0.8)
        c.disc(tip, c.px(0.04 + 0.05 * k), A_[1], 1.0)
        c.disc(tip, c.px(0.02 + 0.025 * k), A_[0], 1.0)
        for j in range(2):                                    # orbit rings tilted around the orb
            rr = c.px(0.16 + 0.10 * k + 0.05 * j); ang0 = f * 0.9 + j * 1.7
            pts = [(tip[0] + rr * math.cos(ang0 + s), tip[1] + rr * 0.35 * math.sin(ang0 + s) + rr * 0.25 * math.cos(ang0 + s) * (1 - 2 * j), tip[2])
                   for s in np.linspace(0, 4.4, 14)]
            c.stroke(pts, 0.9 * S, A_[1], 0.8 * k + 0.2, (0.2, 1, 0.2))
        R = rng("b3", 3)
        for i in range(10):                                   # motes drawn into the tip
            ang = R.uniform(0, TAU); d0 = c.px(0.45) * (1 - ((f * 0.37 + i / 10) % 1))
            p = (tip[0] + d0 * math.cos(ang), tip[1] + d0 * math.sin(ang), tip[2])
            q = (tip[0] + d0 * 0.72 * math.cos(ang), tip[1] + d0 * 0.72 * math.sin(ang), tip[2])
            c.seg(p, q, 0.3 * S, 0.9 * S, A_[i % 2], 0.9)
        for i in range(9):                                    # ground suction: streaks sliding in toward her feet
            ang = TAU * i / 9 + 0.3; ph = (f * 0.29 + i * 0.37) % 1; r0 = 1.05 * (1 - ph) + 0.25
            p0, p1 = c.P(math.cos(ang) * r0, math.sin(ang) * r0, 0.01), c.P(math.cos(ang) * (r0 - 0.22), math.sin(ang) * (r0 - 0.22), 0.01)
            c.seg(p0, p1, 0.4 * S, 1.2 * S, DU[i % 2] if i % 3 else A_[2], 0.8 * k + 0.2)
        if f >= 6:                                             # crackle around the over-drawn orb
            R2 = rng("b3c", f)
            for i in range(3):
                ang = R2.uniform(0, TAU); pts = [tip]; rr = c.px(0.05)
                for j in range(4):
                    rr += c.px(0.05); ang += R2.uniform(-0.6, 0.6)
                    pts.append((tip[0] + rr * math.cos(ang), tip[1] + rr * math.sin(ang), tip[2]))
                c.stroke(pts, 0.8 * S, A_[0 if i else 1], 1.0, (1, 1, 0.3))
    if f == 9 and tipok: c.star(c.pt("arrow_tip"), c.px(0.45), A_[0], 1.0, rot=0.4)
    if f >= 10:
        t = f - 10
        for j, (r0, g, w) in enumerate(((0.22, 0.24, 2.2), (0.15, 0.20, 1.6), (0.10, 0.15, 1.1))):
            release_ring(c, t - 0.5 * j, r0, g, w=w)
        if t <= 2.5:                                           # the beam, wider and longer than the teen's
            pts = [c.along("bow", 0.25 + 2.2 * i / 14) for i in range(15)]
            a = 1 - t / 3
            c.stroke(pts, 7.0 * S * a, A_[3], 0.6 * a, (0.4, 1, 1))
            c.stroke(pts, 4.6 * S * a, A_[2], 0.85 * a, (0.4, 1, 1))
            c.stroke(pts, 2.4 * S * a, A_[1], a, (0.4, 1, 1))
            c.stroke(pts, 1.1 * S, A_[0], a, (0.4, 1, 1))
            for j in range(3): aim_ring(c, "bow", 0.5 + 0.45 * j + 0.3 * t, 0.12 + 0.05 * j + 0.06 * t, A_[1], a, 1.5)
        if t <= 5:                                             # scorch line burned along the ground under the beam
            a = 1 - env(t, 3, 6)
            pts = [c.P(0.0, 0.45 + 1.6 * i / 10 * min(1, (t + 1) / 1.5), 0.005) for i in range(11)]
            c.stroke(pts, 2.2 * S, CRACK, a, (0.3, 1, 0.6)); c.stroke(pts, 0.9 * S, A_[2], a, (0.3, 1, 0.5))
        if 1 <= t <= 5:                                        # impact burst down range
            tt = t - 1; p = c.along("bow", 1.35)
            c.disc(p, c.px(0.26 + 0.16 * tt), A_[3], 0.7 * (1 - tt / 5))
            c.disc(p, c.px(0.18 + 0.10 * tt), A_[2], 0.85 * (1 - tt / 5))
            c.disc(p, c.px(0.11 + 0.05 * tt), A_[1], 1 - tt / 5)
            if tt < 2: c.disc(p, c.px(0.07), A_[0], 1)
            burst(c, p, c.px(0.25 + 0.25 * tt), A_[:2], 1 - tt / 5, 10, 0.3, 0.5, 1.4)
        if t <= 3:                                             # step-in dust at the back foot
            for i in range(6):
                c.disc(c.P(-0.25 + 0.1 * i, -0.18 - 0.08 * t, 0.04 + 0.03 * t), c.px(0.06 + 0.03 * t), DU[1 + i % 2], 0.85 * (1 - t / 4))


# ======================= wind (adult) =======================
def fx_wind1(c, f):         # tempest burst: wind spirals up around her, is pulled into her palms, blasts out in a cone
    if 1 <= f <= 8:
        k = env(f, 1, 5); a = 0.6 + 0.4 * k
        for j in range(3):                                    # rising rings around her body
            u = 0.15 + 0.5 * j + 0.15 * k; ang0 = -f * 1.2 + j * 2.1
            c.stroke(c.ring((0, 0, u), 0.55 - 0.08 * j, a0=ang0, a1=ang0 + 3.8, n=18), (1.6 - 0.3 * j) * S, W_[1 + j % 2], a, (0.1, 1, 0.2))
        R = rng("w1", 4)
        for i in range(10):                                   # leaves orbiting up
            ang = R.uniform(0, TAU) - f * 1.1; rr = R.uniform(0.4, 0.7)
            c.disc(c.P(math.cos(ang) * rr, math.sin(ang) * rr, R.uniform(0.05, 1.7) * (0.4 + 0.6 * k)), 1.2 * S, W_[i % 3], 0.9)
        if f >= 6:                                            # compressed wind between the hands
            hand = tuple((c.pt("handL")[i] + c.pt("handR")[i]) / 2 for i in range(3)); kk = env(f, 6, 8)
            swirl(c, (0, 0.30, 1.15), 0.22 - 0.08 * kk, -f * 1.5, 3, 0.0, a=1.0, w=1.2)
            c.disc(hand, c.px(0.05 + 0.03 * kk), W_[0], 0.9)
    if f >= 9:
        t = f - 9; a = 1 - env(t, 2.5, 5)
        for j in range(3):                                    # three vertical rings rushing forward
            tt = t - 0.5 * j
            if tt >= 0:
                c.stroke(c.ring((0, 0.55 + 0.38 * tt, 1.1), 0.18 + 0.16 * tt, (1, 0, 0), (0, 0, 1), n=26), (2.0 - 0.4 * j) * S, W_[j % 3], a, (1, 1, 1))
        R = rng("w1", 5)
        for i in range(12):                                   # wide gust cone
            ang = -0.75 + 1.5 * i / 11 + R.uniform(-0.08, 0.08); u = R.uniform(0.3, 1.7)
            d0 = 0.35 + 0.38 * t; d1 = d0 + 0.45 + 0.1 * t
            pts = [c.P(math.sin(ang) * (d0 + (d1 - d0) * s), math.cos(ang) * (d0 + (d1 - d0) * s), u + (u - 1.1) * 0.25 * t * s) for s in np.linspace(0, 1, 6)]
            c.stroke(pts, 1.2 * S, W_[i % 2], a, (0.1, 1.0, 0.1))
        if t < 4: dust_ring(c, (0, 0.1, 0), 0.35 + 0.25 * t, t, 9, 0.8 * (1 - t / 4), 6)


def tornado(c, base, t, a, seed, scale=1.0):
    for j in range(7):
        h = (0.08 + 0.2 * j) * scale; rad = (0.06 + 0.04 * j + 0.02 * math.sin(t + j)) * scale
        ang0 = -t * 1.8 - j * 0.7
        c.stroke(c.ring((base[0], base[1], h), rad, a0=ang0, a1=ang0 + 4.6, n=14), (1.0 + 0.12 * j) * S, W_[1 + j % 2], 0.85 * a, (0.2, 1, 0.2))
        if j % 2 == 0: c.stroke(c.ring((base[0], base[1], h + 0.07), rad * 0.8, a0=ang0 + 2.5, a1=ang0 + 4.0, n=8), 0.6 * S, W_[0], a, (0.2, 1, 0.2))
    c.stroke(c.ring((base[0], base[1], 0.02), 0.25 * scale, a0=-t * 1.6, a1=-t * 1.6 + 5.0, n=20), 1.3 * S, DU[1], 0.7 * a, (0.2, 1, 0.2))
    R = rng("tw", seed)
    for i in range(5):
        ang = R.uniform(0, TAU) - t * 1.6; h = R.uniform(0.1, 1.3) * scale
        c.disc(c.P(base[0] + math.cos(ang) * (0.1 + 0.2 * h), base[1] + math.sin(ang) * 0.18, h), 1.1 * S, DU[i % 2], a)


def fx_wind2(c, f):         # twin cyclone: wind winds around both raised hands, then two tornadoes braid forward
    if 2 <= f <= 5:
        for hn, sgn in (("handR", 1), ("handL", -1)):
            hp = c.pt(hn); rad = c.px(0.15)
            for k in range(2):
                ang0 = sgn * f * 1.4 + k * math.pi
                pts = [(hp[0] + rad * math.cos(ang0 + sgn * s), hp[1] + rad * 0.45 * math.sin(ang0 + sgn * s), hp[2]) for s in np.linspace(0, 3.4, 10)]
                c.stroke(pts, 1.2 * S, W_[k + 1], 0.9, (0.2, 1, 0.3))
    if f >= 5:
        t = f - 5; fwd = 0.6 + 0.12 * t; a = 1 - env(t, 6, 9)
        for k in (0, 1):                                      # two columns orbiting each other as they travel
            ph = t * 1.3 + k * math.pi
            tornado(c, (0.30 * math.cos(ph), fwd + 0.18 * math.sin(ph), 0), t + k, a, 6 + k, 0.92)


def blade_dir(c, ang, dist, u, rad, span, tilt, a, w=1.0):
    """Wind crescent flying out along heading ang (radians from forward, + = her left), dist metres out."""
    d = (-math.sin(ang), math.cos(ang), 0.0); side = (math.cos(ang), math.sin(ang), 0.0)
    e1 = tuple(side[i] * math.cos(tilt) + (0, 0, 1)[i] * math.sin(tilt) for i in range(3))
    C = (d[0] * dist, d[1] * dist, u)
    pts = c.ring(C, rad, e1, d, a0=math.pi / 2 - span, a1=math.pi / 2 + span, n=16)
    c.stroke(pts, 2.8 * w * S, W_[2], 0.7 * a, (0.1, 1, 0.1))
    c.stroke(pts, 1.5 * w * S, W_[1], a, (0.1, 1, 0.1))
    c.stroke(pts, 0.6 * w * S, W_[0], a, (0.1, 1, 0.1))


def fx_wind3(c, f):         # gale waltz: blades thrown all around during the spin, then a giant crossed pair forward
    if 2 <= f <= 7:
        t = f - 2
        c.stroke(c.ring((0, 0, 0.9), 0.55, a0=-t * 1.6, a1=-t * 1.6 - 4.0, n=22), 1.5 * S, W_[1], 0.8 * bell(t, 0, 1, 5), (0.1, 1, 0.2))
    for f0, ang in ((3, 2.0), (4, -2.2), (5, 0.9), (6, -0.8), (5, 3.1)):
        t = f - f0
        if 0 <= t <= 3: blade_dir(c, ang, 0.35 + 0.35 * t, 1.0, 0.40, 0.85, 0.3 * (1 if ang > 0 else -1), 1 - env(t, 1.5, 3.5))
    t = f - 9
    if 0 <= t <= 4:
        a = 1 - env(t, 3, 5)
        for tilt in (0.78, -0.78): blade_dir(c, 0.0, 0.35 + 0.36 * t, 1.0, 0.72, 1.0, tilt, a, w=1.35)
        if t <= 1.5: c.star(c.P(0, 0.45 + 0.36 * t, 1.0), c.px(0.30) * (1 - t / 2.5), W_[0], 1 - t / 2)
        R = rng("w3", 7)
        for i in range(6):
            u = R.uniform(0.4, 1.6); s0 = 0.3 + 0.36 * t - 0.3
            c.stroke([c.P(R.uniform(-0.5, 0.5), s0, u), c.P(R.uniform(-0.5, 0.5) * 0.6, s0 + 0.35, u)], 0.9 * S, W_[i % 2], a, (0.1, 1, 0.1))


# ======================= fire (adult) =======================
def fx_fire1(c, f):         # blazing comet: fire spirals into her hands, is packed white-hot at the hip, then a comet
    hand = tuple((c.pt("handL")[k] + c.pt("handR")[k]) / 2 for k in range(3))
    if 2 <= f <= 6:
        k = env(f, 2, 6); R = rng("f1", 8)
        for i in range(9):
            ang = R.uniform(0, TAU) + f * 1.2; d0 = c.px(0.38) * (1 - k * 0.7) * R.uniform(0.6, 1.0)
            c.flame((hand[0] + d0 * math.cos(ang), hand[1] + d0 * 0.6 * math.sin(ang), hand[2]), c.px(0.06), F_[1 + i % 2], 0.9)
        fireball(c, hand, c.px(0.05 + 0.06 * k), f)
        if f >= 5: c.disc(hand, c.px(0.05), F_[0], 1.0)            # white-hot core
    if 7 <= f <= 9:
        t = f - 7 + 0.5
        p = c.P(0, 0.6 + 0.45 * t, 1.05 - 0.2 * t)
        for i in range(9):                                      # long tail
            q = c.P(0.03 * math.sin(i * 1.7 + f), 0.6 + 0.45 * t - 0.1 * (i + 1), 1.05 - 0.2 * t + 0.04 * (i + 1))
            c.disc(q, c.px(0.12 - 0.011 * i), F_[1 + min(3, i // 2)], 0.95 - 0.09 * i)
        fireball(c, p, c.px(0.17), f); c.disc(p, c.px(0.07), F_[0], 1.0)
    if f >= 9:
        t = f - 9; C = (0, 1.35, 0.0)
        explosion(c, c.P(0, 1.35, 0.55), t, 1.45)
        if t < 4: c.stroke(c.ring(C, 0.3 + 0.28 * t, n=30), 2.0 * S * (1 - t / 5), F_[2], 1 - t / 4, (1, 1, 1))
        if 1 <= t <= 4: explosion(c, c.P(0.40, 1.5, 0.3), t - 1, 0.7)
        if 2 <= t <= 5: explosion(c, c.P(-0.40, 1.2, 0.3), t - 2, 0.6)


def fx_fire2(c, f):         # inferno crescent: a wall of fire dragged across her front that rolls outward
    if 2 <= f <= 4:
        fireball(c, c.pt("handR"), c.px(0.06 + 0.015 * (f - 2)), f)
    R = rng("f2", 9)
    if f >= 4:
        sweep = env(f, 4, 8)
        for row, (dist0, hs) in enumerate(((0.80, 1.0), (1.05, 0.75))):
            for i in range(10):
                u = i / 9
                if u > sweep + 0.04: continue
                age = (sweep - u) * 4 + max(0, f - 8)
                if age > 6: continue
                ang = -1.15 + 2.3 * u; dist = dist0 + 0.12 * age + 0.1 * R.random()
                p = c.P(-math.sin(ang) * dist, math.cos(ang) * dist, 0.0)
                h = c.px((0.45 + 0.3 * R.random()) * hs) * (1 - env(age, 3, 6)) * (0.6 + 0.4 * env(age, 0, 1))
                c.flame(p, h, F_[3], 0.9); c.flame(p, h * 0.68, F_[2], 1.0); c.flame(p, h * 0.38, F_[1 if age > 1 else 0], 1.0)
                if age > 3 and row == 0:
                    c.disc((p[0], p[1] - h - c.px(0.1) * (age - 3), p[2]), c.px(0.08 + 0.02 * (age - 3)), SM[i % 3], 0.7 * (1 - env(age, 3, 6)))
        if f <= 8:
            hp = c.pt("handR"); ang = -1.15 + 2.3 * sweep
            tip = c.P(-math.sin(ang) * 1.0, math.cos(ang) * 1.0, 0.2)
            c.seg(hp, tip, 2.0 * S, 6.5 * S, F_[3], 0.8); c.seg(hp, tip, 1.4 * S, 4.2 * S, F_[2], 0.9); c.seg(hp, tip, 0.7 * S, 2.0 * S, F_[0], 1.0)


def pillar(c, C, t, hmax, seed, width=1.0):
    a = 1 - env(t, 3.5, 7)
    hgt = hmax * env(t, 0, 1.3) * (1 - 0.35 * env(t, 4, 7))
    if t < 3.5: c.stroke(c.ring(C, 0.18 + 0.16 * min(t, 3), n=24), 1.8 * S, F_[2], 1 - t / 3.5, (1, 1, 1))
    R = rng("pl", seed)
    for j in range(9):
        u = j / 8; p = c.P(C[0] + 0.04 * math.sin(t * 2 + j), C[1], hgt * u)
        sz = c.px((0.45 - 0.2 * u) * width) * (0.85 + 0.3 * R.random()) * a
        c.flame(p, sz, F_[3], 0.9 * a); c.flame(p, sz * 0.7, F_[2], a); c.flame(p, sz * 0.4, F_[1 if j > 2 else 0], a)
    if t >= 3:
        for i in range(3):
            c.disc(c.P(C[0] + 0.1 * math.sin(i * 2), C[1], hgt + 0.15 * (t - 3) + 0.15 * i), c.px(0.08 + 0.03 * (t - 3)), SM[i % 3], 0.7 * a)
    for i in range(6):
        ang = TAU * i / 6 + t * 0.3; rr = 0.22 + 0.05 * t
        c.disc(c.P(C[0] + math.cos(ang) * rr, C[1] + math.sin(ang) * rr, 0.2 + 0.25 * t * R.random()), 1.0 * S, F_[1], a)


def fx_fire3(c, f):         # sunfall: a sun grows overhead, is slammed down, three pillars march away from her
    if 2 <= f <= 7:
        k = env(f, 2, 6.5)
        hand = tuple((c.pt("handL")[i] + c.pt("handR")[i]) / 2 for i in range(3))
        p = (hand[0], hand[1] - c.px(0.30 + 0.1 * k), hand[2])
        R = rng("f3", 10)
        for i in range(8):
            ang = R.uniform(0, TAU) + f; d0 = c.px(0.45) * (1 - k * 0.5)
            c.flame((p[0] + d0 * math.cos(ang), p[1] + d0 * math.sin(ang), p[2]), c.px(0.07), F_[1 + i % 2], 0.9)
        c.disc(p, c.px(0.13 + 0.14 * k), F_[4], 0.5)
        fireball(c, p, c.px(0.08 + 0.10 * k), f)
        burst(c, p, c.px(0.30 + 0.12 * k), F_[1:3], 0.7, 10, f * 0.3, 0.7, 1.0)
    C0 = (0.0, 0.75, 0.0)
    if f == 8:
        top = c.P(0, 0.1, 2.3)
        c.seg(top, c.P(*C0), 1.5 * S, 4.5 * S, F_[2], 0.8); c.seg(top, c.P(*C0), 0.7 * S, 2.2 * S, F_[0], 1.0)
    if f >= 8:
        t = f - 8
        pts = [c.P(0.0, 0.5 + 1.25 * i / 10 * env(t, 0, 2.5), 0.005) for i in range(11)]   # burning crack linking the pillars
        a = 1 - env(t, 5, 7.5)
        c.stroke(pts, 2.2 * S, CRACK, a, (1, 1, 0.5)); c.stroke(pts, 1.0 * S, F_[1], a, (1, 1, 0.5))
        for j, (dist, hmax, wd) in enumerate(((0.75, 1.15, 0.9), (1.2, 1.45, 1.0), (1.65, 1.8, 1.15))):
            tj = t - j
            if tj >= 0: pillar(c, (0.0, dist, 0.0), tj, hmax, 11 + j, wd)


# ======================= ice (adult) =======================
def frost_circle(c, rad, k, seed, a=1.0):
    """Frost spreading in a full circle around her feet; drawn as wedges so each sorts behind/in front by depth."""
    for i in range(24):
        a0, a1 = TAU * i / 24, TAU * (i + 1) / 24
        r0 = rad * k * (0.85 + 0.15 * math.sin(i * 1.9)); r1 = rad * k * (0.85 + 0.15 * math.sin((i + 1) * 1.9))
        q = [c.P(0, 0, 0), c.P(math.cos(a0) * r0, math.sin(a0) * r0, 0), c.P(math.cos(a1) * r1, math.sin(a1) * r1, 0)]
        fr = c.front(sum(p[2] for p in q[1:]) / 2)
        c.poly(q, I_[3], 0.5 * a, fr)
        q2 = [q[0]] + [(q[0][0] + (p[0] - q[0][0]) * 0.72, q[0][1] + (p[1] - q[0][1]) * 0.72, p[2]) for p in q[1:]]
        c.poly(q2, I_[2], 0.5 * a, fr)


def rim_crystal(c, ang, rr, h, w, a=1.0, crack=False):
    base = (math.cos(ang) * rr, math.sin(ang) * rr)
    side = (-math.sin(ang) * w, math.cos(ang) * w)
    p0 = c.P(base[0], base[1], 0); pl = c.P(base[0] - side[0], base[1] - side[1], 0); pr = c.P(base[0] + side[0], base[1] + side[1], 0)
    pt = c.P(base[0] * 1.04, base[1] * 1.04, h); fr = c.front(p0[2])
    c.poly([pl, pt, pr], I_[2], a, fr); c.poly([p0, pt, pr], I_[1], a, fr)
    c.poly([(p0[0] + (pt[0] - p0[0]) * 0.2, p0[1] + (pt[1] - p0[1]) * 0.2), pt, (p0[0] + (pr[0] - p0[0]) * 0.5, p0[1])], I_[0], a, fr)
    if crack:
        c.stroke([c.P(base[0], base[1], h * 0.2), c.P(base[0] * 1.02, base[1] * 1.02, h * 0.55)], 0.8 * S, CRACK, a, (1, 1, 0.5))


def fx_ice1(c, f):          # glacial domain: frost spreads in a full circle, crystals rise on the rim, all shatter outward
    if 5 <= f <= 12:
        k = env(f, 5, 9); frost_circle(c, 1.15, k, 12)
        if f >= 9: cracks(c, (0, 0, 0), 1.0 * env(f, 9, 10.5), 13, 12, 1.0, math.pi)
        for i in range(12):                                   # rim crystals rise one after another around her
            ang = TAU * i / 12 + 0.26; t = f - 6 - (i % 4) * 0.5
            if t <= 0: continue
            rim_crystal(c, ang, 1.0, (0.35 + 0.1 * (i % 3)) * env(t, 0, 1.5), 0.09, 1.0, crack=f >= 11)
        if f in (10, 11):
            for i in range(10):
                ang = TAU * i / 10; c.star(c.P(math.cos(ang) * 0.9, math.sin(ang) * 0.9, 0.05), c.px(0.06), I_[0], 0.85)
    if f >= 12:
        t = f - 12 + 0.5; a = 1 - env(t, 2.5, 4.5)
        R = rng("i1", 14)
        for i in range(28):                                   # shards thrown outward all round
            ang = TAU * i / 28 + R.uniform(-0.1, 0.1); rr = 0.95 + 0.22 * t * R.uniform(0.8, 1.3)
            h = 0.1 + R.uniform(0.3, 0.6) * t * 0.35 - 0.03 * t * t
            c.shard(c.P(math.cos(ang) * rr, math.sin(ang) * rr, max(0.02, h)), c.px(R.uniform(0.08, 0.15)), c.px(0.035), R.uniform(0, TAU) + t, I_[i % 3], a)
        if t <= 1.5:
            c.fill_ring((0, 0, 0.02), 1.0 + 0.3 * t, I_[0], 0.6 * (1 - t / 1.5), inner=0.85 + 0.3 * t)


def spike_s(c, base, h, w, a=1.0, crack=False):
    """Ice spike whose base width is measured on screen, so it keeps its body in side views too."""
    p0, pt = c.P(base[0], base[1], 0), c.P(base[0], base[1], h); ww = c.px(w)
    pl, pr = (p0[0] - ww, p0[1], p0[2]), (p0[0] + ww, p0[1], p0[2]); fr = c.front(p0[2])
    c.poly([pl, pt, pr], I_[2], a, fr); c.poly([p0, pt, pr], I_[1], a, fr)
    c.poly([(p0[0] + (pt[0] - p0[0]) * 0.2, p0[1] + (pt[1] - p0[1]) * 0.2), pt, (p0[0] + ww * 0.5, p0[1])], I_[0], a, fr)
    if crack:
        m = c.P(base[0], base[1], h * 0.5)
        c.stroke([(p0[0] - ww * 0.4, p0[1] - (p0[1] - pt[1]) * 0.15, p0[2]), m, (p0[0] + ww * 0.3, p0[1] - (p0[1] - pt[1]) * 0.75, p0[2])], 0.8 * S, CRACK, a, (1, 1, 0.5))


def fx_ice2(c, f):          # glacier rampart: two spike lines converge on the target, a giant spike bursts there
    tgt = (0.0, 1.55)
    lines = [[(sd * 0.45 * (1 - i / 5), 0.35 + (tgt[1] - 0.35) * i / 5) for i in range(5)] for sd in (-1, 1)]
    if 4 <= f <= 12:
        frost_patch(c, (0, 0.2, 0), 1.45, env(f, 4, 8), 15, 0, a=0.45)
        for L in lines:
            for i, b in enumerate(L):
                t = f - (4 + i)
                if t < 0: continue
                spike_s(c, b, (0.42 + 0.08 * i) * env(t, 0, 1.2), 0.09 + 0.015 * i, 1.0, crack=f >= 11)
                if t == 0: shatter(c, (b[0], b[1] - 0.05, 0), 0.6, 16 + i, 3, 0.1, 0.8)
        t = f - 9
        if t >= 0:                                           # the giant spike
            spike_s(c, tgt, 1.45 * env(t, 0, 1.2), 0.30, 1.0, crack=f >= 11)
            if t <= 1: c.fill_ring((tgt[0], tgt[1], 0.02), 0.30 + 0.2 * t, I_[1], 0.95 * (1 - t / 2), inner=0.18 + 0.2 * t)
            if t == 0: shatter(c, (tgt[0], tgt[1] - 0.1, 0), 0.8, 40, 6, 0.2, 1.2)
    if f >= 12:
        t = f - 12 + 0.5; a = 1 - env(t, 2, 4)
        for L in lines:
            for i, b in enumerate(L): shatter(c, (b[0], b[1] - 0.1, 0.0), t, 20 + i, 4, 0.16, 1.5, a, 1.2)
        shatter(c, (tgt[0], tgt[1] - 0.2, 0.2), t, 45, 14, 0.4, 2.2, a, 3.0)


def fx_ice3(c, f):          # frost javelins: three lances form in a fan overhead, then are hurled one after another
    slots = [(-0.40, 2.05, -0.30), (0.0, 2.25, 0.0), (0.40, 2.05, 0.30)]    # (right offset, height, launch yaw)
    for j, (r0, h0, yaw) in enumerate(slots):
        launch = 7 + j
        if 2 <= f < launch:                                  # forming / hovering, pointing down range
            k = env(f, 2 + 0.6 * j, 6); hv = 0.03 * math.sin(f * 1.3 + j)
            fwd = (-math.sin(yaw), math.cos(yaw))
            half = 0.30 * (0.35 + 0.65 * k)
            tail = c.P(r0 - fwd[0] * half * 0.8, -fwd[1] * half * 0.8, h0 + hv)
            head = c.P(r0 + fwd[0] * half, fwd[1] * half, h0 + hv - 0.05)
            lance(c, tail, head, c.px(0.05) * (0.5 + 0.5 * k))
            if k < 1:
                R = rng("i3", 21 + j)
                for i in range(5):
                    p = c.P(r0, 0, h0)
                    ang = R.uniform(0, TAU); d0 = c.px(0.35) * (1 - ((f * 0.29 + i / 5) % 1))
                    c.shard((p[0] + d0 * math.cos(ang), p[1] + d0 * math.sin(ang), p[2]), c.px(0.055), c.px(0.02), ang + math.pi / 2, I_[i % 3], 0.9)
            c.star(c.P(r0, 0.1, h0), c.px(0.06 + 0.05 * k), I_[0], 0.7, rot=f * 0.5 + j)
        t = f - launch
        if 0 <= t <= 2:                                      # in flight, dropping onto its target
            fwd = (-math.sin(yaw), math.cos(yaw))
            def at(s): d = 0.3 + 0.6 * s; return (r0 * (1 - s / 2.5) + fwd[0] * d, fwd[1] * d, h0 - (h0 - 0.4) * min(1, s / 2.2))
            tl, hd = at(max(0, t - 0.6)), at(t)
            for i in range(4):
                q = at(max(0, t - 0.6 - 0.15 * i)); c.star(c.P(*q), c.px(0.05), I_[i % 2], 0.9 - 0.18 * i)
            lance(c, c.P(*tl), c.P(*hd), c.px(0.07))
        t = f - launch - 2
        if t >= 0:                                           # impact burst
            fwd = (-math.sin(yaw), math.cos(yaw)); C = (r0 * 0.2 + fwd[0] * 1.5, fwd[1] * 1.5, 0.35); a = 1 - env(t, 2.5, 5)
            if t < 2:
                c.disc(c.P(*C), c.px(0.18 + 0.12 * t), I_[2], 0.8 * (1 - t / 2)); c.disc(c.P(*C), c.px(0.10 + 0.04 * t), I_[0], 1 - t / 2)
            R = rng("i3b", 22 + j)
            for i in range(9):
                ang = R.uniform(0, TAU); el = R.uniform(-0.2, 1.0); v = R.uniform(0.25, 0.45); tt = t + 0.3
                q = (C[0] + math.cos(ang) * math.cos(el) * v * tt, C[1] + math.sin(ang) * math.cos(el) * v * tt, max(0.01, C[2] + math.sin(el) * v * tt - 0.06 * tt * tt))
                c.shard(c.P(*q), c.px(R.uniform(0.07, 0.12)), c.px(0.03), ang + tt, I_[i % 3], a)
            frost_patch(c, (C[0], C[1] - 0.25, 0), 0.45, env(t, 0, 1), 50 + j, 4, a=a * 0.8)


EFFECTS = {"sword1": fx_sword1, "sword2": fx_sword2, "sword3": fx_sword3, "bow1": fx_bow1, "bow2": fx_bow2, "bow3": fx_bow3,
           "wind1": fx_wind1, "wind2": fx_wind2, "wind3": fx_wind3, "fire1": fx_fire1, "fire2": fx_fire2, "fire3": fx_fire3,
           "ice1": fx_ice1, "ice2": fx_ice2, "ice3": fx_ice3}


def layers(meta, anim, f, d):
    """(behind, in front) RGBA layers, CELL x CELL, for one attack frame."""
    c = FX(meta, d)
    EFFECTS[anim](c, f)
    return c.layers()
