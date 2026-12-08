# Protagonist sprite (female, 8 directions)

Adult female protagonist (~21): white high ponytail with a dark navy hair tie, white brows, royal purple eyes (#8b05f2), a small silver feather clasp on her **right** bangs (viewer's left on S), dark slate double-breasted coat with crisp light-silver trim on the V-lapel, the rectangular front flap and the full length of the split tails, a dark slate wrapped scarf, a layered silver pauldron on the right shoulder, a brown chest strap from her **left** shoulder to her **right** waist, double brown belts, dark brown leather forearm cuffs under curved silver outer plates (plus a small silver guard on the right elbow), dark charcoal gloves and charcoal-black boots. The base animations and the unarmed combo are weaponless (empty hands). The longsword, longbow, arrows and quiver appear only in the weapon and magic attacks (see Weapon and magic attacks).

All sheets and strips were re-rendered from the updated model (same rig, camera, timings and combo as before).

## Files

- `protagonist_sheet.png`: idle, walk and run in one sheet. 1024x3072, **128x128 cells**, 8 columns x 24 rows.
- `protagonist_attack_sheet.png`: the unarmed 3-hit combo. 2560x3072, 20 columns x 24 rows (see Attack combo).
- `strips/<anim>_<dir>.png`: one file per animation and direction (e.g. `walk_SE.png`, `attack2_W.png`).
- `source/protagonist.blend`: the rigged model (`MC_Rig`, objects prefixed `MC_`), animation and render script `mc_pose.py` inside the file.
- `source/mc_pixelize.py`: turns the 4x renders into pixel frames and draws the slash trails. Usage: `python mc_pixelize.py <raw_dir> <out_dir>` (add `--gif` for the compass preview GIFs; off by default).
- `protagonist_sword_sheet.png` and `protagonist_bow_sheet.png`: idle, walk and run while holding the sword or the bow. Same layout as `protagonist_sheet.png` (1024x3072, 128x128 cells, 8 columns x 24 rows), strips as `strips/sword_walk_<dir>.png`, `strips/bow_run_<dir>.png` and so on (see Holding a weapon).
- `attacks/<category>/<pattern>_sheet.png` and `attacks/<category>/strips/<pattern>_<dir>.png`: the 15 weapon and magic attacks, **256x256 cells** (see Weapon and magic attacks).
- `source/mc_attacks.py` (also inside the .blend): poses, weapon placement and render script for those attacks.
- `source/mc_attack_pixelize.py` and `source/mc_fx.py`: pixel pass and the baked effects for those attacks.
- `title/mc_title_idle.gif`: title-screen breathing idle made from the 2D key art (`source/title_art.webp`). 648x666, transparent, framed like the art (bottom cut on the frame edge), 140 frames at 20 fps (7 s loop).
- `title/mc_title_idle_sheet.png`: the same 140 frames as a sprite sheet with full alpha (soft edges, true colour). 9072x6660, **648x666 cells, 14 columns x 10 rows**, read left to right, top to bottom, play at **20 fps**, looping. In Godot: AnimatedSprite2D, SpriteFrames, "Add frames from sprite sheet", Horizontal 14, Vertical 10, select all, FPS 20.
- Rebuild both with `python source/mc_title_idle.py` (pass `1` for full 1296x1333 cells, saved as `mc_title_idle_1x.gif` / `_1x_sheet.png`; that sheet is 18144 px wide, past Godot's 16384 limit).

To re-render all animations in 8 directions, then pixelize:

```
blender -b protagonist.blend --python-expr "import bpy; exec(bpy.data.texts['mc_pose.py'].as_string()); render_all(r'C:/tmp/raw_mc')"
python mc_pixelize.py C:/tmp/raw_mc ..
```

## Directions

Every animation uses this order, clockwise from north:

`N, NE, E, SE, S, SW, W, NW`

N = back view (walking up the screen), S = facing the camera, E = facing right. All 8 are rendered separately, none mirrored, because the pauldron, chest strap and arm band sit on one side.

## Sheet layout

| Rows  | Animation | Frames | Godot FPS |
|-------|-----------|--------|-----------|
| 0-7   | idle      | 8      | 9         |
| 8-15  | walk      | 8      | 12        |
| 16-23 | run       | 8      | 14        |

Example: `walk_SE` is row 8 + 3 = 11. `run_W` is row 16 + 6 = 22.

## Attack combo

Three unarmed hits, each a different motion, all ending in a recovery to idle:

| Rows  | Animation | Frames | Move | Slash trail |
|-------|-----------|--------|------|-------------|
| 0-7   | attack1   | 16 | step-in right cross (straight thrust) | frames 7-9 |
| 8-15  | attack2   | 14 | lead left hook (horizontal sweep, torso unwinds the other way) | frames 4-6 |
| 16-23 | attack3   | 20 | leaping two-fisted hammer, diagonal chop from over the right shoulder, heavy landing | frames 8-11, wider with a soft glow |

None of them loop. Per-frame durations in ms (uneven on purpose: slow wind-up, fast strike, a hold on impact):

- attack1: `70, 70, 70, 80, 80, 100, 120, 40, 120, 60, 70, 80, 80, 80, 80, 90`
- attack2: `60, 60, 70, 90, 40, 110, 60, 70, 70, 80, 80, 80, 80, 90`
- attack3: `60, 70, 70, 90, 60, 60, 70, 100, 40, 170, 70, 80, 90, 90, 90, 90, 90, 90, 100, 100`

At a flat rate about 12 FPS is close. In `SpriteFrames` you can set each frame's duration to match.

**Chaining.** attack2 and attack3 start from the previous hit's follow-through pose, not from idle, so only play them as combo follow-ups:

- attack1 frames 0-10, then on combo input jump to attack2 frame 0. Without input, let attack1 finish (frames 11-15 return to idle).
- attack2 frames 0-8, then on combo input jump to attack3 frame 0. Without input, let attack2 finish (frames 9-13 return to idle).
- attack3 plays to the end and returns to idle.

Frames 10 (attack1) and 8 (attack2) are the cancel points: the body is momentarily still there, so the switch has no pop.

**Root motion.** She lunges forward during the combo (up to about 0.22 m on attack1, 0.28 m on attack2, 0.30 m on attack3) and steps back during each recovery, so the sprite shifts inside the cell. Leave the node's position alone and keep the origin at the feet.

**Slash trails.** The white trails are baked into the attack frames. They're the only semi-transparent pixels in the sprites (a few fixed alpha steps); everything else uses the hard alpha cutoff. Parts of a trail that pass behind her body are hidden by it.

## Holding a weapon

`protagonist_sword_sheet.png` and `protagonist_bow_sheet.png` use the same rows as the base sheet: rows 0-7 idle, 8-15 walk, 16-23 run, 8 frames each, same frame times (110 / 85 / 70 ms), same 128 cell and feet anchor (64, 97). Legs, torso and ponytail are the base loops frame for frame; only the weapon arm and the weapon change. So you can switch between the empty-handed, sword and bow versions mid-loop (keep the frame index) with no pop.

- **Sword:** longsword in the relaxed right hand, blade hanging down and back beside her leg. It is gripped rigidly, so it swings with the arm on the walk. On the run the arm stays back and the blade trails low behind her. The scabbard stays on her hip.
- **Bow:** longbow in the relaxed left hand, limbs along her leg, tilting with the arm as it swings. On the run the forearm is bent and the bow is carried on a diagonal. The quiver is on her back. No arrow is nocked.

Re-render with `render_all(r'C:/tmp/raw_mc_held', anims=['sword_idle','sword_walk','sword_run','bow_idle','bow_walk','bow_run'])` from `mc_attacks.py`, then `python mc_attack_pixelize.py C:/tmp/raw_mc_held ..` (it builds only what the raw folder holds).

## Weapon and magic attacks

The same 15 attack slots as the teen set, re-choreographed for the adult: wider grounded stances, longer wind-ups and follow-throughs, bigger and layered effects. She uses a longer sword (0.75 m blade, hand-and-a-half grip) and a longer bow (1.30 m) than the teen.

```
attacks/sword/        sword1_twin_crescent, sword2_earthsplitter, sword3_piercing_tempest
attacks/bow/          bow1_normal_shot, bow2_spin_slide_volley, bow3_charged_heavy_shot
attacks/magic/wind/   wind1_tempest_burst, wind2_twin_cyclone, wind3_gale_waltz
attacks/magic/fire/   fire1_blazing_comet, fire2_inferno_crescent, fire3_sunfall
attacks/magic/ice/    ice1_glacial_domain, ice2_glacier_rampart, ice3_frost_javelins
```

Every pattern has its own sheet (columns = frames, 8 rows = directions `N, NE, E, SE, S, SW, W, NW`) and its own 8 strips in `strips/`. No GIFs.

**Cells.** **256x256**, feet anchor **(128, 161)**, so use the same `offset = Vector2(0, -33)` as the 128 sheets. She is drawn at the same 58.18 px per metre. The cell is the base cell with 64 px of margin on each side, so switching between a 128 sheet and a 256 sheet causes no jump. The attacks render the whole 256 cell, because the adult sword reach and lunges go past the teen's 192 px body area.

| Category | File | Frames | Motion and effects |
|----------|------|--------|--------------------|
| Sword | `sword1_twin_crescent` | 14 | Rising diagonal cut from her low right to high left, the blade turns over, then a driving horizontal return cut on a pivot step. Each cut throws a crescent wave forward; sparks and pivot dust on the second. |
| Sword | `sword2_earthsplitter` | 16 | Gathers low, leaps with the blade raised two-handed, and drives it into the ground on landing. Energy builds on the raised blade, then flash, triple shockwave ring, a glowing fissure running forward, rocks thrown up along it, dust ring. |
| Sword | `sword3_piercing_tempest` | 20 | Finisher. Coiled back stance, explosive lunge thrust with a spiral piercing line and sonic rings, a full spin with a hop (haloed sweeping trail, dust and wind rings), then a wide horizontal cut that sends a huge double crescent forward. |
| Bow | `bow1_normal_shot` | 12 | One smooth pull to full draw (a frame earlier than the teen), steady hold, release that kicks her back half a step. Tip glint, twin release rings, sonic ring, long streak, impact spark down range. |
| Bow | `bow2_spin_slide_volley` | 16 | Full turn with a hop, lands sliding back into a kneel, draws, and looses a three-arrow fan. Purple turn rings, skid dust along the slide, orbiting charge at the tip. |
| Bow | `bow3_charged_heavy_shot` | 16 | Same frame count and timing as the teen's heavy shot; the weight comes from momentum. She raises the bow high, brings it down into the draw while winding back, rocks onto her rear leg in the over-draw, then drives forward through the release. Energy coils up the shaft into a growing orb with orbit rings and crackle, the ground is pulled in toward her, then a flash, a wide beam with triple shockwaves, a scorch line, a big impact burst and step-in dust. |
| Wind | `wind1_tempest_burst` | 14 | Arms sweep open, wind spirals up around her and lifts her off her heels, she pulls it into her palms and blasts it out: three vertical rings rushing forward, a wide gust cone, dust ring. |
| Wind | `wind2_twin_cyclone` | 14 | Both hands wind opposite circles overhead, then two tornadoes travel forward, orbiting each other. |
| Wind | `wind3_gale_waltz` | 14 | A spinning turn with arms flung wide throws wind blades out all around her, then crossed arms fling a giant crossed pair forward. |
| Fire | `fire1_blazing_comet` | 14 | Fire spirals into her hands, is wound back to her right hip and packed white-hot, then both palms drive out a comet with a long tail that detonates down range with two follow-up blasts. |
| Fire | `fire2_inferno_crescent` | 14 | Low twist back, then a sweeping arm drags a double crescent wall of flame across her front; the wall rolls outward and burns down to smoke. |
| Fire | `fire3_sunfall` | 16 | A sun grows overhead, a small hop, she slams it down; a burning crack runs forward and three pillars of fire erupt one after another, each taller than the last. |
| Ice | `ice1_glacial_domain` | 16 | Hands up, then she drops to a knee and slams both palms down. Frost spreads in a full circle around her, crystals rise along the rim, cracks run out, and everything shatters outward. |
| Ice | `ice2_glacier_rampart` | 16 | Arms rise and drive down-forward; two lines of spikes erupt and converge in a V, and a giant spike bursts up where they meet. Then it all shatters. |
| Ice | `ice3_frost_javelins` | 16 | Three lances form in a fan above her while her left hand aims, then she hurls them one after another; each bursts into shards and frost where it lands. |

Per-frame durations (ms):

```
sword1  70 70 80 90 40 40 60 40 40 130 70 80 90 100
sword2  70 70 80 90 70 70 80 40 40 170 80 80 90 90 100 100
sword3  70 70 80 90 40 40 120 60 50 40 40 40 40 50 170 80 80 90 100 100
bow1    70 70 80 80 90 100 110 40 90 80 90 100
bow2    60 60 60 60 60 70 80 80 90 90 100 40 100 80 90 100
bow3    70 70 80 80 90 90 100 110 110 40 150 90 90 90 100 100
wind1   80 70 70 70 70 70 70 80 90 40 90 80 80 90
wind2   70 70 70 70 60 70 70 70 70 70 80 80 90 100
wind3   70 70 50 50 50 50 80 80 40 120 80 80 90 100
fire1   70 70 80 80 80 90 100 40 60 60 80 90 90 100
fire2   70 70 80 60 60 60 60 70 90 90 90 90 100 100
fire3   70 70 80 90 90 100 110 40 60 120 90 90 90 100 100 100
ice1    70 70 80 60 70 80 80 80 80 90 120 130 40 90 100 100
ice2    70 70 80 40 60 60 60 70 90 100 120 40 90 90 100 100
ice3    70 70 80 90 100 100 110 40 50 50 140 90 90 90 100 100
```

None loop. Each starts from a ready stance close to idle frame 0 and returns to it, so any of them can follow idle. They are separate from the unarmed combo and don't chain into it.

**Effects** are baked into the frames in pixel-art palettes (white and cyan slashes, mint wind, yellow-to-red fire with smoke, pale blue ice with dark cracks, purple arrow energy) and are the only semi-transparent pixels. Each one is placed in 3D and projected through the sprite camera, so it points the right way in all 8 directions, and parts behind her are hidden by her body. Projectiles travel to the cell edge or burst inside it; spawn real projectiles in-game if they need to go further.

**Root motion.** She moves inside the cell on several attacks (up to about 0.4 m forward on sword3, about 0.3 m back on the bow2 slide) and settles back. Leave the node position alone.

**Weapons in the .blend** (collection `MC_Weapons`, hidden for rendering by default): `MC_Sword` (blade, guard, grip, pommel), `MC_Scabbard` (on bone Hips), `MC_Bow`, `MC_String` (rebuilt every frame from the bow tips to the nock), `MC_Arrow` (purple fletching), `MC_Quiver` (on bone Chest, purple fletching over the shoulder). `Forearm.R` has a `DrawIK` constraint (target `MC_DrawTarget`, pole `MC_DrawPole`), used only while the string is drawn. `mc_attacks.py` shows and places the weapons per attack and hides them again afterwards, so `mc_pose.py` renders stay weaponless.

To re-render the attacks (split across several Blender processes by direction if you like), then pixelize:

```
blender -b protagonist.blend --python-expr "import bpy; exec(bpy.data.texts['mc_attacks.py'].as_string()); render_all(r'C:/tmp/raw_mc_atk', dirs=['N','NE'])"
python mc_attack_pixelize.py C:/tmp/raw_mc_atk ..
```

`render_all(folder, anims, dirs, frames)` takes optional lists. `mc_attack_pixelize.py --only sword1,bow3` rebuilds just those outputs.

In Godot, attack sheets use "Add frames from sprite sheet" with Horizontal = frame count, Vertical 8.

## Anchor and scale

- **Feet anchor: pixel (64, 97)** in every 128x128 cell. Set the sprite offset so this point sits on the character's position (`offset = Vector2(0, -33)` with `centered = true`).
- Scale: 58.18 px per metre (orthographic). She is 1.69 m tall. The 45° camera foreshortens her, so on screen she stands about 72 px from feet to crown and about 79 px to the top of the ponytail, inside the 64–80 px target.
- Camera: orthographic, 45° pitch. Light from the top front left, plus a rim light.

## Sockets (in the .blend)

| Empty                  | Bone   | Use                    |
|------------------------|--------|------------------------|
| `MC_Socket_RightHand`  | Hand.R | held weapon            |
| `MC_Socket_LeftHip`    | Hips   | sheathed sidearm/blade |
| `MC_Socket_UpperBack`  | Chest  | back-carried weapon    |

They follow the rig in every animation. To try a weapon, parent a mesh to the empty and re-render.

## Godot notes

- Set texture filtering to **Nearest** (Project Settings > Rendering > Textures > Canvas Textures > Default Texture Filter), or per node `texture_filter = Nearest`. Otherwise the pixels blur.
- Import with **Compress: Lossless** and mipmaps off.
- In `SpriteFrames`, use "Add frames from sprite sheet" (Horizontal 8, Vertical 24) and pick one row per animation, or load the matching file from `strips/`.
- Pick the direction from a movement vector: `var i = wrapi(int(round(rad_to_deg(dir.angle()) / 45.0)) + 2, 0, 8)` gives the index in the order above (Godot's y axis points down, so up the screen is N).
