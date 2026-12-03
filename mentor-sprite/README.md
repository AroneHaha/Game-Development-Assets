# Mentor sprite (8 directions: idle, walk, run)

Battle-worn soldier in his early-to-mid 30s, built from the reference portrait. Deep warm brown skin (bronze highlights, umber shadows), clean-shaven, short grey spiky crew cut over a darker faded undercut, dark stern brows. His **left** eye (viewer's right on S) is closed under a vertical scar; the right eye is open, a sharp narrow eye with white sclera and a black iris. A short diagonal scar crosses the lower-left corner of his lips. Dark grey steel breastplate with a high round collar, 3-plate layered pauldrons on both shoulders (a cap and two short lames over the top of the shoulder), and two brown leather straps crossing his chest (and back), joined at the crossing by two stacked silver buckles. His **right** arm ends just below the elbow: the stump is wrapped in a dirty off-white bandage with two ragged tails hanging from it. The left forearm has a brown leather vambrace and a black fingerless glove. Double brown belt with two stacked front buckles, two larger pouches on his right hip and a smaller one on his left, dark charcoal trousers and dark boots. Weaponless: his left hand is empty and has a socket for the greatsword.

Same pipeline, camera and pixel rules as the other characters (see `../CHARACTER_SPRITE_GUIDE.md`). PNG sheets and strips only, no GIFs.

## Files

```
mentor_sheet.png        idle, walk, run (1024x3072, 128x128 cells)
strips/<anim>_<dir>.png  one 1024x128 strip per loop and direction (idle_S, walk_E, run_NW, ...)
source/mentor.blend     rigged model (MN_Rig, objects prefixed MN_), scene MentorSprite, pose/render script mn_pose.py inside
source/mn_pixelize.py    4x renders -> pixel frames, sheet and strips
source/build_mn.py       how the model was built (from a copy of the father's rig)
```

## Sheet layout

Directions, top to bottom in each block: `N, NE, E, SE, S, SW, W, NW` (N = back view, S = facing the camera). All 8 are rendered separately, never mirrored, because the stump, the scar, the straps and the pouches are one-sided.

| Rows  | Animation | Frames | Frame time | Godot FPS |
|-------|-----------|--------|-----------|-----------|
| 0-7   | idle      | 8 (loop) | 110 ms | ~9 |
| 8-15  | walk      | 8 (loop) | 85 ms  | ~12 |
| 16-23 | run       | 8 (loop) | 70 ms  | ~14 |

- **Idle:** heavy, planted stance with the weight on his left leg, slow deep breathing (chest and shoulders rise about 1 px). The stump hangs loose and the bandage tails sway slightly.
- **Walk:** full stride with a slightly wider gait for his bulk, arms swinging opposite the legs.
- **Run:** forward lean from the hips, elbows bent and pumping (the stump pumps too).
- **Bandage tails:** a 3-bone chain (`Wrap.01-03`) on the stump, always hanging under gravity with a damped spring. They lag on the walk and trail back on the run.

## Anchor and scale

- **Feet anchor: pixel (64, 97)** in every 128x128 cell. In Godot: `centered = true`, `offset = Vector2(0, -33)`.
- 58.18 px per metre, orthographic camera at 45°, same key and rim lights as the other characters.
- **Height 1.85 m** from the boot soles to the top of the hair (the father's body, broadened at the shoulders, arms and legs, then scaled up 1.011x). He stands taller than the adult protagonist (1.69 m) and the father (1.80 m).

## Rig

- Core bones as in the guide (`Hips`, `Chest`, `Head`, arms and legs), plus `Wrap.01-03` for the bandage tails. The arm bones sit wider than the father's to clear the breastplate.
- `Forearm.R` carries the stump and bandage; `Hand.R` stays in the rig (no mesh) so the socket still exists.
- Pauldron caps are on `Chest`; the two lames on each side follow the upper arm.
- Sockets (empties, hidden in renders): `MN_Socket_LeftHand` (Hand.L, for the one-handed greatsword), `MN_Socket_UpperBack` (Chest, for carrying it on his back), plus `MN_Socket_LeftHip` (Hips) and `MN_Socket_RightHand` (Hand.R, at the stump).
- Face helpers `MN_EyeLoc.L/.R`, `MN_LipScar` and `MN_HeadCenter`. The pixel pass paints the open right eye, the closed left eye with its scar, and the lip scar.

## Re-rendering

```
blender -b mentor.blend --python-expr "import bpy; exec(bpy.data.texts['mn_pose.py'].as_string()); render_all(r'C:/tmp/raw_mn')"
python mn_pixelize.py C:/tmp/raw_mn ..
```

`render_all(folder, anims, dirs, frames)` takes optional lists, so you can split the work across up to 4 Blender processes by direction. Each writes its own `eyes_<tag>.json` and the pixelize script merges them.

## Godot notes

- Texture filter **Nearest**, import with **Compress: Lossless**, mipmaps off.
- `SpriteFrames`: "Add frames from sprite sheet" (Horizontal 8, Vertical 24), or load the matching strip.
- Direction row from a movement vector: `var i = wrapi(int(round(rad_to_deg(dir.angle()) / 45.0)) + 2, 0, 8)` gives the row in the order above (add 8 for walk, 16 for run).
