# Kit issues reported in wave 1 (Waxworks)

Reported by the builders in their own words. Paths are inside `art/hounds/01-waxworks/` and `art/bosses/01-waxworks/` unless they say otherwise.

- The motion check does not enforce foot slide or part overlap for the death clip, but docs/CREATURE_QUEUE.md says planted feet must slide less than 0.1 studs in every clip. The rule and the kit should be made to agree.
- seg_sdf and drip_lines with k above 0, as the README suggests, leave a bump at every joint, so drips look beaded. k=0 fixes it.
- Thin sculpted drips turn into jagged shards when the mesh is reduced. I built them as small lathe meshes instead.
- cr.layer borders look ragged on the reduced mesh. I combined the shapes with np.minimum and painted the border instead.
- The bake can leave near-black specks at triangle corners where two sculpted surfaces almost touch. Limiting ao and cav inside the paint function reduces them but does not remove them all.
- The default dog death leaves the folded paws hovering about a stud above the floor. Both dogs use their own death clip because of this.
- The plain-Python draft pictures do not hide geometry that is below the floor, so sinking is easy to miss.
- When the precheck fails, `all` stops and leaves the old previews in place with no warning that they are out of date.
- `all` never refreshes front.png or back.png unless they are listed in --only, so they go out of date unnoticed. I re-rendered both views for both dogs from the final builds.
- motion.png shows only the walk and bite, so howl and death are never rendered from the exported GLB by default.
- Texture bake: where the reduced mesh sits more than about 0.12 x scale off the sculpt, the bake keeps the off-surface point, measures it as fully buried and paints a black speck (brows, ears, folds). In Twinwick I limited the ao and cav values in my own paint and Look, which reduced the specks but did not remove them all.
- When precheck fails, `all` stops and leaves the old previews in place, so they are easy to mistake for new ones. Using `--only` also leaves the views you did not name out of date.
- motion.png shows only walk and bite. Howl and death are checked by numbers but never rendered from the exported GLB. I posed the final GLBs with my own script; those sheets are previews/draft/glb_clips.png in each asset folder.
- A second head without its own neck (rig.heads with neck=None) gets the neck and head rotation twice. In Twinwick's howl it went past its joint limits. I replaced its motion through rig.layers.
- Joints marked open=True are skipped without any line in the report, so a PASS does not say which joints were left out.
- Parts built only from meshes get automatic joint balls of about 64 triangles each, which can show as stray balls. Moving the joint inside the mesh, or ball=False, avoids it.
- The `column` stance gives a skewed knee hinge, so knees bend sideways. I set the hinge by hand for Curtainhide.
- `dangle` with `hang` makes flared panels sag inward at rest, into the legs.
- Precheck reports a PROBLEM above 97.5% of the triangle budget when all counts are fixed, so the usable limit is about 4,387 for M dogs and 5,850 for XL.
- Baked contact shadows show stair-steps or banding on large thin meshes such as the drapes.
- Texture patches, main fault: where a drip hides cloth or skin behind it, both surfaces sit side by side in one texture patch with no gap, so they swap edge pixels and leave dark or light ticks. geom.overlap_faces also tests on a 48 x 48 grid and misses thin overlaps. Working fix: _crowded and _split in either asset's scripts/waxlib.py. They patch the kit only while it runs; the kit files are unchanged. The fix also raised texture use on Mother Tallow from 47% to 52%. Worth moving into geom.charts/layout.
- Baking: texels that miss the sculpt keep a buried position and come out dark. Worked around by _shade in the same waxlib.py.
- The motion check prints foot slide for death clips but never fails on it. The kit's default biped death slid 0.604 studs on The Candlewright's exported model. Working fix: hold_feet in the-candlewright/scripts/steady.py. Other two-legged bosses that use the default death probably have the same slide.
- Swinging parts such as aprons ignore the legs and cut into the shins (up to 0.91 studs). Working fix: clear_apron in the-candlewright/scripts/steady.py.
- The default slam wind-up swings a long weapon into anything carried on the back. rig.layers can correct it and can also set a carrying pose, but the README does not mention it.
- motion.png ignores the hero 'glow' setting, so yellow glows look pink or washed out there.
- versions/vN saves only sculpt.py, not helper modules such as waxlib.py, poses.py or steady.py, so an older version cannot be rebuilt exactly from its folder.
- In asset scripts 'curve' is the sculpting function and the keyframe one is called 'key'. They are easy to mix up.
- On skirt bosses the kit keeps the hem level by itself. Tilting the Hem joint to compensate for body lean lifts the skirt off the floor, and the README does not say so.
- seg_sdf with tapered segments leaves visible rings at the joints of long drips. tube() in waxlib.py gives a smooth version.
- pair(): a second call for the same mesh without on= resets which joint the left copy rides on, giving a KeyError (seen with Armor_LeftPan) in look and anim. Workaround: pass on= every time.
- Two child joints at the same position with the same radius create two identical joint balls, so the mesh fails verify ('edges without exactly two faces'). Precheck does not catch it. Workaround: give the joints slightly different radii.
- The default biped death slides planted feet about 1.4 studs and the default multi-leg death about 0.67, but the motion check exempts death from the 0.10 limit, so it passes unnoticed. I wrote my own handling for both bosses.
- The default multi-leg death ignores parts hanging under the body: the King's lamp went about 0.9 studs through the floor until I wrote a custom death.
- Dangling joints (swing in motion.py) have no collision with the body: a chain hanging down the back swung up to 1.03 studs into the torso. I added a drape() pass in the King's own scripts/moves.py that lays it on the surface; it could be worth moving into the kit.
- The motion check prints clipping as 'cuts' notes and never fails on it, so MOTION PASS does not mean the clip is free of clipping. In precheck the numbers were larger than on the final GLB.
- keep_version copies only sculpt.py. Helper modules such as moves.py, armature.py and waxlib.py are not saved, so an older version cannot be fully rebuilt from versions/vN.
- Putting seed in a paint settings tuple raises a TypeError because it clashes with Style.__call__.
- The names curve and tube exist in more than one module (sdf, motion, helper files), so star imports silently pick the wrong one.
- The default hero glow blows out eyes and flames; the King needed glow=.6.

## From the wave review

- Dark specks on Wickling's and Twinwick's faces come mostly from texture patches that overlap each other. `overlap_faces` in `art/kit/lib/geom.py` lets small overlaps through and verify does not look for them. The reviewer unwrapped the exported heads again in memory with a face flagged at 1 shared cell instead of 2, 8 passes instead of 3, and a 50-degree patch limit instead of 74. Clashing texels fell from 133 to 0 on Wickling, 46 to 3 on Twinwick and 78 to 3 on Tallowmaw, for about 12 to 18% more texture area. Not tried in a full rebuild. Twinwick's own `scripts/unwrap.py` was then used in a real rebuild and ended with no overlapping pixels, but its sharpness fell from 38 to 35 pixels per stud.
- `hitReach` is only the forward distance from the creature's centre. For Mother Tallow's sweep and The Chandelier King's rear it is smaller than the boss's own footprint, so a game that used it as a radius would never land those attacks.
