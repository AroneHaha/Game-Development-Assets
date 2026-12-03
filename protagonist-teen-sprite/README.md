# Teen protagonist sprite (15, 8 directions)

The protagonist at 15: about 1.56 m and roughly 5 heads tall, lean. Messy, shorter, spikier white high ponytail with a short bone chain. Silver feather clasp on her **right** side (viewer's left on S), violet eyes (#8b05f2) and white brows. Sleeveless patched olive-gray tunic with a torn, ragged hem over a charcoal sleeveless undershirt. Brown chest strap from her **right** shoulder to her **left** hip, bare upper arms, off-white forearm wraps and charcoal fingerless gloves. Double brown belts with silver buckles, a pouch on each hip, charcoal leggings, medium-gray shin gaiters and worn brown laced boots.

The base animations are weaponless (empty hands). The sword, bow, arrows and quiver appear only in their attacks.

Same pipeline, camera and pixel rules as the protagonist (see `../CHARACTER_SPRITE_GUIDE.md`). No GIF previews: only PNG sheets and strips.

## Files

```
protagonist_teen_sheet.png            idle, walk, run (128x128 cells)
protagonist_teen_sword_sheet.png      idle, walk, run holding the sword (same layout)
protagonist_teen_bow_sheet.png        idle, walk, run holding the bow (same layout)
strips/<anim>_<dir>.png               one strip per loop and direction (idle_S, sword_walk_E, bow_run_NW, ...)
attacks/sword/<pattern>_sheet.png     + attacks/sword/strips/<pattern>_<dir>.png
attacks/bow/...
attacks/magic/wind/...
attacks/magic/fire/...
attacks/magic/ice/...
source/protagonist_teen.blend         rigged model + pose/render script tn_pose.py (inside the file)
source/tn_pixelize.py                 4x renders -> pixel frames, sheets and strips
source/tn_fx.py                       the attack effects (imported by tn_pixelize.py)
```

Every attack pattern has its own sheet (columns = frames, 8 rows = directions) and its own 8 strips. Unrelated attacks are never combined.

Directions, top to bottom in every sheet: `N, NE, E, SE, S, SW, W, NW` (N = back view, S = facing the camera). All 8 are rendered separately, never mirrored, because the clasp, strap and weapons are one-sided.

## Cells and anchors

| Sheets | Cell | Feet anchor | Godot (`centered = true`) |
|--------|------|-------------|---------------------------|
| `protagonist_teen_sheet.png`, `strips/` | **128x128** | **(64, 97)** | `offset = Vector2(0, -33)` |
| everything under `attacks/` | **256x256** | **(128, 161)** | `offset = Vector2(0, -33)` |

The attack cells are bigger only so the effects fit. The character is the same size in both: 58.18 px per metre, same 45° orthographic camera. The attack cell is the base cell with 64 px of margin on each side, so the feet stay at the node origin with the same offset. Switching between a 128 and a 256 sheet causes no jump.

**Height 1.56 m** (0.923x the adult rig, head 1.06x for the younger proportions). On screen, the top of her ponytail is at about row 24 of the 128 cell, ~73 px above the feet anchor. The adult reaches ~79 px, so the teen reads visibly shorter and slighter.

## Base animations

| Rows  | Animation | Frames | Frame time | Godot FPS |
|-------|-----------|--------|-----------|-----------|
| 0-7   | idle      | 8 (loop) | 110 ms | ~9 |
| 8-15  | walk      | 8 (loop) | 85 ms  | ~12 |
| 16-23 | run       | 8 (loop) | 70 ms  | ~14 |

- **Idle:** alert hunter stance. Slightly wide footing, weight a little on the back leg, hands loose and ready. Athletic breathing (chest and shoulders rise about 1 px), a small coiled weight shift, and the ponytail and torn hem drift.
- **Walk:** brisk, confident hunter stride, longer and quicker-looking than the child's. Balanced arm swing, a subtle vertical bob (highest on the passing step), and a light swing in the ponytail and ragged hem.
- **Run:** scrappy athletic sprint with about a 20° forward chest lean. Snappy driving knees that sink into each contact, bent arms pumping (more back than forward), a short flight phase, and a lively backward whip in the ponytail and torn hem. The thighs are set slightly apart so the legs never clip.

## Holding a weapon

`protagonist_teen_sword_sheet.png` and `protagonist_teen_bow_sheet.png` use the same rows as the base sheet: rows 0-7 idle, 8-15 walk, 16-23 run, 8 frames each, same frame times, same 128 cell and feet anchor (64, 97). Legs, torso and ponytail are the base loops frame for frame; only the weapon arm and the weapon change, so you can switch between the empty-handed, sword and bow versions mid-loop (keep the frame index) with no pop.

- **Sword:** relaxed right hand, blade hanging down and back beside her leg, gripped rigidly so it swings with the arm on the walk. On the run the arm stays back and the blade trails low behind her. Scabbard on her hip.
- **Bow:** relaxed left hand, limbs along her leg, tilting with the arm as it swings. Carried on a diagonal with the forearm bent on the run. Quiver on her back, no arrow nocked.

## Attacks

None loop. Each starts from a ready stance close to idle and returns to it, so any attack can follow idle. Frame times are uneven on purpose (slow wind-up, fast strike, a hold on impact). In `SpriteFrames`, set each frame's duration, or use about 12 FPS flat.

| Category | File | Frames | Motion and effects |
|----------|------|--------|--------------------|
| Sword | `sword1_horizontal_cleave` | 12 | Step-in cut from her right to her left. White and cyan blade trail, a horizontal cut line and sparks thrown toward her left. |
| Sword | `sword2_vertical_chop` | 12 | Two-handed overhead chop into the ground. Vertical trail and flash, ground impact ring, cracks, dust and debris. |
| Sword | `sword3_spin_rising_slash` | 16 | Crouch, full 360° spin with a hop, then a rising diagonal finisher. Wide haloed trail, dust ring during the spin, star burst at the top of the cut. |
| Bow | `bow1_normal_shot` | 12 | Nock, draw to the jaw, aim, release. Tip glint while aiming, release ring, purple arrow streak. |
| Bow | `bow2_spin_kneel_shot` | 16 | Full turn with a hop, dropping to one knee, then the shot. Purple turn ring, landing dust, spiral charge at the tip, spiralling arrow. |
| Bow | `bow3_heavy_shot` | 16 | Wide plant and slow over-draw with a back lean, charge glow with particles drawn in, then a recoil slide. Double shockwave, thick beam, impact burst down range, recoil dust. |
| Wind | `wind1_gale_burst` | 14 | Swirl on the ground ahead gathers and compacts, then explodes outward in her facing direction (ring + gust cone). |
| Wind | `wind2_cyclone` | 14 | Right hand winds overhead, then a tornado column travels forward. |
| Wind | `wind3_wind_blades` | 14 | Right sweep, left sweep, crossed fling: three wind crescents flying forward. |
| Fire | `fire1_fireball` | 14 | Fire gathers between the hands, concentrates, is pushed out, and explodes on impact, then smoke. |
| Fire | `fire2_flame_fan` | 14 | Flame in the right palm swept across the front, leaving ground flames that burn down to smoke. |
| Fire | `fire3_meteor_pillar` | 16 | Orb gathered overhead, slammed down, and a pillar of fire erupts ahead with a ground ring and embers. |
| Ice | `ice1_frost_field` | 16 | Palm to the ground: frost spreads ahead in the attack direction, cracks, then a heavy shatter with flying fragments. |
| Ice | `ice2_ice_spikes` | 16 | Spikes erupt one after another along a line ahead, crack, then shatter. |
| Ice | `ice3_ice_lance` | 16 | A lance forms above the raised hand from converging shards, is thrown, and bursts into shards on impact. |

Per-frame durations (ms):

```
sword1  70 70 80 90 40 40 130 70 70 80 80 90
sword2  70 80 90 110 40 40 150 80 80 80 90 100
sword3  70 70 80 90 60 40 40 40 40 50 160 80 80 90 90 100
bow1    70 70 80 80 90 100 110 40 90 80 90 100
bow2    60 60 60 60 60 70 80 80 90 90 100 40 100 80 90 100
bow3    70 70 80 80 90 90 100 110 110 40 150 90 90 90 100 100
wind1   80 70 70 70 70 70 70 80 90 40 90 80 80 90
wind2   70 70 70 70 60 70 70 70 70 70 80 80 90 100
wind3   70 70 40 90 70 40 90 80 40 120 80 80 90 100
fire1   70 70 80 80 80 90 100 40 60 60 80 90 90 100
fire2   70 70 80 60 60 60 60 70 90 90 90 90 100 100
fire3   70 70 80 90 90 100 110 40 60 120 90 90 90 100 100 100
ice1    70 70 80 60 70 80 80 80 80 90 120 130 40 90 100 100
ice2    70 70 80 40 60 60 60 70 90 100 120 40 90 90 100 100
ice3    70 70 80 90 100 100 110 40 50 50 140 90 90 90 100 100
```

**Effects** are baked into the attack frames and drawn in pixel-art palettes: white and cyan slashes, mint wind, yellow-to-red fire with smoke, pale blue ice with dark cracks, purple arrow energy. They are the only semi-transparent pixels (a few fixed alpha steps). Each effect is placed in 3D and projected through the sprite camera, so it points the right way in all 8 directions. Parts behind her body are hidden by it. The projectiles (arrows, fireball, lance, cyclone, wind blades) travel to the edge of the cell or burst inside it; spawn real projectiles in-game if they need to go further.

**Root motion.** She steps forward on several attacks (up to about 0.25 m) and settles back, so the sprite shifts inside the cell. Leave the node position alone.

## Rig and sockets (in the .blend)

- Core bones as in the guide (`Hips`, `Chest`, `Head`, arms and legs), plus `CoatFront/Back.L/.R` driving the tunic panels and `Pony.01-03` for the ponytail (damped spring).
- `Forearm.R` carries a `DrawIK` constraint (target `TN_DrawTarget`, pole `TN_DrawPole`), used only while the bowstring is drawn.
- Sockets: `TN_Socket_RightHand` (Hand.R, sword), `TN_Socket_LeftHip` (Hips, scabbard), `TN_Socket_UpperBack` (Chest, quiver).
- Weapons: `TN_Sword` (blade, guard, grip, pommel), `TN_Scabbard`, `TN_Bow`, `TN_String` (rebuilt every frame from the bow tips to the nock), `TN_Arrow` (purple fletching), `TN_Quiver` with purple fletching over the right shoulder. All are hidden for rendering by default. `tn_pose.py` shows and places them per attack.

## Re-rendering

```
blender -b protagonist_teen.blend --python-expr "import bpy; exec(bpy.data.texts['tn_pose.py'].as_string()); render_all(r'C:/tmp/raw_tn')"
python tn_pixelize.py C:/tmp/raw_tn ..
```

`render_all(folder, anims, dirs, frames)` takes optional lists, so you can split the work across several Blender processes by direction (the held loops are `sword_idle, sword_walk, sword_run, bow_idle, bow_walk, bow_run`). `tn_pixelize.py --only sword1,bow2` rebuilds just those outputs, and it only builds what the raw folder holds.

## Godot notes

- Texture filter **Nearest**, import with **Compress: Lossless**, mipmaps off.
- `SpriteFrames`: "Add frames from sprite sheet". Base sheet: Horizontal 8, Vertical 24. Attack sheets: Horizontal = frame count, Vertical 8. Or load the matching strip.
- Direction row from a movement vector: `var i = wrapi(int(round(rad_to_deg(dir.angle()) / 45.0)) + 2, 0, 8)`.
