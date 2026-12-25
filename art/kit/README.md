# Creature kit

Builds demon dogs and carnival bosses that follow `docs/CREATURE_QUEUE.md`: sculpted parts, a painted texture, a rig, clips, checks and previews.
You write one file per creature, `scripts/sculpt.py`. The kit does the rest.

The starter shapes exist so that you can see a whole creature in the first minute. **They all look alike.** Replace the ones that carry the
silhouette (chest, head, whatever makes the brief special) with your own sculpting, and give each creature its own materials.

This is the kit of wave 3. Old `sculpt.py` files still run. What changed, and which workarounds you can drop, is at the end.
Earlier kits are kept in `art/kit-versions/before-wave-2/` and `before-wave-3/`. Never delete them.

## Quick start

Use Git Bash, starting in the project folder. `K` is the kit folder; paths may be relative or absolute.

```bash
K=$PWD/art/kit/kit.sh
A=$PWD/art/hounds/wave-x/my-dog      # art/bosses/<wave>/<asset> for a boss

$K new $A dog --style pier --title "My Dog"     # rigs: dog twohead humanoid skirt multileg
$K look $A                                      # sculpt, look, sculpt again        -> previews/draft/look.png
$K anim $A                                      # every clip as a strip of poses    -> previews/draft/anim.png
$K precheck $A                                  # sizes, triangles, motion, before Blender
$K all $A                                       # precheck, build, export, five previews, verify, motion
```

Then open `hero.png`, `side.png`, `silhouette.png`, `motion.png` and `clips.png` in `previews/` and judge them. The checks find broken geometry, not dull creatures.
`clips.png` shows every clip on the exported model, so look there for the howl, the stagger and the end of the death.
`previews/draft/clips_front.png` and `clips_below.png` show the same clips from the front and from below. **Look at both.** In wave 2 a loose rod under a horse could only be seen from the front.
Look at large plain surfaces too: paint chips are random, and one of them looked like a cross. Another `seed` in the recipe moves them.

| Command | What it does | Blender | Typical time |
|---|---|---|---|
| `new <folder> <rig> [--style S --title T]` | folders and a starter script; never overwrites one | no | 1 s |
| `look <folder> [--parts Head,Jaw]` | painted views from every side and from below, or a close-up of the named meshes with finer paint. `--yaw 20 --pitch -10` adds a view of your own | no | 6 to 25 s |
| `anim <folder> [clip ...] [--yaw 90] [--pitch 9]` | poses from every clip on the draft, or only the ones named. A negative pitch looks up from below | no | 6 to 30 s |
| `precheck <folder>` | the rule and motion checks on the draft | no | 2 to 55 s |
| `build <folder>` | sculpt, paint, export GLB + JSON + .blend | yes | 25 to 80 s |
| `render <folder> [--only hero,side,...]` | previews from the exported GLB | yes | 11 s for one, 30 to 70 s for all |
| `verify <folder>` | reads the GLB, JSON and previews back and checks every rule | no | 2 to 5 s |
| `motion <folder>` | plays every clip on the GLB and measures it | no | 3 to 20 s |
| `clips <folder> [clip ...] [--yaw 70] [--pitch 9]` | `previews/clips.png`: every clip on the GLB with its real texture, and the front and below sheets in `previews/draft/`. With clip names or another view it writes only `previews/draft/clips.png` | no | 5 to 25 s |
| `reclip <folder>` | new clips on the finished GLB, no rebuild (joints must not have moved). Run `render` afterwards | no | 3 to 12 s |
| `all <folder> [--force] [--only ...]` | everything, in one Blender run | yes | 1 min for a plain creature, 4 min for a heavy one |
| `lineup <out.png> <folders ...>` | silhouettes side by side, to compare a wave | no | 1 s per asset |
| `swatches <out.png> [recipe or style ...]` | materials painted on balls | no | 7 to 18 s |

The longer times were measured while the PC was busy. Waiting for a Blender slot comes on top.
Exit codes: 0 good, 1 problems were printed, 75 no Blender slot (run it again), 74 disk nearly full (stop and report), 124 Blender ran out of time (`--limit 600`).

`render` and `all` make hero, side, motion, silhouette and clips, and also redo `front`, `back` and `left` if those files exist already. Ask for one of them once with `--only front`, and it stays up to date from then on.

## Reading the checks

