"""Protagonist pixel pass: 4x renders -> crisp 128px cells.

- nearest/majority downsampling (no blended colours) with a hard alpha cutoff
- internal creases from the object-ID render (hair/scarf/belt/limbs separated by a darker tone)
- 1px deep indigo-charcoal outer outline
- violet anime eyes painted at the projected eye positions
- white slash trails on the attack strikes (trails.json), split in front of / behind the body
Outputs sheet, attack sheet and strips (compass GIFs only with --gif).

usage: python mc_pixelize.py <raw_dir> <out_dir> [--test <out.png>] [--gif]
"""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw

RAW, OUT = sys.argv[1], sys.argv[2]
TEST = "--test" in sys.argv
K = 4
OUTLINE = (30, 26, 44, 255)
ANIMS = {"idle": 8, "walk": 8, "run": 8, "attack": 16, "attack2": 14, "attack3": 20}
NAME = {"attack": "attack1"}          # raw renders keep the old "attack" name; outputs say attack1
MS = {"idle": [110] * 8, "walk": [80] * 8, "run": [70] * 8,
      "attack": [70, 70, 70, 80, 80, 100, 120, 40, 120, 60, 70, 80, 80, 80, 80, 90],
      "attack2": [60, 60, 70, 90, 40, 110, 60, 70, 70, 80, 80, 80, 80, 90],
      "attack3": [60, 70, 70, 90, 60, 60, 70, 100, 40, 170, 70, 80, 90, 90, 90, 90, 90, 90, 100, 100]}
COMBO = [("attack", f) for f in range(11)] + [("attack2", f) for f in range(9)] + [("attack3", f) for f in range(20)]
DIRS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
BG = (58, 64, 60)
# ID groups (must match the Blender build) and their front-to-back priority for creases
PRIO = {1: 1, 3: 1, 4: 2, 2: 3, 5: 4, 6: 4, 7: 5, 9: 6, 10: 6, 11: 7}
NO_CREASE = {0, 8, 10, 12}       # background, thin silver trim, skin, eyes stay clean
# thin dark-violet lash, royal purple #8b05f2 iris, soft lilac lower highlight, white catchlight
EYE_LASH, EYE_IRIS, EYE_LOW, EYE_LIGHT = (52, 22, 82), (139, 5, 242), (196, 150, 255), (244, 240, 255)
BROW = (240, 240, 250)


def srgb(v):
    return 255 * (v * 12.92 if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055)


ID_RED = {g: srgb(g / 16.0) for g in range(1, 13)}


def blocks(a):
    n = a.shape[0] // K
    return a.reshape(n, K, n, K, -1).transpose(0, 2, 1, 3, 4).reshape(n, n, K * K, -1), n


def mode_rgb(path):
    """Most frequent opaque colour per KxK block; hard alpha if at least half the block is solid."""
    a = np.asarray(Image.open(path).convert("RGBA"))
    b, n = blocks(a)
    rgb = b[..., :3].astype(np.int64)
    key = (rgb[..., 0] << 16) | (rgb[..., 1] << 8) | rgb[..., 2]
    solid = b[..., 3] > 127
    key = np.where(solid, key, -1)
    eq = (key[..., :, None] == key[..., None, :]) & solid[..., None, :]
    counts = eq.sum(-1)
    best = np.take_along_axis(key, counts.argmax(-1)[..., None], -1)[..., 0]
    opaque = solid.sum(-1) >= (K * K) // 2
    out = np.zeros((n, n, 4), np.uint8)
    out[..., 0] = (best >> 16) & 255; out[..., 1] = (best >> 8) & 255; out[..., 2] = best & 255
    out[..., 3] = opaque * 255
    return out


def mode_id(path):
    a = np.asarray(Image.open(path).convert("RGBA"))
    b, n = blocks(a)
    red = b[..., 0].astype(np.float32); solid = b[..., 3] > 127
    groups = np.array(list(ID_RED.keys())); reds = np.array(list(ID_RED.values()))
    g = groups[np.abs(red[..., None] - reds).argmin(-1)]
    g = np.where(solid, g, 0)
    best = np.zeros((n, n), np.int64)
    cnt = np.zeros((n, n), np.int64)
    for gid in groups:
        c = (g == gid).sum(-1)
        upd = c > cnt
        best[upd] = gid; cnt[upd] = c[upd]
    return best


