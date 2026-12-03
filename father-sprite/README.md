# Protagonist's father sprite (8 directions, idle)

Seraphim villager, mid-30s, weaponless. Loose white hair worn down (no tie), falling to the nape with layered ends and covering the ears, violet eyes (#8b05f2), clean-shaven. Pale slate-gray sleeveless linen vest-tunic with silver-gray embroidery on the V-collar and hem, over a cream linen shirt with the sleeves rolled to the elbows. Off-white wrist wraps, a thick braided cream-and-slate sash knotted on his **left** hip (viewer's right on S) with hanging ends, dark charcoal trousers, and taupe-brown laced boots.

Same pipeline, camera and pixel rules as the protagonist (see `../CHARACTER_SPRITE_GUIDE.md`). **Idle only** for now; walk, run and attacks come after the look is approved.

## Files

- `protagonist_father_sheet.png`: idle, 1024x1024, **128x128 cells**, 8 columns (frames) x 8 rows (directions).
- `strips/idle_<dir>.png`: one 1024x128 strip per direction.
- `source/protagonist_father.blend`: the rigged model (`FA_Rig`, objects prefixed `FA_`), scene `FatherSprite`. Pose and render script `fa_pose.py` is inside the file.
- `source/fa_pixelize.py`: turns the 4x renders into pixel frames. Usage: `python fa_pixelize.py <raw_dir> <out_dir>`.

To re-render idle in 8 directions, then pixelize:

```
blender -b protagonist_father.blend --python-expr "import bpy; exec(bpy.data.texts['fa_pose.py'].as_string()); render_all(r'C:/tmp/raw_fa', ['idle'])"
python fa_pixelize.py C:/tmp/raw_fa ..
```

## Directions and sheet layout

Rows, top to bottom: `N, NE, E, SE, S, SW, W, NW` (N = back view, S = facing the camera). All 8 are rendered separately, never mirrored, because the sash knot sits on one side.

| Rows | Animation | Frames | Frame time | Godot FPS |
|------|-----------|--------|-----------|-----------|
| 0-7  | idle      | 8 (loops) | 110 ms | ~9 |

Idle is a breathing loop: the chest, shoulders and head rise about 1 px on the inhale (frames 2-6) and settle back, with no side-to-side sway. The feet stay planted.

## Anchor and scale

- **Feet anchor: pixel (64, 97)** in every 128x128 cell. In Godot: `centered = true`, `offset = Vector2(0, -33)`.
- 58.18 px per metre, orthographic camera at 45°. Light from the top front left, plus a rim light.
- **Height 1.80 m** (sole to top of head; 1.065x the protagonist rig). On screen the top of his hair is at pixel row ~18, about 79 px above the feet anchor. The protagonist's crown is about 72 px, so he stands visibly taller.

## Rig

- Core bones as in the guide (`Hips`, `Chest`, `Head`, arms and legs), plus `CoatFront/Back.L/.R` driving the tunic panels.
- The hair is parented to `Head` (`FA_HairCap`, the bangs, the side locks and the `FA_BackHair` shell); it has no hair chain because it is short and worn down.
- `Sash.01-03`: a 3-bone chain for the hanging sash ends, on the same damped spring as the protagonist's ponytail (gentle idle sway).
- Sockets (empty for now): `FA_Socket_RightHand` (Hand.R), `FA_Socket_LeftHip` (Hips), `FA_Socket_UpperBack` (Chest).
- Eye helpers `FA_EyeLoc.L/.R` and `FA_HeadCenter`. The eyes are painted on in the pixel pass.

## Godot notes

- Texture filter **Nearest** (Project Settings > Rendering > Textures > Canvas Textures > Default Texture Filter, or per node).
- Import with **Compress: Lossless**, mipmaps off.
- `SpriteFrames`: "Add frames from sprite sheet" (Horizontal 8, Vertical 8), one row per direction, or load the matching strip.
- Direction from a movement vector: `var i = wrapi(int(round(rad_to_deg(dir.angle()) / 45.0)) + 2, 0, 8)` gives the row index in the order above.
