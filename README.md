# Game Development Assets

Character sprites for an untitled **2.5D top-down fantasy action RPG** demo built in **Godot**. The game follows a Seraphim girl with white hair and purple eyes through three stages of her life: a child who escapes a raid on her hidden village, a teen raised in the woods by a one-armed mercenary, and an adult guild fighter who uses Fire, Ice and Wind weapon enchants.

## Attack previews

| Sword | Bow |
|:---:|:---:|
| ![Sword light](gifs%20samples/sword%20light.gif) | ![Bow light](gifs%20samples/bow%20light.gif) |
| Light | Light |
| ![Sword medium](gifs%20samples/sword%20medium.gif) | ![Bow medium](gifs%20samples/bow%20medium.gif) |
| Medium | Medium |
| ![Sword heavy](gifs%20samples/sword%20heavy.gif) | ![Bow heavy](gifs%20samples/bow%20heavy.gif) |
| Heavy | Heavy |

### Magic

> **Prototype:** these are base versions only. The effects are still placeholders and will be improved.

| Fire | Ice | Wind |
|:---:|:---:|:---:|
| ![Fire](gifs%20samples/fire%20sample.gif) | ![Ice](gifs%20samples/ice%20sample.gif) | ![Wind](gifs%20samples/wind%20sample.gif) |

## What's in the repo

| Folder | Character | Animations |
|---|---|---|
| [`protagonist-child-sprite/`](protagonist-child-sprite/) | MC, age 7–8 (Act 1) | idle, look-around idle, walk, run |
| [`protagonist-teen-sprite/`](protagonist-teen-sprite/) | MC, age 15 (Act 2) | idle, walk, run (unarmed, sword, bow) + sword, bow, Fire, Ice and Wind attacks |
| [`protagonist-sprite/`](protagonist-sprite/) | MC, adult (Act 3) | idle, walk, run (unarmed, sword, bow), unarmed 3-hit combo + 15 sword, bow and magic attacks |
| [`mentor-sprite/`](mentor-sprite/) | One-armed scarred mercenary mentor | idle, walk, run |
| [`father-sprite/`](father-sprite/) | MC's father | idle |
| [`mother-sprite/`](mother-sprite/) | MC's mother | idle |
| [`teammate-a-sprite/`](teammate-a-sprite/) | Guild teammate A, frontline vanguard | idle, stretch idle, walk, run |
| [`teammate-b-sprite/`](teammate-b-sprite/) | Guild teammate B, methodical defender | idle, observe idle, walk, run |
| [`teammate-c-sprite/`](teammate-c-sprite/) | Guild teammate C, crossbowman | idle, scan idle, walk, run |
| [`villain-sprite/`](villain-sprite/) | Red-Eyed Villain, main villain | idle, conjure idle, walk |
| [`lieutenant-boss-sprite/`](lieutenant-boss-sprite/) | Lieutenant Boss, base form (Act 3 finale) | idle, coil idle, walk, run |
| [`lieutenant-boss-morphed-sprite/`](lieutenant-boss-morphed-sprite/) | Lieutenant Boss, morphed weapon arm | idle, aim idle, walk, run |
| [`gifs samples/`](gifs%20samples/) | Preview GIFs of the attacks above | |

Each character folder has its own `README.md` with the exact sheet layout, frame counts and timings. Every folder follows the same structure:

```
<character>/
  *_sheet.png          full sprite sheet(s)
  strips/              one PNG strip per animation and direction (e.g. walk_SE.png)
  attacks/             weapon and magic attack sheets (teen and adult only)
  source/              rigged .blend model + Python render / pixelize scripts
  README.md
```

## Sprite specs

- **View:** orthographic camera, 45° pitch, 3/4 top-down.
- **Directions:** 8 (`N, NE, E, SE, S, SW, W, NW`), each rendered separately, never mirrored.
- **Cells:** 128×128 px (attacks use 256×256), feet anchored at pixel (64, 97).
- **Scale:** 58.18 px per metre; humanoids are 1.69 m tall so everyone lines up in game.
- **Style:** cel-shaded pixel art with flat colour bands, no dithering, no gradients.

## How the sprites are made

No AI image generation and no hand-painted frames. Each character is:

1. Modelled and rigged in **Blender**.
2. Posed and rendered at 4× from a script stored inside the `.blend` file.
3. Reduced to pixel art by a Python script in `source/` (needs `numpy` and `Pillow`).

Exact commands are in each character's README. To add a new character in the same style, fill in Part 1 of [`CHARACTER_SPRITE_GUIDE.md`](CHARACTER_SPRITE_GUIDE.md); the rest of that file holds the house rules.

## Using them in Godot

Load a sheet as a texture in an `AnimatedSprite2D` / `SpriteFrames` resource with a 128×128 grid (or 256×256 for attacks), one row per direction. Frame times and suggested FPS for each animation are listed in the character READMEs.
