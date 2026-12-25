# Midnight Midway

A co-op zombies game for Roblox, set in an abandoned carnival at night, and the Blender creatures made for it. One to four players board up windows, buy weapons and perks, and hold out against each round.

**In development.** Rounds, zombies, weapons, perks, doors and the HUD are built in Roblox Studio. The Blender creatures are finished as models with animation data, but they are not in the game yet.

## Creatures

The demon dogs and bosses are made in sets, each with its own art style. New sets are added as they are finished. Every model is listed in the [catalogue](art/CATALOGUE.md).

<!-- gallery:start -->
### Waxworks

![The Waxworks dogs and bosses](art/sheets/01-waxworks.png)

### Clockwork Toybox More Bosses

![The Clockwork Toybox More Bosses dogs and bosses](art/sheets/02-clockwork-toybox-more-bosses.png)

### Clockwork Toybox

![The Clockwork Toybox dogs and bosses](art/sheets/02-clockwork-toybox.png)

### Drowned Pier

![The Drowned Pier dogs and bosses](art/sheets/03-drowned-pier.png)

### Ink Show

![The Ink Show dogs and bosses](art/sheets/04-ink-show.png)
<!-- gallery:end -->

### The first set

| | |
|---|---|
| ![Cinderjowl, a heavy demon dog with glowing jowls](art/hounds/previews/hound_cinderjowl_hero.png) | ![Double Bill, two show dogs stapled into one body](art/hounds/previews/hound_doublebill_hero.png) |
| ![Ottokar the Unbroken, a giant strongman boss](art/bosses/humanoid/previews/boss_ottokar_hero.png) | ![The Grand Cacophony, a walking fairground organ boss](art/bosses/machine/previews/grand_cacophony_hero.png) |

## What is where

| Folder | Contents |
|---|---|
| `art/hounds`, `art/bosses` | Demon dogs and bosses, one folder per creature |
| `art/zombies`, `art/weapons`, `art/props` | Zombies, guns, perk machines, gates and other props |
| `art/kit` | The Python toolkit that sculpts, paints, animates, checks and renders the creatures |
| `game/zombie.rbxl` | The Roblox place file |
| `src` | The game's Luau scripts, by system |
| `docs` | Game design and the creature list |
| `tools` | Scripts that run Blender and publish this repository |

Each creature folder holds:

- `blend`: the Blender file
- `glb`: the exported model, plus a JSON file with its joints, sizes and animation clips (walk, attacks, death)
- `previews`: pictures
- `scripts`: the Python that builds it

## Opening things

- **A creature:** open its `.blend` in Blender 5.3 or later, or import its `.glb` into any 3D program. The animations are in the JSON file, not in the GLB.
- **The game:** open `game/zombie.rbxl` in Roblox Studio.
- **Building a creature:** start with [art/kit/README.md](art/kit/README.md). The tools are written for Windows with Git Bash, Python 3.12 and Blender from the Microsoft Store.

One unit in Blender is one stud in Roblox.
