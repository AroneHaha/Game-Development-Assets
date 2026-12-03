# Child protagonist sprite (age 7-8, 8 directions: idle, look-around idle, walk, run)

The protagonist as a young child, weaponless, built from the reference portrait. Fluffy chin-to-shoulder snow-white hair with soft swept bangs, a stray strand on the crown and outward-flicking tips (pale lavender-grey shadow band). A small silver feather clip on her **left** side (viewer's right on S), white brows and vivid violet eyes (#8b05f2). Warm fair ivory skin. Slightly oversized cream linen tunic to mid-thigh with a silver-grey trimmed V-neck and hem, over a pale slate under-tunic that shows through a slit on her left side and peeks under the hem (also trimmed). Loose sleeves rolled to the elbows over bare forearms. A braided slate-and-cream sash knotted on her **left** hip with two short hanging tails. Dark charcoal-slate shorts peeking under the hem, bare legs, and worn taupe-brown laced ankle boots.

Same pipeline, camera and pixel rules as the other characters (see `../CHARACTER_SPRITE_GUIDE.md`). PNG sheets and strips only, no GIFs.

## Files

```
protagonist_child_sheet.png   all loops (1024x4096, 128x128 cells)
strips/idle_<dir>.png         2 lines (1024x256): line 1 breathing idle, line 2 looking around
strips/walk_<dir>.png         1024x128
strips/run_<dir>.png          1024x128
source/protagonist_child.blend   rigged model (CH_Rig, objects prefixed CH_), scene ChildSprite, pose/render script ch_pose.py inside
source/ch_pixelize.py         4x renders -> pixel frames, sheet and strips
source/build_ch.py            how the model was built (from a copy of the mother's rig)
```

## Sheet layout

Directions, top to bottom in each block: `N, NE, E, SE, S, SW, W, NW` (N = back view, S = facing the camera). All 8 are rendered separately, never mirrored, because the feather clip, the sash knot and the side slit are one-sided.

| Rows  | Animation | Frames | Frame time | Godot FPS |
|-------|-----------|--------|-----------|-----------|
| 0-7   | idle (breathing) | 8 (loop) | 110 ms | ~9 |
| 8-15  | idle, looking around | 8 (loop) | 130 ms | ~8 |
| 16-23 | walk      | 8 (loop) | 85 ms  | ~12 |
| 24-31 | run       | 8 (loop) | 70 ms  | ~14 |

- **Idle (line 1):** innocent, slightly restless stance. She shifts her weight from foot to foot, her shoulders and head bob gently with her breathing, and she gazes up a little with a curious tilt. The hair tips, tunic and sash tails sway.
- **Idle, looking around (line 2):** from the same neutral pose she turns her head to her left, glances up with a tilt, comes back through the centre, then looks to her right and back. The chest follows a little and her weight shifts with each look. Frame 0 of both lines is the same pose, so you can switch between them at frame 0 with no pop (for example, play line 2 every few idle loops).
- **Walk:** light and cheerful. Short, springy steps with a small bounce on each one, a gentle relaxed arm swing, and a soft head bob and tilt. The hair bounces softly and the sash tails sway side to side.
- **Run:** energetic and a little clumsy, not athletic. A slight forward lean, quick short steps with a lively hop, and bent arms pumping with the elbows wider than in the walk (left and right slightly uneven, the head wobbling a little). The hair flares and bounces back, and the tunic lifts with each stride while the dark shorts stay visible.

## Anchor and scale

- **Feet anchor: pixel (64, 97)** in every 128x128 cell. In Godot: `centered = true`, `offset = Vector2(0, -33)`.
- 58.18 px per metre, orthographic camera at 45°, same key and rim lights as the other characters.
- **Height about 1.21 m** from sole to the top of her hair, about 4.4 heads tall (larger head for child proportions, not chibi). She stands clearly smaller than the adult characters (1.67-1.85 m).

## Rig

- Core bones as in the guide (`Hips`, `Chest`, `Head`, arms and legs), plus `CoatFront/Back.L/.R` driving the tunic and under-tunic panels and the sash tails.
- `Pony.01-03`: a short chain behind the head carrying the lower back hair, on a damped spring, so the tips bob subtly.
- Sockets: `CH_Socket_RightHand` (Hand.R), `CH_Socket_LeftHip` (Hips), `CH_Socket_UpperBack` (Chest).
- Eye helpers `CH_EyeLoc.L/.R` and `CH_HeadCenter`. The eyes and brows are painted on in the pixel pass.

## Re-rendering

```
blender -b protagonist_child.blend --python-expr "import bpy; exec(bpy.data.texts['ch_pose.py'].as_string()); render_all(r'C:/tmp/raw_ch')"
python ch_pixelize.py C:/tmp/raw_ch ..
```

`render_all(folder, anims, dirs, frames)` takes optional lists (`idle, look, walk, run`), so you can split the work across up to 4 Blender processes by direction. Each writes its own `eyes_<tag>.json` and the pixelize script merges them.

## Godot notes

- Texture filter **Nearest**, import with **Compress: Lossless**, mipmaps off.
- `SpriteFrames`: "Add frames from sprite sheet" (Horizontal 8, Vertical 32), or load a strip (idle strips: Horizontal 8, Vertical 2).
- Direction row from a movement vector: `var i = wrapi(int(round(rad_to_deg(dir.angle()) / 45.0)) + 2, 0, 8)` gives the row in the order above (add 8 for look-around, 16 for walk, 24 for run).
