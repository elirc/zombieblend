# Kit issues reported in wave 3 (Drowned Pier) and in the refresh of waves 1 and 2

Reported by the builders in their own words. Paths are inside `art/hounds/03-drowned-pier/` and `art/bosses/03-drowned-pier/` unless they say otherwise.

## Do these first

1. **Loose ends that jump.** No check compares where a rope, chain or train ends in a clip with where the walk starts. That hid jumps of up to 3.8 studs in The Lamprey Queen's net and Captain Undertow's buoy. Report above 1 stud. Also check halfway between keys: a chain whose links turn 40 to 70 degrees between two keys can swing its load under the floor although both keys are fine.
2. **Ropes with a load.** `rig.rope` only simulates a free end. Many later bosses carry something heavy on a chain, or hold both ends. Captain Undertow's Tow simulation and The Lamprey Queen's flat net are the working examples.
3. **Silent changes.** `keep_clear` and `guard=True` turn approved poses without a word: a candle held up in a death, a mane spread like wings, a neck bent back by 31 degrees. Name every joint that was turned and by how much.
4. **Legs.** The knee hinge is not worked out again after `rig.move`, `leg['toe']` is not checked against the real paw, and "a leg is short of its target" is reported when the leg is folded too far, which makes `fit()` sink the hips further.
5. **Deaths** on bowed legs, on very long legs and on wide skirts. The check also misses a body that leans on nothing.
6. **Precheck and build disagree** on width by up to 0.07 studs, on small hooks, and on paws cut flat at the floor.
7. **A sheet command.** Every reviewer writes a new script for the contact sheets, and they come out in different fonts. Add one command that makes `art/sheets/<name>.png` and `<name>_silhouettes.png` from a list of asset folders, in the layout of `art/sheets/03-drowned-pier.png`.
8. **Room to move.** List the width, length and height each clip really needs, because the game has to know which arena a boss fits. Captain Undertow's swing is 23 studs high.

## Everything reported

