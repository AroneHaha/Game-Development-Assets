"""Lieutenant Boss pixel pass: 4x renders -> crisp 128px cells.

- majority downsampling (no blended colours) with a hard alpha cutoff
- internal creases from the object-ID render (torso, arms, legs, sash layers, horns and spikes separated by a darker
  tone; crimson veins, the mana core and the eyes stay clean)
- 1px deep indigo-charcoal outer outline
- glowing eyes painted at the projected positions: two narrow horizontal ruby eyes, the vertical crimson slit third eye
  on the forehead, and a closed jagged fang line across the jaw
Base form:    python lt_pixelize.py <raw_dir> <out_dir>            -> lieutenant_boss_sheet.png + strips/idle|walk|run_<dir>.png
Morphed form: python lt_pixelize.py <raw_dir> <out_dir> --morph    -> lieutenant_boss_morphed_sheet.png + strips/idle|walk|run_<dir>.png
Both lines of each form share frame 0. No GIFs.

usage: python lt_pixelize.py <raw_dir> <out_dir> [--morph] [--test <out.png>]
"""
import glob, json, os, sys
import numpy as np
from PIL import Image

RAW, OUT = sys.argv[1], sys.argv[2]
TEST = "--test" in sys.argv
MORPH = "--morph" in sys.argv
K = 4
OUTLINE = (30, 26, 44, 255)
ANIMS = {"midle": 8, "maim": 8, "mwalk": 8, "mrun": 8} if MORPH else {"idle": 8, "coil": 8, "walk": 8, "run": 8}
LINE1, LINE2 = list(ANIMS)[:2]
SHEET = "lieutenant_boss_morphed_sheet.png" if MORPH else "lieutenant_boss_sheet.png"
DIRS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
BG = (58, 64, 60)
P = "LT_"
# ID groups (must match build_lt.py): 1 legs, 2 torso, 3 sash, 4 inner sash / loincloth, 5 arms, 6 hands, 7 spikes and
# fins, 8 crimson veins, 9 claws and fangs, 10 head, 11 horns and crest, 12 eyes, 13 morph plates, 14 mana core.
PRIO = {1: 1, 2: 2, 4: 3, 3: 3.5, 5: 4, 6: 4.5, 13: 5, 7: 5.5, 10: 6, 11: 6.5, 9: 7}
NO_CREASE = {0, 8, 12, 14}       # background, veins, eyes, core stay clean
CREASE_SKIP = (8, 12, 14)
EYE_GLOW, EYE_CORE = (255, 92, 100), (232, 30, 52)
TE_GLOW, TE_HOT, TE_RIM = (255, 86, 98), (255, 200, 196), (150, 12, 32)
SLIT, FANG = (10, 6, 14), (150, 142, 176)
EYE = 12
FACE = (10, 12, 11, 9)           # head, eyes, horns, fangs: where face paint may land
NGROUPS = 14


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
        m &= ~np.isin(ids, list(NO_CREASE)) & ~np.isin(nid, list(CREASE_SKIP))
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
    return 0 <= xx < n and 0 <= yy < n and (ids is None or ids[yy, xx] in FACE)


def paint_eyes(img, eye, n, ids=None):
    """Two narrow horizontal glowing ruby eyes: 2px (bright outer, hot inner) facing, 1px at a steep angle."""
    L, R = eye[P + "EyeLoc.L"], eye[P + "EyeLoc.R"]
    centre = (L[0] + R[0]) / 2 * n
    for name in (P + "EyeLoc.L", P + "EyeLoc.R"):
        x, y, facing = eye[name]
        if facing < 0.05:
            continue
        fx, iy = x * n, int((1 - y) * n) - 1
        if facing > 0.4:
            outer = -1 if fx < centre else 1
            x0 = int(round(fx - 0.5))
            pix = [(x0, EYE_CORE), (x0 + outer, EYE_GLOW)] if outer > 0 else [(x0, EYE_GLOW), (x0 + 1, EYE_CORE)]
        else:
            pix = [(int(fx), EYE_GLOW)]
        for xx, c in pix:
            if on_face(ids, xx, iy, n) and img[iy, xx, 3]:
                img[iy, xx, :3] = c


