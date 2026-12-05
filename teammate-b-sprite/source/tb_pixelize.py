"""Teammate B pixel pass: 4x renders -> crisp 128px cells.

- majority downsampling (no blended colours) with a hard alpha cutoff
- internal creases from the object-ID render (tunic, sleeves, slate yoke and piping, belt gear separated by a darker tone)
- 1px deep indigo-charcoal outer outline
- eyes painted at the projected eye positions: dark lash, white sclera, olive-hazel iris, dark-brown brows, and thin
  round wire spectacles (a rim pixel beside and under each eye, joined by a bridge); the vials keep their bright colours
Outputs teammate_b_sheet.png (idle, observe idle, walk, run) and strips/idle_<dir>.png (2 lines),
walk_<dir>.png and run_<dir>.png. No GIFs.

usage: python tb_pixelize.py <raw_dir> <out_dir> [--test <out.png>]
"""
import glob, json, os, sys
import numpy as np
from PIL import Image

RAW, OUT = sys.argv[1], sys.argv[2]
TEST = "--test" in sys.argv
K = 4
OUTLINE = (30, 26, 44, 255)
ANIMS = {"idle": 8, "observe": 8, "walk": 8, "run": 8}
DIRS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
BG = (58, 64, 60)
P = "TB_"
SHEET = "teammate_b_sheet.png"
# ID groups (must match build_tb.py): 1 olive tunic, 2 cream sleeves, 3 trousers, 4 boots, 5 leather (belt, strap, pouches,
# buckler band), 6 slate yoke and piping, 7 amber vials, 8 thin trim (laces, corks, buckles), 9 green vials, 10 skin,
# 11 hair, 12 eyes/brows, 13 parchment scrolls. Higher = in front.
PRIO = {3: 1, 4: 2, 2: 2.5, 1: 3, 6: 3.5, 5: 4, 13: 4.2, 7: 4.5, 9: 4.5, 11: 7}
NO_CREASE = {0, 7, 8, 9, 10, 12}     # background, vials, trim, skin, eyes stay clean
EYE_LASH, EYE_SCLERA, EYE_IRIS = (34, 24, 20), (246, 246, 242), (104, 124, 46)
BROW = (40, 27, 22)
FRAME = (62, 54, 54)                 # thin dark wire rim
SKIN, EYE, HAIR = 10, 12, 11
NGROUPS = 13


def srgb(v):
    return 255 * (v * 12.92 if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055)


ID_RED = {g: srgb(g / 16.0) for g in range(1, NGROUPS + 1)}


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


def on_face(ids, xx, yy, n):
    return 0 <= xx < n and 0 <= yy < n and (ids is None or ids[yy, xx] in (SKIN, EYE))


def paint_eyes(img, eye, n, ids=None):
    L, R = eye[P + "EyeLoc.L"], eye[P + "EyeLoc.R"]
    centre = (L[0] + R[0]) / 2 * n

    def put(xx, yy, c):
        if 0 <= xx < n and 0 <= yy < n and img[yy, xx, 3]:
            img[yy, xx, :3] = c
    boxes = []
    for name in (P + "EyeLoc.L", P + "EyeLoc.R"):
        x, y, facing = eye[name]
        if facing < 0.05:
            continue
        fx, iy = x * n, int((1 - y) * n) - 1
        w = 2 if facing > 0.4 else 1        # profile / far eye gets a narrower eye
        x0 = int(round(fx - 1)) if w == 2 else int(fx)
        if w == 1 and not on_face(ids, x0, iy + 1, n):
            continue
        outer = 0 if fx < centre else 1     # sclera on the outer side, iris toward the nose
        for dx in range(w):
            xx = x0 + dx
            put(xx, iy, EYE_LASH)
            put(xx, iy + 1, EYE_IRIS if (w == 1 or dx != outer) else EYE_SCLERA)
            if on_face(ids, xx, iy - 2, n): put(xx, iy - 2, BROW)
        boxes.append((x0, w, iy, outer))
    # round wire spectacles: rim pixel at the outer edge of each eye and a rim row under it, bridge between the lenses
    for x0, w, iy, outer in boxes:
        side = x0 - 1 if outer == 0 else x0 + w
        if 0 <= side < n and ids is not None and ids[iy + 1, side] in (SKIN, EYE, HAIR):
            put(side, iy + 1, FRAME)
        for dx in range(w):
            if on_face(ids, x0 + dx, iy + 2, n): put(x0 + dx, iy + 2, FRAME)
    if len(boxes) == 2:
        (a0, aw, ay, _), (b0, bw, by, _) = sorted(boxes)
        for xx in range(a0 + aw, b0):
            if on_face(ids, xx, min(ay, by) + 1, n): put(xx, min(ay, by) + 1, FRAME)


def frame(key, eye):
    img = mode_rgb(os.path.join(RAW, key + ".png"))
    idp = os.path.join(RAW, key + "_id.png")
    ids = mode_id(idp) if os.path.exists(idp) else None
    if ids is not None:
        img = crease(img, ids)
    paint_eyes(img, eye, img.shape[0], ids)
    img = outline(img)
    ys, xs = np.nonzero(img[..., 3] > 0)
    n = img.shape[0]
    assert xs.min() > 0 and ys.min() > 0 and xs.max() < n - 1 and ys.max() < n - 1, (key, xs.min(), xs.max(), ys.min(), ys.max())
    return Image.fromarray(img, "RGBA")


eyes = {}
for p in glob.glob(os.path.join(RAW, "eyes*.json")):
    eyes.update(json.load(open(p)))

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


def row(a, d):
    st = Image.new("RGBA", (8 * N, N), (0, 0, 0, 0))
    for i in range(ANIMS[a]):
        st.paste(frames[f"{a}_{d}_{i:02d}"], (i * N, 0))
    return st


A1, A2 = list(ANIMS)[:2]
sh = Image.new("RGBA", (8 * N, 32 * N), (0, 0, 0, 0))
for r, (a, d) in enumerate((a, d) for a in ANIMS for d in DIRS):   # idle lines 0-7 and 8-15, walk 16-23, run 24-31
    sh.paste(row(a, d), (0, r * N))
sh.save(os.path.join(OUT, SHEET))
print(SHEET, sh.size)
for d in DIRS:
    st = Image.new("RGBA", (8 * N, 2 * N), (0, 0, 0, 0))   # idle strip: line 1 breathing idle, line 2 the idle variant
    st.paste(row(A1, d), (0, 0)); st.paste(row(A2, d), (0, N))
    st.save(os.path.join(OUT, "strips", f"idle_{d}.png"))
    for a in ("walk", "run"):
        row(a, d).save(os.path.join(OUT, "strips", f"{a}_{d}.png"))
