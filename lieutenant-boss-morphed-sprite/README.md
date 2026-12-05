# Lieutenant Boss sprite (morphed form, 8 directions: idle, aim idle, walk, run)

The Lieutenant Boss with his **morphed combat left forearm**, built from the second reference image. His left forearm's obsidian plates have parted and unfurled around a bright, glowing crimson mana core, which fuses into elongated split blade-prongs and emitter claws reaching past where his hand was, with glowing crimson inner edges. Everything else matches the base form: the obsidian chitin body with crimson veins, the horns and three glowing eyes, the clawed right hand, and the tattered maroon waist wrap. The base form and the full description are in [`../lieutenant-boss-sprite/`](../lieutenant-boss-sprite/).

No floating smoke ribbons are baked in. Spawn the dark-crimson wisps and projectiles on the sockets in Godot.

Same pipeline, camera and pixel rules as the other characters (see `../CHARACTER_SPRITE_GUIDE.md`). PNG sheets and strips only, no GIFs.

## Files

```
lieutenant_boss_morphed_sheet.png   morphed form, both idle lines, walk and run (1024x4096, 128x128 cells)
strips/idle_<dir>.png               2 lines (1024x256): line 1 breathing idle, line 2 aim
strips/walk_<dir>.png               8-frame stalk loop (1024x128)
strips/run_<dir>.png                8-frame dash loop (1024x128)
```

There is no separate model. This form is the hidden `LT_LeftArm_Morph` collection inside `../lieutenant-boss-sprite/source/lieutenant_boss.blend`, on the same rig, so he can shift arms mid-combat without a rebuild.

## Sheet layout

Directions, top to bottom in each block: `N, NE, E, SE, S, SW, W, NW` (N = back view, S = facing the camera). All 8 are rendered separately, never mirrored.

| Rows  | Animation | Frames | Frame time | Godot FPS |
|-------|-----------|--------|-----------|-----------|
| 0-7   | idle (breathing), morphed arm | 8 (loop) | 120 ms | ~8 |
| 8-15  | idle, aim                     | 8 (loop) | 120 ms | ~8 |
| 16-23 | walk (stalk), morphed arm     | 8 (loop) | 100 ms | ~10 |
| 24-31 | run (dash), morphed arm       | 8 (loop) | 65 ms  | ~15 |

- **Idle (line 1):** the same living swordmaster idle as the base form (same frame 0 pose, weight shift, deep breathing with knee sink, head held straight, flexing right claw and sash sweep), with the weapon forearm weaving forward in coiled readiness.
- **Idle, aim (line 2):** while the body keeps breathing and shifting, he raises the weapon forearm forward to take aim, turning his chest behind it while his head stays facing forward. The arm holds steady on target for two frames (3-4, a good moment to charge a shot at `LT_Socket_LProjectileMuzzle`), then lowers again. Frame 0 of both lines is the same pose.
- **Walk and run:** the same predatory stalk and duelist dash as the base form (same body, timing and wrap motion), with the weapon forearm carried a little higher in the walk so the long blade-prongs point ahead. In the dash the blade forearm trails low behind him like a dragged sword, ready to swing up on arrival, while the empty right claw pumps close to his body. In every walk and run frame, a mesh intersection test confirms that the prongs and plates stay clear of both legs. Rows 16-31 line up with the base sheet, so you can swap sheets mid-stride on the same frame.

## Anchor and scale

- **Feet anchor: pixel (64, 97)** in every 128x128 cell. In Godot: `centered = true`, `offset = Vector2(0, -33)`.
- 58.18 px per metre, orthographic camera at 45°. Height 1.94 m to the top of the skull, plus about 0.12 m of horns.

## Rig and sockets

Same rig as the base form (`LT_Rig`). The morph meshes are parented to `bone_l_morph_arm`, a child of `Forearm.L`.

| Requested socket | Object | Bone |
|---|---|---|
| `socket_l_projectile_muzzle` | `LT_Socket_LProjectileMuzzle` (at the prong tips) | `bone_l_morph_arm` |
| `socket_l_forearm_fx` | `LT_Socket_LForearmFX` (on the mana core) | `Forearm.L` |
| `socket_third_eye_laser` | `LT_Socket_ThirdEyeLaser` | `Head` |
| `socket_right_hand_mana_weapon` | `LT_Socket_RightHandManaWeapon` | `Hand.R` |

## Re-rendering

From `../lieutenant-boss-sprite/source/`:

```
blender -b lieutenant_boss.blend --python-expr "import bpy; exec(bpy.data.texts['lt_pose.py'].as_string()); render_all(r'C:/tmp/raw_lt', anims=['midle', 'maim', 'mwalk', 'mrun'])"
python lt_pixelize.py C:/tmp/raw_lt ../../lieutenant-boss-morphed-sprite --morph
```

## Godot notes

- Texture filter **Nearest**, import with **Compress: Lossless**, mipmaps off.
- `SpriteFrames`: "Add frames from sprite sheet" (Horizontal 8, Vertical 32), or load the matching strip.
- Direction row: `var i = wrapi(int(round(rad_to_deg(dir.angle()) / 45.0)) + 2, 0, 8)` (add 8 for the aim line, 16 for walk, 24 for run).
- To morph mid-fight, switch the `AnimatedSprite2D` from the base sheet to this one at frame 0. Both share the anchor, the rows and the frame 0 body pose.
