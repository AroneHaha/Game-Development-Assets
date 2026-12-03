"""Teen attack effects: slashes, impacts, arrows and magic, drawn in 2D from world-space shapes projected with the
Blender camera affine (meta.json), so every direction shows the same effect from its own angle.

Shapes are drawn 4x supersampled, then box-downsampled, snapped to the effect palette and to a few alpha steps,
so they read as pixel art. Each shape goes on a behind-the-body or in-front layer by its depth against the chest.
Character space: r = her right, f = forward (facing), u = up, in metres; the origin is her feet anchor.
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw

S = 4                    # supersampling
CELL, BODY, OFF = 256, 192, 32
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


def fx_sword1(c, f):        # horizontal cleave: smear + a horizontal cut line across the front + sparks to her left
    sword_trail(c)
    t = f - 5
    if 0 <= t <= 2.5:
        a = 1 - t / 3
        y = 1.0
        for k, (col, w) in enumerate(((SL[2], 2.6), (SL[0], 1.2))):
            pts = [c.P(0.75 - 1.5 * i / 16, 0.62 + 0.18 * math.sin(math.pi * i / 16), y + 0.04 * t) for i in range(17)]
            c.stroke(pts, w * S * (1 + 0.3 * t), col, a, (0.05, 1.0, 0.05))
        sparks(c, rng("s1", 0), (-0.2, 0.7, 1.0), 9, t * 0.35, 1.6, (-1, 0.4, 0.1))


def fx_sword2(c, f):        # overhead chop: vertical smear, vertical flash, ground impact with ring, cracks and debris
    sword_trail(c)
    if 5 <= f <= 6:
        a = 1.0 if f == 5 else 0.6
        pts = [c.P(0.0, 0.8, 1.7 - 1.7 * i / 12) for i in range(13)]
        c.stroke(pts, 2.2 * S, SL[0], a, (0.05, 1.0, 0.6))
    t = f - 6
    if t >= 0:
        C = (0.0, 0.85, 0.0)
        for k, (col, rad, ww) in enumerate(((SL[1], 0.18 + 0.22 * t, 1.6), (DU[0], 0.12 + 0.30 * t, 1.0))):
            pts = c.ring(C, rad, n=30)
            if t < 4: c.stroke(pts, ww * S * (1 - t / 5), col, 0.9 * (1 - t / 4.5), (1, 1, 1))
        R = rng("s2", 1)
        for i in range(7):                                  # ground cracks spreading forward and out
            ang = -1.2 + 2.4 * i / 6 + R.uniform(-0.15, 0.15); ln = (0.25 + 0.35 * R.random()) * min(1, (t + 1) / 2)
            pts, x, y = [], 0.0, 0.0
            for j in range(6):
                x += math.sin(ang) * ln / 5 + R.uniform(-0.03, 0.03); y += math.cos(ang) * ln / 5
                pts.append(c.P(C[0] + x, C[1] + y, 0.0))
            pts.insert(0, c.P(*C))
            if t < 6: c.stroke(pts, 0.9 * S, CRACK, 1.0 * (1 - env(t, 3.5, 6)), (1, 0.9, 0.3))
        if t <= 2:
            c.fill_ring(C, 0.10 * (1 - t / 3) + 0.02, SP[0], 1 - t / 3)
            sparks(c, R, (0, 0.85, 0.02), 10, t * 0.12 + 0.05, 1.4, (0, 0.2, 1.0), DU, grav=2.5, size=1.6, life=0.35)
        for i in range(5):                                  # dust puffs rolling out
            ang = TAU * i / 5 + 0.4; rr = 0.2 + 0.18 * t
            p = c.P(C[0] + math.cos(ang) * rr, C[1] + math.sin(ang) * rr * 0.8, 0.05 + 0.04 * t)
            if t < 5: c.disc(p, c.px(0.07 + 0.03 * t), DU[1 + (i % 2)], 0.8 * (1 - t / 5))


def fx_sword3(c, f):        # spin + rising finisher: wide haloed smear, spin dust ring, star burst at the top
    sword_trail(c, halo=True)
    if 4 <= f <= 9:
        t = f - 4; a = bell(t, 0, 1.5, 6)
        pts = c.ring((0, 0, 0.03), 0.55 + 0.04 * t, a0=t * 1.1, a1=t * 1.1 + 4.0, n=24)
        c.stroke(pts, 1.6 * S, DU[0], 0.7 * a, (0.1, 1, 0.1))
        pts = c.ring((0, 0, 0.35), 0.62, a0=t * 1.1 + 1.0, a1=t * 1.1 + 3.6, n=22)
        c.stroke(pts, 1.2 * S, SL[1], 0.6 * a, (0.1, 1, 0.1))
    if 10 <= f <= 13:
        t = f - 10; tip = c.pt("tip")
        c.star(tip, c.px(0.35) * (1 - t / 5) + 3 * S, SL[0], 1 - t / 4.5)
        c.star(tip, c.px(0.2) * (1 - t / 5) + 2 * S, SL[1], 1 - t / 4.5, rot=math.pi / 4)
        sparks(c, rng("s3", 2), (-0.25, 0.45, 1.75), 10, t * 0.3 + 0.1, 1.5, (-0.3, 0.3, 1.0), SL, grav=0.4)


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


def fx_bow1(c, f):          # normal shot: tip glint while aiming, release ring, arrow streak
    glint(c, f, 5, 7)
    if f >= 8:
        t = f - 8; release_ring(c, t)
        if t <= 1: arrow_flight(c, t)


def fx_bow2(c, f):          # spin, kneel, special shot: purple turn ring, landing dust, spiral charge, spiral arrow
    if 1 <= f <= 5:
        t = f - 1; a = bell(t, 0, 1, 5)
        pts = c.ring((0, 0, 0.05), 0.5, a0=-t * 1.5, a1=-t * 1.5 - 3.6, n=22)
        c.stroke(pts, 1.5 * S, A_[1], 0.8 * a, (0.1, 1, 0.2))
        pts = c.ring((0, 0, 0.45), 0.42, a0=-t * 1.5 + 0.8, a1=-t * 1.5 - 2.2, n=18)
        c.stroke(pts, 1.0 * S, A_[2], 0.7 * a, (0.1, 1, 0.2))
    if 5 <= f <= 8:
        t = f - 5
        for i in range(6):
            ang = TAU * i / 6; rr = 0.18 + 0.12 * t
            c.disc(c.P(math.cos(ang) * rr, math.sin(ang) * rr, 0.04 + 0.03 * t), c.px(0.06), DU[i % 2 + 1], 0.8 * (1 - t / 4))
    if 7 <= f <= 11 and "arrow_tip" in c.d:
        t = f - 7; tip = c.pt("arrow_tip"); rad = c.px(0.16 - 0.025 * t)
        for k in range(3):
            ang = f * 1.3 + k * TAU / 3
            p = (tip[0] + rad * math.cos(ang), tip[1] + rad * 0.6 * math.sin(ang), tip[2])
            c.seg(tip if t > 3 else p, p, 0.4 * S, 1.2 * S, A_[1], 0.9)
        c.disc(tip, c.px(0.035 + 0.012 * t), A_[0], 1.0)
    if f >= 12:
        t = f - 12; release_ring(c, t, 0.12, 0.14)
        if t <= 2: arrow_flight(c, t, spiral=True, speed=1.0)


def fx_bow3(c, f):          # heavy shot: charge glow and inward particles, ground dust, shockwave, thick beam, impact
    if 4 <= f <= 9 and "arrow_tip" in c.d:
        k = (f - 4) / 5; tip = c.pt("arrow_tip")
        c.disc(tip, c.px(0.07 + 0.08 * k), A_[2], 0.7)
        c.disc(tip, c.px(0.04 + 0.05 * k), A_[1], 0.9)
        c.disc(tip, c.px(0.02 + 0.025 * k), A_[0], 1.0)
        R = rng("b3", 3)
        for i in range(8):
            ang = R.uniform(0, TAU); d0 = c.px(0.35) * (1 - ((f * 0.37 + i / 8) % 1))
            p = (tip[0] + d0 * math.cos(ang), tip[1] + d0 * math.sin(ang), tip[2])
            q = (tip[0] + d0 * 0.7 * math.cos(ang), tip[1] + d0 * 0.7 * math.sin(ang), tip[2])
            c.seg(p, q, 0.3 * S, 0.8 * S, A_[i % 2], 0.9)
        pts = c.ring((0, 0, 0.03), 0.45 - 0.05 * k, a0=f * 0.9, a1=f * 0.9 + 4.5, n=24)
        c.stroke(pts, 1.4 * S, DU[1], 0.6, (0.1, 1, 0.1))
    if f >= 10:
        t = f - 10
        release_ring(c, t, 0.18, 0.2, w=1.8)
        release_ring(c, t - 0.6, 0.12, 0.16, w=1.2)
        if t <= 2:                                          # beam straight through the cell
            pts = [c.along("bow", 0.3 + 2.0 * i / 12) for i in range(13)]
            a = 1 - t / 3
            c.stroke(pts, 4.2 * S * a, A_[2], 0.8 * a, (0.3, 1, 1))
            c.stroke(pts, 2.2 * S * a, A_[1], a, (0.3, 1, 1))
            c.stroke(pts, 1.0 * S, A_[0], a, (0.3, 1, 1))
        if 1 <= t <= 4:                                     # impact burst down range
            tt = t - 1; p = c.along("bow", 1.55)
            c.disc(p, c.px(0.18 + 0.12 * tt), A_[2], 0.8 * (1 - tt / 4))
            c.disc(p, c.px(0.11 + 0.06 * tt), A_[1], 1 - tt / 4)
            if tt < 2: c.disc(p, c.px(0.06), A_[0], 1)
            for i in range(8):
                ang = TAU * i / 8 + 0.3; d0 = c.px(0.15 + 0.2 * tt)
                c.seg((p[0] + d0 * 0.5 * math.cos(ang), p[1] + d0 * 0.5 * math.sin(ang), p[2]),
                      (p[0] + d0 * math.cos(ang), p[1] + d0 * math.sin(ang), p[2]), 1.2 * S, 0.3 * S, A_[i % 2], 1 - tt / 4)
        if t <= 3:                                          # recoil dust kicked behind her feet
            for i in range(5):
                c.disc(c.P(-0.25 + 0.12 * i, -0.15 - 0.12 * t, 0.04 + 0.03 * t), c.px(0.06 + 0.03 * t), DU[1 + i % 2], 0.8 * (1 - t / 4))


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


def fx_wind1(c, f):         # gale burst: swirl gathers and compacts on the ground ahead, then blows out in her facing
    C = (0.0, 0.95, 0.0)
    if 2 <= f <= 9:
        k = env(f, 2, 8.5)
        swirl(c, (C[0], C[1], 0.02 + 0.12 * k), 0.75 - 0.42 * k, -f * 0.9, 3, 0.35 * k, a=0.6 + 0.4 * k)
        R = rng("w1", 4)
        for i in range(8):                                   # leaves / dust pulled into the eye
            ang = R.uniform(0, TAU) - f * 0.8; rr = (0.85 - 0.5 * k) * R.uniform(0.6, 1.1)
            c.disc(c.P(C[0] + math.cos(ang) * rr, C[1] + math.sin(ang) * rr, 0.05 + R.uniform(0, 0.3) * k), 1.2 * S, W_[i % 3], 0.9)
        if f >= 6: c.fill_ring((C[0], C[1], 0.12 * k + 0.1), 0.06 + 0.04 * (f - 6), W_[0], 0.8, e1=(1, 0, 0), e2=(0, 0, 1))
    if f >= 9:
        t = f - 9; a = 1 - t / 5
        for j, rad in enumerate((0.25 + 0.35 * t, 0.15 + 0.25 * t)):
            pts = c.ring((C[0], C[1], 0.05 + 0.15 * j), rad, n=30)
            c.stroke(pts, (1.8 - 0.5 * j) * S, W_[j + 1], a, (1, 1, 1))
        R = rng("w1", 5)
        for i in range(9):                                   # gust streaks thrown forward in a cone
            ang = -0.9 + 1.8 * i / 8 + R.uniform(-0.1, 0.1); u = R.uniform(0.1, 1.0)
            d0 = 0.15 + 0.35 * t; d1 = d0 + 0.35 + 0.1 * t
            pts = [c.P(C[0] + math.sin(ang) * (d0 + (d1 - d0) * s), C[1] + math.cos(ang) * (d0 + (d1 - d0) * s) - 0.2, u + 0.05 * math.sin(s * 3))
                   for s in np.linspace(0, 1, 6)]
            c.stroke(pts, 1.1 * S, W_[i % 2], a, (0.1, 1.0, 0.1))


def fx_wind2(c, f):         # cyclone: gust around the raised hand, then a tornado column travelling forward
    if 2 <= f <= 5:
        hp = c.pt("handR"); rad = c.px(0.14)
        for k in range(2):
            ang0 = f * 1.4 + k * math.pi
            pts = [(hp[0] + rad * math.cos(ang0 + s), hp[1] + rad * 0.45 * math.sin(ang0 + s), hp[2]) for s in np.linspace(0, 3.4, 10)]
            c.stroke(pts, 1.2 * S, W_[k + 1], 0.9, (0.2, 1, 0.3))
    if f >= 5:
        t = f - 5; fwd = 0.55 + 0.11 * t; a = 1 - env(t, 6, 9)
        for j in range(7):                                   # stacked spinning rings, wider at the top
            h = 0.08 + 0.22 * j; rad = 0.07 + 0.045 * j + 0.02 * math.sin(t + j)
            sway = 0.05 * math.sin(t * 0.9 + j * 0.6)
            ang0 = -t * 1.6 - j * 0.7
            pts = c.ring((sway, fwd, h), rad, a0=ang0, a1=ang0 + 4.6, n=14)
            c.stroke(pts, (1.0 + 0.12 * j) * S, W_[1 + j % 2], 0.85 * a, (0.2, 1, 0.2))
            if j % 2 == 0:
                pts = c.ring((sway, fwd, h + 0.08), rad * 0.8, a0=ang0 + 2.5, a1=ang0 + 4.0, n=8)
                c.stroke(pts, 0.6 * S, W_[0], a, (0.2, 1, 0.2))
        pts = c.ring((0, fwd, 0.02), 0.28, a0=-t * 1.6, a1=-t * 1.6 + 5.0, n=20)
        c.stroke(pts, 1.4 * S, DU[1], 0.7 * a, (0.2, 1, 0.2))
        R = rng("w2", 6)
        for i in range(6):
            ang = R.uniform(0, TAU) - t * 1.6; h = R.uniform(0.1, 1.3)
            c.disc(c.P(math.cos(ang) * (0.12 + 0.07 * h * 3), fwd + math.sin(ang) * 0.2, h), 1.1 * S, DU[i % 2], a)


def blade(c, C, rad, span, tilt, a, w=2.0):
    """Wind crescent centred at C, flying forward; tilt rolls it about the forward axis (radians)."""
    e1 = (math.cos(tilt), 0, math.sin(tilt)); e2 = (0, 1, 0)
    pts = c.ring(C, rad, e1, e2, a0=math.pi / 2 - span, a1=math.pi / 2 + span, n=16)
    c.stroke(pts, 2.8 * S, W_[2], 0.7 * a, (0.1, 1, 0.1))
    c.stroke(pts, 1.5 * S, W_[1], a, (0.1, 1, 0.1))
    c.stroke(pts, 0.6 * S, W_[0], a, (0.1, 1, 0.1))


def fx_wind3(c, f):         # wind blades: right sweep, left sweep, then a crossed pair
    for f0, tilt, u in ((3, 0.35, 1.05), (6, -0.35, 1.0)):
        t = f - f0
        if 0 <= t <= 4: blade(c, (0, 0.25 + 0.32 * t, u), 0.45, 0.9, tilt, 1 - env(t, 2.5, 4.5))
    t = f - 9
    if 0 <= t <= 4:
        a = 1 - env(t, 3, 5)
        for tilt in (0.75, -0.75): blade(c, (0, 0.30 + 0.34 * t, 0.95), 0.5, 0.95, tilt, a, w=2.4)
        if t <= 1: c.star(c.P(0, 0.35 + 0.34 * t, 1.0), c.px(0.22), W_[0], 1 - t / 2)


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


def fx_fire1(c, f):         # fireball: gathered between the hands, released, explodes on impact
    hand = tuple((c.pt("handL")[k] + c.pt("handR")[k]) / 2 for k in range(3))
    if 2 <= f <= 6:
        k = env(f, 2, 6)
        R = rng("f1", 8)
        for i in range(7):                                   # sparks spiralling in
            ang = R.uniform(0, TAU) + f * 1.2; d0 = c.px(0.30) * (1 - k * 0.7) * R.uniform(0.6, 1.0)
            c.flame((hand[0] + d0 * math.cos(ang), hand[1] + d0 * 0.6 * math.sin(ang), hand[2]), c.px(0.05), F_[1 + i % 2], 0.9)
        fireball(c, hand, c.px(0.045 + 0.06 * k), f)
    if 7 <= f <= 8:
        t = f - 7 + 0.5
        p = c.P(0, 0.55 + 0.42 * t, 1.0 - 0.18 * t)
        for i in range(6):                                   # flame trail back to the hands
            q = c.P(0, 0.55 + 0.42 * t - 0.09 * (i + 1), 1.0 - 0.18 * t + 0.03 * (i + 1))
            c.disc(q, c.px(0.09 - 0.012 * i), F_[2 + min(2, i // 2)], 0.9 - 0.12 * i)
        fireball(c, p, c.px(0.11), f)
    if f >= 9:
        explosion(c, c.P(0, 1.30, 0.62), f - 9, 1.15)


def fx_fire2(c, f):         # flame fan: fire in the right palm, swept across the front, lingering ground flames
    if 2 <= f <= 4:
        hp = c.pt("handR"); fireball(c, hp, c.px(0.05 + 0.01 * (f - 2)), f)
    R = rng("f2", 9)
    if f >= 4:
        sweep = env(f, 4, 8)                                 # 0 = her right .. 1 = her left
        for i in range(11):
            u = i / 10
            if u > sweep + 0.05: continue
            ang = -1.0 + 2.0 * u; dist = 0.75 + 0.25 * R.random()
            age = (sweep - u) * 4 + max(0, f - 8)
            if age > 6: continue
            p = c.P(-math.sin(ang) * dist, math.cos(ang) * dist, 0.0)
            h = c.px(0.30 + 0.25 * R.random()) * (1 - env(age, 3, 6)) * (0.6 + 0.4 * env(age, 0, 1))
            c.flame(p, h, F_[3], 0.9); c.flame(p, h * 0.68, F_[2], 1.0); c.flame(p, h * 0.38, F_[1], 1.0)
            if age > 3:
                c.disc((p[0], p[1] - h - c.px(0.1) * (age - 3), p[2]), c.px(0.07 + 0.02 * (age - 3)), SM[i % 3], 0.7 * (1 - env(age, 3, 6)))
        if f <= 8:                                           # the fan stream from the palm to the leading edge
            hp = c.pt("handR"); ang = -1.0 + 2.0 * sweep
            tip = c.P(-math.sin(ang) * 0.95, math.cos(ang) * 0.95, 0.15)
            c.seg(hp, tip, 1.5 * S, 5 * S, F_[2], 0.85); c.seg(hp, tip, 0.8 * S, 2.6 * S, F_[1], 1.0)


def fx_fire3(c, f):         # meteor pillar: orb gathered overhead, slammed down, a column of fire erupts ahead
    head = c.P(0, 0.1, 2.05)
    if 3 <= f <= 7:
        k = env(f, 3, 6)
        hand = tuple((c.pt("handL")[i] + c.pt("handR")[i]) / 2 for i in range(3))
        p = (hand[0], hand[1] - c.px(0.26), hand[2])
        R = rng("f3", 10)
        for i in range(6):
            ang = R.uniform(0, TAU) + f; d0 = c.px(0.35) * (1 - k * 0.6)
            c.flame((p[0] + d0 * math.cos(ang), p[1] + d0 * math.sin(ang), p[2]), c.px(0.06), F_[1 + i % 2], 0.9)
        fireball(c, p, c.px(0.06 + 0.07 * k), f)
    C = (0.0, 1.0, 0.0)
    if f == 8:                                               # the slam: streak from overhead to the target
        c.seg(head, c.P(*C), 3 * S, 6 * S, F_[2], 0.9); c.seg(head, c.P(*C), 1.4 * S, 3 * S, F_[0], 1.0)
    if f >= 8:
        t = f - 8; a = 1 - env(t, 4, 7.5)
        pts = c.ring(C, 0.2 + 0.18 * min(t, 3), n=26)
        if t < 4: c.stroke(pts, 1.8 * S, F_[2], 1 - t / 4, (1, 1, 1))
        hgt = 1.7 * env(t, 0, 1.5) * (1 - 0.35 * env(t, 4, 7))
        R = rng("f3p", 11)
        for j in range(9):                                   # stacked flame tongues make the column
            u = j / 8; hh = hgt * u
            wob = 0.04 * math.sin(t * 2 + j)
            p = c.P(wob, C[1], hh)
            sz = c.px(0.50 - 0.22 * u) * (0.85 + 0.3 * R.random()) * a
            c.flame(p, sz, F_[3], 0.9 * a); c.flame(p, sz * 0.7, F_[2], a); c.flame(p, sz * 0.4, F_[1 if j > 2 else 0], a)
        if t >= 3:
            for i in range(4):
                c.disc(c.P(0.1 * math.sin(i * 2), C[1], hgt + 0.15 * (t - 3) + 0.15 * i), c.px(0.09 + 0.03 * (t - 3)), SM[i % 3], 0.7 * a)
        for i in range(8):
            ang = TAU * i / 8 + t * 0.3; rr = 0.25 + 0.05 * t
            c.disc(c.P(math.cos(ang) * rr, C[1] + math.sin(ang) * rr, 0.2 + 0.25 * t * R.random()), 1.0 * S, F_[1], a)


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


def fx_ice1(c, f):          # frost field: spreads ahead from the palm, cracks, then a heavy shatter
    C = (0.0, 0.35, 0.0)
    if 5 <= f <= 12:
        k = env(f, 5, 9.5)
        frost_patch(c, C, 1.15, k, 12, 14)
        if f >= 10: cracks(c, C, 1.05 * (0.6 + 0.4 * env(f, 10, 11)), 13, 8)
        if f in (11, 12):
            for i in range(8):                               # the strain line shining before it breaks
                c.star(c.P(-0.6 + 0.17 * i, 0.9, 0.05), c.px(0.05), I_[0], 0.8)
    if f >= 12:
        t = f - 12; a = 1 - env(t, 2, 4)
        shatter(c, C, t + 0.5, 14, 18, 1.1, 1.6, a)
        if t <= 1: c.fill_ring((0, 0.9, 0.02), 0.5 + 0.4 * t, I_[0], 0.6 * (1 - t), inner=0.35 + 0.4 * t)


def spike(c, base, h, w, a=1.0, crack=False):
    p0, pl, pr, pt = c.P(base[0], base[1], 0), c.P(base[0] - w, base[1], 0), c.P(base[0] + w, base[1], 0), c.P(base[0] + 0.02, base[1], h)
    fr = c.front(p0[2])
    c.poly([pl, pt, pr], I_[2], a, fr)
    c.poly([p0, pt, pr], I_[1], a, fr)
    c.poly([(p0[0] + (pt[0] - p0[0]) * 0.2, p0[1] + (pt[1] - p0[1]) * 0.2), pt, (p0[0] + (pr[0] - p0[0]) * 0.5, p0[1])], I_[0], a, fr)
    if crack:
        m = c.P(base[0], base[1], h * 0.5)
        c.stroke([c.P(base[0] - w * 0.4, base[1], h * 0.15), m, c.P(base[0] + w * 0.3, base[1], h * 0.75)], 0.8 * S, CRACK, a, (1, 1, 0.5))


def fx_ice2(c, f):          # ice spikes erupting in a line ahead, cracking, then shattering
    line = [(0.06 * ((i % 2) * 2 - 1), 0.35 + 0.25 * i) for i in range(5)]
    if 4 <= f <= 12:
        frost_patch(c, (0, 0.2, 0), 1.2, env(f, 4, 8), 15, 0, a=0.45)
        for i, b in enumerate(line):
            t = f - (4 + i)
            if t < 0: continue
            h = (0.35 + 0.08 * i) * env(t, 0, 1.2) * (1 + 0.15 * (t == 1))
            spike(c, b, h, 0.08 + 0.015 * i, 1.0, crack=f >= 11)
            if t == 0: shatter(c, (b[0], b[1] - 0.05, 0), 0.6, 16 + i, 4, 0.12, 0.8)
    if f >= 12:
        t = f - 12 + 0.5; a = 1 - env(t, 2, 4)
        for i, b in enumerate(line):
            shatter(c, (b[0], b[1] - 0.1, 0.0), t, 20 + i, 5, 0.18, 1.6, a, 1.2)


def lance(c, tail, head, w, a=1.0):
    """Ice crystal spear from tail to head (canvas points)."""
    fr = c.front((tail[2] + head[2]) / 2)
    dx, dy = head[0] - tail[0], head[1] - tail[1]; L = math.hypot(dx, dy) or 1e-6; nx, ny = -dy / L * w, dx / L * w
    mid = (tail[0] + dx * 0.7, tail[1] + dy * 0.7)
    c.poly([tail, (mid[0] + nx, mid[1] + ny), head, (mid[0] - nx, mid[1] - ny)], I_[2], a, fr)
    c.poly([tail, (mid[0] + nx, mid[1] + ny), head], I_[1], a, fr)
    c.poly([(tail[0] + dx * 0.45, tail[1] + dy * 0.45), (mid[0] + nx * 0.4, mid[1] + ny * 0.4), head], I_[0], a, fr)


def fx_ice3(c, f):          # ice lance: forms above the raised hand, thrown forward, bursts on impact
    if 2 <= f <= 6:
        k = env(f, 2, 6); hp = c.pt("handR")
        base = (hp[0], hp[1] - c.px(0.14), hp[2])
        fw = c.P(0, 0.6, 1.95); bw = c.P(0, -0.25, 1.95)
        dx, dy = fw[0] - bw[0], fw[1] - bw[1]; L = math.hypot(dx, dy) or 1; dx, dy = dx / L, dy / L
        half = c.px(0.30) * (0.35 + 0.65 * k)
        lance(c, (base[0] - dx * half * 0.8, base[1] - dy * half * 0.8, base[2]), (base[0] + dx * half, base[1] + dy * half, base[2]), c.px(0.05) * (0.5 + 0.5 * k))
        R = rng("i3", 21)
        for i in range(7):                                   # shards converging on the forming lance
            ang = R.uniform(0, TAU); d0 = c.px(0.4) * (1 - ((f * 0.29 + i / 7) % 1))
            c.shard((base[0] + d0 * math.cos(ang), base[1] + d0 * math.sin(ang), base[2]), c.px(0.06), c.px(0.02), ang + math.pi / 2, I_[i % 3], 0.9)
        c.star(base, c.px(0.08 + 0.08 * k), I_[0], 0.8, rot=f * 0.5)
    if 7 <= f <= 9:
        t = f - 7
        tail = c.P(0, 0.45 + 0.42 * t, 1.25 - 0.18 * t); head = c.P(0, 0.95 + 0.42 * t, 1.15 - 0.18 * t)
        for i in range(5):                                   # frost sparkle trail
            c.star(c.P(0.05 * math.sin(i * 2.3), 0.45 + 0.42 * t - 0.12 * i, 1.27 - 0.18 * t + 0.02 * i), c.px(0.05), I_[i % 2], 0.9 - 0.15 * i)
        lance(c, tail, head, c.px(0.07))
    if f >= 9:
        t = f - 9 + 0.3; C = (0.0, 1.45, 0.0); a = 1 - env(t, 3, 6)
        if t < 2:
            c.disc(c.P(0, 1.45, 0.75), c.px(0.22 + 0.15 * t), I_[2], 0.8 * (1 - t / 2))
            c.disc(c.P(0, 1.45, 0.75), c.px(0.12 + 0.05 * t), I_[0], 1 - t / 2)
        R = rng("i3b", 22)
        for i in range(14):                                  # shards burst out radially, then fall
            ang = R.uniform(0, TAU); el = R.uniform(-0.3, 1.0); v = R.uniform(0.25, 0.5)
            q = (math.cos(ang) * math.cos(el) * v * t, 1.45 + math.sin(ang) * math.cos(el) * v * t, 0.75 + math.sin(el) * v * t - 0.06 * t * t)
            if q[2] < 0: q = (q[0], q[1], 0.01)
            c.shard(c.P(*q), c.px(R.uniform(0.07, 0.13)), c.px(0.03), ang + t, I_[i % 3], a)
        cracks(c, (0, 1.2, 0), 0.5, 23, 6, a, 3.0)


EFFECTS = {"sword1": fx_sword1, "sword2": fx_sword2, "sword3": fx_sword3, "bow1": fx_bow1, "bow2": fx_bow2, "bow3": fx_bow3,
           "wind1": fx_wind1, "wind2": fx_wind2, "wind3": fx_wind3, "fire1": fx_fire1, "fire2": fx_fire2, "fire3": fx_fire3,
           "ice1": fx_ice1, "ice2": fx_ice2, "ice3": fx_ice3}


def layers(meta, anim, f, d):
    """(behind, in front) RGBA layers, CELL x CELL, for one attack frame."""
    c = FX(meta, d)
    EFFECTS[anim](c, f)
    return c.layers()
