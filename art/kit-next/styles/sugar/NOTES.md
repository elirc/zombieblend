# Sugar Rot (wave 7): notes for the builders

Style key `sugar`, code in `art/kit-next/lib/styles/sugar.py`. Every rig, recipe and helper has its settings in its own description there. Write `S = styles.sugar` at the top of your script.

Pictures: `recipes.png` (Blender, every surface on a ball and a plate), `dark.png` (the same in the dark, and as small as at 30 studs), `swatches.png` (from `kit.sh swatches`), `shapes.png`, `rigs.png` (rigs on rough stand-ins: rest, walk, attack, end of the death), `beside.png` and `compare.png` (next to the earlier styles). The last four show the older `candy`, with more white shine, and the older `brittle`. `example/humbug` is a finished dog: stripes that run on from part to part, a snapped shoulder with boiling sugar in it, a wrapper ear and a bitten lollipop ear.

**The look:** twisted stripes of dirty pink and mint, burnt brown only at broken edges, molten amber glow. Everything is stretched, wound, swollen or snapped off sharp. Nothing drips, or it turns into Waxworks.

## Surfaces

| role or recipe | what it is | use it for |
|---|---|---|
| `skin` (taffy) | pulled taffy, wide twisted stripes | bodies and limbs. Give it the `wind` of the shape, see below |
| `skin2`, `plate` (candy) | pink or mint hard candy, cracked to burnt sugar, with one small shine per bulge | faces, shells, armour, ears. Keep it glossy and mostly one colour: pink with much white and brown in it looks like bacon |
| `rope` (cane) | red and white candy cane | canes, weapons, tails |
| `bone` (glass) | clear amber sugar glass, burnt at the root | teeth, splinters, spines |
| `claw` (burnt) | blistered black-brown sugar | claws, stumps, thin legs. Nearly black in the dark, so never a whole body |
| `cloth` (wrapper) | striped sweet wrapper with foil creases | sleeves, ruffs, bows |
| `trim` (pan) | dented pan metal with syrup on it | the cake stand, knives, tools |
| `wood` (wetwood) | pale stick wood, stained pink | the apple's stick |
| `glow`, `eye` (molten) | molten amber, lit | weak spots, eyes, cracks |
| `layers` | rings of a jawbreaker, broken open | the Jawcracker's mouth. Only with `shells` |
| `popcorn` | lobed kernels with butter and hulls | the Kernel. Only over `popped` lumps |
| `floss` | spun sugar, crossing threads | Old Floss, wigs, beards. Only over `cloud` |
| `glaze` | dark red toffee coat, broken off pale apple | the Baron's head |
| `brittle` | red and amber sheet with chopped nuts | the Cracknel Twins. Look that no two nuts sit side by side on a face like eyes; `seed` moves them |
| `nougat` | pale slab with coloured bits | Madame Nougat's slabs |
| `treacle` | near-black syrup with pink and mint ribbons | Slow Molasses' lump |
| `swirl` | lollipop spiral round `c0` | discs, buttons, cheeks |

`width`, `turn`, `band`, positions and paths are real studs. All other patterns grow with the creature; `size` in `glaze` and `popcorn` makes them smaller again.

## Shapes

```python
arm = S.pull([(2, 0, 8), (2.3, .1, 6), (2.4, .3, 4)], [.7, .4, .55], turn=3.0)     # turn: about 6 times the radius
cr.add("RightUpperArm", arm, ("taffy", arm.wind))                                  # the stripes follow the twist

cut = S.jag((0, 0, 9), (0, 0, 1), amp=.3)                                          # snapped off, burnt towards the break
cr.add("UpperTorso", S.snapped(body, cut), S.scorch(paint, cut), crease=35)
```

`paint` in the second one is a paint function, such as `S.taffy()`.

- Taffy: `pull` (strand), `knot` (heavy lump drawn out to a strand), `coil` (points of a roll, for `pull`), `crook` (points of a cane).
- Breaks: `jag`, `snapped`, `scorch`, `bitten` (tooth marks out of a rim), `splinter`, `splinters`.
- Sweets: `shells` (ball broken open in steps), `husk` (piece of a shell), `popped` (kernels), `cloud` (spun sugar), `pane` (broken sheet), `twist_end` (end of a wrapper).

## The eight creatures

These settings passed `precheck` on rough stand-ins. Start from them.

