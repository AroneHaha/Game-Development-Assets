# Character Sprite Guide

Reusable instructions for making a new character in the same style, motion and quality as the protagonist (`protagonist-sprite/`).

**How to use:** copy this whole file into the request and fill in **Part 1** only. Parts 2–7 are the fixed house rules and apply to every character unless Part 1 explicitly overrides one.

---

## Part 1: Character sheet (fill this in)

```
Name / file prefix:      e.g. "Ranger" / RG_
Role:                    protagonist / ally / NPC / enemy
Body type:               humanoid | non-humanoid (describe)
Age and build:           e.g. adult, lean / broad / small
Gender presentation:
Height:                  leave blank for the humanoid standard (Part 2), or give one for non-humanoids

Hair:                    style, length, colour, ties/ornaments (and anything that should swing)
Face and eyes:           eye colour, scars, markings, expression
Skin tone:

Outfit, outer layer:     coat / cloak / armour; length; how it moves
Outfit, mid layer:       shirt, vest, scarf, etc.
Outfit, lower body:      trousers, skirt, boots
Armour / metal parts:    which side, what shape
Straps, belts, pouches:
Gloves / bracers:

Colour palette:          base, secondary, one accent, metal, leather
One-sided details:       anything only on the left or right (pauldron, eye colour, holster, arm band)
Weapon:                  none (empty hands + sockets) | describe it
Fighting style:          e.g. unarmed brawler, swordswoman, heavy axe; used to design the 3 attacks
Movement personality:    e.g. calm and upright, cocky, heavy and grounded, light and quick
Reference image:         attach if any; follow it as faithfully as possible
```

Movement personality only nudges posture and timing (stance width, lean, how springy). It never breaks Parts 4–5.

---

## Part 2: Art style (fixed)

**Pipeline.** Build the character as a 3D model in Blender, rig it, pose it with a script, render it, and turn the renders into pixel art with a script. No AI image generation and no hand-painted frames.

**Camera and scale**
- Orthographic camera, 45° pitch, 3/4 top-down view.
- 128×128 px cells. Feet anchor at pixel **(64, 97)** in every frame.
- 58.18 px per metre. Render at 4× (512 px) on a transparent background, then reduce to 128.
- **Humanoid standard height: 1.69 m** without hair crests, hats or horns. Every human or humanoid uses this height so they line up in game; the 45° camera makes that about 72 px on screen (64–80 px target). Only non-humanoids may differ, and they still use the same camera and px per metre.
- The sprite must never touch the cell edge (leave room for the outline).

**Proportions and shapes**
- Anime-leaning adult proportions, about 5–5.5 heads tall.
- Sculpted, tapered forms: not blocky and not cylinder-looking. Taper limbs, shape the torso (chest, waist, hips), and give clothing real panels and folds.
- Layered clothing that reads at 1×: separate coat panels, collar, belts, straps and trims.
- The silhouette must read clearly at 1× in all 8 directions.

**Shading (cel style)**
- Flat colour bands from the light, plus a mild ambient-occlusion darkening (0.6–1.0). No smooth gradients, no dithering, no texture noise.
- Fabric, leather, skin: 2–3 bands. Metal: 4 bands with one crisp specular highlight.
- Hue-shifted shadows, never just darker grey:
  - hair: shadows shift toward lavender/cool
  - fabric: indigo-charcoal shadows
  - skin: peach shadows
  - leather: deeper red-brown
  - metal: cool steel with a near-white specular
- Lighting: one key light from the top front left, plus one soft rim light. Nothing else.

**Pixel conversion**
- Majority-colour downsampling: each output pixel takes the most common colour in its 4×4 block. Never blend colours.
- Hard alpha: a pixel is opaque if at least half its block is covered, otherwise fully transparent.
- **1 px outer outline** in dark indigo `(30, 26, 44)`.
- **Internal creases:** where one part overlaps another, darken the lower part's edge pixel. Front-to-back priority: hair > scarf/skin > metal > leather/gloves > sleeves > boots > coat/trousers. No creases on thin trim, skin or eyes.
- **Eyes** are painted on after conversion: a lash pixel, an iris pixel in the eye colour, and a highlight. 2 px wide when facing the camera, 1 px in profile, hidden when facing away.

**Palette and vibe**
- Muted dark-fantasy palette: desaturated bases (slate, charcoal, dirty white, earth tones), one secondary colour, and at most one accent.
- Steel/silver metals, brown leathers.
- No neon, no saturated glows, no gradient fills, nothing glowing on the body.
- Colours stay identical across every frame and direction.

**Directions**
- 8 directions, in this order everywhere: **N, NE, E, SE, S, SW, W, NW** (N = back view, S = facing the camera).
- Every direction is rendered separately and never mirrored, so one-sided details stay on the correct side.

