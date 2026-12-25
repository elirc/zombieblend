# Demon hounds: report

Three original show dogs from the abandoned midway, built to look heavy and slow: two regular variants and a two-headed alpha. Everything is procedural (Blender 5.3.1, no downloads). Nothing has been uploaded, published or put into Studio.

## Files

Folder: `C:\Users\elirc\OneDrive\Pictures\robloxxombie\art\hounds\`

| | Cinderjowl | Stakejaw | Double Bill (alpha) |
|---|---|---|---|
| Model | `glb\hound_cinderjowl.glb` | `glb\hound_stakejaw.glb` | `glb\hound_doublebill.glb` |
| Data (meshes, joints, limits, keyframes) | `glb\hound_cinderjowl.json` | `glb\hound_stakejaw.json` | `glb\hound_doublebill.json` |
| Blender source | `blend\hound_cinderjowl.blend` | `blend\hound_stakejaw.blend` | `blend\hound_doublebill.blend` |
| Atlas copy | `blend\hound_cinderjowl_atlas.png` | `blend\hound_stakejaw_atlas.png` | `blend\hound_doublebill_atlas.png` |
| Previews | `previews\hound_cinderjowl_*.png` | `previews\hound_stakejaw_*.png` | `previews\hound_doublebill_*.png` |

Previews per dog: `hero, front, side, walk, bite, howl, death` (Double Bill also has `side2`, its other flank). The last four are contact sheets rendered from the exported GLB with the JSON keyframes. `previews\silhouette_40_studs.png` shows plain outlines at the size a 1080p player sees from 40 studs. The size comparison with a zombie, a 5-stud player and the boss is `C:\Users\elirc\OneDrive\Pictures\robloxxombie\art\bosses\humanoid\previews\size_comparison.png`.

## The dogs

**Cinderjowl** is a barrel-chested mastiff: broken iron muzzle with bent bars, rotten red and cream ruff, iron collar with a snapped chain, torn red show blanket with a star, one flopped ear and one cropped.
- Weak spot: `Glow_WeakSpot_Core`, a molten core on top of the shoulders.
- Breakable: `Armor_Muzzle`, `Armor_Collar`.

**Stakejaw** is a high-humped tent-puller: tent stakes hammered into the hump with rope strung between them, bear trap for a jaw, jester hood with bells, rope mane and tail. After feedback the head was rebuilt from a long flat snout into a broad dog skull with a forehead, a short deep muzzle, a black nose and torn upright ears.
- Weak spot: `Glow_WeakSpot_Throat`, a glowing throat sac that opens to view when the head rears up (bite wind-up, howl).
- Breakable: `Armor_TrapJaw`, `Armor_DrumLid`.

**Double Bill**, the alpha, is two different dogs stapled together down the middle. The left half is a russet mastiff: thick foreleg, broad muzzled head held low. The right half is an ash-pale hound: lean roped foreleg, higher shoulder, long-muzzled head held high in a crushed ringmaster hat.
- Weak spot: `Glow_WeakSpot_Seam`, the burning seam along the top of the shoulders. It is widest open once the staples break.
- Breakable: `Armor_SeamStaples`, `Armor_Muzzle` (left head), `Armor_TopHat` (right head).
- Its skeleton has two of each head joint: `NeckL`, `HeadL`, `JawL` and `NeckR`, `HeadR`, `JawR` instead of `Neck`, `Head`, `Jaw`. Code that looks for `Head` needs to handle that. The four legs, `Hips` and `Tail` use the same names as on the other dogs.

## Against the brief

| | Limit | Cinderjowl | Stakejaw | Double Bill |
|---|---|---|---|---|
| Triangles | 4,500 | 4,492 | 4,444 | 4,494 |
| Largest mesh | - | 540 | 650 | 436 |
| Texture | one 512 | one 512 | one 512 | one 512 |
| Width | 3.5 max | 3.11 | 3.26 | 3.32 |
| Height | 5.5 max | 4.48 | 5.45 (stake tips) | 5.48 (ear and hat) |
| Length | 7 to 9 | 8.17 | 8.43 | 8.10 |
| Meshes | - | 25 | 25 | 29 |

Heights are for the rest pose. While howling, the two regular dogs rear up to about 6 studs and Double Bill to 6.4. It also reaches 5.8 in the bite and 6.0 in the death clip, and Stakejaw 5.56 in the death clip. All of that still fits under a 7-stud opening.

## Checks on the exported files

- **File check** (raw GLB bytes): names, single root, watertight, normals outward, triangle counts, sizes, feet on the ground, eyes facing forward, JSON matches the GLB. All three pass, and so does re-importing them into Blender.
- **Motion check** (plays the JSON on the GLB's own vertices, 40 samples a second). All three pass. Full numbers: `logs\checks.log`.

| | Cinderjowl | Stakejaw | Double Bill |
|---|---|---|---|
| Walk: most a planted paw drifts in one cycle | 0.011 studs | 0.015 studs | 0.019 studs |
| Bite: most a planted paw drifts | 0.041 | 0.043 | 0.043 |
| Walk, bite, howl: deepest dip below the ground | 0.012 | 0.005 | 0.016 |
| Walk: deepest extra overlap between parts | 0.18 (hind knee into belly) | 0.06 | 0.24 (hind knee into belly) |
| Bite: deepest extra overlap | 0.30 (hind knee into belly) | 0.18 | 0.36 (hind knee into belly) |
| Death: deepest dip below the ground | 0.22 | 0.27 | 0.11 |

Every joint keeps a shared volume inside both neighbours, so rotating within the listed limits should not open gaps, and I saw none in the contact sheets. The front paws slide on purpose in the death clip as the legs give way.

## Animations in the JSON

`playback` in each JSON explains the maths. Clips are angles over time, linear between keys, and can be played directly by game code.

| Clip | Length | Key times |
|---|---|---|
| `walk` (loop) | 1.30 s | ground speed 2.75 studs/s at rate 1, paw-down events |
| `lungeBite` | 2.60 s | 1.05 s wind-up, bite lands at 1.32 s (window 1.26 to 1.42), then a slow recovery |
| `howl` | 3.60 s | loud from 1.2 to 2.6 s |
| `death` | 3.00 s | chest down 1.0 s, body down 1.75 s, `FadeGlow` at 2.2 s |

- **Walk speed:** play the walk at `actual speed / groundSpeed`. At 5 studs/s that is rate 1.8 and still looks heavy. Near 7 (the zombie walk speed) the legs get hurried, so I suggest keeping the dogs at about 5.
- **Bite reach:** the head moves about 1.3 studs forward and the hind feet stay put, so the clip has no net travel. Add a short push in game code if you want a longer lunge.
- **Double Bill bites twice:** left head at 1.32 s, right head at 1.54 s, with one `Bite` event for each (`part` says which jaw). In the walk, howl and death the heads are slightly out of step.
- **Blending:** blend about 0.2 s between clips. The start of `walk` is not the same pose as the start of the other clips.

## Honest view of quality

- Strong: silhouettes, glow, faces, weight in the walk, clear wind-ups.
- The texture is soft up close (27 to 32 pixels per stud on the body, 42 to 54 on the head). That is the price of one 512 atlas on something 8 studs long.
- Double Bill spreads the same 4,500 triangles over two heads, so its heads and paws are plainer up close than on the other two. In the walk seen from its right side, the low head is partly hidden behind the tall one.
- Seen straight on in pure outline, Cinderjowl and Stakejaw are blocky. From the front the eyes and throat glow do the work.
- On Cinderjowl and Stakejaw the left and right legs share one mirrored texture, so their markings are identical.
- The lit renders are Blender Cycles with extra lamps. I haven't seen the dogs in Roblox lighting.
- The thin ember lines painted on the hide do not glow; only the `Glow_` meshes can.

## DEVIATIONS

1. The alpha is not longer or wider than the other two. All three already fill the size limit for the 7 x 7 openings, so it looks bigger through its bulk, its second head and its height at the shoulder.
2. Shoulder height: the body at the shoulders is about 4.4 on Cinderjowl and 4.8 on Stakejaw and Double Bill, a little over the "about 4".
3. The walk is a rolling amble (both legs on one side move almost together), like a bear, instead of a normal dog walk. It stops the thick legs hitting each other and looks heavier.

## Importer notes

- 1 unit = 1 stud. Import at scale 1 with no rotation: the dogs face Roblox -Z, origin on the ground at the centre. Every mesh has its origin there too, so use the JSON joints as pivots, not the mesh centres.
- `ridesOn` tells which body part each armour, glow or weak-spot mesh must follow.
- Set `Glow_` meshes to Neon or give them a light, using `glowColorSRGB`.
- Turn collision off on the visual meshes and use simple hit boxes.
- `orientationCheck` in each JSON says how to spot a mirrored or turned import.

## Rebuilding

All Blender runs go through `tools/run-blender.sh`. Exit code 75 means the other builder had the lock, so try again.

- Build: `bash tools/run-blender.sh 220 art/hounds/scripts/10_build.py art/hounds/logs/build.log [cinderjowl] [stakejaw] [doublebill]` (about 75 s for the first two, 45 s for Double Bill)
- Change only the motion, without Blender: `python art/hounds/scripts/15_motion.py stakejaw`
- Check: `python art/zombies/scripts/cglb.py art/hounds/glb/hound_stakejaw.glb 4500 3000 512 3.5 5.5` and `python art/zombies/scripts/cmotion.py art/hounds/glb/hound_stakejaw.glb`
- Render: `bash tools/run-blender.sh 300 art/hounds/scripts/30_render.py art/hounds/logs/render.log stakejaw:hero,walk`

The hounds and the boss share library files in `art\zombies\scripts\` (`creature.py`, `crig.py`, `cbuild.py`, `cglb.py`, `cmotion.py`, `cstage.py`), so keep the folders together.
