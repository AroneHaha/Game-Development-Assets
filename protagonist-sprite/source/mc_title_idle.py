"""Title-screen floating idle for the adult MC, made from the 2D key art.

Usage: python mc_title_idle.py [scale]   (default 0.5 -> ../title/mc_title_idle.gif + _sheet.png)
Cuts the white background, then warps the art per frame (framing kept as in the art,
bottom cut pinned to the frame edge): travelling waves through the hair and the coat tail (amplitude
grows with distance from the rigid head/torso), hair tips trailing a slow virtual bob,
and breathing (shoulders/head rise, chest widens) twice per loop.
"""
import sys, os
from collections import deque
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "title_art.webp")
OUT = os.path.join(HERE, "..", "title", "mc_title_idle.gif")
FPS, SECONDS = 20, 7.0          # 20 fps: same "not too smooth" feel as the 21 fps sprites
N = int(FPS * SECONDS)
PAD = 40                        # room for the hair flutter (top/left/right)

# Rigid core (face, torso, arms, hands) in source pixels; everything else may move.
CORE = [(670, 30), (800, 20), (920, 60), (1010, 200), (1020, 330), (1080, 450), (1110, 560),
        (1090, 700), (1110, 900), (1180, 1040), (1216, 1293), (570, 1293), (560, 1100),
        (540, 1050), (540, 840), (578, 700), (585, 560), (600, 430), (680, 330), (720, 290),
        (700, 200), (680, 120)]


def cutout(rgb):
    """Flood-fill near-white from the border; unmix the white fringe on the edge band."""
    a = np.asarray(rgb).astype(np.float32)
    cand = (a.min(2) > 232) & (a.max(2) - a.min(2) < 18)
    m = Image.fromarray((cand * 255).astype(np.uint8)).copy()  # copy: floodfill on an array-backed image is lost
    w, h = m.size
    for x, y in [(x, 0) for x in range(w)] + [(x, h - 1) for x in range(w)] + \
                [(0, y) for y in range(h)] + [(w - 1, y) for y in range(h)]:
        if m.getpixel((x, y)) == 255:
            ImageDraw.floodfill(m, (x, y), 128)
    bg = np.asarray(m) == 128  # copy below: asarray of a PIL image is read-only
    bg = bg.copy()
    # closed-in gaps (hair loops, arm/torso, neck) are neutral pure white; hair highlights are warm
    left = cand & ~bg
    for y0, x0 in np.argwhere(left):
        if not left[y0, x0]:
            continue
        q, pts = deque([(y0, x0)]), []
        left[y0, x0] = False
        while q:
            y, x = q.popleft(); pts.append((y, x))
            for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= yy < h and 0 <= xx < w and left[yy, xx]:
                    left[yy, xx] = False; q.append((yy, xx))
        if len(pts) > 300:
            pi = np.array(pts); mc = a[pi[:, 0], pi[:, 1]].mean(0)
            if mc[0] - mc[2] < 3 and mc[1] > 250:
                bg[pi[:, 0], pi[:, 1]] = True
    band = np.asarray(Image.fromarray((bg * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))) > 0
    band &= ~bg
    alpha = np.where(bg, 0.0, 1.0)
    # edge pixels: alpha from how far they are from white, colour un-premultiplied
    ea = np.clip((255 - a.min(2)) / 90.0, 0, 1)
    alpha = np.where(band, ea, alpha)
    safe = np.maximum(alpha, 1e-3)[..., None]
    col = np.clip((a - (1 - alpha[..., None]) * 255) / safe, 0, 255)
    col = np.where(band[..., None], col, a)
    return col, alpha


def seg_dist(px, py, poly):
    d = np.full(px.shape, np.inf, np.float32)
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        vx, vy = x1 - x0, y1 - y0
        t = np.clip(((px - x0) * vx + (py - y0) * vy) / (vx * vx + vy * vy), 0, 1)
        d = np.minimum(d, np.hypot(px - x0 - t * vx, py - y0 - t * vy))
    return d


