# Humanoid boss: report

**Ottokar the Unbroken**, a giant hunched carnival strongman. Everything is original and procedural (Blender 5.3.1, no downloads). Nothing has been uploaded, published or put into Studio.

## Look at these first

Folder: `C:\Users\elirc\OneDrive\Pictures\robloxxombie\art\bosses\humanoid\previews\`

- `boss_ottokar_hero.png` - main picture
- `boss_ottokar_broken.png` - all armour broken off, furnace heart exposed
- `boss_ottokar_slam.png`, `boss_ottokar_slamfront.png` - the wind-up slam from the side and the front
- `boss_ottokar_walk.png`, `boss_ottokar_stagger.png`, `boss_ottokar_collapse.png` - the other clips
- `size_comparison.png` - with a 5-stud player figure, a normal zombie (carny) and the dogs, next to a ruler marked in studs
- `boss_ottokar_hero2.png`, `_front.png`, `_side.png`, `_back.png`

All previews are rendered from the exported GLB, and the clips play the same JSON keyframes the game would.

## Files

Folder: `C:\Users\elirc\OneDrive\Pictures\robloxxombie\art\bosses\humanoid\`

| | |
|---|---|
| Model | `glb\boss_ottokar.glb` |
| Data (meshes, joints, limits, keyframes) | `glb\boss_ottokar.json` |
| Blender source, atlas copy | `blend\boss_ottokar.blend`, `blend\boss_ottokar_atlas.png` |
| Scripts | `scripts\` |
| Earlier version | `versions\v1\` (same boss, before the eyebrows were painted in) |

## Against the brief

| | Limit | Measured |
|---|---|---|
| Height | 10 to 12 studs | 10.92 |
| Width | about 7 (gates are 12) | 7.49 |
| Length | - | 7.10 (the hammer hangs behind him) |
| Triangles, total | 15,000 | 14,788 |
| Triangles, largest mesh | 3,000 | 2,080 (UpperTorso) |
| Texture | one 1024 | one 1024 |
| Body parts | 15 R15 names | 15, exact names |
| Meshes in all | - | 25 |

## What can break, glow and hurt

| Mesh | Rides on | Role |
|---|---|---|
| `Glow_WeakSpot_Heart` | UpperTorso | **Weak spot**: furnace heart in the open chest, caged by the grate |
| `Armor_FurnaceGrate` | UpperTorso | Breakable, covers the weak spot |
| `Armor_CrownMask` | Head | Breakable |
| `Armor_BumperPauldron` | LeftUpperArm | Breakable; remove `Glow_Headlight` with it |
| `Armor_ChampionBelt` | LowerTorso | Breakable |
| `Weapon_CarouselHammer` | RightHand | A broken carousel horse on its brass pole; `Glow_HorseEyes` goes with it |
| `Glow_BodyCracks`, `Glow_Eyes`, `Glow_Headlight`, `Glow_HorseEyes` | see JSON | Glow only |

When a piece breaks, also remove every mesh whose `breaksWith` in the JSON names that piece. The body underneath each armour piece is fully modelled.

## Animations in the JSON

| Clip | Length | Key times |
|---|---|---|
| `walk` (loop) | 1.70 s | ground speed 2.6 studs/s at rate 1, `FootDown` at 0 and 0.85 s |
| `windUpSlam` | 6.40 s | 3.0 s wind-up, `Slam` at 3.26 s, hammer stuck until 4.4 s, then a slow recovery |
| `stagger` | 3.60 s | two stumbling steps back; chest exposed 1.6 to 2.7 s |
| `collapse` | 4.60 s | knees down at 1.75 s, `FadeGlow` at 3.0 s, ends kneeling |

- The slam lands 8.9 studs in front of him and 1.3 to his left. `hitPoint` in the JSON is relative to his root.
- While winding up he points at the target with his left hand, and the hammer tops out about 16.7 studs above the floor. Check ceilings in the boss area.
- The stuck hammer (1.1 s) and the stagger are the intended openings for players.

## Checks on the exported files

- **File check** (raw GLB bytes): names, single root, watertight, normals outward, triangle counts, sizes, boots on the ground, facing, JSON matches the GLB. PASS.
- **Blender re-import check**: PASS.
- **Motion check** (plays the JSON on the GLB's own vertices, 40 samples a second): PASS.
  - Planted boots drift at most 0.02 studs in the walk and 0.04 in the slam and stagger.
  - Lowest point below the ground: 0.05 in the slam (hammer), 0.02 in the walk, 0.09 in the collapse (boot tip).
  - No parts cut into each other more than 0.05 studs deeper than in the rest pose.
  - Every joint shares at least 0.30 studs of volume with its neighbour, so rotating within the limits should not open gaps, and I saw none.
- The hammer touches the floor exactly on the `Slam` event.

Full numbers: `logs\checks.log`.

## Honest view of quality

- Strong: silhouette, the tiny crowned head on a huge body, the horse hammer, the furnace, and how readable the slam is.
- From straight ahead the hammer is mostly hidden behind his leg while he walks. It shows clearly from any other angle and in every attack.
- In the stagger the left arm is flung out for balance. I first planned for the hand to clutch the chest, but the arm is too thick to reach it cleanly.
- Texture is about 38 pixels per stud on the body and 72 on the head: good at fighting distance, soft if the camera touches him.
- Lit renders are Blender Cycles with extra lamps. I haven't seen him in Roblox lighting.

## DEVIATIONS

1. Width is 7.49 studs instead of "about 7". With arms spread in the wind-up he is wider still.
2. I added two clips that weren't asked for: `walk`, because he is too heavy for a stock walk, and `collapse`.
3. In `collapse` the boots slide back about 1.3 studs on purpose as he drops to his knees.
4. Stock R15 animations are untested on him. The part names match, but his proportions don't: short legs, huge arms, 7-stud hammer. Expect the hammer to dip into the floor with stock clips, so the JSON clips are the safe choice.

## Importer notes

- 1 unit = 1 stud. Import at scale 1 with no rotation: he faces Roblox -Z, origin on the ground at the centre. Every mesh has its origin there too, so use the JSON joints as pivots, not the mesh centres.
- `playback` in the JSON gives the formula. `ridesOn` tells which body part each extra mesh follows.
- Set `Glow_` meshes to Neon or give them a light, using `glowColorSRGB`.
- Turn collision off on the visual meshes and use simple hit boxes. The hammer needs its own.
- `orientationCheck` in the JSON says how to spot a mirrored or turned import.

## Rebuilding

All Blender runs go through `tools/run-blender.sh`. Exit code 75 means another builder had the lock, so try again.

- Build: `bash tools/run-blender.sh 220 art/bosses/humanoid/scripts/10_build.py art/bosses/humanoid/logs/build.log` (about 40 s)
- Change only the motion, without Blender: `python art/bosses/humanoid/scripts/15_motion.py`
- Check: `python art/zombies/scripts/cglb.py art/bosses/humanoid/glb/boss_ottokar.glb 15000 3000 1024 7.7 12` and `python art/zombies/scripts/cmotion.py art/bosses/humanoid/glb/boss_ottokar.glb`
- Render: `bash tools/run-blender.sh 330 art/bosses/humanoid/scripts/30_render.py art/bosses/humanoid/logs/render.log hero slam`

The boss uses the shared library in `art\zombies\scripts\` (the `size` picture also loads the zombie and hound GLBs), so keep the folders together.
