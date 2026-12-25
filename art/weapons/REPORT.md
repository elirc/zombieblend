# Builder 07 report: weapons and props

All 7 weapons and all 7 props (13 prop files, counting the perk colourways and the three boards) are modelled, exported and checked. Every file is inside its size and triangle contract. Nothing has been imported or uploaded, and nothing has been seen in Roblox Studio yet.

## Look at these first

1. `C:\Users\elirc\OneDrive\Pictures\robloxxombie\art\weapons\previews\weapons_lineup.png`
2. `C:\Users\elirc\OneDrive\Pictures\robloxxombie\art\props\previews\props_lineup.png`
3. `C:\Users\elirc\OneDrive\Pictures\robloxxombie\art\props\previews\perk_machines.png` (the four perks side by side)

Each weapon also has `<id>_side.png`, `<id>_fp.png` (behind and right of the gun) and `<id>_viewmodel.png` (roughly the in-game first-person angle) in `art\weapons\previews`. Each prop has `<name>.png` in `art\props\previews`, plus `lucky_dip_open.png` and `power_switch_swung.png`.

## Where the models are

- Weapons: `C:\Users\elirc\OneDrive\Pictures\robloxxombie\art\weapons\glb\<id>.glb` with `<id>.json` beside it
- Props: `C:\Users\elirc\OneDrive\Pictures\robloxxombie\art\props\glb\<name>.glb` with `<name>.json` beside it
- Editable scenes: `art\weapons\blend\` and `art\props\blend\`. Source textures: `textures\` in each folder (also embedded in the GLBs).
- To rebuild: `build_weapons.py` and `build_props.py` in each `scripts\` folder, run through `tools/run-blender.sh`.

## Weapons, measured from the exported GLBs

Sizes in studs. Every weapon has one 256 x 256 texture and one material.

| Weapon | Contract length | Measured W x H x L | Triangles (budget 2,500) | Body / Mag / Action |
|---|---|---|---|---|
| ticket_puncher | 1.4 | 0.375 x 1.579 x 1.419 | 1,706 | 1162 / 56 / 488 |
| midway_carbine | 4.0 | 0.515 x 1.238 x 4.000 | 1,962 | 1750 / 80 / 132 |
| rattler_smg | 2.6 | 0.525 x 1.691 x 2.602 | 2,408 | 2136 / 140 / 132 |
| ringmaster_12 | 3.8 | 0.411 x 1.135 x 3.800 | 2,442 | 1842 / none / 600 |
| coaster_ar | 3.6 | 0.320 x 1.701 x 3.600 | 2,246 | 1970 / 192 / 84 |
| high_striker | 1.8 | 0.444 x 1.456 x 1.810 | 2,186 | 1522 / 404 / 260 |
| calliope_lmg | 4.4 | 0.711 x 1.545 x 4.400 | 2,496 | 2046 / 328 / 122 |

## Props, measured from the exported GLBs

| Prop | Contract W x H x D | Measured | Triangles / budget | Texture | Mesh objects |
|---|---|---|---|---|---|
| perk_machine | 4 x 7.5 x 3 | 4.000 x 7.470 x 2.990 | 2,550 / 3,000 | 512x512 | Body 2102, Glow 448 |
| perk_second_act | 4 x 7.5 x 3 | 4.000 x 7.470 x 2.990 | 2,566 / 3,000 | 512x512 | Body 2118, Glow 448 |
| perk_strongman_tonic | 4 x 7.5 x 3 | 4.000 x 7.490 x 2.990 | 2,614 / 3,000 | 512x512 | Body 2174, Glow 440 |
| perk_jitter_fizz | 4 x 7.5 x 3 | 4.000 x 7.490 x 2.990 | 2,576 / 3,000 | 512x512 | Body 2086, Glow 490 |
| perk_barkers_brew | 4 x 7.5 x 3 | 4.000 x 7.490 x 2.990 | 2,610 / 3,000 | 512x512 | Body 2102, Glow 508 |
| lucky_dip | 6 x 3 x 3 | 5.984 x 2.959 x 3.030 | 1,076 / 1,500 | 512x512 | Body 644, Lid 432 |
| board_a | 7.5 x 1.0 x 0.3 | 7.500 x 1.000 x 0.300 | 86 / 100 | 512x64 | board_a 86 |
| board_b | 7.5 x 1.0 x 0.3 | 7.500 x 0.980 x 0.300 | 86 / 100 | 512x64 | board_b 86 |
| board_c | 7.5 x 1.0 x 0.3 | 7.500 x 1.000 x 0.300 | 86 / 100 | 512x64 | board_c 86 |
| barricade_frame | 16 x 8 x 1 | 15.960 x 7.990 x 1.000 | 564 / 600 | 256x256 | barricade_frame 564 |
| power_switch | 2.5 x 4 x 1 | 2.500 x 4.000 x 1.009 | 718 / 800 | 256x256 | Body 578, Lever 140 |
| wallbuy_sign | 5 x 3 x 0.3 | 5.000 x 3.000 x 0.300 | 292 / 300 | 256x256 | wallbuy_sign 292 |
| gate | 12 x 9 x 1 | 11.980 x 8.960 x 1.052 | 794 / 800 | 512x512 | gate 794 |

The barricade frame's 7 x 7 opening was checked to be clear of geometry.

| Perk file | Colour | Sign shape and symbol |
|---|---|---|
| perk_second_act | teal | arch, heart |
| perk_strongman_tonic | red | crown, barbell |
| perk_jitter_fizz | yellow-green | burst, bolt |
| perk_barkers_brew | orange | fan, megaphone |
| perk_machine | burgundy | arch, star (neutral base) |

## Weapon attachments

Roblox axes, studs, relative to the grip point. The muzzle points to -Z. The same numbers are in each JSON.

| Weapon | Muzzle | Sight | LeftGrip | Eject |
|---|---|---|---|---|
| ticket_puncher | (0, 0.52, -1.02) | (0, 0.75, 0.4) | (-0.02, -0.4, -0.06) | (0.16, 0.56, -0.35) |
| midway_carbine | (0, 0.5, -2.65) | (0, 0.735, -0.03) | (0, 0.2, -1.15) | (0.15, 0.52, -0.5) |
| rattler_smg | (0, 0.42, -1.85) | (0, 0.703, 0.27) | (0, 0.27, -1.2) | (0.18, 0.46, -0.42) |
| ringmaster_12 | (0, 0.5, -2.55) | (0, 0.695, -0.16) | (0, 0.16, -1.46) | (0.16, 0.5, -0.6) |
| coaster_ar | (0, 0.47, -2.4) | (0, 0.8, 0.04) | (0, 0.3, -1.28) | (0.15, 0.52, -0.4) |
| high_striker | (0, 0.565, -1.415) | (0, 0.852, 0.12) | (-0.02, -0.36, -0.06) | (0.23, 0.4, -0.31) |
| calliope_lmg | (0, 0.5, -3.1) | (0, 1.03, -0.25) | (0, 0.08, -1.28) | (0.2, 0.47, -0.6) |

`high_striker.json` also has the cylinder's spin axis, for turning `_Mag`.

## Prop pivots

Roblox axes, studs, relative to the ground centre.

| Prop | Part | Pivot point | Axis | How it moves |
|---|---|---|---|---|
| lucky_dip | Lid | (0, 2.07, 1.42) | +X | A positive angle opens it; about 100 degrees is fully open |
| power_switch | Lever | (-0.1, 1.02, -0.15) | +X | Rest pose is OFF. +7 degrees closes it to ON; a negative angle swings it further out |

Studio re-centres mesh pivots at import, so set these from the JSON.

## Which way round

The front (or muzzle) is -Z in Roblox. To check at import:

- **Weapons:** ejection ports and bolt handles are on the right (+X). The High Striker has no ejection port: its cylinder release latch is on the left (-X).
- **Perk machines:** coin plate and crank at +X.
- **Power switch:** round gauge at -X, red lamp at +X.
- **Gate:** corrugated sheet on the -X leaf, torn poster on the +X leaf.

Every JSON has an `orientation_check` line.

## Checks run

| Check | Result |
|---|---|
| Build validation in Blender (names, sizes, pivots, budgets, closed meshes) | 20 of 20 passed |
| Plain-Python read-back of the GLBs (the same, plus muzzle direction, attachments against JSON, outward normals, UVs, embedded texture) | 20 of 20 passed |
| Re-import of each GLB into Blender (node names, mesh counts, triangles, sizes) | 20 of 20 passed |
| Aim-down-sights view | Front sight centred and visible on all 7 |
| Lid and lever swung about their recorded pivots | Both hinge correctly |
| Overlapping coplanar faces (flicker) | Real cases fixed; the largest one left is 0.023 square studs |

Logs: `art\weapons\logs\verify_glb.log` and `art\weapons\logs\reimport_check.log` (both cover the props too).

**Not checked:** Studio import, how the textures look under Roblox lighting, how the guns sit in the block hands, and how they look in the real viewmodel camera.

## How good they look

**Strong**
- The seven guns are easy to tell apart, and each has one clear carnival idea:
  - Ticket Puncher: brass ticket plate and a hanging strip of tickets
  - Midway Carbine: bullseye stock, painted tin duck, broken counter chain
  - Rattler: diamondback paint, fangs, rattle-shaped muzzle
  - Ringmaster 12: red-and-gold stock and pump, shells on the side
  - Coaster AR: truss handguard and a coaster-track top rail
  - High Striker: mallet hammer, bell muzzle, painted strength-tower scale
  - Calliope: a row of brass organ pipes and a star-painted ammo crate
- The perk machines and the Lucky Dip are the best props. They read as worn carnival machinery straight away, and the four perks differ in colour, sign shape and symbol.

**Weak**
- Textures go soft on the large flat faces nearest the camera, mostly the backs of the receivers. That is the 256 x 256 limit.
- There is only a colour texture, so metal looks painted rather than shiny. The same grey steel appears on most guns.
- The Coaster AR and Midway Carbine have fairly ordinary outlines for their class. Their paint and details carry the theme.
- The High Striker's mallet hammer fills a good part of the first-person view. If it gets in the way, it is a small change.
- The gate and barricade planks are simple slabs. They are fine in fog at a distance and plain up close.
- Parts are separate closed shells that overlap, not one fused surface. This is not visible in the previews.

## DEVIATIONS from ARCHITECTURE.md 10.2 and 10.3, and the brief

1. **`ringmaster_12` has no `_Mag`.** It has a fixed tube magazine, so there is only `_Body` and `_Action`. Reload code must not expect a magazine part.
2. **Three guns are wider than the 0.25-0.45 guidance:** calliope_lmg 0.711, rattler_smg 0.525, midway_carbine 0.515. Side handles, and the Calliope's crate and belt, cause it.
3. **`Sight` is on the aperture centre line** for the ring-sight guns, not just above the rear sight, so the aim line passes through the ring to the front sight.
4. **Single-mesh props** (boards, frame, sign, gate) use the file name as the mesh name, under an empty called `<name>_root`.
5. **`Lid` and `Lever` have their object origins on the hinge,** not at the ground centre.
6. **Extra neutral `perk_machine`** alongside the four perk versions, and extra `textures\` folders.
7. **Prop textures above the 256 preference** but within the 512 limit: perk machines, lucky_dip and gate are 512 x 512, boards are 512 x 64.
8. **The lever's rest pose is only 7 degrees off closed,** to stay within the 1-stud depth. Swing it further out in code for a clearer OFF.
9. **`Glow` is an ordinary textured mesh.** The lit look in the previews is added at render time. In Studio its texture may need clearing before Neon and the on-colour show properly; this is untested.

All sizes are within the 0.1-stud tolerance.

## Runner notes

- No timeouts (124) and no lock failures (75). Exit 3 happened only when my own validation stopped a build on a real fault; all of those are fixed.
- Builds took about 20-60 s. Renders took about 20-90 s, and up to 156 s when the PC was busy.
- Waiting for the shared lock added most of the elapsed time.
