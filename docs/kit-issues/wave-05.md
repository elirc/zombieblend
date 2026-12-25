# Kit issues reported in wave 5 (Frostbite Menagerie) and by the extra bosses built beside it

Reported by the builders in their own words. The repair of `art/kit-next/` that began on 2026-12-25 at 10:02 worked from `wave-03.md` and `wave-04.md` only, so nothing in this file is part of it.

## Extra Clockwork Toybox bosses

- A bar that hangs on two arms from one axle (Old Sunup's seat) fails the joint cover check if its joint lies on the centre line ("1.86 studs outside its meshes"). Workaround: move the joint along its own axis into one of the arms.
- keep_clear and _off_floor only work for swinging (dangle) joints. A stiff part driven by the clip that must stay clear of the legs or the floor, such as a seat on rods, tail blades or a lever tail, needs its own pass after bake. Both bosses carry such helpers in scripts/moves.py (seat, keep_up).
- mark_hit puts hitPoint at the lowest 0.5 studs of the striking parts. For a long jaw that is the tip, so the circle ran 4.6 studs past the mouth (radius 6.55); for a long tail only the knob was covered (radius 1.73). I overwrote both. A setting for long parts that lie down flat would help. On a symmetric bar 6 studs wide it also gave an off-centre x of 0.34.
- A boss rig with base "quad" gets the ready-made stomp and a bite when it defines no slam or sweep of its own; both have to be set to None.
- There is no way to tie one joint to another. A push rod that must always point at a fixed guide, and a jaw that follows the tail, were solved with rig.layers and a function in the script. A small link or aim helper would be reusable.
- The default two-legged death does not fit a body that tips on an axle between stiff legs, so Old Sunup has its own.
- The note "Head ends 2.24 studs above the floor, and could come 2.24 lower" also appears when the head rests on another part of the same creature.
- bake silently lifts the whole body when the upper or lower part of a leg would go under the floor. A hand-written death ended 1.3 studs in the air with no message; a note naming the leg and the time would help.
- The 'a leg is N studs short' value that bake returns does not say which leg or at what time.
- The metal recipe's dark stains look like black cow spots on large flat steel at boss size. I wrote my own brushed-steel paint for both bosses.
- Faces hidden between stacked plates still take texture, and the median sharpness counts them. The magnet measured 17 pixels per stud until I built each side as one skin; it now measures 28. The message only says 'soft' and does not point to the hidden faces.
- rig.wheel always marks the joint open, so the gap check never looks at axles, even when the wheel hub overlaps the axle.
- mark_hit gives a large circle for long, narrow or rolling blows: radius 7.76 for a drum 6.5 studs wide. I split the steamroll into three blows with radius 4.6 set by hand.
- The end-of-death check judges only the part's own mesh. When the red panels became separate meshes on the magnet's Body, the death failed as 'propped up 1.74 studs' although the panels lay on the floor.
- motion.curve eases to a stop at every key, so a movement through several keys goes in jerks. A smooth path through points would be a useful helper; I wrote one called glide in grim-lullaby/scripts/moves.py.
- reclip marks hero, silhouette, motion and clips pictures as out of date even when only a hit radius in the JSON changed.
- Joint-ball notes are numerous for parts built only from meshes. They are cosmetic, but they hide the more useful lines.

### From the review

- No check covers shapes that can be read as something rude. Hickory Clamp's raised, round-ended jaw between two round eyes, and the red bulb on its tail, passed everything. Look at the black shape from straight ahead and from behind, in every clip.
- The JSON of a creature can lack the `events` list of its clips without a warning.
- A weak spot that can never be seen from the front isn't reported.

## Frostbite Menagerie

### Rimeback and Cagebreaker

- A rig joint whose own part is named Armor_ crashes the build with 'max() iterable argument is empty' in creature.py cover(), because armour is left out of the list of meshes that cover a joint. With ball=False it gets past that, but the closed-joint check then always reports 0.00 studs shared. Workaround: give the joint a plain body part (CageIce) and put the Armor_ mesh on it with on=.
- The motion check did not mention the tail touching the cage bars. A test of my own on the GLB measured gaps of 0.003 to 0.006 studs between the tail and the rear bars, in every clip. Contact between a swinging part and armour could be listed as a note.
- A default tail (dangle joint) can end the bite or howl away from where it started: up to 13.9 degrees on Cagebreaker and 2.5 on Rimeback. No check compares the first and last pose of a clip that does not loop. I removed the dangle on Cagebreaker and move the tail from the clips.
- The README says rotation x > 0 'lifts a head or leans a body back'. For a tail, which points backwards, x > 0 lowers it. One line about tails would help.
- The default dog death folded a raised neck straight down, with the muzzle pointing at the floor. On Cagebreaker I overrode Neck and Head through rig.layers so that the head lies stretched out in front.
- A part made of many thin bars uses the texture poorly: 57 to 60% of a 512 texture with about 775 patches, against 76% on Rimeback at 1024.
- Already reported in wave 3 and still there: look --parts overwrites previews/draft/look.png, and every build or reclip stores another version folder, so both dogs now have five.

### Old Two-Step and The Sleigh Engine

- geom.charts leaves long bent strips (scroll flanks, curved board edges) as hoop-shaped patches with empty middles, so the atlas packs badly: 55 to 57% used on The Sleigh Engine. Cutting patches that fill less than 42% of their box raised it to 73%. The workaround is _compact in that asset's scripts/sculpt.py and may be worth moving into the kit.
- mark_hit takes hitPoint only from the lowest 0.5 studs of the striking part. For a long part that lands flat (the 12 stud plough blade) the circle was off-centre: it missed the far end and hurt players standing next to the machine. I overrode it in the asset's moves.py; a 'lands flat' option would help.
- feet() cannot roll a foot sideways, which runners need when they tip over in a death. I replaced motion._plant inside the asset's moves.py to allow it.
- The build saves full Windows folder paths, including the user name, into every .blend. The publisher removes them with tools/clean_blend.py before publishing, but they stay in the local file until then. I ran that tool on the-sleigh-engine.blend (2 paths removed) and searched it again: none left. The kit could run it at the end of each build.
- The texture sharpness figure is a median over all surfaces, so giving hidden surfaces less texture lowers it even though the visible surfaces get sharper.
- The message that a leg is N studs short is also printed for paws carried in the air, where it does no harm.
- look --parts overwrites previews/draft/look.png.
- On a rig without a head, the head close-up in look shows whatever is at 80% of the height.

### The Bearkeeper and Miss Coldcatch

- motion.drag only handles ropes with a free end, not a heavy weight on a chain. The Bearkeeper uses his own chain-and-ball simulation (class Flail in the-bearkeeper/scripts/keeperlib.py), which could be moved into the kit.
- Clips that depend on the exported shape can pass precheck and still fail on the GLB. The Bearkeeper went from 0 precheck problems to 4 motion problems (flail spikes up to 1.49 studs under the floor, head held 3.30 up).
- The motion check gives no verdict on cuts shallower than about 1 stud on bosses, and none on deep cuts by swinging parts. The Bearkeeper's flail ball went 1.08 studs into his back and the result was still PASS; I found it in the NOT JUDGED lines and fixed it.
- Changing only the hero pose, or testing one clip on the exported model, needs a full reclip (134 s for the Bearkeeper), and each reclip adds another folder under versions/. A way to re-bake one clip without saving would help.
- The joint gap check measures shared depth on a coarse grid, so a thin joint can jump between passing and 0.00 when nothing near it changed. Miss Coldcatch's trapeze joint did this until I put a solid knot over it.
- The kit does not check whether hips stay covered from behind and below in bent poses. Miss Coldcatch passed everything while her shorts still showed as two rounded shapes; I only saw it by viewing the bent poses from below.

### Iceblock Ike and Topplefin

- The note "a leg is N studs short of its target" does not say which leg or at what time in the clip. Finding the cause took a script of my own on both bosses.
- mark_hit(path=False) puts hitPoint at the lowest 0.5 studs of the striking parts. For a long part that lands flat, such as Topplefin's tail, this put the circle round the fluke with a radius of 6.59, so players far beyond the tail would have been hurt. I worked around it in the asset's own moves.py by centring the circle on the whole strip (radius 4.46). An option for strip-shaped blows would help.
- The motion check does not judge cuts shallower than about 0.95 to 0.98 studs on bosses, so clipping of 0.3 to 0.4 studs is only listed. Somebody has to look at the clip sheets for it.
- Drafts from look and anim show fine paint (cracks, wrinkles, pleats, scratches) as dotted lines, so fine paint can only be judged after a full Blender build.
- The hull() helper in the wave's shared icework.py makes a mesh with open edges when more than three points lie in one plane. It is not part of the kit. I avoided it by moving the points slightly.

## Extra Waxworks bosses

### Taperback and The Lying Likeness

- `look --parts` overwrites the whole-body picture previews/draft/look.png, so the two views cannot be kept side by side.
- The clipping check and the floor helper treat a long jointed chain attached to the trunk as part of the trunk unless it is set up as an arm.
- There is no built-in way to solve a jointed chain again, or the legs of figures that hang on the body, against the baked root movement. Both assets needed their own pass after bake.
- A foot cannot be marked as off duty for part of a clip. Legs that stand in one phase and dangle in the next needed their own solver.
- The quick precheck samples foot slides at 20 Hz and the final motion check at 40 Hz. A slide of 0.09 studs passed the precheck and then failed at 0.12 after a full build. Sampling the feet at 40 Hz in the precheck would save a build.
- Drips made with `poured` or `runs` have thick round starts that show as lumps, and some start hidden in joints or run through other parts such as the ears. A start that seats itself on the surface would help.
- The note that a foot hangs short does not say which foot, clip or time.
- `all` prints nothing useful until it ends when its output goes through a pipe, so a long build looks stalled.

## Extra Drowned Pier bosses

### Skiffbill and Isinglass

- motion.mark_hit centres hitPoint on the lowest 0.5 studs of the striking parts. For long, thin weapons (a 10-stud bill, a tail blade) that lands on the tip, so I overwrote hitPoint and hitRadius by hand in both assets.
- Swinging parts can sink into the floor when the part that carries them hits it. The four feelers under Isinglass's snout went 0.36 to 1.32 studs under in snout_drive, and shorter feelers, tighter limits or extra keys did not fix it. The floor correction picks one direction for the whole clip. I dropped the simulation for them and keyed them directly.
- When knees or thighs end up below the floor in a death, bake() lifts the whole body and prints nothing. Skiffbill's body stayed up to 1.3 studs in the air until I searched for a leg fold separately. A note such as 'body lifted 1.28 by the thighs' would save time.
- bake() reports how far a leg falls short, but not which leg or when. I needed my own script to find out.
- The quick mesh and the exported GLB can disagree about the end pose: one Isinglass build passed the precheck but ended with its head 0.18 studs under the floor on the GLB (limit 0.15).
- The motion check does not test whether a sweeping attack passes at player height. My first tail_whip stayed above 4.3 studs and still passed.
- Repeating the full precheck for clip changes is slow. A small script outside the project that cached the quick meshes cut a clip check to about 15 s; a built-in 'clips only' check would help.