def paint_mouth(img, eye, n, ids=None):
    """Calm closed jagged fang slit across the lower jaw."""
    L, R = eye[P + "EyeLoc.L"], eye[P + "EyeLoc.R"]
    if max(L[2], R[2]) < 0.2:
        return
    x, y, _ = eye[P + "Mouth"]
    px, py = int(x * n), int((1 - y) * n) - 1
    front = min(L[2], R[2]) > 0.3
    pts = [(-2, 0, SLIT), (-1, 0, SLIT), (0, 0, SLIT), (1, 0, SLIT), (-1, 1, FANG), (1, 1, FANG)] if front else \
          [(0, 0, SLIT), (1 if L[2] > R[2] else -1, 0, SLIT), (0, 1, FANG)]
    for dx, dy, c in pts:
        xx, yy = px + dx, py + dy
        if on_face(ids, xx, yy, n) and img[yy, xx, 3]:
            img[yy, xx, :3] = c


def paint_third_eye(img, eye, n, ids=None):
    """Vertical crimson slit third eye between the horn crests: hot centre, dark rim when facing."""
    x, y, facing = eye[P + "ThirdEye"]
    if facing < 0.12:
        return
    px, py = int(x * n), int((1 - y) * n) - 1
    pix = [(0, -1, TE_GLOW), (0, 0, TE_HOT), (0, 1, TE_GLOW)]
    if facing > 0.45:
        pix += [(-1, 0, TE_RIM), (1, 0, TE_RIM)]
    for dx, dy, c in pix:
        xx, yy = px + dx, py + dy
        if on_face(ids, xx, yy, n) and img[yy, xx, 3]:
            img[yy, xx, :3] = c


def frame(key, eye):
    img = mode_rgb(os.path.join(RAW, key + ".png"))
    idp = os.path.join(RAW, key + "_id.png")
    ids = mode_id(idp) if os.path.exists(idp) else None
    if ids is not None:
        img = crease(img, ids)
    paint_eyes(img, eye, img.shape[0], ids)
    paint_mouth(img, eye, img.shape[0], ids)
    paint_third_eye(img, eye, img.shape[0], ids)
    img = outline(img)
    ys, xs = np.nonzero(img[..., 3] > 0)
    n = img.shape[0]
    assert xs.min() > 0 and ys.min() > 0 and xs.max() < n - 1 and ys.max() < n - 1, (key, xs.min(), xs.max(), ys.min(), ys.max())
    return Image.fromarray(img, "RGBA")


eyes = {}
for p in glob.glob(os.path.join(RAW, "eyes*.json")):
    eyes.update(json.load(open(p)))

if TEST:
    keys = sorted(k for k in eyes if k.split('_')[0] in ANIMS)
    fr = [frame(k, eyes[k]) for k in keys]
    n = fr[0].width
    row = Image.new("RGBA", (n * len(fr), n), BG + (255,))
    for i, f in enumerate(fr):
        row.alpha_composite(f, (i * n, 0))
    row.resize((row.width * 3, n * 3), Image.NEAREST).save(sys.argv[sys.argv.index("--test") + 1])
    sys.exit()

frames = {k: frame(k, eyes[k]) for k in (f"{a}_{d}_{f:02d}" for a in ANIMS for d in DIRS for f in range(ANIMS[a]))}
N = frames[f"{LINE1}_S_00"].width
os.makedirs(os.path.join(OUT, "strips"), exist_ok=True)


def row(a, d):
    st = Image.new("RGBA", (8 * N, N), (0, 0, 0, 0))
    for i in range(ANIMS[a]):
        st.paste(frames[f"{a}_{d}_{i:02d}"], (i * N, 0))
    return st


sh = Image.new("RGBA", (8 * N, len(ANIMS) * 8 * N), (0, 0, 0, 0))
for r, (a, d) in enumerate((a, d) for a in ANIMS for d in DIRS):   # idle 0-7, line 2 8-15 walk 16-23, run 24-31
    sh.paste(row(a, d), (0, r * N))
sh.save(os.path.join(OUT, SHEET))
print(SHEET, sh.size)
for d in DIRS:
    st = Image.new("RGBA", (8 * N, 2 * N), (0, 0, 0, 0))   # idle strip: line 1 breathing idle, line 2 variant
    st.paste(row(LINE1, d), (0, 0)); st.paste(row(LINE2, d), (0, N))
    st.save(os.path.join(OUT, "strips", f"idle_{d}.png"))
    for a in [a for a in ANIMS if a in ("walk", "run", "mwalk", "mrun")]:
        row(a, d).save(os.path.join(OUT, "strips", f"{a.removeprefix('m')}_{d}.png"))