def crease(img, ids):
    out = img.copy()
    solid = img[..., 3] > 0
    prio = np.vectorize(lambda g: PRIO.get(int(g), 0))(ids)
    dark = np.zeros(ids.shape, bool)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        nid = np.roll(np.roll(ids, dy, 0), dx, 1)
        npr = np.roll(np.roll(prio, dy, 0), dx, 1)
        m = solid & (nid != ids) & (nid != 0) & (npr > prio)
        m &= ~np.isin(ids, list(NO_CREASE)) & ~np.isin(nid, [8, 12])
        dark |= m
    c = out[..., :3].astype(np.float32)
    c[dark] = c[dark] * np.array([0.66, 0.64, 0.76])
    out[..., :3] = c.astype(np.uint8)
    return out


def outline(img):
    out = img.copy()
    solid = img[..., 3] > 0
    ring = np.zeros_like(solid)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        ring |= np.roll(np.roll(solid, dy, 0), dx, 1)
    ring &= ~solid
    out[ring] = OUTLINE
    return out


def paint_eyes(img, eye, n, ids=None):
    for name in ("MC_EyeLoc.L", "MC_EyeLoc.R"):
        x, y, facing = eye[name]
        if facing < 0.05:
            continue
        fx, iy = x * n, int((1 - y) * n) - 1
        w = 2 if facing > 0.4 else 1        # profile / far eye gets a narrower eye
        x0 = int(round(fx - 1)) if w == 2 else int(fx)
        # the profile / far eye only when it actually sits on visible face (skin or eye), not behind hair
        if w == 1 and ids is not None and not (0 <= iy + 1 < n and 0 <= x0 < n and ids[iy + 1, x0] in (10, 12)):
            continue
        for dx in range(w):
            # thin violet lash, bright lilac iris with a highlight, lightest at the bottom (no under-eye shadow)
            rows = ((0, EYE_LASH), (1, EYE_LIGHT if dx == 0 and w == 2 else EYE_IRIS), (2, EYE_LOW))
            for dy, col in rows:
                xx, yy = x0 + dx, iy + dy
                if 0 <= xx < n and 0 <= yy < n and img[yy, xx, 3]:
                    img[yy, xx, :3] = col
            xx, yy = x0 + dx, iy - 2   # white brow, only where it sits on skin (bangs already read white)
            if 0 <= xx < n and 0 <= yy < n and img[yy, xx, 3] and (ids is None or ids[yy, xx] == 10):
                img[yy, xx, :3] = BROW


def trail_layers(tr, n):
    """Tapered white crescent along the projected strike path -> (behind, in-front) RGBA layers."""
    S = 4; W = n * S
    pts = [(x * W, (1 - y) * W, dz) for x, y, dz in tr["pts"]]
    m = len(pts)
    lay = {True: Image.new("L", (W, W), 0), False: Image.new("L", (W, W), 0)}
    dr = {k: ImageDraw.Draw(v) for k, v in lay.items()}
    passes = [(1.8, 0.40), (1.0, 1.0)] if tr["w"] > 4 else [(1.0, 1.0)]    # the finisher gets a soft halo
    for wk, ak in passes:
        for i in range(m - 1):
            u0, u1 = i / (m - 1), (i + 1) / (m - 1)
            (x0, y0, z0), (x1, y1, z1) = pts[i], pts[i + 1]
            L = math.hypot(x1 - x0, y1 - y0) or 1e-6
            nx, ny = -(y1 - y0) / L, (x1 - x0) / L
            w0, w1 = (S * tr["w"] * wk / 2 * u ** 0.6 * (1 - 0.55 * u ** 6) for u in (u0, u1))
            a = int(255 * tr["a"] * ak * tr["fade"] * (0.35 + 0.65 * u1))
            d = dr[(z0 + z1) / 2 < 0]                                       # nearer the camera than the shoulders
            d.polygon([(x0 + nx * w0, y0 + ny * w0), (x1 + nx * w1, y1 + ny * w1),
                       (x1 - nx * w1, y1 - ny * w1), (x0 - nx * w0, y0 - ny * w0)], fill=a)
            d.ellipse([x1 - w1, y1 - w1, x1 + w1, y1 + w1], fill=a)
    out = []
    for front in (False, True):
        al = np.asarray(lay[front].resize((n, n), Image.BOX)).astype(np.int32)
        al = np.where(al < 40, 0, np.minimum(255, np.round(al / 64) * 64)).astype(np.uint8)   # few crisp alpha steps
        rgba = np.zeros((n, n, 4), np.uint8); rgba[..., :3] = 255; rgba[..., 3] = al
        out.append(Image.fromarray(rgba, "RGBA"))
    return out


