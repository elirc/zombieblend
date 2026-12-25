# Builder 07 report: the machine boss, "The Grand Cacophony"

A walking fairground organ that has come alive. It has a cracked clown mask with glowing eyes, piano keys for teeth, a furnace in its belly and a crown of organ pipes and horns. It carries a striker mallet in its right hand and has a three-fingered claw for a left. The model, joints and six motion clips are finished and pass every check. Nothing has been imported or uploaded, and nothing has been seen in Roblox Studio yet.

## Look at these first

All in `C:\Users\elirc\OneDrive\Pictures\robloxxombie\art\bosses\machine\previews\`:

1. `grand_cacophony_tq.png` (three-quarter view)
2. `grand_cacophony_hero.png` (top of the slam wind-up, from a player's height)
3. `grand_cacophony_scale.png` (beside a clown zombie and a 5-stud player)
4. `grand_cacophony_slam_tq.png` and `grand_cacophony_walk_left.png` (contact sheets)

There are also `_face`, `_front`, `_side` and `_back` stills, and contact sheets for the stagger, sweep and death.

## Files

- Model: `C:\Users\elirc\OneDrive\Pictures\robloxxombie\art\bosses\machine\glb\grand_cacophony.glb`
- Joints, limits, weak spots, clips and playback notes: `grand_cacophony.json` beside it
- Editable scene: `blend\grand_cacophony.blend`. Texture: `textures\grand_cacophony.png` (also embedded in the GLB).
- Scripts: `build_boss.py` builds, `render_boss.py` renders and checks for gaps, `verify_boss.py` checks the exported files without Blender.

## Measured from the exported GLB

| | Measured | Limit |
|---|---|---|
| Height | 12.92 studs | 11 to 13 |
| Body width | 6.94 (the main cabinet is 6.40) | about 8 |
| Width with arms, standing | 10.14 | none given |
| Depth | 5.67 | none given |
| Triangles | 14,646 | 15,000 |
| Largest mesh | Torso, 2,890 | 3,000 |
| Texture | one, 1024 x 1024 | one 1024 |
| Meshes / joints | 31 / 24 | |

## Where it can go

It is **arena only**, marked `"arenaOnly": true` in the JSON with the clearance it needs:

- Its entrance must be at least 12 wide and 13.5 tall. It won't fit under a 9-tall gate.
- Walking, the widest swing is 5.74 studs to one side, so a 12-wide opening leaves about a quarter of a stud. Walk it through the centre and don't let it attack in the opening.
- To fight, it needs 12 studs clear all round and a 15-stud ceiling (the raised mallet reaches 14.1).

## Weak spots and armour

| Weak spot | Kind | Covered by | Opens |
|---|---|---|---|
| Glow_Weak_Furnace (belly) | main | Armour_DoorR, Armour_DoorL | during the stagger, or when the doors are broken off |
| Glow_Weak_Boiler (back) | main | Armour_Back | during the stagger, or when the plate is broken off |
| Glow_Weak_ValveR, Glow_Weak_ValveL (shoulders) | minor | Armour_ShoulderR, Armour_ShoulderL | only when that canopy is broken off |

In the stagger the two main weak spots are open from 0.55 to 3.35 s, which gives players 2.8 seconds. The other glowing meshes are `Glow_Eyes`, `Glow_Mouth` and `Glow_Bulbs`.

## Clips

The JSON holds joint angles over time, so game code can play them without uploading an animation. The rule for turning them into CFrames is under `how_to_play`.

| Clip | Length | Loops | What happens | Events (seconds) |
|---|---|---|---|---|
| idle | 3.6 | yes | breathing, jaw and fingers move | none |
| walk | 2.4 | yes | 6 studs per loop, 2.5 studs per second | footstep 0, footstep 1.2 |
| slam | 3.8 | no | mallet overhead, held, then down in front | windup 0, strike 1.7, impact 1.967, footstep 1.967, footstep 3.3 |
| sweep | 3.9 | no | claw drawn back, then a wide swing in front | windup 0, strike 1.6, swing_end 2.3 |
| stagger | 4.6 | no | rocks back, belly doors and back plate swing open | hit 0, footstep 0.52, weak_open 0.55, weak_close 3.55, footstep 4.3 |
| death | 5.2 | no, holds the last pose | shakes, sits down hard, slumps forward, lights go out | hit 0, weak_open 0.5, impact 2.25, impact 2.95, impact 3.05, lights_out 3.5 |

- **Slam:** the wind-up lasts 1.7 s with the mallet held above the head. The blow lands at 1.967 s, at (2.10, 0, -8.20) from the boss's root: just over 8 studs ahead and 2 to its right.
- **Sweep:** the wind-up lasts 1.6 s. The claw reaches 11.3 studs and passes between 2.4 and 6.9 studs above the ground. It swings from behind its left side round to just right of straight ahead. Players dodge it by backing off or standing to its right.
- **Walk:** move the root 6 studs per loop. To change speed, scale the playback and the movement together, or the feet will slide.

## Joints

Positions are in Roblox axes, in studs from the ground under the boss, facing -Z. Limits are degrees.

| Joint | Parent | Position (x, y, z) | Limits x | Limits y | Limits z |
|---|---|---|---|---|---|
| Pelvis | model root | (0.00, 4.65, 0.00) | -20 to 25 | -30 to 30 | -10 to 10 |
| Torso | Pelvis | (0.00, 5.55, 0.00) | -45 to 22 | -60 to 60 | -12 to 12 |
| Crown | Torso | (0.00, 9.95, 0.25) | -10 to 10 | -6 to 6 | -8 to 8 |
| Jaw | Torso | (0.00, 7.85, -1.55) | -30 to 0 | locked | locked |
| Armour_DoorR | Torso | (0.84, 6.40, -2.03) | locked | -125 to 0 | locked |
| Armour_DoorL | Torso | (-0.84, 6.40, -2.03) | locked | 0 to 125 | locked |
| Armour_Back | Torso | (0.00, 8.95, 2.36) | -100 to 0 | locked | locked |
| UpperArmR | Torso | (3.45, 8.75, 0.00) | -45 to 175 | -60 to 90 | -4 to 100 |
| ForearmR | UpperArmR | (3.95, 6.30, 0.15) | -5 to 105 | locked | -12 to 12 |
| Armour_ShoulderR | Torso | (3.45, 8.75, 0.00) | -25 to 95 | locked | 0 to 32 |
| ThighR | Pelvis | (1.50, 4.65, 0.00) | -60 to 118 | -20 to 20 | -32 to 32 |
| ShinR | ThighR | (1.60, 2.74, -0.28) | -105 to 12 | locked | locked |
| FootR | ShinR | (1.66, 1.00, 0.12) | -45 to 75 | -30 to 30 | -30 to 30 |
| UpperArmL | Torso | (-3.45, 8.75, 0.00) | -45 to 175 | -90 to 60 | -100 to 4 |
| ForearmL | UpperArmL | (-3.95, 6.30, 0.15) | -5 to 105 | locked | -12 to 12 |
| Armour_ShoulderL | Torso | (-3.45, 8.75, 0.00) | -25 to 95 | locked | -32 to 0 |
| ThighL | Pelvis | (-1.50, 4.65, 0.00) | -60 to 118 | -20 to 20 | -32 to 32 |
| ShinL | ThighL | (-1.60, 2.74, -0.28) | -105 to 12 | locked | locked |
| FootL | ShinL | (-1.66, 1.00, 0.12) | -45 to 75 | -30 to 30 | -30 to 30 |
| Hammer | ForearmR | (4.02, 3.95, -0.15) | -50 to 60 | locked | locked |
| Claw | ForearmL | (-4.02, 3.95, -0.15) | -50 to 60 | -90 to 90 | locked |
| ClawFingerA | Claw | (-4.45, 3.12, -0.62) | -20 to 40 | locked | locked |
| ClawFingerB | Claw | (-3.59, 3.12, -0.62) | -20 to 40 | locked | locked |
| ClawThumb | Claw | (-4.02, 3.12, 0.42) | -40 to 20 | locked | locked |

## Meshes

| Mesh | Turns with joint | Triangles | Size W x H x D |
|---|---|---|---|
| Pelvis | Pelvis | 678 | 4.76 x 1.81 x 2.87 |
| Torso | Torso | 2,890 | 6.94 x 6.02 x 5.31 |
| Crown | Crown | 2,268 | 7.38 x 2.94 x 2.25 |
| Jaw | Jaw | 532 | 3.44 x 0.98 x 1.09 |
| Armour_Back | Armour_Back | 396 | 2.41 x 2.40 x 0.85 |
| Hammer | Hammer | 576 | 2.24 x 2.43 x 3.67 |
| Claw | Claw | 340 | 1.60 x 1.21 x 1.60 |
| Armour_DoorR | Armour_DoorR | 176 | 0.91 x 1.60 x 0.33 |
| Armour_ShoulderR | Armour_ShoulderR | 298 | 2.70 x 2.26 x 2.74 |
| UpperArmR | UpperArmR | 550 | 1.70 x 3.65 x 1.86 |
| ForearmR | ForearmR | 512 | 1.44 x 3.03 x 1.62 |
| ThighR | ThighR | 320 | 1.43 x 3.17 x 1.73 |
| ShinR | ShinR | 640 | 1.92 x 2.65 x 2.14 |
| FootR | FootR | 388 | 2.00 x 1.43 x 3.34 |
| Armour_DoorL | Armour_DoorL | 176 | 0.91 x 1.60 x 0.33 |
| Armour_ShoulderL | Armour_ShoulderL | 298 | 2.70 x 2.26 x 2.74 |
| UpperArmL | UpperArmL | 550 | 1.70 x 3.65 x 1.86 |
| ForearmL | ForearmL | 424 | 1.56 x 3.03 x 1.72 |
| ThighL | ThighL | 320 | 1.43 x 3.17 x 1.73 |
| ShinL | ShinL | 640 | 1.92 x 2.65 x 2.14 |
| FootL | FootL | 388 | 2.00 x 1.43 x 3.34 |
| ClawFingerA | ClawFingerA | 152 | 0.40 x 1.97 x 0.92 |
| ClawFingerB | ClawFingerB | 152 | 0.40 x 1.97 x 0.92 |
| ClawThumb | ClawThumb | 152 | 0.40 x 1.97 x 0.92 |
| Glow_Eyes | Torso | 140 | 2.92 x 0.92 x 0.23 |
| Glow_Mouth | Torso | 12 | 3.16 x 0.98 x 0.06 |
| Glow_Bulbs | Torso | 374 | 5.30 x 0.95 x 0.18 |
| Glow_Weak_Furnace | Torso | 82 | 1.60 x 1.56 x 0.16 |
| Glow_Weak_Boiler | Torso | 82 | 1.44 x 1.40 x 0.30 |
| Glow_Weak_ValveR | Torso | 70 | 0.56 x 0.23 x 0.57 |
| Glow_Weak_ValveL | Torso | 70 | 0.56 x 0.23 x 0.57 |

## Checks, from the exported GLB and JSON only

- **Feet:** the worst slide of a planted foot in any clip is 0.032 studs. Nothing goes more than 0.02 studs below the ground.
- **Gaps:** no joint opens in any frame tested (every 0.1 s of all six clips).
- **Clipping:** some parts still pass into each other. The tops of the thighs tuck up inside the body in most clips, and the shins do too once it sits down in the death. The raised arms touch the inside of the shoulder canopies in the slam and sweep. None of it stands out in the contact sheets.
- **Weak spots:** at least 95% of each one is hidden at rest, tested by rays from where a player would look. In the stagger the doors and back plate swing completely clear.
- **Limits and loops:** every key is inside its joint limits, idle and walk loop with no jump, and the attacks start and end in the same standing pose.

The checks caught real faults, all fixed: the shoulder valves poked out through their canopies, the walk swung the mallet wider than a 12-wide gate, the rear foot floated 0.07 studs while its heel lifted, the open jaw cut into the belly doors, and the slam wind-up hid the mallet and face from the front.

## What is weak

- Edges are visibly faceted up close, mostly on the mallet, canopies and boots. It reads well from fighting distance.
- The back is plainer than the front, and the thighs are simple boxes.
- The motion has only been seen as still frames, not as moving video. Judge the weight and timing in Studio.
- The glow in the previews is set by the renderer. In Studio the `Glow_` meshes will look different until they are given Neon or lights.

## Deviations

- `idle` is an extra clip that wasn't in the request.
- The two shoulder valves are extra weak spots. With the canopies on, up to half of one can show for a moment: the right one during the slam wind-up, and both in the first half second of the stagger. Ignore them if two weak spots are enough.
- The death clip ends 2.1 studs further back than it starts, sitting down, and holds that pose.

## Blender runs

Builds took 20 to 50 s and render batches 40 to 80 s once they had the slot. A few runs hit exit 75 while the slot was busy, and all went through on a retry. There were no timeouts.