| creature | rig | what to know |
|---|---|---|
| Taffyhound (L) | `S.pulled(shoulder=5.0)` | Middle: `pull(st, [1.0, .62, .36, .6, 1.0], turn=2.6)` with `st = rig.size["strand"]`. Chest: `knot((0, 1.5, 3.55), (1.45, 1.55, 1.5), st[1], .6, turn=4)`. Hips: `knot((0, -2.75, 3.25), (1.15, 1.2, 1.15), st[3], .6, turn=3.4)`. The ready-made chest and hips would fill the gap |
| Jawcracker (M) | `quadruped(shoulder=3.9, length=.92, width=.66, leg=.60, hip=.86, neck=.55, neck_up=-14, head=1.5, bulk=.95)` | Head: `shells`, radius 1.62, split at the hinge into Head and Jaw. `clips=dict(bite=dict(gape=30), howl=dict(up=22, up_head=18))`. `cr.touch` between Jaw and both front paws and lower legs |
| Kernel (S) | `quadruped(shoulder=2.7, length=1.0, width=.85, leg=.74, hip=1.45, neck=.8, neck_up=-8, head=.95, bulk=.85, tail=False)` | Rump: `popped` with 34 kernels, `r=.42`, on an ellipsoid of 1.05 x 1.2 x 1.15 above the hips; `popcorn` with `size=.8` |
| Old Floss (XL) | `quadruped(shoulder=6.4, length=.86, width=.80, leg=.74, hip=.98, neck=1.1, neck_up=-34, head=.62, bulk=.62, stance="bear", tail=False)` | Body: `cloud((.15, -.35, 6.9), (2.1, 2.6, 2.3), .7, seed=4)`, joined to the neck. Longer legs, or `column` legs, can't fold up in the death |
| The Toffee Baron | `S.stick(height=13)` | Walk, slam and sweep come with the rig. The cane is the part `Weapon_Cane`: `p = crook(foot, top, R=.95)`, `mesh.sweep(p, .30, 8)`, `("cane", dict(path=p, turn=1.9))`, with foot and grip in `rig.size["cane"]` and the top at 7.2. It must stand upright at rest. Head: `("glaze", dict(size=.55, bare=.25))` |
| Madame Nougat | `S.cakestand(height=12.5)` | Sculpt Body, UpperTorso (the stem from `rig.size["stem"]` and a yoke to both shoulders) and `Slab1` to `Slab3` (from `rig.size["slabs"]`). Keep the slabs that thin, so there is daylight between them. She walks slowly, 1.07 studs a second. `clips=dict(walk=dict(stride=1.5, pace=.85))` gives 1.83 |
| Slow Molasses | `S.hauler(height=10.5)` | Walk and death come with the rig; add `clips=dict(slam=dict(arm="Both"))`. Skirt is the treacle lump he drags |
| The Cracknel Twins | `S.twins(height=12)` | LowerTorso and UpperTorso: `pane` with two bodies of capsules, joined by `smin`. The backward man is on their LEFT. The second arms and legs end in `2`; his eyes are `Glow_BackEyes`. `sweep=dict(arm="Right")` strikes in front |

`cakestand` and `twins` have only been checked on drafts, not built in Blender yet. The other three rigs passed `kit.sh all`.

## Traps

- `hauler` and `stick` bring their own clips. Give only settings in `clips=`, such as `walk=dict(pace=1.1)`; a function there replaces theirs.
- The hands of `hauler` and the cane of `stick` stand on the floor in the walk, so the motion check measures how far they slide ("it also stands on ..."). The limit is 0.1, as for feet.
- `pulled` and `twins` fail the precheck until you sculpt their bodies: the filler closes the gap in the middle of the one and is too thick for the other.
- In `splinters(..., where=...)` the function gets two arguments, points and normals: `where=lambda P, N: ...`.
- `scorch` colours whatever lies within 0.1 studs of the cut as broken sugar, because the built mesh is never exactly on it. Aim the cut so that it does not run along the surface for long.
- `shells` and `layers` need the same `c0` and `band`, and `wear=.35`.
- A narrow mouth wedge looks like an eye from the front. Open it wide and add teeth.
- `cloud`: make it lopsided or wider at the top, with many puffs. A round heap with a point is soft ice cream; few, deep folds are a brain; more than 3 tufts are horns.
- `coil` and `knot` together soon look like a snail.
- Two burnt chips side by side look like eyes. Another `seed` moves them.
- `popped` takes about 40 triangles a kernel, and 60 kernels take about 14 seconds to build. Use fewer, bigger ones.
- Keep `dirt` in `taffy` low (.12). More looks like camouflage.
- The amber is close to the Waxworks glow. Show it through cracks or as bubbling sugar, not as a candle flame.
