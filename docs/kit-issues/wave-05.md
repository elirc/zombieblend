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
