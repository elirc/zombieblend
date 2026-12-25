# Report 06 - Blender zombies

Four carnival zombies are built, exported and checked: `carny`, `clown`, `patron` (Variant 1, 2, 3) and the optional `strongman`. All four pass the rig contract when read back from the exported GLB files. Nothing was imported or uploaded, and Studio was not touched.

## Look at these first

- `C:\Users\elirc\OneDrive\Pictures\robloxxombie\art\zombies\previews\keyart.png` - the three zombies under a warm bulb, with more shapes in the fog behind
- `C:\Users\elirc\OneDrive\Pictures\robloxxombie\art\zombies\previews\lineup.png` - the three side by side
- `C:\Users\elirc\OneDrive\Pictures\robloxxombie\art\zombies\previews\heads.png` - face close-ups
- `C:\Users\elirc\OneDrive\Pictures\robloxxombie\art\zombies\previews\lineup_with_strongman.png` - all four

Each variant also has `<variant>_front.png`, `_side.png`, `_back.png`, `_threequarter.png` and `_posed.png` in the same folder. Every preview is rendered from the exported GLB, not from the Blender source scene. The rest pose stands straight, as the contract asks; the `_posed` and key art images show the shambling look the game's animations should give.

## Models

- `C:\Users\elirc\OneDrive\Pictures\robloxxombie\art\zombies\glb\zombie_carny.glb` + `.json`
- `C:\Users\elirc\OneDrive\Pictures\robloxxombie\art\zombies\glb\zombie_clown.glb` + `.json`
- `C:\Users\elirc\OneDrive\Pictures\robloxxombie\art\zombies\glb\zombie_patron.glb` + `.json`
- `C:\Users\elirc\OneDrive\Pictures\robloxxombie\art\zombies\glb\zombie_strongman.glb` + `.json` (optional fourth; the game currently uses 3 variants)
- Sources: `C:\Users\elirc\OneDrive\Pictures\robloxxombie\art\zombies\blend\` (`zombie_<variant>.blend`, `keyart.blend`, atlas PNGs) and `C:\Users\elirc\OneDrive\Pictures\robloxxombie\art\zombies\scripts\`

## Measured from the exported files

Sizes in studs, triangles in brackets. Limits: Head 1,500, any other part 500.

| Part | Contract box (x, y, z) | carny size (tris) | clown size (tris) | patron size (tris) | strongman size (tris) |
|---|---|---|---|---|---|
| Head | 1.16, 1.16, 1.18 | 1.17, 1.31, 1.37 (1344) | 1.40, 1.26, 1.47 (1490) | 1.07, 1.24, 1.39 (1496) | 1.05, 1.13, 1.24 (1376) |
| UpperTorso | 1.94, 1.00, 1.70 | 2.31, 1.15, 2.09 (498) | 2.33, 1.22, 2.01 (496) | 2.41, 1.24, 1.99 (500) | 2.40, 1.20, 2.12 (496) |
| LowerTorso | 1.99, 1.00, 0.40 | 1.72, 1.01, 0.48 (334) | 1.77, 1.14, 0.49 (270) | 1.84, 1.12, 0.48 (270) | 1.83, 1.04, 0.49 (220) |
| LeftUpperArm | 1.00, 1.00, 1.24 | 0.96, 0.81, 1.03 (280) | 0.94, 0.80, 1.09 (270) | 0.96, 0.79, 1.09 (270) | 0.89, 0.82, 1.13 (290) |
| LeftLowerArm | 1.00, 1.00, 1.12 | 0.79, 0.81, 1.15 (300) | 0.82, 0.78, 1.17 (310) | 0.75, 0.80, 1.20 (310) | 0.78, 0.77, 1.22 (280) |
| LeftHand | 0.98, 1.03, 0.32 | 0.80, 0.85, 0.39 (370) | 0.80, 0.85, 0.39 (370) | 0.80, 0.83, 0.40 (360) | 0.80, 0.85, 0.40 (350) |
| RightUpperArm | 1.00, 1.00, 1.24 | 0.95, 0.78, 1.09 (280) | 0.93, 0.76, 1.08 (270) | 0.94, 0.78, 1.03 (270) | 0.94, 0.84, 1.13 (290) |
| RightLowerArm | 1.00, 1.00, 1.12 | 0.76, 0.77, 1.14 (300) | 0.81, 0.80, 1.16 (310) | 0.80, 0.83, 1.16 (310) | 0.79, 0.78, 1.24 (280) |
| RightHand | 0.98, 1.03, 0.32 | 0.80, 0.84, 0.40 (370) | 0.80, 0.84, 0.40 (370) | 0.80, 0.83, 0.39 (360) | 0.80, 0.83, 0.39 (350) |
| LeftUpperLeg | 0.99, 0.97, 1.36 | 0.87, 0.90, 1.45 (250) | 0.91, 0.94, 1.50 (250) | 0.91, 0.90, 1.42 (250) | 1.01, 1.00, 1.47 (260) |
| LeftLowerLeg | 0.99, 0.97, 1.30 | 0.79, 0.79, 1.47 (338) | 0.83, 0.80, 1.43 (338) | 0.75, 0.78, 1.40 (340) | 0.84, 0.83, 1.47 (320) |
| LeftFoot | 1.01, 1.00, 0.31 | 0.79, 1.01, 0.38 (260) | 0.79, 1.16, 0.37 (264) | 0.77, 0.94, 0.35 (330) | 0.80, 1.01, 0.38 (250) |
| RightUpperLeg | 0.99, 0.97, 1.36 | 0.91, 0.89, 1.45 (250) | 0.91, 0.93, 1.45 (250) | 0.92, 0.89, 1.41 (250) | 1.00, 1.00, 1.48 (260) |
| RightLowerLeg | 0.99, 0.97, 1.30 | 0.78, 0.79, 1.46 (340) | 0.79, 0.85, 1.45 (340) | 0.79, 0.79, 1.39 (340) | 0.77, 0.79, 1.47 (320) |
| RightFoot | 1.01, 1.00, 0.31 | 0.78, 1.00, 0.38 (260) | 0.78, 1.16, 0.37 (264) | 0.78, 1.00, 0.38 (260) | 0.80, 1.01, 0.38 (250) |
| **Total** (limit 6,000) | about 4.0 x 1.2 x 5.2 overall | 3.77 x 1.34 x 5.23 (**5774**) | 3.81 x 1.34 x 5.36 (**5862**) | 3.77 x 1.28 x 5.25 (**5916**) | 3.79 x 1.24 x 5.07 (**5592**) |

Texture: one 512 x 512 PNG atlas per zombie, embedded, one material. GLB files are 730-853 KB.

## Checks

`20_verify.py` reads each GLB twice: once straight from its bytes, once by importing it into Blender. Result for all four: PASS.

- 15 mesh parts with the exact names, directly under one empty named `zombie_<variant>`; no cameras, lights, skins or animations.
- Every part within +-25% of its box on each axis and centred within 0.15.
- Every edge has exactly two faces, no inside-out shells, triangles only.
- Feet at z = 0 (worst 0.0001). Faces Blender +Y, which is Roblox -Z.
- JSON sidecars match the GLB sizes and triangle counts.
- Joints were also bent hard (arm 92 degrees, elbow 55, hip 45, knee 60) on all four and inspected by eye from one or two angles each: no open gaps seen.

## How good they look

Strong: the faces (uneven eyes, broken teeth, heavy brows), the clown as a whole, clear differences between variants, torn clothing with real holes, and hands that become grasping claws when the arms are raised.

Weak:
- The carny is the darkest. In a simulated 60-stud foggy view he fades before the other two.
- The rig's wide arm boxes force bulky sleeves, so upper arms look puffy next to the torso, most of all in the rest pose.
- Hands stick out flat in the rest pose because the hand box is only 0.32 tall. They look right once the arms are raised.
- Hair and the clown's collar are visibly faceted up close, and small patterns blur within a few studs (about 45 texture pixels per stud on bodies, 85 on faces).
- Nobody has seen them in Roblox lighting or with Roblox animations yet. Eyes are pale paint and do not glow.

## DEVIATIONS from section 10.1

- Texture is 512 x 512, not the preferred 256 x 256. It is within the 512 limit; faces need the detail.
- "Enclose the rig box" is met as the +-25% size rule, not literally: arms, hands and feet are about 75-85% of the box width, so hitboxes are slightly larger than the visible limb there.
- Extra beyond the brief: the strongman, `heads.png`, `lineup_with_strongman.png` and the `_posed` views. The key art also has six background figures, which are copies of the same three zombies.
- Builder 01's alignment rule (stand on the feet, face -Z) does not conflict: the models already do both, so no `RigOrigin` attribute should be needed.

## For the importer

- Every part's origin is the zombie's ground centre (0, 0, 0); assembled positions are in the vertices. If the importer re-centres pivots, use `centerRoblox` and `sizeRoblox` in the JSON to check placement.
- Close to a limit: hands 0.39-0.40 tall (max 0.40), the clown's head 1.47 tall (max 1.475), torsos up to 2.41 wide (max 2.425), patron torso exactly 500 triangles, patron head 1,496.
- If eyes should glow in the dark, add small neon parts at the eyes; the texture cannot do it.

Orientation checks (left is the zombie's own left, Blender -X):

- **carny**: Cap brim points +Y (front). The neckerchief knot is on the front. Overalls strap is only on the RIGHT shoulder (+X); the LEFT strap (-X) is torn and hangs from the bib. Knee patch is on the RIGHT leg (+X).
- **clown**: Red ball nose points +Y (front). Suit is RED on the LEFT half (-X) and CREAM on the RIGHT half (+X). The little hat sits over the RIGHT side (+X). Pom-poms run down the front.
- **patron**: Bare foot is the LEFT foot (-X); shoe on the RIGHT foot (+X). The camera hangs on the front (+Y). Prize rosette is on the LEFT chest (-X). Paper wristband on the RIGHT wrist (+X).
- **strongman**: Handlebar moustache points +Y (front). The singlet strap is over the RIGHT shoulder (+X); the LEFT chest (-X) is bare with a stitched scar. Belt plate is on the front.

Base colours (sRGB, before baked grime and shading):

- **carny**: skin #7d8a68, denim #3f4c60, shirt #a3957a, cap #5a4a38, neckerchief #8e3b30, leather #3f3024, teeth #c9b98a, eyes #efe6b4
- **clown**: skin #75836a, greasepaint #bdb7a2, suitRed #7c2f2b, suitCream #a3987c, hairAndSash #4d6778, shoeMustard #9a7a35, nose #94302a, hat #33303a, gloves #a59f8c
- **patron**: skin #87906f, shirtOchre #8a6b33, shirtCream #a59b80, trousers #4b4336, hair #2b221b, rosette #86302b, leather #3c2a20
- **strongman**: skin #7a7f70, singlet #6b5836, tights #54282a, belt #33241b, moustache #241a15, brass #8f7a42, wraps #8d866f

## Runner

No timeouts and no exit 75. Early draft runs returned exit 3 twice on my own script errors, both fixed. A three-zombie build took 78-149 s including start-up, verification 26-34 s, a set of five views 56-122 s and the final key art 180 s, because the PC slowed down late in the session. The limit covers only Blender's own run, so allow about 240 s for `40_keyart.py ... 28 final` if it is repeated.

To rebuild: `10_build.py [variant ...]`, then `20_verify.py [variant ...]`, `30_render.py <variant>:front,side,... | lineup | lineup4 | heads`, `40_keyart.py 28 final`. `zpreview.py` is a quick sculpt viewer for ordinary Python and is not part of the pipeline.