---

## Part 3: Model and rig (fixed)

- **Orientation:** the character faces −Y; +X is the character's left.
- **Naming:** every object gets the character's prefix (e.g. `RG_Rig`, `RG_Coat`, `RG_Hair`). One scene per character.
- **Core bones (same names every time):** `Hips`, `Chest`, `Head`, `UpperArm/Forearm/Hand.L/.R`, `Thigh/Shin.L/.R`.
- **Secondary bones as needed:**
  - long hair or ponytail: a 3-bone chain (`Pony.01–03` or `Hair.01–03`)
  - coats and capes: `CoatFront.L/.R` and `CoatBack.L/.R`
  - other dangling items (tails, scarves, tassels): their own short chains
- **Sockets:** empties parented to bones, even if the character carries no weapon:
  - `<P>_Socket_RightHand` (Hand.R)
  - `<P>_Socket_LeftHip` (Hips)
  - `<P>_Socket_UpperBack` (Chest)
- **Ground contact:** every frame, the lowest sole is planted at ground level. Only real jumps (`air`) lift it.
- **Clothing behaviour:**
  - Front coat panels lift away from a forward-swinging thigh.
  - Back panels flare with speed and with a backward-swinging thigh.
  - Panels widen slightly in big motions.
  - Nothing ever clips through the legs.
- **Hair and dangling items:** a damped spring (stiffness ≈ 45, damping ≈ 5) driven by the head's movement and turns.
  - Each lower segment lags the one above by ≈ 0.05 s.
  - Add a small idle sway.
  - Damp the push on big jumps and landings, so hair never whips out flat or hooks into a crescent.
  - The spring carries over between chained animations instead of resetting.
- **Eye helpers:** an empty at each eye and one at the head centre, so the pixel script can place and hide the eyes.

---

## Part 4: Locomotion (fixed)

All three loop seamlessly.

| Anim | Frames | Frame time | Godot FPS |
|------|--------|-----------|-----------|
| idle | 8 | 110 ms | ~9 |
| walk | 8 | 85 ms | ~12 |
| run  | 8 | 70 ms | ~14 |

**Idle**
- Relaxed contrapposto: weight on one leg, the other knee soft, hips and shoulders tilted opposite ways.
- Slow breathing in the chest and shoulders, a tiny head drift a beat behind.
- Hair and cloth sway gently. Never a frozen T-pose with only a bob.

**Walk**
- Full stride with the arms swinging opposite the legs.
- Hips twist with the leading leg and the chest counter-twists.
- About 3° forward lean and a small vertical bob.
- The knee bends on the passing leg, and the heel strikes then rolls.
- Coat panels follow the legs, and the hair bounces slightly.

**Run**
- 15–20° forward lean from the hips, not just a tilted head.
- Elbows bent about 85° and pumping, with higher knee lift and a short airborne phase.
- Stronger hip and chest twist, coat flaring behind, hair streaming back.

---

## Part 5: Attacks (fixed rules, character-specific moves)

Every character gets a **3-hit combo** designed from Part 1's fighting style.

**Every attack has 5 phases**
1. **Anticipation:** an exaggerated wind-up. The body coils away from the strike direction, weight loads onto the back leg or sinks low.
2. **Execution:** a fast strike (one short frame).
3. **Impact:** a held frame at full extension.
4. **Follow-through:** the body keeps rotating past the target, the arms and cloth overshoot, the hair lags.
5. **Recovery:** an eased return to idle.

**Timing.** Uneven on purpose: wind-up 60–120 ms per frame, strike 40 ms, impact hold 100–170 ms, follow-through and recovery 60–100 ms.

**Body mechanics**
- **Kinetic chain:** legs and hips start the move, then the chest, then the shoulder, then the arm or weapon. The hips lead the chest by a beat.
- **Weight transfer:** step or drive onto the front leg on the strike; the back leg extends.
- **Counter-rotation:** the torso winds one way to build power, then unwinds through the strike.
- **Head lock:** the head stays on the target while the torso twists.
- **The off hand works too:** it guards, pulls back for balance, or loads the next hit.
- Legs are never static during an attack.
- Joints stay within natural range: no hyperextended elbows or knees, no impossible shoulder or neck turns.
- Never a static body with only an arm swinging.