def frame(key, eye):
    img = mode_rgb(os.path.join(RAW, key + ".png"))
    idp = os.path.join(RAW, key + "_id.png")
    ids = mode_id(idp) if os.path.exists(idp) else None
    if ids is not None:
        img = crease(img, ids)
    paint_eyes(img, eye, img.shape[0], ids)
    img = outline(img)
    a = img[..., 3] > 0
    ys, xs = np.nonzero(a)
    n = img.shape[0]
    assert xs.min() > 0 and ys.min() > 0 and xs.max() < n - 1 and ys.max() < n - 1, (key, xs.min(), xs.max(), ys.min(), ys.max())
    im = Image.fromarray(img, "RGBA")
    if key in trails:
        back, front = trail_layers(trails[key], n)
        im = Image.alpha_composite(Image.alpha_composite(back, im), front)
    return im


eyes = json.load(open(os.path.join(RAW, "eyes.json")))
tp = os.path.join(RAW, "trails.json")
trails = json.load(open(tp)) if os.path.exists(tp) else {}

if TEST:
    keys = sorted(eyes)
    fr = [frame(k, eyes[k]) for k in keys]
    n = fr[0].width
    row = Image.new("RGBA", (n * len(fr), n), BG + (255,))
    for i, f in enumerate(fr):
        row.alpha_composite(f, (i * n, 0))
    row.resize((row.width * 3, n * 3), Image.NEAREST).save(sys.argv[sys.argv.index("--test") + 1])
    sys.exit()

frames = {k: frame(k, eyes[k]) for k in (f"{a}_{d}_{f:02d}" for a in ANIMS for d in DIRS for f in range(ANIMS[a]))}
N = frames["idle_S_00"].width
os.makedirs(os.path.join(OUT, "strips"), exist_ok=True)


def sheet(anims, path):
    cols = max(ANIMS[a] for a in anims)
    rows = [(a, d) for a in anims for d in DIRS]
    sh = Image.new("RGBA", (cols * N, len(rows) * N), (0, 0, 0, 0))
    for r, (a, d) in enumerate(rows):
        for i in range(ANIMS[a]):
            sh.paste(frames[f"{a}_{d}_{i:02d}"], (i * N, r * N))
    sh.save(path)
    print(os.path.basename(path), sh.size)


sheet(["idle", "walk", "run"], os.path.join(OUT, "protagonist_sheet.png"))
sheet(["attack", "attack2", "attack3"], os.path.join(OUT, "protagonist_attack_sheet.png"))
for a in ANIMS:
    for d in DIRS:
        st = Image.new("RGBA", (ANIMS[a] * N, N), (0, 0, 0, 0))
        for i in range(ANIMS[a]):
            st.paste(frames[f"{a}_{d}_{i:02d}"], (i * N, 0))
        st.save(os.path.join(OUT, "strips", f"{NAME.get(a, a)}_{d}.png"))

if "--gif" not in sys.argv:   # previews are opt-in
    sys.exit()

FEET = tuple(json.load(open(os.path.join(RAW, "meta.json")))["feet_px"])
CELL = {"NW": (0, 0), "N": (1, 0), "NE": (2, 0), "W": (0, 1), "E": (2, 1), "SW": (0, 2), "S": (1, 2), "SE": (2, 2)}
SC = 2


def tile(fr):
    t = Image.new("RGBA", (N, N), BG + (255,))
    sh = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([FEET[0] - 15, FEET[1] - 5, FEET[0] + 15, FEET[1] + 5], fill=(0, 0, 0, 70))
    t.alpha_composite(sh); t.alpha_composite(fr)
    return t


def loop(a, times):
    return [(a, i) for _ in range(times) for i in range(ANIMS[a])]


def gif(seq, path):
    out, durs = [], []
    for a, i in seq:
        c = Image.new("RGBA", (3 * N, 3 * N), BG + (255,))
        for d, (cx, cy) in CELL.items():
            c.paste(tile(frames[f"{a}_{d}_{i:02d}"]), (cx * N, cy * N))
        out.append(c.resize((3 * N * SC, 3 * N * SC), Image.NEAREST))
        durs.append(MS[a][i])
    picks = out[:: max(1, len(out) // 8)]
    mont = Image.new("RGB", (out[0].width, out[0].height * len(picks)))
    for i, g in enumerate(picks):
        mont.paste(g.convert("RGB"), (0, i * out[0].height))
    pal = mont.quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    q = [g.convert("RGB").quantize(palette=pal, dither=Image.Dither.NONE) for g in out]
    q[0].save(path, save_all=True, append_images=q[1:], duration=durs, loop=0, disposal=1, optimize=True)
    print(os.path.basename(path), len(q), q[0].size)


gif(loop("idle", 2) + loop("walk", 3) + loop("run", 4), os.path.join(OUT, "preview_hd.gif"))
gif(loop("walk", 2) + COMBO + loop("idle", 1) + COMBO + loop("idle", 1), os.path.join(OUT, "preview_combo.gif"))