- The precheck's width can be up to about 0.07 studs less than the built model's (3.48 became 3.52 in one build and 3.55 in another), so the 3.5 limit can fail only after a full build.
- A sculpted paw cut flat at z = 0 can end up about 0.023 studs under the floor after triangle reduction. Cutting it at z = 0.012 avoids this.
- Dog shoulder height is measured only on the chest right above the front leg joints. The README does not say so, and a hump further back does not count.
- look --parts overwrites previews/draft/look.png, so the full sheet is lost each time.
- When a stalk ends exactly at its joint, the closed-joint check reports 0.00 studs shared even though the next piece starts inside it. The parent mesh has to run about 0.13 studs past the joint.
- A lamp on a plumb dangle joint with low damping (0.16) swung out to horizontal during the walk. Stiffness 1.25 and damping 0.55 calmed it. The README gives no advice on heavy hanging lamps.
- The reduction stopped about 100 triangles short of the 4,500 budget on Barnacle Bruiser (4,404), even after I raised the shells' detail share.
- After rig.move() on a leg's joints, the leg keeps the knee hinge axis worked out from the old positions. On Clamjaw's bowed legs I recalculated leg['hinge'] by hand in sculpt.py. A rebuild of the axis inside rig.move would avoid this.
- leg['toe'] (how far ahead of the ankle the paw rolls) is not checked against the real paw. Clamjaw's claws reach 1.01 studs ahead of the ankle but the value was 0.52, so the walk slid 0.15 to 0.19 studs and failed. With the value set to 0.93 the slide is 0.007.
- The default dog death does not suit bowed legs. With pace=1.5 on Clamjaw it pushed LeftHindUpper 0.44 studs under the floor, and precheck failed it. Clamjaw has its own death clip.
- The default dog death on the long-legged XL Kelpback flips the front upper legs by about 100 degrees between two keys and sinks the paws about 0.4 studs. Precheck and motion still pass it, because the limit in a death grows with size. Kelpback's scripts/moves.py has two general repairs, no_flip and soles_up.
- The same default death also asked for more than the kit's own FrontLower and FrontPaw limits on Kelpback, so I widened those limits.
- There is no ready-made way to make hinged blades trail and sway as if under water. dangle swings a joint freely instead of bending it across the blade, so Kelpback has its own function, current(), in moves.py.
- mesh.sheet gives both sides of a sheet the same dense grid. For large curved shells that costs many triangles nobody sees. Clamjaw's scripts/shell.py has a version with a coarse inside, which used far fewer triangles.
- motion.py fit() and its note 'a leg is N studs short of its target; use a smaller stride or a lower hip' appear to mislead when the leg is too folded rather than too short. With a shin much longer than the thigh (about 5.7 against 2.3 studs) the clips reported 0.69 to 1.69 studs short. fit() then sinks the hips further, which makes it worse. Shortening the shin and lengthening the thigh cleared every note. I inferred the cause from solve_leg and did not test it separately.
- motion.slam(arm='Both') / mark_hit: hitPoint comes only from the lowest 0.5 studs, so two arms of different length give a hit area off to one side with too large a radius. On the Belle it was x 2.14 with radius 6.94. I worked around it in her own clip (now x 0, radius 4.82).
- On the Belle, a boss made of many thin planks (about 1,300 texture patches), only 47 to 49% of the atlas is used, because both faces of a thin sheet get full texture and there is no setting per face or group. I overrode geom.project from her own script. The Pier King, with about 2,000 patches, reached 65% without that.
- In the default two-legged walk, an arm that nearly touches the floor went 0.19 studs under it in the precheck, although the floor guard was on. I bent the elbows with a layer in the Belle's folder. The cause is not confirmed.
- Drafts from 'look' sample paint per vertex, so wood grain and chipped paint look like blotches. The surface can only be judged after a real build and render (already known).
- motion.drag (rig.rope) uses the 90th percentile of distance from the rope axis as thickness, so a wide net or train hovers by about half its width, and nothing keeps a flat piece lying flat. The Queen's scripts replace motion.drag with their own function.
- rig.rope only simulates a free end. It can't carry a heavy load at the end of a chain or hold both ends. Captain Undertow uses his own Tow simulation, also by replacing motion.drag.
- Clips are checked and played between keys on joint angles, so a chain whose links turn 40-70 degrees between keys can swing its load up to about 1 stud under the floor between two keys that are both correct. It took keys every 0.04 s and smoothing of the links over time. A note in the README or a warning about large steps between keys would help.
- mesh.lathe has no open ring version: its caps close the shape to a disc. I wrote my own hoop helper.
- rig.rope joints have no open option, so every link needs a knot of mesh at its joint for the gap check. Links thinner than about 0.15 studs radius fail because the check samples at 0.1*k studs.
- The precheck can pass a joint that fails on the GLB: Captain Undertow's Lantern joint was clean in precheck and shared 0.00 studs on the exported model. Small hooks need more overlap than precheck asks for.
- The default guard=True silently turns a head out of the floor when the pose is meant to take it there. It bent the Queen's neck from -36 to -5 degrees with no note. guard="trunk" avoids it.
- The pos channel is in Roblox axes: the second value is height and negative third is forward. The rest of the sculpting is in Blender axes, so it is easy to misread.
- mesh.link takes L and W as half sizes, and its docstring does not say so.
- keep_clear changes approved poses without a note. It held Wickling's candle up in the death, spread Curtainhide's mane and ears like wings, and swung Mother Tallow's earring out by up to 60 degrees. The way round it is dangle=dict(..., clear=False) for each joint. A line in the output naming the joints it turned, and by how much, would help.
- The default death for bosses with a skirt (_death_skirt) can tip a wide table too far. Mother Tallow's ended balanced on the table rim with the hem in the air, 0.55 studs up, and still passed the motion check. The check does not notice a body that leans on nothing.
- hero=dict(glow=...) below 0.95 is silently raised, so the old settings of 0.55 to 0.75 do nothing, and values above 1 over-brighten. I removed the setting from the wave 1 scripts that had it.
- The kit writes hitParts, while the task and older files speak of hitPart. Twinwick now carries both.
- Every build or reclip saves another version even when the same files are already saved, so there are duplicate version folders. For wave 1 models that copy also stores the scripts as they are now, not the ones the old model was built with; the originals are in the versions I saved by hand before starting.
- Loose, floating pieces and a boss walk wider than the 12 stud gates are only listed, never failed. Curtainhide's floating footlights and the Chandelier King's 14.1 stud walk would have passed.
- There is no script in the project for the contact and silhouette sheets, so I wrote a temporary one that matched the old layouts, text included. A sheet command in the kit would keep all waves alike: wave 1 uses Segoe UI Bold and wave 2 Segoe UI Semibold.
- The right-hand Tallowmaw and Twinwick silhouettes on the old wave 1 sheet came from earlier pictures and did not match their folders. The new sheet uses the current ones, so those two look different although the shapes have not changed.

## From the review

- Paws that cut into each other are not reported: Kelpback's front paws overlap by 0.24 studs, its hind paws by 0.32.
- Bare hips and thighs on a creature with a human shape are a content risk. Cover them with cloth, armour or a clearly non-human surface.
- A shape that carries the idea of a creature has to show in black too. Barnacle Bruiser's horns first read as round ears.
