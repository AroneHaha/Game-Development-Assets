# Protagonist's mother sprite (8 directions, idle)

Seraphim villager, early 30s, weaponless. Long snow-white hair worn half-up, with face-framing locks to the shoulders and back hair to the waist. A silver feather hairpin on her **right** side (viewer's left on S), violet eyes (#8b05f2). Cream linen tunic-dress with a crossover V-collar trimmed in silver-gray embroidery, softly billowed sleeves gathered into embroidered cuffs, and a long front-split cream outer panel with an embroidered hem. Underneath is a pale slate pleated under-skirt to the ankles. A braided slate-and-cream sash is knotted toward her **right** front (viewer's left on S) with hanging ends, and she wears soft taupe-brown boots.

Same pipeline, camera and pixel rules as the protagonist (see `../CHARACTER_SPRITE_GUIDE.md`). **Idle only** for now; walk, run and attacks come after the look is approved.

## Files

- `protagonist_mother_sheet.png`: idle, 1024x1024, **128x128 cells**, 8 columns (frames) x 8 rows (directions).
- `strips/idle_<dir>.png`: one 1024x128 strip per direction.
- `source/protagonist_mother.blend`: the rigged model (`MO_Rig`, objects prefixed `MO_`), scene `MotherSprite`. The pose and render script `mo_pose.py` is inside the file.
- `source/mo_pixelize.py`: turns the 4x renders into pixel frames. Usage: `python mo_pixelize.py <raw_dir> <out_dir>`.

To re-render idle in 8 directions, then pixelize:

```
blender -b protagonist_mother.blend --python-expr "import bpy; exec(bpy.data.texts['mo_pose.py'].as_string()); render_all(r'C:/tmp/raw_mo', ['idle'])"
python mo_pixelize.py C:/tmp/raw_mo ..
```

## Directions and sheet layout

Rows, top to bottom: `N, NE, E, SE, S, SW, W, NW` (N = back view, S = facing the camera). All 8 are rendered separately, never mirrored, because the hairpin, the sash knot and the crossover collar are one-sided.

| Rows | Animation | Frames | Frame time | Godot FPS |
|------|-----------|--------|-----------|-----------|
| 0-7  | idle      | 8 (loops) | 110 ms | ~9 |

## Anchor and scale

- **Feet anchor: pixel (64, 97)** in every 128x128 cell. In Godot: `centered = true`, `offset = Vector2(0, -33)`.
- 58.18 px per metre, orthographic camera at 45°. Light from the top front left, plus a rim light.
- **Height 1.665 m** (sole to top of head; 0.985x the protagonist rig). On screen the top of her head is at pixel row ~24, about 73 px above the feet anchor.

## Rig

- Core bones as in the guide (`Hips`, `Chest`, `Head`, arms and legs).
- `Pony.01-03`: a 3-bone chain carrying the long back hair, with the protagonist's damped spring (soft breeze drift).
- `CoatFront/Back.L/.R` drive the cream outer panels. The back of the pleated under-skirt is weighted to `CoatBack.L/.R`, so its hem drifts with them, and the sash ends hang from `CoatFront.R`.
- Sockets (empty for now): `MO_Socket_RightHand` (Hand.R), `MO_Socket_LeftHip` (Hips), `MO_Socket_UpperBack` (Chest).
- Eye helpers `MO_EyeLoc.L/.R` and `MO_HeadCenter`. The eyes are painted on in the pixel pass.

## Godot notes

- Texture filter **Nearest** (Project Settings > Rendering > Textures > Canvas Textures > Default Texture Filter, or per node).
- Import with **Compress: Lossless**, mipmaps off.
- `SpriteFrames`: "Add frames from sprite sheet" (Horizontal 8, Vertical 8), one row per direction, or load the matching strip.
- Direction from a movement vector: `var i = wrapi(int(round(rad_to_deg(dir.angle()) / 45.0)) + 2, 0, 8)` gives the row index in the order above.
