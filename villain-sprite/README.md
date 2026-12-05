# Red-Eyed Villain sprite (main villain, 8 directions: idle, conjure idle, walk)

Ageless aristocrat mastermind with an early-30s look, built from the reference image. Cool pale alabaster skin, a sharp jaw and a cold, composed half-smirk. Sharp black brows and narrow, piercing dark charcoal eyes with white sclera. Sleek, glossy, swept-back jet-black hair falls long past his shoulders down his upper back, with crisp blue-slate shine bands so it never merges into his coat. Centred on his forehead is a glowing vertical ruby third eye with a dark slit.

**Clothing:**
- Fitted charcoal mandarin-collar inner shirt with a thin silver front seam, and a glowing crimson teardrop brooch at the throat.
- Ankle-length matte charcoal double-breasted robe-coat with a bold burgundy asymmetric crossover lapel trimmed in silver, and small silver buttons.
- Burgundy sleeve cuffs with silver trim over white shirt cuffs.
- A front skirt split just to his right of centre, trimmed in silver, with silver withered-vine filigree at the lower front hem corners.
- A deep maroon waist sash, pinned on his **left** hip (viewer's right on S) by a silver medallion, with two long tails hanging down his left thigh.
- A full-length matte-black overcoat draped over his shoulders like a cape. It has a burgundy lining that shows along the open front, and empty hanging sleeves with burgundy-and-silver cuffs at his sides.
- Black leather dress gloves on both empty hands, and streamlined black boots.

Weaponless and FX-free base version: there is no flame mesh on his hand. Sockets on his left palm and his third eye are ready for the black-crimson flame and energy VFX in Godot.

Same pipeline, camera and pixel rules as the other characters (see `../CHARACTER_SPRITE_GUIDE.md`). PNG sheets and strips only, no GIFs.

## Files

```
villain_sheet.png       both idle lines and walk (1024x3072, 128x128 cells)
strips/idle_<dir>.png   2 lines (1024x256): line 1 breathing idle, line 2 conjure
strips/walk_<dir>.png   8-frame walk loop (1024x128)
source/villain.blend    rigged model (VL_Rig, objects prefixed VL_), scene VillainSprite, pose/render script vl_pose.py inside
source/vl_pixelize.py   4x renders -> pixel frames, sheet and strips
source/build_vl.py      how the model was built (from a copy of the mentor's rig)
```

## Sheet layout

Directions, top to bottom in each block: `N, NE, E, SE, S, SW, W, NW` (N = back view, S = facing the camera). All 8 are rendered separately, never mirrored, because the lapel, the sash and its medallion, and the skirt split are one-sided.

| Rows  | Animation | Frames | Frame time | Godot FPS |
|-------|-----------|--------|-----------|-----------|
| 0-7   | idle (breathing) | 8 (loop) | 120 ms | ~8 |
| 8-15  | idle, conjure    | 8 (loop) | 130 ms | ~8 |
| 16-23 | walk             | 8 (loop) | 100 ms | ~10 |

- **Idle (line 1):** still, chillingly composed stance. Slow, measured breathing, his chin held up with a slow arrogant drift, and his left palm held slightly open in front of him. A slow, eerie breeze wave travels round the draped overcoat (left panel, back, right panel), and the sash tails and long hair drift with it.
- **Idle, conjure (line 2):** from the same pose he lifts his open left palm to chest height as if weighing a flame, tilts his head toward it, then lowers it. Frame 0 of both lines is the same pose, so you can switch between them at frame 0 with no pop. Spawn the flame VFX on `VL_Socket_LeftHandMagic` during frames 2-5.
- **Walk:** an unhurried, gliding aristocratic stride (8 frames, seamless loop). His spine stays upright and his chin up, his left palm is carried a little forward and his right arm barely swings. His boots step out cleanly through the silver-trimmed front split. The draped overcoat billows heavily behind him (twice per loop), and the long hair and the sash tails trail back. The sash tails swing out away from his left thigh. There is no run: he never hurries.

## Anchor and scale

- **Feet anchor: pixel (64, 97)** in every 128x128 cell. In Godot: `centered = true`, `offset = Vector2(0, -33)`.
- 58.18 px per metre, orthographic camera at 45°, same key and rim lights as the other characters.
- **Height 1.88 m** from the boot soles to the top of the hair, lean and regal. He stands a little taller than the mentor (1.85 m) and well over the adult protagonist (1.69 m) and the child (1.21 m).

## Rig

- Core bones as in the guide (`Hips`, `Chest`, `Head`, arms and legs).
- Overcoat: three 2-bone panel chains on `Chest`, `Cloak.L.01-02`, `Cloak.B.01-02` and `Cloak.R.01-02`. The upper coat rides the chest; the lower coat and the hanging sleeves split across the three panels. The idle drives them with a slow travelling wave.
- `Hair.01-02`: 2-bone chain on `Head` for the long back hair (damped spring, partly cancels head turns so it stays on his back).
- `Sash.01-02`: 2-bone chain on `Hips` for the two sash tails (damped spring plus breeze sway).
- The robe skirt is skinned to `Hips` with a little `Thigh.L/R` at the hem, so it never clips the legs.
- Sockets (empties, hidden in renders). The names follow the house `VL_Socket_*` convention:

| Requested socket | Object | Bone |
|---|---|---|
| `socket_left_hand_magic` | `VL_Socket_LeftHandMagic` (on the open left palm) | `Hand.L` |
| `socket_third_eye_fx` | `VL_Socket_ThirdEyeFX` (just in front of the third eye) | `Head` |
| (extra) | `VL_Socket_RightHand` | `Hand.R` |

- Face helpers `VL_EyeLoc.L/.R`, `VL_Mouth` and `VL_ThirdEye`. The pixel pass paints the eyes, the brows, the smirk and the third eye (a crimson diamond with a dark vertical slit facing the camera, a bright sliver from steep angles). The ruby gem is also modelled, so the third eye glows in the raw renders too.

## Re-rendering

```
blender -b villain.blend --python-expr "import bpy; exec(bpy.data.texts['vl_pose.py'].as_string()); render_all(r'C:/tmp/raw_vl')"
python vl_pixelize.py C:/tmp/raw_vl ..
```

`render_all(folder, anims, dirs, frames)` takes optional lists, so you can split the work across several Blender processes by direction. Each writes its own `eyes_<tag>.json` and the pixelize script merges them.

## Godot notes

- Texture filter **Nearest**, import with **Compress: Lossless**, mipmaps off.
- `SpriteFrames`: "Add frames from sprite sheet" (Horizontal 8, Vertical 24), or load the matching strip.
- Direction row from a movement or facing vector: `var i = wrapi(int(round(rad_to_deg(dir.angle()) / 45.0)) + 2, 0, 8)` gives the row in the order above (add 8 for the conjure line, 16 for walk).
