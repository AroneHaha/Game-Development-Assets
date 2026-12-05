# Guild Teammate C sprite (pragmatic crossbowman, 8 directions: idle, scan idle, walk, run)

Pragmatic, quiet crossbowman, built from the reference image. Ivory-peach skin, a deadpan expression, auburn brows and golden-amber eyes. Copper-auburn hair parted in the centre with face-framing strands, gathered into a low side ponytail draped forward over her **right** shoulder. A deep navy hooded shoulder mantle reaching just above the waist, with taupe trim on the hem and the front opening, a clasp at the throat, and the hood down on her back. Chocolate leather vest buttoned down the centre over a cream collared shirt with pointed tails, its sleeves rolled just below the elbows. A crossbody strap from her **right** shoulder to her **left** hip. Bare right forearm, a dark brown laced bracer on her **left** forearm only, and charcoal-navy fingerless gloves on both hands. An angled belt, higher on her left hip and buckled on her **right** hip. Espresso trousers and medium-brown cuffed boots with dusty taupe toes. Weaponless base version: the hands are empty and the sockets are ready for the crossbow and quiver.

Same pipeline, camera and pixel rules as the other characters (see `../CHARACTER_SPRITE_GUIDE.md`). PNG sheets and strips only, no GIFs.

## Files

```
teammate_c_sheet.png      both idle lines, walk and run (1024x4096, 128x128 cells)
strips/idle_<dir>.png     2 lines (1024x256): line 1 breathing idle, line 2 scanning
strips/walk_<dir>.png     8-frame walk loop (1024x128)
strips/run_<dir>.png      8-frame run loop (1024x128)
source/teammate_c.blend   rigged model (TC_Rig, objects prefixed TC_), scene TeammateCSprite, pose/render script tc_pose.py inside
source/tc_pixelize.py     4x renders -> pixel frames, sheet and strips
source/build_tc.py        how the model was built (from a copy of the adult protagonist's rig)
```

## Sheet layout

Directions, top to bottom in each block: `N, NE, E, SE, S, SW, W, NW` (N = back view, S = facing the camera). All 8 are rendered separately, never mirrored, because the ponytail, the bracer, the strap and the belt are one-sided.

| Rows  | Animation | Frames | Frame time | Godot FPS |
|-------|-----------|--------|-----------|-----------|
| 0-7   | idle (breathing) | 8 (loop) | 110 ms | ~9 |
| 8-15  | idle, scan       | 8 (loop) | 130 ms | ~8 |
| 16-23 | walk             | 8 (loop) | 85 ms | ~12 |
| 24-31 | run              | 8 (loop) | 70 ms | ~14 |

- **Idle (line 1):** calm, watchful backline stance with her weight on her left leg, steady subtle breathing and poised shoulders. The ponytail and the mantle hem sway gently.
- **Idle, scan (line 2):** from the same pose she checks over her right shoulder, sweeps back across and checks her left flank, then settles. Frame 0 of both lines is the same pose, so you can switch between them at frame 0 with no pop (for example, play line 2 every few idle loops).
- **Walk:** a light, pragmatic ranger stride with quiet, nimble steps and minimal upper-body bounce. The ponytail and the mantle hem sway gently.
- **Run:** an agile, low-profile sprint leaning about 16° forward, with quick light steps and a tucked, efficient arm drive. Her chin stays up so her face reads under the bangs. The mantle hem flares back with the speed and the ponytail lifts back off her chest, without cutting into the vest or the collar.

Walk and run loop seamlessly (frame 7 runs into frame 0), with the legs and arms on opposite phases.

## Anchor and scale

- **Feet anchor: pixel (64, 97)** in every 128x128 cell. In Godot: `centered = true`, `offset = Vector2(0, -33)`.
- 58.18 px per metre, orthographic camera at 45°, same key and rim lights as the other characters.
- **Height 1.67 m** from the boot soles to the top of the hair.

## Rig

- Core bones as in the guide (`Hips`, `Chest`, `Head`, arms and legs, `CoatFront/Back.L/R`).
- `Pony.01-03`: 3-bone chain on `Head` for the side ponytail. It hangs with a damped spring and cancels most of the head's turn, so it stays draped over her right shoulder.
- `Mantle.L/R`: two light bones on `Chest` carrying the lower edge of the mantle (the upper part is skinned to `Chest`).
- Sockets (empties, hidden in renders). The names follow the house `TC_Socket_*` convention:

| Requested socket | Object | Bone |
|---|---|---|
| `socket_right_hand` | `TC_Socket_RightHand` | `Hand.R` |
| `socket_left_hand` | `TC_Socket_LeftHand` | `Hand.L` |
| `socket_upper_back_crossbow` | `TC_Socket_UpperBackCrossbow` (over the right shoulder) | `Chest` |
| `socket_right_hip_quiver` | `TC_Socket_RightHipQuiver` | `Hips` |
| (extra) | `TC_Socket_LeftHip` | `Hips` |

- Face helpers `TC_EyeLoc.L/.R`. The pixel pass paints the eyes (lash flick at the outer corner, golden-amber iris) and the brows.

## Re-rendering

```
blender -b teammate_c.blend --python-expr "import bpy; exec(bpy.data.texts['tc_pose.py'].as_string()); render_all(r'C:/tmp/raw_tc')"
python tc_pixelize.py C:/tmp/raw_tc ..
```

`render_all(folder, anims, dirs, frames)` takes optional lists, so you can split the work across several Blender processes by direction. Each writes its own `eyes_<tag>.json` and the pixelize script merges them.

## Godot notes

- Texture filter **Nearest**, import with **Compress: Lossless**, mipmaps off.
- `SpriteFrames`: "Add frames from sprite sheet" (Horizontal 8, Vertical 32), or load the matching strip.
- Direction row from a movement or facing vector: `var i = wrapi(int(round(rad_to_deg(dir.angle()) / 45.0)) + 2, 0, 8)` gives the row in the order above (add 8 for the scan line, 16 for walk, 24 for run).
