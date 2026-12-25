# Builder 07 report: boss-fight set pieces

All the set pieces are modelled, exported and checked: a cage wagon, a drop gate, a piece of cover in two states, and a boss reward crate. Every file is inside its triangle budget. Nothing has been imported or uploaded, and nothing has been seen in Roblox Studio yet.

The first batch of props (perk machines, Lucky Dip, boards and so on) is covered in `C:\Users\elirc\OneDrive\Pictures\robloxxombie\art\weapons\REPORT.md`.

## Look at these first

1. `C:\Users\elirc\OneDrive\Pictures\robloxxombie\art\props\previews\setpieces_lineup.png` (all five beside a player figure)
2. `C:\Users\elirc\OneDrive\Pictures\robloxxombie\art\props\previews\cage_wagon.png` and `cage_wagon_open.png`
3. `C:\Users\elirc\OneDrive\Pictures\robloxxombie\art\props\previews\boss_crate.png` and `boss_crate_open.png`

`arena_gate.png`, `cover_stall.png` and `cover_stall_wrecked.png` are in the same folder.

## Measured from the exported GLBs

Models are in `art\props\glb\<name>.glb` with `<name>.json` beside each. Sizes are in studs. Every piece has one material and one 512 x 512 texture.

| Piece | W x H x D | Triangles / budget | Mesh objects |
|---|---|---|---|
| cage_wagon | 6.480 x 9.636 x 12.816 | 2,466 / 2,500 | Body 2174, Door 292 |
| arena_gate | 11.980 x 9.633 x 1.000 | 1,196 / 1,200 | arena_gate 1196 |
| cover_stall | 8.000 x 5.300 x 2.601 | 776 / 800 | cover_stall 776 |
| cover_stall_wrecked | 7.814 x 2.159 x 2.927 | 632 / 800 | cover_stall_wrecked 632 |
| boss_crate | 5.714 x 5.550 x 4.457 | 1,496 / 1,500 | Body 1068, Lid 316, Glow 112 |

## How each one works

Positions use Roblox axes, in studs from the ground centre. The front is -Z.

**cage_wagon.** `Door` hinges at (2.10, 4.666, -5.80) on the vertical axis. A negative angle about +Y swings it outwards, about 115 degrees to fully open. The inside is 4.3 wide, 5.78 high and 10.9 long. The doorway is 3.78 wide and 5.66 high, with the floor 1.62 above the ground, so a dog has to jump down. A 9 x 5.5 x 3.5 box was tested against the mesh: it fits inside and leaves through the open doorway without touching anything, stepping over a 0.11 sill. The fit is snug, with 0.14 to spare on each side of the doorway.

**arena_gate.** The rest pose is closed, with the teeth on the ground. Raise it at least 9.7 studs to clear a 9-tall opening. A fast fall of about 0.35 s and a short bounce of 0.25 studs should feel heavy.

**cover_stall and cover_stall_wrecked.** Both share one origin and footprint, so swap them at the same CFrame. The whole counter is 3.91 high, so a standing 5-stud player shoots over it. The wreck is 2.16 at its tallest point and no longer hides a player.

**boss_crate.** A black and gold strongbox called the "Grand Prize strongbox". It has organ-pipe corners and a gold star on the lid, so it can't be mistaken for the Lucky Dip. `Lid` hinges at (0, 3.05, 1.62) on the X axis. A positive angle opens it, about 100 degrees. `Glow` is the star lock and the heap of prize gold, and it stays with the body.

## Checks

- `python art\weapons\scripts\verify_glb.py` reads the exported files without Blender. It checks names, sizes, budgets, closed meshes, texture size, origins, pivots and the wagon fit. All 25 files pass: 7 weapons and 18 props.
- `reimport_check.py` imports the same 25 files back into an empty Blender scene and compares them with their JSON files. All 25 match.
- A scan for overlapping faces that would flicker found nothing left larger than 0.02 square studs. It caught one patch on the crate, now fixed.
- Looking at the renders caught a real fault that the numbers missed: the crate's gold rim was solid, so opening the lid showed a flat gold slab. The rim is now open and the prize shows.

## What is weak

- The wagon's roof scallops and the wreck's planks look simple from close up.
- The prize heap is a smooth glowing mound, not separate coins. An in-game light and some sparkle would help it.
- Collision isn't set up. The wagon should use a few simple boxes in Studio, because its bars would be a costly collision mesh.

## Deviations

- The wagon is 6.48 wide and 9.64 tall because the dog has to fit inside. It won't go through a 9-tall gate, so place it inside the arena.
- The wagon, stall and wreck are up to 0.55 off centre front to back. Their origins are the centre of the wagon box or counter, not of the overhanging parts.