def bilinear(img, sx, sy):
    h, w = img.shape[:2]
    x0 = np.clip(np.floor(sx).astype(np.int32), 0, w - 2)
    y0 = np.clip(np.floor(sy).astype(np.int32), 0, h - 2)
    fx = np.clip(sx - x0, 0, 1)[..., None]
    fy = np.clip(sy - y0, 0, 1)[..., None]
    out = (img[y0, x0] * (1 - fx) * (1 - fy) + img[y0, x0 + 1] * fx * (1 - fy) +
           img[y0 + 1, x0] * (1 - fx) * fy + img[y0 + 1, x0 + 1] * fx * fy)
    outside = (sx < 0) | (sy < 0) | (sx > w - 1) | (sy > h - 1)
    out[outside] = 0
    return out


def main(scale=0.5):
    src = Image.open(SRC).convert("RGB")
    col, alpha = cutout(src)
    H0, W0 = alpha.shape
    prem = np.dstack([col * alpha[..., None], alpha * 255]).astype(np.float32)

    # downscale first (premultiplied, so no fringe), work at output resolution
    W, H = int(W0 * scale), int(H0 * scale)
    prem = np.dstack([np.asarray(Image.fromarray(prem[..., c]).resize((W, H), Image.LANCZOS))
                      for c in range(4)])
    s = scale
    prem = np.pad(prem, ((int(PAD * s), 0), (int(PAD * s), int(PAD * s)), (0, 0)))  # no bottom pad: keep the art's cut edge on the frame edge
    p = int(PAD * s)
    Hc, Wc = prem.shape[:2]
    gy, gx = np.mgrid[0:Hc, 0:Wc].astype(np.float32)
    ox, oy = (gx - p) / s, (gy - p) / s          # source-pixel coords of each output pixel

    poly = [(x, y) for x, y in CORE]
    inside = np.asarray(_poly_mask(poly, Wc, Hc, s, p)) > 0
    d = np.where(inside, 0, seg_dist(ox, oy, poly))
    reach = np.clip(d / 450.0, 0, 1)
    reach = reach * reach * (3 - 2 * reach)        # 0 at the core edge, 1 at the hair tips
    cloak = np.clip((oy - (1000 + (690 - ox) * 0.4)) / 40.0 + 0.5, 0, 1)  # below the coat-tail's top edge
    hair = 1 - cloak

    TAU = 2 * np.pi
    def body(t):                                   # slow virtual bob; only drives the hair-tip lag, the body itself stays put
        ph = TAU * t
        return -3 * np.sin(ph + 0.9), -8 * np.sin(ph)

    def breath(t):                                 # 0..1, two breaths per loop; inhale 40%, exhale 60%
        ph = (2 * t) % 1.0
        u = ph / 0.8 if ph < 0.4 else 0.5 + (ph - 0.4) / 1.2
        return np.sin(np.pi * u) ** 2

    # breathing field: shoulders/head rise (fades out by the waist), chest widens a touch
    lift = np.clip((880 - oy) / 450.0, 0, 1)
    lift = lift * lift * (3 - 2 * lift)
    chest = np.exp(-((ox - 880) / 170.0) ** 2 - ((oy - 640) / 140.0) ** 2)
    bdx = 3.0 * chest * (ox - 880) / 170.0
    bdy = -5.0 * lift - 1.5 * chest * (oy - 640) / 140.0

    pin = np.clip((H0 - oy) / 80.0, 0, 1)          # no vertical motion at the bottom cut, so it never lifts off the frame edge
    thr = 0.5                                       # 1-bit GIF alpha: plain 50% cut (moves smoothly with sub-pixel motion)
    frames = []
    for i in range(N):
        t = i / N
        bx, by = body(t)
        b = breath(t)
        # hair tips lag the body by up to ~0.5 s: they sag when she rises, lift when she sinks
        lag = reach * (0.5 / SECONDS)
        lx, ly = body(t - lag)
        tx, ty = (lx - bx) * 0.9, (ly - by) * 0.9
        # travelling waves outward from the roots, phase varies across strands
        strand = 0.9 * np.sin(oy / 55.0) + 0.5 * np.sin(ox / 90.0 + 1.3)
        w1 = np.sin(TAU * (2 * t) - d / 320.0 * TAU + strand)
        w2 = np.sin(TAU * (3 * t) - d / 190.0 * TAU + 1.7 * strand + 0.6)
        hdx = 5.0 * w1 + 2.0 * w2
        hdy = 9.0 * w1 + 3.5 * w2
        cw = np.sin(TAU * (2 * t) - d / 260.0 * TAU + 0.3 * strand)
        cdx, cdy = 10.0 * cw, 3.0 * cw
        dx = reach * (hair * (hdx + tx) + cloak * (cdx + tx * 0.5))
        dy = reach * (hair * (hdy + ty) + cloak * (cdy + ty * 0.5))
        dx = dx + b * bdx
        dy = dy + b * bdy
        # inverse map: output pixel samples source at (pos - local); sub-pixel for smoothness
        sx = gx - dx * s
        sy = np.minimum(gy - dy * pin * s, Hc - 1)  # never sample past the cut edge (keeps the last row solid)
        f = bilinear(prem, sx, sy)
        frames.append((f, thr))

    gif = OUT if scale == 0.5 else OUT.replace(".gif", f"_{scale:g}x.gif")
    _save_gif(frames, gif)
    _save_sheet(frames, gif.replace(".gif", "_sheet.png"))


