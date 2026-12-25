# Kit issues reported in wave 4 (Ink Show) and with the first extra Waxworks bosses

Reported by the builders in their own words. Paths are inside `art/hounds/04-ink-show/`, `art/bosses/04-ink-show/` and `art/bosses/01-waxworks/` unless they say otherwise.

## Do these first

1. **Hit areas.** `motion.mark_hit` centres a blow on the lowest 0.5 studs of the striking parts. For long jaws and for large parts that close like doors, that puts `hitPoint` in the wrong place and makes `hitRadius` far too big (3.82 studs for Snipper, 8.89 for Snuffwing's clap). Let builders give the centre by hand. The check tests only the moment of `hitTime`: The Paper Ringmaster's sweep passed with half of the whip outside its circle. Sample the whole `hitWindow`.
2. **Loose ends that jump**, again (also first in wave 3). The Paper Ringmaster's whip tip jumped 12 to 20 studs between three clips and the walk, and every check passed.
3. **Deaths on the side.** Six creatures wrote their own, because the ready-made ones leave the legs propping the body up, only crouch, or put the legs back after the fold. Add one death that rolls the body onto its side and lays the legs on the floor. The working versions are `fit_legs` in the `scripts` of Posterhound and Broadstroke, and `moves.py` of Longshade and Snipper.
4. **Toe length.** `leg['toe']` is not compared with the paw or sole. It made planted feet slide in creatures of both wave 3 and wave 4. Measure it from the mesh, or warn.
5. **Precheck and build disagree**, in both directions, on foot drift and on resting poses. Offer a precheck that uses the shapes of the exported GLB.
6. **Thin sheets.** Anything thinner than about 0.107 studs counts as edge all over and comes out washed out. The `Card` class in Longshade's and Snipper's `cutlib.py` (flat plates with holes and folds) belongs in the kit.
7. **Fine paint in drafts.** `look` and `anim` sample paint per corner, so prints, lettering and brush strokes can only be judged after a Blender build. Add a finer option.
8. **Lying on its own armour** counts as hovering in the end-of-death check, because every mesh is measured by itself.

## Everything reported


### Posterhound and Broadstroke

- The hind and front foot pivot (the toe length in add_leg) is not compared with the paw mesh. When the paw was about 0.4 studs longer than the given toe length, planted paws slid 0.11 studs in the walk. Setting the toe length to the real paw length cut that to 0.028. A warning, or measuring it from the mesh, would save a lot of time.
- precheck reports foot drift that differs from the GLB in both directions: 0.085 on the draft against 0.109 on the GLB for Broadstroke (PASS, then FAIL after a full build), 0.094 against 0.072 for Posterhound.
- The kit's edge and cavity values are too coarse for sheets about 0.055 studs thick and leave pale stripes, so thin card needs its own edge wear paint.
- The default dog death can pass the end height rule while the dog only crouches: a high-hipped dog still stood on its hind legs, and Broadstroke lay with head and tail up as if resting. Both dogs needed their own death clip.
- There is no helper to lay the legs on the floor for a death on the side. With bake(settle, fold) the posed legs prop the body up, so both dogs carry their own fit_legs search.
- Thin sheets cannot cover a joint, so ears, ruffs and tails made of card need extra joint balls or hidden boxes before the overlap check passes.
- Draft pictures (look, anim) blur fine paint: dry brush streaks looked like chrome or camouflage and lettering was unreadable. Paint could only be judged after a full build. A finer-paint option for the whole body would help.
- When no Blender slot is free halfway through, 'all' ends with the message that nothing was built although the GLB had just been exported and three previews rendered. Running the same command again fixed it.

### The Walking Mural and Ten-in-One

- The end-of-death check measures each mesh on its own, so a body that lies on its own Armor_ mesh counts as hovering. Ten-in-One was reported as 1.02 studs above the floor (limit 0.62) while it lay on its front mask. I changed the final pose until another part of the pile touched the floor.
- The default four-legged death does not suit a long-limbed body on hands and feet: it pushed a shin 0.58 studs under the floor and went past the ankle limits. The Walking Mural has its own death clip.
- A spine joint named Neck gets no motion when the head has no neck of its own, because the channel name is reserved for heads. There is no warning. I avoided it by renaming the joint.
- The toe setting of add_leg must reach the front edge of a stiff sole. With a shorter value, the walk slid 0.10 to 0.11 studs in the precheck and the message did not hint at the cause.
- Draft pictures blur printed artwork, so it can only be judged after a Blender build of about 1.5 minutes plus the renders.
- versions/ and blend/source keep only .py files. Image or data files beside the script would be lost, so both creatures generate their artwork from Python.

### The Paper Ringmaster and Handshadow

- mark_hit with path=True can miss half of a wide sweep and verify and motion still pass. The Ringmaster's ring sweep got one circle on his right, and from 2.6 s on 0% of the whip was inside it. The check only tests the moment of hitTime; it should sample the whole hitWindow. Worked around with second_hit. Other assets with wide sweeps may have the same fault.
- Paint: c['edge'] reads any sheet thinner than about 0.107 studs (at boss scale) as edge everywhere, so thin paper comes out washed out. Worked around by drawing fold lines from the mesh edges (folded() in scripts/paperlib.py).
- look and anim sample paint per corner, so prints on large flat facets are blurred and cannot be judged before the Blender render.
- rig.rope limits node speed (about 11 studs/s, from reading the code) and has no guided mode, so it cannot be used for a thrown whip. Worked around with my own chain simulation, lash() in scripts/paperlib.py.
- The default biped death assumes arms that hang straight in the rest pose and poses bent or raised arms badly. From reading the code, the default attacks assume the same.
- bake(down=...) lowers the body only after the clip has worked out its pose, so hands placed at world positions sink through the floor in a death. Worked around by lowering the trunk inside my own pose function.
- Clip keys are Euler angles played back in straight lines, so joints that turn far can swing wide between keys: whip links went up to 4.6 studs under the floor with keys 0.04 to 0.10 s apart. Worked around by baking densely and then removing only keys that make no difference (dense() and thin() in scripts/paperlib.py).
- keep_clear for swinging parts is slow with many keys: about 32 of 53 s for one clip when profiled.

### Longshade and Snipper

- Shoulder height is measured only at x = 0 on the largest Chest shape. A body made of two side cards reads 0.00, and every size-dependent motion limit then becomes 0, which prints a flood of false problems. Workaround: join the cards with a central ridge in one mesh.
- motion.mark_hit centres hitPoint on the lowest 0.5 studs of the striking parts. With long jaws pointing down that is the tips, and the radius then stretches back to the skull: Snipper got 3.82 studs and would have hurt players about 3.5 studs in front of its blades. Worked around in snipper/scripts/moves.py; other long-muzzled dogs may be affected.
- The default walk turns the Tail sideways by 9 degrees whatever the joint's own limits are, so a tail with narrow limits fails the limit check. Longshade zeroes it in a rig layer.
- There is no kit function for a flat plate with holes or folds. Both dogs use their own Card class (cutlib.py in each scripts folder), which could be moved into the kit.
- The feet() callback has no roll channel, so a death that ends lying on its side needs its own leg solving. Both dogs do this in moves.py, as Posterhound and Broadstroke did.
- hero=dict(size=(w, h)) works but is not in the README.
- The Paint drafts sample colour per corner, so thin lines on flat cards can only be judged after a Blender build. This is already documented, but it costs an extra build for graphic styles.

### Oxbow and Snuffwing

- Limbs with two joints: the kit's legs must have three. Oxbow's horns needed their own solver, patched into motion._plant from its own scripts. The feet list in the JSON can only come from rig.legs, so the horn tips were added to rig.legs after the clips were baked.
- bake(down=...) plants the legs again after the fold pose and overwrites it, so a body that topples on to its side cannot fold its legs through the normal settings.
- There is no ready-made death for a body that falls on its side, or for wings that sink open; both creatures needed their own.
- The default key grid is too sparse around a sudden start. Planted feet slipped up to about 0.1 studs between keys in hand-written clips until extra keys were added.
- motion.mark_hit centres a blow on the lowest 0.5 studs of the striking parts. For large flat parts that close like doors this puts hitPoint at the far corner and makes hitRadius far too big (8.89 for the clap). It would help to be able to give the centre by hand.
- The precheck and the build use slightly different shapes. A death that searches for a resting pose found another pose in Blender, and the GLB failed after the precheck had passed. Baking clips with the shapes of the exported GLB solved it, so a precheck option for that would help.
- The guard that keeps heads and arms off the floor either acts on everything or on nothing (guard="trunk"). Lifting only chosen parts, such as feelers and a hanging abdomen, had to be written in the asset.
- One back.png render took 5,865 s instead of about 15 s, then finished normally. I did not find the cause; the PC may have been asleep or fully loaded.
- The tongues helper in the-chandelier-king/scripts/waxlib.py uses sin(1.7 * angle), which leaves a visible seam at the back of a poured coat. I fixed it in my own copies and left the original alone.

### Repairs to The Paper Ringmaster, The Walking Mural and Snipper

- `rig.rope` and chain clips can't end in the walk's first pose, so every trailing whip, chain or train jumps when a clip hands over. The Paper Ringmaster's `scripts/paperlib.py` has a working way: `trail()` and `lash(rest=, home=)`.
- The motion check doesn't compare where a clip ends with where the walk begins. List the largest distance for each part, swinging parts included.
- The walk's step function (`_step` in `lib/motion.py`) lets a stiff toe scrape along the floor for about 0.08 s after it lifts off, which counts as sliding. A short extra lift at the start of the swing brought The Walking Mural's boots from 0.091 to 0.030 studs. Other stiff soles close to the 0.10 limit probably have the same cause.
- `motion` prints only the worst foot drift, not which foot or when.
- The "loose piece" message doesn't say when the piece touches a neighbouring part.

## From the review

- No check notices that a creature reads as the wrong animal. Snipper passed everything and looked like a crocodile, because its blades were longer than its body. Look at the black side view before building.
- No check covers content: a profile close to a hateful caricature and modelled buttocks both got as far as the review.
