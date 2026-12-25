# Kit issues reported in wave 2 (Clockwork Toybox)

Reported by the builders in their own words. Paths are inside `art/hounds/02-clockwork-toybox/` and `art/bosses/02-clockwork-toybox/` unless they say otherwise.

## Do these first

1. **Checks that pass when they should not.** `mark_hit` and `second_hit` accept a part name that is not in `rig.hull` and write hitPoint (0, 0, 0). The end-of-death test looks only at the root part, so a dog on a cart or a head left hanging in the air is never tested. A clip's greatest height is printed but not compared with the size class.
2. **Checks that fail when they should not.** "Glow_Eyes do not face +Y" compares average positions, so any head with a long or detailed muzzle fails, and only after a full build. Three of four builders lost time to it. Test the direction the eye surface faces, and test it in precheck too.
3. **Soft textures.** The review found all eight creatures soft up close, worst on the big dogs (Pull-Along 16 pixels per stud, Springjaw 21). Two changes: the rules now allow a 1024 texture for L and XL dogs, so the kit must support it and choose it by default for those sizes; and the layout fills only 49 to 55% of the texture, so pack it better if that is possible without bringing back overlapping patches. The build log and `verify` also report different sharpness for the same model.
4. **Stray joint balls.** Several reports below describe the same fault: the test for whether a mesh covers a joint is wrong for joined meshes, for other meshes on the same part, and for joints placed away from the surface.
5. **Deaths.** The default dog death left both of one builder's dogs propped up, hanging ears lift the whole neck, and the humanoid death does not suit very short legs.
6. **Wheels.** `bake()` overwrites wheel joints in every clip that is not named walk, and plants the feet before it corrects the height. Later waves have more creatures on wheels, sledges and slabs.
7. **Hit areas for wide swings** also hurt players behind the creature, or for a full spin ignore them. Both had to be set by hand.

A `.blend` stores this PC's folder paths. The publisher takes them out (`tools/clean_blend.py`), so the kit needs no change for that.

## Everything reported