SHEET_COLS = 14                                   # 140 frames -> 14 x 10 grid, row by row


def _save_sheet(frames, path):
    """PNG sprite sheet with full 8-bit alpha (soft edges, no GIF 1-bit cut)."""
    h, w = frames[0][0].shape[:2]
    rows = -(-len(frames) // SHEET_COLS)
    sheet = Image.new("RGBA", (w * SHEET_COLS, h * rows), (0, 0, 0, 0))
    for i, (f, _) in enumerate(frames):
        a = f[..., 3:4] / 255.0
        rgb = f[..., :3] / np.maximum(a, 1e-3)    # un-premultiply
        px = np.clip(np.dstack([rgb, f[..., 3:4]]), 0, 255).round().astype(np.uint8)
        sheet.paste(Image.fromarray(px, "RGBA"), ((i % SHEET_COLS) * w, (i // SHEET_COLS) * h))
    sheet.save(path, optimize=True)
    print(path, f"{SHEET_COLS}x{rows} cells of {w}x{h}", os.path.getsize(path) // 1024, "KB")


def _poly_mask(poly, Wc, Hc, s, p):
    m = Image.new("L", (Wc, Hc), 0)
    ImageDraw.Draw(m).polygon([(x * s + p, y * s + p) for x, y in poly], fill=255)
    return m


def _save_gif(frames, path):
    # one fixed palette from the still art so colours never flicker between frames
    f0 = frames[0][0]
    a0 = f0[..., 3] / 255.0
    rgb0 = np.clip(f0[..., :3] / np.maximum(a0, 1e-3)[..., None], 0, 255).astype(np.uint8)
    opaque = rgb0[a0 > 0.5]
    pal = Image.fromarray(opaque[None]).quantize(255, method=Image.Quantize.FASTOCTREE)  # octree keeps the small violet eyes
    palette = pal.getpalette()[:255 * 3] + [255, 0, 255]  # slot 255 = transparent; magenta so nothing maps to it
    palimg = Image.new("P", (1, 1)); palimg.putpalette(palette)
    out = []
    for f, thr in frames:
        a = f[..., 3] / 255.0
        rgb = np.clip(f[..., :3] / np.maximum(a, 1e-3)[..., None], 0, 255).astype(np.uint8)
        keep = a > thr
        q = np.asarray(Image.fromarray(rgb).quantize(palette=palimg, dither=Image.Dither.NONE)).copy()
        q[~keep] = 255
        im = Image.fromarray(q, "P"); im.putpalette(palette)
        out.append(im)
    out[0].save(path, save_all=True, append_images=out[1:], duration=1000 // FPS, loop=0,
                transparency=255, background=255, disposal=2, optimize=False)  # background = transparent slot: some viewers fill with it
    print(path, f"{len(out)} frames", os.path.getsize(path) // 1024, "KB")


if __name__ == "__main__":
    main(float(sys.argv[1]) if len(sys.argv) > 1 else 0.5)
