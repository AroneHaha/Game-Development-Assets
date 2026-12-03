"""Teen protagonist pixel pass: 4x renders -> crisp pixel cells, plus the attack effects (tn_fx.py).

- base anims (idle, walk, run) and the held-weapon loops (sword_/bow_ idle, walk, run): 512 px renders -> 128x128 cells,
  feet anchor (64, 97); held loops go to protagonist_teen_sword_sheet.png / protagonist_teen_bow_sheet.png
- only what is in <raw_dir> is built, so parts can be rendered and rebuilt separately
- attacks: 768 px renders -> 192 px body, pasted at (32, 32) into 256x256 cells, feet anchor (128, 161);
  effects are drawn on top / behind the body by depth
- same rules as the protagonist: majority-colour downsample, hard alpha, ID creases, 1 px outline, painted eyes

usage: python tn_pixelize.py <raw_dir> <out_dir> [--only anim,anim] [--test <out.png> <anim> <dirs,> [frames,]]
"""
import glob, json, os, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tn_fx

RAW, OUT = sys.argv[1], sys.argv[2]
K = 4
OUTLINE = (30, 26, 44, 255)
DIRS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
BASE = ["idle", "walk", "run"]
HELD = {w: [f"{w}_{b}" for b in BASE] for w in ("sword", "bow")}
CELL128 = BASE + [a for v in HELD.values() for a in v]
# output folder and file name per attack
ATTACK_OUT = {
    "sword1": ("sword", "sword1_horizontal_cleave"), "sword2": ("sword", "sword2_vertical_chop"),
    "sword3": ("sword", "sword3_spin_rising_slash"),
    "bow1": ("bow", "bow1_normal_shot"), "bow2": ("bow", "bow2_spin_kneel_shot"), "bow3": ("bow", "bow3_heavy_shot"),
    "wind1": ("magic/wind", "wind1_gale_burst"), "wind2": ("magic/wind", "wind2_cyclone"), "wind3": ("magic/wind", "wind3_wind_blades"),
    "fire1": ("magic/fire", "fire1_fireball"), "fire2": ("magic/fire", "fire2_flame_fan"), "fire3": ("magic/fire", "fire3_meteor_pillar"),
    "ice1": ("magic/ice", "ice1_frost_field"), "ice2": ("magic/ice", "ice2_ice_spikes"), "ice3": ("magic/ice", "ice3_ice_lance"),
}
PRIO = {1: 1, 3: 1, 4: 2, 2: 3, 5: 4, 6: 4, 7: 5, 9: 6, 10: 6, 11: 7}
NO_CREASE = {0, 8, 10, 12}
EYE_LASH, EYE_IRIS, EYE_LOW, EYE_LIGHT = (52, 22, 82), (139, 5, 242), (196, 150, 255), (244, 240, 255)
BROW = (240, 240, 250)


def srgb(v):
    return 255 * (v * 12.92 if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055)


ID_RED = {g: srgb(g / 16.0) for g in range(1, 13)}


def blocks(a):
    n = a.shape[0] // K
    return a.reshape(n, K, n, K, -1).transpose(0, 2, 1, 3, 4).reshape(n, n, K * K, -1), n


