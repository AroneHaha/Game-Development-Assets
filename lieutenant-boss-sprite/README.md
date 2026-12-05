# Lieutenant Boss sprite (Act 3 finale boss, base form, 8 directions: idle, coil idle, walk, run)

Humanoid monster swordmaster, built from both reference images. This folder is his calm **base form**. The same rig with the morphed crimson-core left forearm is in [`../lieutenant-boss-morphed-sprite/`](../lieutenant-boss-morphed-sprite/).

**Head:**
- Smooth, armoured, noseless skull in near-black obsidian chitin with midnight-violet cel highlight bands.
- Two swept-back curved obsidian horns rise from his temples, with smaller cheek and ear fins sweeping backward and a central crest.
- Two narrow glowing ruby horizontal eyes, plus a vertical crimson slit third eye centred on his forehead between the horn crests.
- A calm, closed, jagged fang line across his jaw.

**Body:**
- Lean, sculpted chitin exoskeleton (V-taper, pecs, abs, ribcage ridges) with spiked obsidian ridges on both shoulders.
- Glowing crimson vein fissures branch down his throat, sternum, pecs, ribcage and abs, along his arms, and diagonally across his outer thighs.

**Arms:**
- **Right arm** (viewer's left on S): elbow spur and forearm spikes, ending in an intact 5-fingered clawed hand held low in a duelist's ready grip.
- **Left arm** (viewer's right on S): two curved obsidian blade-fins jut up and back from the forearm, with glowing crimson inner grooves, and it ends in an intact clawed hand.

**Lower body:**
- A tattered dark-maroon waist wrap knotted at the front, with a jagged front loincloth and long, ragged side and back tails hanging toward his calves.
- Sinewy chitin legs and 3-toed clawed bare feet with heel spurs.

Weaponless: no mana sword, smoke or wisps are baked into any mesh. Sockets are ready for them in Godot.

Same pipeline, camera and pixel rules as the other characters (see `../CHARACTER_SPRITE_GUIDE.md`). PNG sheets and strips only, no GIFs.

## Files

```
lieutenant_boss_sheet.png       base form, both idle lines, walk and run (1024x4096, 128x128 cells)
strips/idle_<dir>.png           2 lines (1024x256): line 1 breathing idle, line 2 coil
strips/walk_<dir>.png           8-frame stalk loop (1024x128)
strips/run_<dir>.png            8-frame dash loop (1024x128)
source/lieutenant_boss.blend    rigged model with BOTH arm states (LT_Rig, objects prefixed LT_), scene LieutenantSprite,
                                pose/render script lt_pose.py inside
source/lt_pixelize.py           4x renders -> pixel frames, sheet and strips (add --morph for the morphed form)
source/build_lt.py              how the model was built (from a copy of the mentor's rig)
```

## Sheet layout

Directions, top to bottom in each block: `N, NE, E, SE, S, SW, W, NW` (N = back view, S = facing the camera). All 8 are rendered separately, never mirrored, because the arms differ.

| Rows  | Animation | Frames | Frame time | Godot FPS |
|-------|-----------|--------|-----------|-----------|
| 0-7   | idle (breathing) | 8 (loop) | 120 ms | ~8 |
| 8-15  | idle, coil       | 8 (loop) | 130 ms | ~8 |
| 16-23 | walk (stalk)     | 8 (loop) | 100 ms | ~10 |
| 24-31 | run (dash)       | 8 (loop) | 65 ms  | ~15 |

- **Idle (line 1):** a calm, lethal swordmaster stance that never goes fully still:
  - a slow, predatory weight shift from side to side, with the hips turning and the chest counter-twisting
  - deep, menacing breaths that lift the chest and shoulders while the knees sink and rise
  - his head held straight, level and facing forward, while the body moves under it
  - the clawed right hand held low and curling with each breath
  - the finned left hand weaving forward in coiled readiness

  The ragged sash tails and the front flap sweep with the body and an eerie breeze.
- **Idle, coil (line 2):** the same breathing, shifting body, while he rolls his shoulders to one side and then the other (head still straight) and turns the finned left forearm out and back. Frame 0 of both lines is the same pose, so you can switch between them at frame 0 with no pop.
- **Walk, predatory stalk:** a calm, gliding duelist pace on soft knees with controlled clawed steps. His torso stays upright and coiled, a touch forward, and his head stays straight. The clawed right hand is poised low and steady, ready to materialise the mana sword, and the finned left arm is balanced lightly in front. The waist wrap tails flow behind him, and the front flap lifts off the forward thigh.
- **Run, duelist dash:** an aggressive dash leaning about 24° forward, with long, explosive strides and his head level, locked on target. Both arms pump naturally in opposite rhythm: the base finned left arm is still light, so it swings like the empty clawed right arm (neither is swept back, since he holds no sword). In the morphed form the heavy blade arm trails behind instead. The ragged side and back tails whip backward, and the front flap is lifted clear of the legs.

Walk and run loop seamlessly and use the base arms. The morphed sheet has the same walk and run on the same rows.

## Anchor and scale

- **Feet anchor: pixel (64, 97)** in every 128x128 cell. In Godot: `centered = true`, `offset = Vector2(0, -33)`.
- 58.18 px per metre, orthographic camera at 45°, same key and rim lights as the other characters.
- **Height 1.94 m** from the claw soles to the top of the skull, plus about 0.12 m of horn crest (2.06 m overall). He is taller and leaner than the mentor (1.85 m) and the adult protagonist (1.69 m).

## Rig

- Core bones as in the guide (`Hips`, `Chest`, `Head`, arms and legs).
- Waist wrap chains on `Hips` (damped spring plus breeze sway): `Flap.01-02` (front loincloth), `TailL.01-03` and `TailR.01-03` (long side tails), `TailB.01-02` (back tail).
- **Morph arm:** `bone_l_morph_arm` is a child of `Forearm.L`. The two left-arm states live in two collections:
  - `LT_LeftArm_Base`: forearm, fins, hand and claws. Visible by default.
  - `LT_LeftArm_Morph`: parted forearm plates around the glowing mana core, and split blade-prongs, all parented to `bone_l_morph_arm`. Hidden by default.

  To swap mid-combat, toggle the two collections' visibility. The pose script's `prepare(anim)` does this for animations whose name starts with `m`.
- Sockets (empties, hidden in renders). The names follow the house `LT_Socket_*` convention:

| Requested socket | Object | Bone |
|---|---|---|
| `socket_third_eye_laser` | `LT_Socket_ThirdEyeLaser` (in front of the third eye) | `Head` |
| `socket_right_hand_mana_weapon` | `LT_Socket_RightHandManaWeapon` | `Hand.R` |
| `socket_l_projectile_muzzle` | `LT_Socket_LProjectileMuzzle` (at the tips of the morph prongs) | `bone_l_morph_arm` |
| `socket_l_forearm_fx` | `LT_Socket_LForearmFX` (on the mana core) | `Forearm.L` |

- Face helpers `LT_EyeLoc.L/.R`, `LT_Mouth` and `LT_ThirdEye`. The pixel pass paints the two eyes, the third eye and the fang line. The glowing eyes and the core are also modelled, so they show in the raw renders.

## Re-rendering

```
blender -b lieutenant_boss.blend --python-expr "import bpy; exec(bpy.data.texts['lt_pose.py'].as_string()); render_all(r'C:/tmp/raw_lt')"
python lt_pixelize.py C:/tmp/raw_lt ..
python lt_pixelize.py C:/tmp/raw_lt ../../lieutenant-boss-morphed-sprite --morph
```

One `render_all` renders all eight lines (`idle`, `coil`, `walk`, `run`, `midle`, `maim`, `mwalk`, `mrun`). `render_all(folder, anims, dirs, frames)` takes optional lists, so you can split the work across several Blender processes by line or direction. Each writes its own `eyes_<tag>.json` and the pixelize script merges them.

## Godot notes

- Texture filter **Nearest**, import with **Compress: Lossless**, mipmaps off.
- `SpriteFrames`: "Add frames from sprite sheet" (Horizontal 8, Vertical 32), or load the matching strip.
- Direction row from a movement or facing vector: `var i = wrapi(int(round(rad_to_deg(dir.angle()) / 45.0)) + 2, 0, 8)` gives the row in the order above (add 8 for the coil line, 16 for walk, 24 for run).
- Both forms share the same anchor, rows and frame 0 pose, so switching the `SpriteFrames` between this sheet and the morphed sheet at frame 0 has no pop.