**Combo structure**
- **Hit 1:** a quick, direct opener.
- **Hit 2:** a different direction and motion that naturally follows Hit 1. It uses Hit 1's ending (usually the torso still wound) as its wind-up.
- **Hit 3:** the finisher and the heaviest hit. It has the biggest wind-up, often a hop, spin or drop, the longest impact hold, a deep landing, and the slowest recovery.
- Each hit has a distinct strike path. Pick one of each, for example: a straight thrust, a horizontal sweep, and a vertical or diagonal chop.
- **Chaining:** Hit 2 starts from Hit 1's follow-through pose, and Hit 3 from Hit 2's. Cancel frames sit on still poses, so switching has no pop.
- Each hit has its own recovery to idle, for when the player stops mid-combo.
- **Root motion:** forward travel of at most 0.30 m per hit, stepped back during recovery. The sprite must stay inside the cell in every direction; south-facing frames are the tightest.
- **Armed characters:** same rules, but the motion is built around the weapon's weight and reach. Heavy weapons get longer wind-ups and recoveries; light weapons get faster strikes.

**Slash trail (every attack)**
- A white, curved, tapered crescent that follows the striking hand, foot or weapon tip:
  - thin, faint tail
  - thickest near the head
  - the head meets the limb or weapon
- The arc bulges outward mid-swing (about 1.15–1.35×) to exaggerate speed, but stays on the real path.
- **When it shows:** only during the strike frames, then it fades over 2 frames (3 for the finisher). Never during wind-up or recovery.
- **Look:** a few stepped transparency levels, no smooth blur.
- **Occlusion:** parts that pass behind the body are hidden by it.
- **Size:** about 4 px at its widest for hits 1–2. The finisher is about 6 px with a soft halo, so it's larger and brighter.
- Each hit's trail follows its own path.
- The trail is a separate effect. Never make the body, arm or weapon glow.

---

## Part 6: Deliverables (fixed)

Folder `<name>-sprite/`:

- `<name>_sheet.png`: idle, walk and run. 8 columns × 24 rows of 128×128 cells. Rows: idle 0–7, walk 8–15, run 16–23, in the direction order from Part 2.
- `<name>_attack_sheet.png`: attack1, attack2 and attack3, 8 rows each, columns = longest attack.
- `strips/<anim>_<dir>.png`: one row per animation and direction.
- `preview_hd.gif`: 2× compass layout (each direction in its compass position), cycling idle → walk → run.
- `preview_combo.gif`: 2× compass layout: walk → full combo → idle.
- `source/<name>.blend`: only that character's scene, rigged, cleanly named, with sockets and the pose script inside. Plus the pixelize script.
- `README.md`: cell size, feet anchor, px per metre, sheet layout, FPS and per-frame durations, combo chaining (cancel frames), root-motion distances, socket names, and Godot notes:
  - Nearest texture filter
  - lossless import, no mipmaps
  - sprite offset to the feet anchor
  - the direction-from-vector snippet

---

## Part 7: Quality checklist (before delivering)

- [ ] Same height as the other humanoids (unless non-humanoid); feet on the anchor in every frame.
- [ ] The body never touches the cell edge, even in the deepest lunge in S/SE/SW. A trail's tip may run off the edge.
- [ ] One-sided details are on the correct side in all 8 directions.
- [ ] Eyes are on the face in front and three-quarter views and hidden in back views.
- [ ] Nothing clips: coat panels clear the legs, and the hands don't pass through the torso.
- [ ] Hair and cloth lag naturally, never flat or hooked, and stay continuous across combo cancels.
- [ ] Idle, walk and run loop with no jump between the last and first frame.
- [ ] Each attack shows all 5 phases; the three hits have distinct paths, and the finisher is clearly heaviest.
- [ ] Trails appear only on strike frames and fade out; no glow on the character.
- [ ] Every frame was checked visually as pixel output, not just the 3D renders.
- [ ] No leftover test renders or scratch scripts in the delivery folder.

---

## Example: Part 1 filled in for the current protagonist

```
Name / file prefix:      Protagonist / MC_
Role:                    protagonist
Body type:               humanoid
Age and build:           adult woman, slim, athletic
Height:                  (standard)
Hair:                    white, long high ponytail with a dark tie, bangs and side locks; the ponytail swings
Face and eyes:           violet eyes
Outfit, outer layer:     double-breasted dark slate coat, silver buttons and centre piping, split tails with silver trim
Outfit, mid layer:       dark slate scarf
Outfit, lower body:      dark trousers, brown boots
Armour / metal parts:    silver pauldron on the right shoulder; silver bracers
Straps, belts, pouches:  diagonal brown chest strap with buckle; two brown belts with silver buckles; brown band on the right upper arm
Gloves / bracers:        dark gloves, silver bracers
Colour palette:          dark slate base, silver secondary, brown leather, violet accent (eyes only)
One-sided details:       right pauldron, right arm band, chest strap direction
Weapon:                  none (empty hands, sockets ready)
Fighting style:          unarmed: right cross -> left hook -> leaping two-fisted hammer
Movement personality:    composed and upright, quick on the strike
```

> Note: the older wanderer (`wanderer-sprite/`) predates this standard: 50° camera, 67 px/m, realistic proportions. Re-render him to this guide if he needs to stand beside the newer characters.