def mode_rgb(path):
    a = np.asarray(Image.open(path).convert("RGBA"))
    b, n = blocks(a)
    rgb = b[..., :3].astype(np.int64)
    key = (rgb[..., 0] << 16) | (rgb[..., 1] << 8) | rgb[..., 2]
    solid = b[..., 3] > 127
    key = np.where(solid, key, -1)
    eq = (key[..., :, None] == key[..., None, :]) & solid[..., None, :]
    best = np.take_along_axis(key, eq.sum(-1).argmax(-1)[..., None], -1)[..., 0]
    out = np.zeros((n, n, 4), np.uint8)
    out[..., 0] = (best >> 16) & 255; out[..., 1] = (best >> 8) & 255; out[..., 2] = best & 255
    out[..., 3] = (solid.sum(-1) >= (K * K) // 2) * 255
    return out


def mode_id(path):
    a = np.asarray(Image.open(path).convert("RGBA"))
    b, n = blocks(a)
    red = b[..., 0].astype(np.float32); solid = b[..., 3] > 127
    groups = np.array(list(ID_RED.keys())); reds = np.array(list(ID_RED.values()))
    g = np.where(solid, groups[np.abs(red[..., None] - reds).argmin(-1)], 0)
    best = np.zeros((n, n), np.int64); cnt = np.zeros((n, n), np.int64)
    for gid in groups:
        c = (g == gid).sum(-1); upd = c > cnt
        best[upd] = gid; cnt[upd] = c[upd]
    return best


def crease(img, ids):
    out = img.copy(); solid = img[..., 3] > 0
    prio = np.vectorize(lambda g: PRIO.get(int(g), 0))(ids)
    dark = np.zeros(ids.shape, bool)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        nid = np.roll(np.roll(ids, dy, 0), dx, 1); npr = np.roll(np.roll(prio, dy, 0), dx, 1)
        m = solid & (nid != ids) & (nid != 0) & (npr > prio)
        m &= ~np.isin(ids, list(NO_CREASE)) & ~np.isin(nid, [8, 12])
        dark |= m
    c = out[..., :3].astype(np.float32); c[dark] = c[dark] * np.array([0.66, 0.64, 0.76])
    out[..., :3] = c.astype(np.uint8)
    return out


def outline(img):
    out = img.copy(); solid = img[..., 3] > 0
    ring = np.zeros_like(solid)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        ring |= np.roll(np.roll(solid, dy, 0), dx, 1)
    out[ring & ~solid] = OUTLINE
    return out


def paint_eyes(img, eye, n, ids=None):
    for name in ("TN_EyeLoc.L", "TN_EyeLoc.R"):
        x, y, facing = eye[name]
        if facing < 0.05: continue
        fx, iy = x * n, int((1 - y) * n) - 1
        w = 2 if facing > 0.4 else 1
        x0 = int(round(fx - 1)) if w == 2 else int(fx)
        if w == 1 and ids is not None and not (0 <= iy + 1 < n and 0 <= x0 < n and ids[iy + 1, x0] in (10, 12)): continue
        for dx in range(w):
            for dy, col in ((0, EYE_LASH), (1, EYE_LIGHT if dx == 0 and w == 2 else EYE_IRIS), (2, EYE_LOW)):
                xx, yy = x0 + dx, iy + dy
                if 0 <= xx < n and 0 <= yy < n and img[yy, xx, 3]: img[yy, xx, :3] = col
            xx, yy = x0 + dx, iy - 2
            if 0 <= xx < n and 0 <= yy < n and img[yy, xx, 3] and (ids is None or ids[yy, xx] == 10): img[yy, xx, :3] = BROW


def body(key):
    img = mode_rgb(os.path.join(RAW, key + ".png"))
    idp = os.path.join(RAW, key + "_id.png")
    ids = mode_id(idp) if os.path.exists(idp) else None
    if ids is not None: img = crease(img, ids)
    paint_eyes(img, eyes[key], img.shape[0], ids)
    img = outline(img)
    ys, xs = np.nonzero(img[..., 3]); n = img.shape[0]
    assert xs.min() > 0 and ys.min() > 0 and xs.max() < n - 1 and ys.max() < n - 1, (key, xs.min(), xs.max(), ys.min(), ys.max())
    return Image.fromarray(img, "RGBA")


def frame(anim, d, f):
    key = f"{anim}_{d}_{f:02d}"
    im = body(key)
    if anim in CELL128: return im
    cell = Image.new("RGBA", (tn_fx.CELL, tn_fx.CELL), (0, 0, 0, 0))
    cell.paste(im, (tn_fx.OFF, tn_fx.OFF))
    back, front = tn_fx.layers(META, anim, f, fxd[key])
    return Image.alpha_composite(Image.alpha_composite(back, cell), front)


def load(prefix):
    out = {}
    for p in glob.glob(os.path.join(RAW, prefix + "_*.json")): out.update(json.load(open(p)))
    return out


eyes, fxd = load("eyes"), load("fx")
mj = json.load(open(os.path.join(RAW, "meta.json"))); META, ANIMS = mj["meta"], mj["anims"]

if "--test" in sys.argv:
    i = sys.argv.index("--test"); out, anim, dirs = sys.argv[i + 1], sys.argv[i + 2], sys.argv[i + 3].split(",")
    frs = [int(x) for x in sys.argv[i + 4].split(",")] if len(sys.argv) > i + 4 else list(range(ANIMS[anim]))
    tiles = [frame(anim, d, f) for d in dirs for f in frs if f"{anim}_{d}_{f:02d}" in eyes]
    n = tiles[0].width; cols = len(frs)
    sh = Image.new("RGBA", (n * cols, n * ((len(tiles) + cols - 1) // cols)), (58, 64, 60, 255))
    for k, t in enumerate(tiles): sh.alpha_composite(t, ((k % cols) * n, (k // cols) * n))
    sh.resize((sh.width * 2, sh.height * 2), Image.NEAREST).save(out)
    sys.exit()

only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else list(ANIMS)


def write(anims, sheet_path, strip_dir, strip_name):
    frames = {(a, d, f): frame(a, d, f) for a in anims for d in DIRS for f in range(ANIMS[a])}
    n = next(iter(frames.values())).width
    cols = max(ANIMS[a] for a in anims); rows = [(a, d) for a in anims for d in DIRS]
    sh = Image.new("RGBA", (cols * n, len(rows) * n), (0, 0, 0, 0))
    for r, (a, d) in enumerate(rows):
        st = Image.new("RGBA", (ANIMS[a] * n, n), (0, 0, 0, 0))
        for f in range(ANIMS[a]):
            sh.paste(frames[(a, d, f)], (f * n, r * n)); st.paste(frames[(a, d, f)], (f * n, 0))
        os.makedirs(strip_dir, exist_ok=True)
        st.save(os.path.join(strip_dir, f"{strip_name(a)}_{d}.png"))
    sh.save(sheet_path); print(os.path.relpath(sheet_path, OUT), sh.size)


def have(a): return f"{a}_N_00" in eyes


if any(a in only for a in BASE) and all(have(a) for a in BASE):
    write(BASE, os.path.join(OUT, "protagonist_teen_sheet.png"), os.path.join(OUT, "strips"), lambda a: a)
for w, anims in HELD.items():
    if any(a in only for a in anims) and all(have(a) for a in anims):
        write(anims, os.path.join(OUT, f"protagonist_teen_{w}_sheet.png"), os.path.join(OUT, "strips"), lambda a: a)
for a, (folder, name) in ATTACK_OUT.items():
    if a not in only or not have(a): continue
    base = os.path.join(OUT, "attacks", *folder.split("/"))
    os.makedirs(base, exist_ok=True)
    write([a], os.path.join(base, name + "_sheet.png"), os.path.join(base, "strips"), lambda _a, name=name: name)