- The toybox style's "bone" role hides the kit's bone recipe, so passing recipe settings such as ("bone", dict(root=...)) raises a TypeError. Workaround: call RECIPES["bone"](...) directly.
- The default dog death left both of these bodies propped up (0.54 and 0.76 studs above the floor) and the motion check still passed. I wrote a custom death for each. A maximum resting height in the check would catch this.
- verify's "Glow_Eyes do not face +Y" test appears to compare average vertex positions, so a long, detailed muzzle fails it even when the eyes face forward. precheck does not catch it, so it only shows up after a full build. Workaround: move the eyes forward.
- Mesh-only parts get an automatic joint ball of 64 triangles unless the mesh covers the joint by about half its radius. This put both dogs over the triangle budget at first, and the README does not give that number.
- Baking clamps joint angles a little past the limit, so the "reaches" messages can understate how far a pose really goes.
- Texture use stays low on dogs with many small parts: about 49% of the 512 atlas on Springjaw after reweighting. The build log and verify also report different sharpness for the same model (25 and 21 pixels per stud).
- The quick look preview has no left-side view, which matters when the asymmetric feature is on the left flank.
- math is not exported by "from kit import *", so each script has to import it.
- bake() overwrites the wheel joints in every clip not named walk, so a creature on wheels cannot roll or break its wheels in other clips. Workaround: pass the name walk to bake.
- bake() plants the feet before it corrects the root height for wheels, so paws can sink when the wheels tilt or fold. Workaround: the clip works out the root height itself.
- The end-of-death test judges only the root part (plus a direct Hips or Waist child). If the root is a cart, the dog on top is never tested. It also passed Boltpup while its head hung 1 stud above the floor.
- In a death, the neck is lifted until everything under it clears the floor, including long hanging ears. That propped Boltpup's head up. Workaround: fold the ears out in the clip.
- trunk() drops every part under a wheel's parent, so it would return nothing if wheels were attached directly to the root (seen in the code; avoided with separate axle joints).
- cover() ignores other meshes that ride on the same part, so it adds joint balls of 64 triangles that are not needed. Workaround: ball=False.
- The Glow_Eyes do not face +Y check compares average vertex positions, so a head with a detailed muzzle or teeth fails even when the eyes face forward. The precheck does not test it, so it only shows up after a Blender build.
- Foot drift adds up all movement while a foot is planted, so a small fast shake in the body can fail the 0.1 limit over a long pose. Shaking a chained spine in pitch and roll together caused most of it; rolling the segments about their own axis did not.
- Clip height is printed as tallest but never compared with the size-class limit.
- One-piece curved sheets made with loft caps get a smeared texture. Building them as strips fixes it.
- There is no ready-made rope that drags on the floor, so Pull-Along has its own rope simulation in scripts/moves.py.
- motion.mark_hit and second_hit silently write hitPoint (0, 0, 0) and hitRadius 1.25 when given a part name that is not in rig.hull, for example Weapon_RightMaul. A weapon only counts as part of the hand that holds it (RightHand). The motion check still says PASS, because it only tests that the fields exist. Other assets with weapons should be checked for a hitPoint of 0, 0, 0.
- mark_hit for a wide swing (path=True) can return a circle at the kit's radius cap (9.18 here) that also hurts players well behind the creature. For a full 360-degree spin it does the opposite and ignores the ground behind. Both needed hit areas set by hand.
- lift_off_floor only turns arms one way. With the torso bent more than 90 degrees forward it left the hands 0.85 to 1.06 studs under the floor, and with the body on its back it pushed an arm down and propped the body up 3 studs. Workaround: guard="trunk" in bake() and placing the arms by hand.
- The default humanoid death does not suit very short legs: it went about 9 degrees past the joint limits and slid a foot 2.21 studs in precheck.
- A joint placed far from its parent's surface, such as a plume on a hat, adds a stray joint ball inside the parent mesh.
- Occlusion counts every piece in the same mesh, so a moustache or strap darkens a whole face. Workaround: put such pieces in their own mesh with on=.
- Draft pictures sample paint per vertex, so printed patterns look smeared and small faces look brown. Judge paint on the Blender render.
- Joint cover test: when several meshes are joined with + in one cr.add, the 'does not cover those joints' note appeared and 64-triangle balls were added, even with a ball mesh sitting on the joint. Putting the ball in its own cr.add removed the notes at the neck, elbows, knees and ankles. Probable cause: the distance is measured to the inner end caps of the joined pieces.
- Three such notes remain on Old Crossbar (waist and both wrists, 192 triangles in all). They are harmless and within the budget.
- The arm floor guard in bake() counts everything hanging from the hand, so strings hanging from a held weapon would keep the arm up in a slam. Workaround in old-crossbar/scripts/clips.py: the strings are left out of bake() and swung by my own function afterwards, with floor and body contact.
- bake(..., down=, guard=False): an arm that reaches under the floor lifts the whole body. In a death that left the trunk about 2.4 studs in the air. guard="trunk" fixes it, but the README does not mention the guard setting.
- The '<Glow_Eye> do not face +Y' rule compares average vertex positions of the eye and the head. An eye set deep in its socket on a long-nosed head failed although it faces forward. I moved the eye forward.
- After cr.pair, cr.add on the Right part also adds the piece to the mirrored Left part. Adding separate left and right pieces in that order put two overlapping cords on the left leg (54 edges without exactly two faces). Only verify caught it, not precheck. Adding the Left piece first avoids it.
- For a rider on a four-legged boss, Creature takes its scale and pattern size from shoulder height and not full height. I set cr.scale and k by hand for The Brass Rider.
- look paints per vertex, so thin painted seams and rope twist look broken or blurred until the real bake.
- The texture atlas was only about 49 to 55% used on these two bosses, which limits them to 29 and 36 pixels per stud.

## From the review

- Glow colours came out right on all eight, so the render fix from the last upkeep works.
- Paint chips are random, and one of them looked like a cross on a red ball. Reviewers and builders should look at large plain surfaces for accidental symbols. A different paint seed fixes it.
- Spring coils that end inside a part must stop at the joint. Ends that are cut flat show when the spring bends.
- Look at every clip from the front and from below as well as from the side. A loose rod under the horse of The Brass Rider was only obvious from the front.