- `PROBLEM`: a rule is broken. Fix it.
- `note` and `cuts`: for you to judge. A `cuts` line such as `Jaw into Chest 0.21 at 1.2 s` means a point of the jaw is 0.21 studs inside the chest at that moment. Deep cuts are problems, except in the two cases below.
- `NOT JUDGED`: what the motion check left out, listed right before the verdict: joints marked `open=True`, pairs allowed with `cr.touch`, shallow cuts, deep clipping of swinging parts, deep clipping in the death, a howl higher than 7 studs. **A PASS says nothing about these. Look at them in `clips.png`.**
- Clipping reads a little deeper in `precheck` than on the GLB, because the quick mesh is rougher.
- `NOTHING WAS BUILT`: the precheck failed, so the GLB and the previews are still the old ones.
- `PREVIEWS OUT OF DATE`: every kit picture remembers which model and which clips it shows. Run `render`.
- `texture: 38 pixels per stud, 79% of it in use, 0 fought over by two surfaces`: the build log and `verify` measure this the same way. Under 24 looks soft up close. Pixels that belong to two surfaces show as specks; more than 40 is a problem.
- `1 loose piece ... 0.36 studs from anything else on Chest`: that piece touches nothing on its part, so it hangs in the air. Sink it in, unless it is meant to float.
- `Glow_Eyes cannot be seen from the front` or `do not face +Y`: the check looks at the head from ten sides and counts how much of the eyes shows. The length of the muzzle doesn't matter. An eye that looks backwards on purpose needs `Back` in its name.

What the checks enforce, besides triangles, sizes and closed meshes:

| Rule | Limit |
|---|---|
| planted feet | slide less than 0.1 studs (where they end up, not every tremble added together) |
| death, until the legs give way | the same 0.1. `legsGiveWay` must be the moment the body really starts to sink |
| death, after that | feet slide at most 1 stud; nothing ends more than 0.15 under the floor |
| end of the death | every heavy part of the body lies down (at most 78% of its standing height unless it has tipped over, and at most about 0.35 studs times the scale above the floor, 0.5 if it lies on its arms), and no head is held up although its neck could lower it. A dog on a cart and a rider are judged as well as the cart and the horse |
| height, S, M and L dogs | 6.5 standing, 6.6 walking, 7 in an attack. A higher howl is only listed: the game should play it in the open |
| width | dogs 3.5 (walking 7), bosses 9. A boss that swings wider than the 12 stud gates in its walk is listed under `NOT JUDGED` |
| texture | 512 for S and M dogs, 1024 for L and XL dogs and for bosses. The kit chooses it; `Creature(..., tex=512)` overrides it |
| every blow | has `hitTime`, `hitPoint` and `hitRadius`; `hitPoint` is not (0, 0, 0), and the parts that strike are inside the area at `hitTime` |

- In the draft pictures (`look`, `anim`) everything that is below the floor is drawn red.

## Versions

Building or reclipping a creature that already has a GLB first copies the .blend, .glb, .json, `hero.png` and `scripts/` to `versions/v1`, then `v2`, and so on. Nothing deletes them.
The scripts are the ones the old model was really built from, with every helper module, including modules shared by the wave. They come from `blend/source/`, which each build refreshes; leave that folder alone.
`scripts/KIT.txt` and `kit` in the JSON name the kit version and a fingerprint of its files. To build an old version again, copy its `scripts/` into a new asset folder and run `all` there.

## A complete small example

This file passes every check as it stands (class L, about 4,370 triangles, about 1.5 minutes for `all`). Two larger ones are finished in `example/`:
`example/padlock` (dog with breakable collar, weak spot and swinging chain) and `example/turnstile` (12-stud boss with a weapon, armour, a cap and a weak spot).

