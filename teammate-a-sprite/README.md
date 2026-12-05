# Guild Teammate A sprite (frontline vanguard, 8 directions: idle, stretch idle, walk, run)

Confident frontline vanguard in his early-to-mid 20s, built from the reference image. Peach-tan skin, a bright grin, dark-brown brows and amber-brown eyes. Messy, spiky russet hair under a wide rust-red bandana knotted at the back, with two tails hanging from the knot. Quilted rust-orange gambeson with a dark rust-brown open collar and cream cuffs rolled at the elbows, under a light gunmetal sleeveless breastplate with a V-point at the bottom. A 2-plate pauldron on his **left** shoulder only. Crossed straps: a thick baldric from his **right** shoulder to his **left** hip, and a thinner pauldron strap with a rectangular buckle at the centre of the chest. Bare forearms, flared brown leather bracers and dark brown fingerless gloves. Rust waist wrap and a brown belt with a silver buckle, a pouch on his **right** hip and a loose belt tail hanging on his **left** thigh. Olive trousers and warm-brown cuffed mid-calf boots. Weaponless base version: the hands are empty and the sockets are ready for weapons.

Same pipeline, camera and pixel rules as the other characters (see `../CHARACTER_SPRITE_GUIDE.md`). PNG sheets and strips only, no GIFs.

## Files

```
teammate_a_sheet.png      both idle lines, walk and run (1024x4096, 128x128 cells)
strips/idle_<dir>.png     2 lines (1024x256): line 1 breathing idle, line 2 stretch
strips/walk_<dir>.png     8-frame walk loop (1024x128)
strips/run_<dir>.png      8-frame run loop (1024x128)
source/teammate_a.blend   rigged model (TA_Rig, objects prefixed TA_), scene TeammateASprite, pose/render script ta_pose.py inside
source/ta_pixelize.py     4x renders -> pixel frames, sheet and strips
source/build_ta.py        how the model was built (from a copy of the mentor's rig)
```

## Sheet layout

Directions, top to bottom in each block: `N, NE, E, SE, S, SW, W, NW` (N = back view, S = facing the camera). All 8 are rendered separately, never mirrored, because the pauldron, the baldric, the pouch and the belt tail are one-sided.

| Rows  | Animation | Frames | Frame time | Godot FPS |
|-------|-----------|--------|-----------|-----------|
| 0-7   | idle (breathing) | 8 (loop) | 110 ms | ~9 |
| 8-15  | idle, stretch    | 8 (loop) | 120 ms | ~8 |
| 16-23 | walk             | 8 (loop) | 85 ms | ~12 |
| 24-31 | run              | 8 (loop) | 70 ms | ~14 |

- **Idle (line 1):** cocky, broad-footed stance with upbeat chest breathing and a relaxed shoulder bounce (twice per loop). The bandana tails and the belt tail sway.
- **Idle, stretch (line 2):** from the same pose he tilts his neck, swings the pauldron arm up and rolls it back, tilts his neck the other way and shakes out his right (sword) arm, then settles with his chin up. Frame 0 of both lines is the same pose, so you can switch between them at frame 0 with no pop (for example, play line 2 every few idle loops).
- **Walk:** a confident, swaggering, broad-shouldered stride with solid heel strikes, a lively arm swing and an upbeat chest bounce (twice per loop). The bandana tails and the belt tail bob with each step.
- **Run:** an energetic charge leaning about 16° forward, with heavy driving steps and a strong bent-arm pump. The bandana tails stream out behind his head, and the belt tail trails back and swings out away from his thigh, so it never cuts into the pouch or the trousers.

Walk and run loop seamlessly (frame 7 runs into frame 0), with the legs and arms on opposite phases.

## Anchor and scale

- **Feet anchor: pixel (64, 97)** in every 128x128 cell. In Godot: `centered = true`, `offset = Vector2(0, -33)`.
- 58.18 px per metre, orthographic camera at 45°, same key and rim lights as the other characters.
- **Height 1.79 m** from the boot soles to the top of the hair, with a broad build (wide shoulders and stance).

## Rig

- Core bones as in the guide (`Hips`, `Chest`, `Head`, arms and legs, `CoatFront/Back.L/R` for the gambeson skirt).
- `Band.01-02`: 2-bone chain on `Head` for the bandana tails. `Strap.01-02`: 2-bone chain on `Hips` for the belt tail. Both hang under gravity with a damped spring.
- The pauldron and its lame follow `UpperArm.L`; the breastplate and straps are on `Chest`.
- Sockets (empties, hidden in renders). The names follow the house `TA_Socket_*` convention:

| Requested socket | Object | Bone |
|---|---|---|
| `socket_right_hand` | `TA_Socket_RightHand` | `Hand.R` |
| `socket_left_hand` | `TA_Socket_LeftHand` | `Hand.L` |
| `socket_upper_back_sword` | `TA_Socket_UpperBackSword` (angled from the right shoulder to the left hip) | `Chest` |
| (extra) | `TA_Socket_LeftHip` | `Hips` |

- Face helpers `TA_EyeLoc.L/.R` and `TA_Mouth`. The pixel pass paints the eyes, the brows and the grin.

## Re-rendering

```
blender -b teammate_a.blend --python-expr "import bpy; exec(bpy.data.texts['ta_pose.py'].as_string()); render_all(r'C:/tmp/raw_ta')"
python ta_pixelize.py C:/tmp/raw_ta ..
```

`render_all(folder, anims, dirs, frames)` takes optional lists, so you can split the work across several Blender processes by direction. Each writes its own `eyes_<tag>.json` and the pixelize script merges them.

## Godot notes

- Texture filter **Nearest**, import with **Compress: Lossless**, mipmaps off.
- `SpriteFrames`: "Add frames from sprite sheet" (Horizontal 8, Vertical 32), or load the matching strip.
- Direction row from a movement or facing vector: `var i = wrapi(int(round(rad_to_deg(dir.angle()) / 45.0)) + 2, 0, 8)` gives the row in the order above (add 8 for the stretch line, 16 for walk, 24 for run).
