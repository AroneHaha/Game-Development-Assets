# Guild Teammate B sprite (methodical defender, 8 directions: idle, observe idle, walk, run)

Calm, methodical defender, built from the reference image. Fair skin and a serious expression. Neat espresso-brown hair parted off-centre with swept bangs, thin round wire glasses and olive-hazel eyes. Sleeveless sage-olive tunic with vertical quilting, reaching mid-thigh, with a dark slate rounded collar yoke, slate piping and a split at the front. Cream full-length sleeves (not rolled). A thin crossbody strap from his **right** shoulder to his **left** hip, and a buckler strap band on his **left** forearm. Bare hands. Belt kit: a pouch on his **right** hip with two rolled scrolls, three amber vials front-right, three green vials front-left and a pouch on his **left** hip. Taupe trousers and chestnut laced mid-calf boots. Weaponless base version: the hands are empty and the sockets are ready for the spear and buckler.

Same pipeline, camera and pixel rules as the other characters (see `../CHARACTER_SPRITE_GUIDE.md`). PNG sheets and strips only, no GIFs.

## Files

```
teammate_b_sheet.png      both idle lines, walk and run (1024x4096, 128x128 cells)
strips/idle_<dir>.png     2 lines (1024x256): line 1 breathing idle, line 2 observing
strips/walk_<dir>.png     8-frame walk loop (1024x128)
strips/run_<dir>.png      8-frame run loop (1024x128)
source/teammate_b.blend   rigged model (TB_Rig, objects prefixed TB_), scene TeammateBSprite, pose/render script tb_pose.py inside
source/tb_pixelize.py     4x renders -> pixel frames, sheet and strips
source/build_tb.py        how the model was built (from a copy of the father's rig)
```

## Sheet layout

Directions, top to bottom in each block: `N, NE, E, SE, S, SW, W, NW` (N = back view, S = facing the camera). All 8 are rendered separately, never mirrored, because the strap, the buckler band, the vials and the pouches are one-sided.

| Rows  | Animation | Frames | Frame time | Godot FPS |
|-------|-----------|--------|-----------|-----------|
| 0-7   | idle (breathing) | 8 (loop) | 110 ms | ~9 |
| 8-15  | idle, observe    | 8 (loop) | 130 ms | ~8 |
| 16-23 | walk             | 8 (loop) | 90 ms | ~11 |
| 24-31 | run              | 8 (loop) | 75 ms | ~13 |

- **Idle (line 1):** upright, alert guard stance with calm, steady breathing and a slight observant drift of the head and shoulders.
- **Idle, observe (line 2):** from the same pose he glances to his left, sweeps across to his right, comes back to the centre and pushes his glasses up his nose with his right hand. Frame 0 of both lines is the same pose, so you can switch between them at frame 0 with no pop (for example, play line 2 every few idle loops).
- **Walk:** a measured, tidy stride: upright posture, an economical arm swing and crisp foot contact. His head is held steady against the body's twist, so the glasses and eyes stay readable.
- **Run:** a controlled tactical jog-sprint leaning about 13° forward, with brisk, balanced steps. The left (buckler) forearm stays raised and guarded across the body with only a small swing, while the right hand pumps compactly, ready to draw. The arms and the tunic skirt stay clear of the potion vials and scroll pouches.

Walk and run loop seamlessly (frame 7 runs into frame 0), with the legs and arms on opposite phases.

## Anchor and scale

- **Feet anchor: pixel (64, 97)** in every 128x128 cell. In Godot: `centered = true`, `offset = Vector2(0, -33)`.
- 58.18 px per metre, orthographic camera at 45°, same key and rim lights as the other characters.
- **Height 1.73 m** from the boot soles to the top of the hair, lean build.

## Rig

- Core bones as in the guide (`Hips`, `Chest`, `Head`, arms and legs, `CoatFront/Back.L/R` for the tunic panels either side of the front split). No dangling chains: the tunic panels follow the legs.
- The buckler band follows `Forearm.L`; the belt kit is on `Hips`.
- Sockets (empties, hidden in renders). The names follow the house `TB_Socket_*` convention:

| Requested socket | Object | Bone |
|---|---|---|
| `socket_right_hand` | `TB_Socket_RightHand` | `Hand.R` |
| `socket_left_forearm_buckler` | `TB_Socket_LeftForearmBuckler` (outer side of the forearm) | `Forearm.L` |
| `socket_upper_back_spear` | `TB_Socket_UpperBackSpear` (over the right shoulder) | `Chest` |
| (extra) | `TB_Socket_LeftHip` | `Hips` |

- Face helpers `TB_EyeLoc.L/.R`. The pixel pass paints the eyes, the brows and the wire glasses (rims and bridge). The glasses are painted per frame, not modelled, so they stay crisp at 128 px.

## Re-rendering

```
blender -b teammate_b.blend --python-expr "import bpy; exec(bpy.data.texts['tb_pose.py'].as_string()); render_all(r'C:/tmp/raw_tb')"
python tb_pixelize.py C:/tmp/raw_tb ..
```

`render_all(folder, anims, dirs, frames)` takes optional lists, so you can split the work across several Blender processes by direction. Each writes its own `eyes_<tag>.json` and the pixelize script merges them.

## Godot notes

- Texture filter **Nearest**, import with **Compress: Lossless**, mipmaps off.
- `SpriteFrames`: "Add frames from sprite sheet" (Horizontal 8, Vertical 32), or load the matching strip.
- Direction row from a movement or facing vector: `var i = wrapi(int(round(rad_to_deg(dir.angle()) / 45.0)) + 2, 0, 8)` gives the row in the order above (add 8 for the observe line, 16 for walk, 24 for run).