```python
"""Moor Hound: a barrel-chested pier dog with a harpoon stuck in its back."""
from kit import *


def ram(rig):                                               # an extra clip written by hand
    move = lambda t: tracks(t, pos=[(0, 0), (1.1, (0, -.35, .55)), (1.4, (0, -.25, -.95), "in"), (2.0, (0, -.25, -.8)), (2.9, 0)],
                            Neck=[(0, -5), (1.1, 16), (1.4, -24, "in"), (2.9, -5)], Jaw=[(0, -6), (1.1, -28), (1.4, -4), (2.9, -6)])
    return bake(rig, "ram", 2.9, motion.grid(2.9, (1.1, 1.5), 1.4), move, feet=lambda leg, t: ((0, 0, 0), 0), windUpEnds=1.1, hitTime=1.4)


def make():
    rig = quadruped(shoulder=5.2, length=.95, width=.69, leg=.62, hip=.72, neck_up=-12, head=1.1, stance="bear", tail=False)
    st = style("pier", skin=("hide", dict(base="#5b6a66", dark="#18211f", ash="#a9b5a4")))
    cr = Creature("Moor Hound", rig, st, asym="the harpoon leans out over its RIGHT shoulder",
                  clips=dict(bite=dict(gape=55), howl=dict(up=26), ram=ram), hero=dict(clip="bite", t=1.4, yaw=-32))
    S, u, head = rig.size["shoulder"], rig.size["head"], rig.at("Head")

    chest = shapes.dog_chest(rig, deep=1.15, wide=.95, muscle=1.2)
    cr.add("Chest", lambda P: chest(P) + lumps(P, seed=2, amp=.05, freq=1.4), "skin")
    shell = lambda P: smax(onion(chest(P) - .10, .09), 3.6 - P[:, 2] + .25 * np.sin(P[:, 1] * 5), .05)      # barnacle crust over the back
    cr.add("Armor_Crust", shell, "barnacle", on="Chest", crease=40)
    a, b = v(.35, .5, S - .3), v(1.05, -.5, S + .85)
    cr.add("Chest", mesh.rod(a, b, .09, n=6), "wood"); cr.add("Chest", mesh.ring(b, .24, .06, axis=(1, 0, .4)), "plate")

    cr.add("Head", shapes.add(shapes.dog_head(rig, muzzle=.7, width=1.2, brow=1.4), shapes.ears(rig, kind="crop", size=.8)), "skin", detail=2.2)
    cr.add("Head", shapes.dog_teeth(rig, muzzle=.7, width=1.2, n=4, size=1.2), "bone")
    cr.add("Jaw", shapes.dog_jaw(rig, muzzle=.76, width=1.2, chin=1.4), "skin")
    cr.add("Jaw", shapes.dog_teeth(rig, lower=True, muzzle=.7, width=1.1, n=4), "bone")
    cr.add("Glow_Eyes", shapes.eyes(rig, width=1.2), "eye", on="Head")
    cr.pair("*FrontPaw", shapes.paw(rig, "RightFrontPaw", size=1.05, toes=3), "skin")
    cr.pair("*FrontPaw", shapes.claws(rig, "RightFrontPaw", size=1.05, toes=3), "claw")
    return cr.fill()                                        # everything not sculpted above gets plain flesh
```

## Axes and units

- Sculpting: Blender axes in studs. **+Y is forward, +Z up, x > 0 is the creature's RIGHT**, floor at z = 0. Everything is sculpted in place, in the rest pose. `rig.at("Head")` gives a joint's position.
- Clips: Roblox axes in studs and degrees, relative to the rest pose. **-Z is forward, +Y up, +X right.** Rotation x > 0 lifts a head or leans a body back, x < 0 bends it forward; y > 0 turns to its left; z tilts.
- Camera `yaw`: 0 is the front, 90 its right side, 180 the back, -35 the usual three-quarter view.

## Rigs

All sizes are multipliers around 1 unless noted. Clips adapt to whatever you choose. Read the docstrings in `lib/rig.py` for each setting.

| Rig | Main settings |
|---|---|
| `quadruped(shoulder=4.3, ...)` | `shoulder` in studs; `length width bulk`; `leg` .45 dachshund to .84 borzoi; `hip` .7 hyena slope to 1.1 rump high; `neck`, `neck_up` degrees; `head`; `paw`; `tail jaw` True/False; `stance` dog, bear, column, sprawl or wheels |
| `RIGS["twohead"](shoulder=4.3, ...)` | the same with two necks (`LeftHead`, `RightHead` ...); `spread` |
| `humanoid(height=11, ...)` | `height` in studs to the top of the head; `legs` .28 squat to .45 stilts; `shoulders arms hunch head stance bulk foot jaw`; `pairs=2` for four arms |
| `skirt(height=11, ...)` | glides; `skirt` waist height / height; `radius` hem radius / height; `arms` pairs; `hem` swinging lower tier |
| `multileg(height=11, legs=6, ...)` | `legs` 3 to 8; `body reach knee hips` as shares of the height; `gap` degrees open in front; `thin`; `upper=False` for no torso |

