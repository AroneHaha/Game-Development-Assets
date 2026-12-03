"""Child protagonist pixel pass: 4x renders -> crisp 128px cells.

- majority downsampling (no blended colours) with a hard alpha cutoff
- internal creases from the object-ID render (tunic over under-tunic over shorts, sash, hair, sleeves)
- 1px deep indigo-charcoal outer outline
- violet anime eyes (#8b05f2) and white brows painted at the projected eye positions
Outputs protagonist_child_sheet.png and strips/<anim>_<dir>.png (idle strips have 2 rows: breathing, looking around).
No GIFs.

usage: python ch_pixelize.py <raw_dir> <out_dir> [--test <out.png>]
"""
import glob, json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw

RAW, OUT = sys.argv[1], sys.argv[2]
TEST = "--test" in sys.argv
K = 4
OUTLINE = (30, 26, 44, 255)
ANIMS = {"idle": 8, "look": 8, "walk": 8, "run": 8}
DIRS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
BG = (58, 64, 60)
# ID groups (must match the Blender build) and their front-to-back priority for creases
# ID groups (must match build_ch.py): 1 cream tunic, 2 sleeves, 3 shorts, 4 boots, 5 sash, 6 slate under-tunic,
# 7 feather clasp, 8 silver trim and laces, 10 skin, 11 hair, 12 eyes/brows. Higher = in front.
PRIO = {3: 0.3, 6: 0.6, 1: 1, 4: 2, 2: 3, 5: 4, 7: 5, 10: 6, 11: 7}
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
    for name in ("CH_EyeLoc.L", "CH_EyeLoc.R"):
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


sh = Image.new("RGBA", (8 * N, 32 * N), (0, 0, 0, 0))
for r, (a, d) in enumerate((a, d) for a in ANIMS for d in DIRS):   # idle 0-7, look 8-15, walk 16-23, run 24-31
    sh.paste(row(a, d), (0, r * N))
sh.save(os.path.join(OUT, "protagonist_child_sheet.png"))
print("protagonist_child_sheet.png", sh.size)
for d in DIRS:
    st = Image.new("RGBA", (8 * N, 2 * N), (0, 0, 0, 0))   # idle strip: line 1 breathing, line 2 looking around
    st.paste(row("idle", d), (0, 0)); st.paste(row("look", d), (0, N))
    st.save(os.path.join(OUT, "strips", f"idle_{d}.png"))
    for a in ("walk", "run"):
        row(a, d).save(os.path.join(OUT, "strips", f"{a}_{d}.png"))