Change any rig before you sculpt: `rig.add(name, parent, at, limits=dict(x=(-60, 60)), r=.2)`, `rig.drop(name)`, `rig.move(name, by=(0, .3, 0))`, `rig.limit(name, x=(-40, 40))`.
`level=True` keeps a joint upright. `open=True` skips the closed-joint check for things on chains or axles.

Every rig calls the joint that carries the body `Root`; the part on it is `Chest`, `LowerTorso` and so on. A wrong joint name stops with a list of the right ones.

`dangle=dict(stiff=1.3, damp=.2, hang=.7, max=55)` makes a joint swing by itself in every clip (tails, chains, ears, lanterns, aprons):
- `hang` 0 to 1 is how much it stays as you sculpted it, seen from the floor, while the body tips. A flared panel keeps its flare. Add `plumb=True` if it should hang straight down instead.
- Swinging parts are turned out of the trunk, the legs and the floor. `clear=False` switches that off for one joint.
- They never hold up an arm, a neck or a dead body (at most 5% of the creature's height, for a strap it lies on). Ears are folded away before a neck is lifted.

**Ropes, chains and trains that drag on the floor.** `rig.rope("Line", "Root", points, r=.12)` makes one joint per point, the last point being the free end; `cr.rope("Line", r=.11)` models it as a plain rope of about 35 triangles per piece.
For a chain, a net or a train of plates, model `Line1`, `Line2` ... yourself, each from its point to the next and a little beyond. Every clip then simulates it: it hangs, is pulled along, slides over the floor and keeps out of the body.
Leave some slack in the points and let the last pieces lie on the floor.

**Wheels** (`stance="wheels"`, or `rig.wheel("LeftWheel", "Root", at, radius)` on any rig, also one without legs) roll with the body in every clip. Set the wheel's own channel in a clip and the kit leaves it alone, so a wheel can break off or spin.
Wheels are put on the floor before the feet are planted. In a walk of your own, make the length a whole number of turns, or the spokes jump when it repeats.

`rig.layers = [fn]` changes the pose of every clip: `fn(name, t, length, pose)` edits `pose`, a dict of joint name to (x, y, z) degrees. Use it for a carrying pose, or to turn a wrist so that a long weapon misses something on the boss's back during the slam's wind-up. The kit does not avoid that by itself.
On skirt bosses the kit keeps the `Hem` level. Do not turn it against the body's lean, or the skirt lifts off the floor.
Your own legs: `add_leg(..., hinge=(1, 0, 0))` sets the axis the knee bends round. Without it the kit works it out from hip, knee and ankle.
Seat a rider with `upper_body(rig, "Root", (0, .8, 6.5), 9.5, 1.6, 4, prefix="Rider", H=9)`: joint, waist position, shoulder height, half shoulder width, arm length.
A quadruped is a dog by default; pass `Creature(..., kind="boss")` for a four-legged boss.

A humanoid's head is the part `Head` but its joint is called `Neck`, so use `rig.at("Neck")`.

## Sculpting

```python
cr = Creature("Title", rig, st, asym="what is only on one side, and which side", clips={...}, hero=dict(clip="bite", t=1.4, yaw=-35, pitch=6, attack="bite"))
cr.add(part, shape, paint, on=None, detail=1, crease=55, flat=False)
cr.layer(part, shape, paint)                        # another material welded into the last sculpted surface of the part, with a crisp border
cr.pair("*FrontPaw", shape, paint)                  # both sides: write the RIGHT one, * stands for the side
cr.pair("Armor_*Pad", shape, paint, on="*UpperArm")
cr.touch("Jaw", "Chest")                            # these are meant to push into each other
cr.fill(skip=("Tail",), ears="bat")                 # starter flesh for whatever is still empty; also muzzle, tail, hands, teeth, eyes, thick
```

- **part** is a rig part, or a new separate mesh with `on=<rig part>`. The start of the name sets its role: `Glow_`, `Armor_` (breaks off), `Weapon_`, `Weak_`. Bosses need at least one `Weak_`.
- **shape** is one of three things: a function `f(P)` giving the distance from points `P` (n x 3) to the surface, negative inside; a mesh from `mesh.*`; or a list `[(shape, paint), ...]` welded together.
- Each further `add` to the same part is a separate piece that overlaps the others in the same mesh. That is right for teeth, bolts and spikes. For soft flesh, join the functions with `smin`.
- **detail** is the share of the triangle budget: 2 to 2.5 for faces, .5 for plain lumps. `tris=300` sets an exact number. `flat=True` gives facets (ice, paper folds). `focus=f(P)->0..1` keeps triangles in one area. `uv=2` sharpens the texture on one mesh.
- Functions get round overlap balls at the joints by themselves (`ball=False` turns that off). Feet sculpted slightly below z = 0 are cut flat; meshes are not.
- **Joint balls.** A part made only of meshes must reach round each of its joints by `1.2 x min(0.30 x r, 0.12 x scale)` studs, where `r` is the joint's radius and scale is shoulder / 4.3 for dogs and height / 11 for bosses. That is 0.04 to 0.2 studs.
  Everything on that part counts together, also pieces joined with `+` and other meshes with `on=`, except armour. Where it falls short, the kit adds a ball of 48 triangles (a short peg if the joint lies outside the part) and a `note` names the joint and the numbers.
  Cover the joint or pass `ball=False`. If the joint is far outside its part, that is a `PROBLEM`: move the joint.
- `shadow=False`: the piece does not darken what lies under it in the same mesh. Use it for moustaches, straps and stitches on a face.
- After `cr.pair`, adding to `Right...` changes only the right side, and the same for `Left...`. Use `cr.pair` again, or `cr.layer("*FrontPaw", ...)`, to change both. Parts that differ get their own share of the texture.
- The border between `cr.layer` materials is softened by .012 studs. It follows the triangles, so for a crisp, wavy border on a small part paint it (`blend`, or your own paint function) instead of using another layer.

**Distance functions** (from `lib/sdf.py`): `sphere ellipsoid capsule box cyl torus prism gem curve chain helix`.
Combine: `smin(a, b, k)` soft join, `sub(a, b, k)` cut, `smax(a, b, k)` overlap only, `onion(d, t)` shell, `cells noise fbm ridge lumps` texture.
Place: `v(x, y, z)`, `rot(rx, ry, rz)`, `frame(direction)`, `sym(P)` for both sides at once, `polar(P, n)` for repeats round an axis.
On the surface: `snap(f, p)`, `normal(f, p)`, `scatter(f, lo, hi, n)` for barnacles, rivets or thorns, `drip_lines` with `seg_sdf(segs, k=.03)` for wax runs and icicles, `grow_lines` for veins and roots.
`curve(P, points, radii)` is one smooth bent tube with an evenly changing thickness: horns, tentacles, long drips. `seg_sdf` rounds only the places where separate runs meet.
Drips and spikes thinner than about .05 studs times the creature's scale turn into shards when the mesh is reduced. Use `mesh.drip(point, drop, r)` for those.

**Meshes**, for anything hard: `mesh.rod box plate sheet lathe loft sweep spike ball ring star gear spring bellows wheel chain_links tooth teeth candle flame drip rivet barnacle shard plank`.
`mesh.sheet(rows, thick)` is one bent sheet (sail, cloak, fin, bent plank): `rows` is a grid of points. Don't build those with `loft` and caps, which smears the texture.
Add them with `+`. Move with `.at(centre, rotation, scale)`, repeat with `.spin(n)`, mirror with `.flip()`.

**Starter anatomy** (`shapes.*`; each takes `rig` first and has size settings):
`dog_chest dog_hips dog_neck dog_head dog_jaw dog_teeth eyes ears dog_leg paw claws dog_tail`, `pelvis torso man_head man_jaw man_eyes arm hand leg boot`, `dress hem pod spider_leg`, and `add cut rough limb`.
`ears`: prick, crop, bat, hang, fold, round. `hand`: fist, open, claw, mitt. `dog_tail`: whip, stub, brush, curl.
Two-headed dogs pass `"Left"` or `"Right"` after the rig: `shapes.dog_head(rig, "Left", ...)`.

## Paint

A paint is a role name (`"skin"`), a colour (`"#7a2b20"`), a recipe with settings (`("tin", dict(base="#335577", chip=.8))`), or your own function `paint(P, N, c)` returning colours.

- Styles: `waxworks toybox pier ink frost thornwood`. Roles in each: `skin skin2 plate trim cloth wood bone claw dark rope glow eye`.
- A role wins over a recipe of the same name. `("bone", dict(root=...))` still reaches the recipe when the settings only fit that one.
- Recipes: `wax tin metal verdigris barnacle wetwood wood paper ink ice snow fur bark straw burlap cloth skin hide leather bone rope gourd mushroom kelp plain glow flamepaint`. Settings are in `lib/paint.py`.
- Glows: a `Glow_` mesh is drawn exactly in the colour of its texture, in the pictures and in the GLB. Choose the colour you want to see. `hero=dict(glow=1.3)` brightens it in the pictures only; you should not need it.
- One creature's own look: `st = style("pier", skin=("hide", dict(base="#5b6a66")), pal=dict(mid="#ffb035"), look=Look(steps=3, line="#101010"))`. `mid`, `hot` and `cool` set the glow colour. The pier's is a plain blue (#3f9bff); keep it there. `Look(steps, line)` gives flat cartoon tones and ink lines.
- Mix: `blend(a, b, mask)`, `stripes(a, b, width, axis)`, `rim(paint, f)` for a scorched edge round a glowing hole, `over(paint, fn)` to draw on top.
- To share a look across a wave, put a module such as `wave_look.py` in the wave folder with a function returning `style(...)`, and `from wave_look import ...` in each script. Patterns grow with the creature; `k=` changes that.

## Clips

Dogs get walk, bite, howl and death. Bosses get walk, slam, sweep, stagger and death. Also ready: `stomp`. Change them in `Creature(..., clips={...})`:

```python
clips={"bite": dict(gape=55, pace=1.3),      # change settings of a default
       "sweep": None,                        # leave it out (bosses still need two attacks)
       "stomp": {},                          # add a ready-made one
       "ram": ram}                           # your own: a function of the rig, as in the example
```

| Clip | Settings |
|---|---|
| `walk` | `pace` (above 1 is slower) `stride lift bob sway neck head jaw` |
| `bite` | `pace reach neck rear gape shake` |
| `howl` | `pace neck up up_head crouch gape` |
| `slam` | `arm` Right, Left or Both; `pace wind hold bend turn high hammer` |
| `sweep` | `arm pace wind lift turn` |
| `stomp` | `pace rise` |
| `stagger` | `pace back` |
| `death` | `pace`; `lean` degrees the body rolls to one side as it settles; `slide` studs the feet are pushed out while falling (four or more legs) |
| any attack | `hitRadius` in studs, if you do not want the measured one |

In your own clip, `move(t)` returns channels: `pos` and `rot` for the whole body, `Spine Waist Neck Head Jaw Tail`, `ArmR ElbowR WristR ArmL ElbowL WristL` (written for the right arm, mirrored for the left), or any joint name.
A number means rotation about x. A key may end in `"in"` (speeds up into the blow) or `"out"`. `feet(leg, t)` returns `((x, y, z), pitch)` as an offset from rest; `(0, 0, 0), 0` keeps the foot planted.
It may also return a yaw and a swivel of the knee after the pitch. `motion.grid(length, (from, to), hit)` puts extra keys around the blow.
`hero=dict(attack="ram")` puts your clip in `motion.png`.
A boss whose arms would swing wider than the gates walks with them closer to the body; `clips=dict(walk=dict(tuck=6))` sets it by hand (0 to 12 degrees).

`bake(..., guard=...)` says what happens when an arm or a head would go through the floor. `True`, the default, turns it out of the floor, whichever way is shortest, and lifts the body only if that is not enough.
`guard="trunk"` leaves arms and heads exactly where your clip puts them; use it when you place them by hand, for instance in a death on the back.
Joint limits: a clip is cut off 9 degrees past a limit, and the message now also says what the pose asked for.

### Attacks and the area they hurt

Pass `windUpEnds=` and `hitTime=`: an attack only counts if it has a `hitTime`, and the wind-up should be long enough to dodge. The JSON then needs, for every blow:

| Field | Meaning |
|---|---|
| `hitTime`, `hitWindow` | seconds; the window is `[from, to]` |
| `hitPoint` | the middle of the area, in the creature's own space (Roblox axes) |
| `hitRadius` | how far round `hitPoint` a player is hurt, half a player's width included |
| `hitReach` | only how far forward the blow gets from the creature's centre. **Not a radius** |

The ready-made clips fill these in. For your own clip end with `return motion.mark_hit(rig, A, hit, ["RightHand"])`, where `A` is the clip (`bake` returns the clip and how far a leg fell short: `A, miss = bake(...)`). Name every part that strikes.
A weapon can be named as a mesh, `["Weapon_LeftMaul"]`, or through the hand that holds it. A name that does not exist stops with a list of those that do. The names are written to the clip as `hitParts`, for the check.
If you leave it out, the kit works it out from the head, hand, foot or weapon that moves fastest and prints a `note`. Check that note.
A blow on the spot is measured where it lands. A swing, meaning a hit window longer than .4 s, is measured over the ground it passes (`path=True` or `False` decides it by hand): a full spin gets a circle round the body, any other swing the circle that fits its path best without hurting players behind.
A second blow in the same clip: `motion.second_hit(rig, A, t, ["LeftHand"])` writes `secondHit` with the same fields; further ones go to the list `moreHits`.

### Deaths

The default deaths suit most bodies: four legs fold or splay until the belly lies on the floor, two legs kneel and topple forward (very short ones just topple), skirts tip over the front hem, many legs are flung out while the body drops between them. Heads are laid down as far as their necks allow.
Feet do not move until `legsGiveWay` (seconds, in the JSON), then slide less than 1 stud. The body comes to rest on its own shape.

To write your own, let `bake` do the same work:

```python
down = lambda t: ease(t, 1.2, 1.9)                          # 0 standing, 1 the trunk lies on the floor; the feet stay planted and the legs fold
A, miss = bake(rig, "death", 4.0, motion.grid(4.0, (1.2, 2.2)), move, feet=lambda leg, t: ((0, 0, 0), 0), down=down, holds=True, legsGiveWay=1.2)
```

That is enough for four legs. A body on two legs also has to kneel or tip over: turn it with `rot`, and turn the feet with the pitch (`_death_biped` in `lib/motion.py` shows how).
`prone=True` also lays the arms on the floor. The channel `Level` (0 to 1) says how upright `level=True` joints still are; bring it to 0 when a lantern or hem should fall over.
Without `legsGiveWay` the check goes by the moment the body starts to drop. The old `settle` and `fold` still work.

## Common mistakes

- **Accepting the fill.** If `silhouette.png` could be the last creature, change the rig numbers first (leg, hip, neck, head, bulk), then the chest and head.
- **Too wide or too tall.** S, M and L dogs must fit 3.5 x 6.5 studs. Bear and sprawl stances need `width` around .7 to .85 at class L. The precheck says by how much.
- **Shoulder out of class.** The height is measured on the chest surface, so a hump or a deep chest raises it. Lower `shoulder`.
- **Floating pieces.** `add` does not attach anything. Sink meshes into the flesh a little; `snap(f, p)` finds the surface. The check notes pieces that touch nothing.
- **Springs that end inside a part.** Stop the coil at the joint. A cut-off end shows as soon as the spring bends.
- **Two pieces exactly on top of each other** share edges and are not watertight. The precheck finds them now.
- **Using x, y, z of the wrong system.** +Y is forward when sculpting, -Z is forward in clips.
- **Meshes under the floor.** Only sculpted functions are cut at z = 0.
- **Judging paint on the drafts.** `look` and `anim` sample the paint per corner of the quick mesh, so thin seams, rope twist and prints look blurred. `--parts` is finer; the Blender render decides.
- **Late binding in loops.** Write `lambda P, a=a: sphere(P, a, r)`, or every copy uses the last `a`.
- **Thin sculpted parts** break up or vanish. Use a mesh for wires, spokes, spikes and drips (`mesh.drip`), or thicken the part.
- **`curve` and `key`.** In a script `curve` is the sculpting tube, and `key` is the keyframe function (`motion.curve`). If a helper module of yours has a `curve`, `tube` or `tracks` of its own, import it by name after `from kit import *`; two star imports silently pick the last one.
- **Helper modules with common names.** Every asset has its own process, but a wave's shared module and a module beside the script must not have the same name.
- **A paint setting in the wrong scale.** `planks`, `hem_h` and `twine` are in studs.
- **"X goes 0.9 into Y"**: change the pose or the shape. Use `cr.touch` only when the contact is meant.
- **"the blow stops 1.2 studs above the floor"**: give the boss longer arms, a lower waist or a weapon. Unarmed skirt and multileg bosses nearly always print this; an attack that hits at player height is fine.
- **A weapon that slams with the wrong end.** Model it pointing forward (+Y) out of the hand while the arm hangs. The slam turns the wrist.
- **Moving joints and then `reclip`.** It refuses; run `all`.
- **Editing the kit.** Don't: other agents are using it. Copy a function into your script, and report the fault.

## Known limits

- Default strides can push a leg 0.2 to 0.3 studs into the belly. These are the `cuts` lines, and they are rarely visible.
- Death clips fold legs into the body by up to about 1.2 studs. They are listed under `NOT JUDGED`, not failed.
- The slam's wind-up swings a long weapon through anything carried on the back. Correct it with `rig.layers`, a smaller `high`, or your own clip.
- Two swinging parts do not avoid each other, only the trunk, the legs and the floor. In a death the body can lie down on its own apron or mane; that may cut up to about 0.9 studs into a leg and is listed, not failed.
- Laying out the texture takes 9 to 25 s in Blender, because the patches are nested pixel by pixel. It is slower than in wave 2 and uses 66 to 79% of the texture instead of 48 to 64%.
- The glow colours of the drafts are a little lighter than in Blender.
- A rider's default slam runs into the mount's head, and the precheck says so. Turn the slam aside or write your own.
- One base-colour texture only: no roughness or normal maps. Ice and tin get their shine from painted highlights.
- The preview colours are close to the Blender render but have no shadows.

## Checking finished work

`$K verify <folder>` and `$K motion <folder>` read only the exported files, so a reviewer can run them on any asset. `$K lineup art/sheets/<wave>-shapes.png <folders ...>` shows whether a wave's silhouettes differ.
Drafts are in `previews/draft/` and can be ignored. Logs are in `logs/`.

## What changed since wave 2

Old scripts that still carry a workaround keep working.

| Wave 2 fault | Now | Drop from your script |
|---|---|---|
| `mark_hit` accepted a wrong part name and wrote hitPoint (0, 0, 0) | stops with the list of names; the check tests that the parts that strike reach the area | |
| the end of a death was judged by the root part only | every heavy part and every head is judged | |
| a clip's height was printed but not compared with the size class | compared, and the width too | |
| "Glow_Eyes do not face +Y" failed on long muzzles, and only after a build | looks at what can be seen, in the precheck too | eyes pushed forward |
| soft textures (16 to 31 pixels per stud on dogs) | 1024 for L and XL dogs, patches nested closer | |
| the build log and `verify` gave different sharpness | one measure | |
| stray joint balls; meshes joined with `+` or on `on=` did not count | see "Joint balls" | `ball=False`, covers of your own |
| default deaths left dogs propped up; hanging ears lifted the neck; short-legged bosses broke | bodies lie down | own deaths, ears folded in the clip |
| wheels rolled only in `walk`; paws sank when wheels tilted | see "Wheels" | clips named walk, own root height |
| swings hurt players behind; full spins missed them | see "Attacks" | hit areas set by hand |
| arms were turned out of the floor one way only; strings on a weapon kept an arm up | the shortest way; swinging parts don't count | `guard="trunk"` for that reason |
| no rope that drags on the floor | `rig.rope`, `cr.rope` | own simulation |
| foot drift added up every tremble | measures where the foot ends up | |
| `cr.add` after `cr.pair` changed both sides | changes one side | the order of the adds |
| straps darkened the face under them | `shadow=False` | own mesh for the strap |
| a rider's scale came from the shoulder height | full height for bosses | `cr.scale`, `k` |
| upper teeth of `dog_teeth` hung up to 0.2 studs under the gum | their roots end inside the head | |
| no left view, no view from below; `math` had to be imported | both there | |

What an old script may do differently: it stops if it names a part for `mark_hit` that never existed; a boss's default walk wider than 11.6 studs is pulled in; an L or XL dog gets a 1024 texture unless it passes `tex=512`.

Wave 2's creatures have not been rebuilt. All eight pass the new `verify`, `motion` and `precheck`. `all` would sharpen their textures.
Wave 1's have not been rebuilt either. They have no `hitRadius`, and the new check also says that the deaths of its four bosses end standing or with the head held up. Their scripts give good deaths with this kit, except The Chandelier King's: it has its own death, which leaves the bowl 1.8 studs up on folded legs, so the precheck now fails.

## What changed since wave 1

Texture specks (`_crowded`, `_split`, `unwrap.py`), steps in the shadows (`_shade`), sliding deaths (`hold_feet`), swinging parts in the legs (`clear_apron`, `drape`), pale glows (`glow=.6`) and beads along drips (`k=0`, own `tube()`) are fixed in the kit, so drop those workarounds. `versions/` keeps every script, and every picture is checked against the model.
