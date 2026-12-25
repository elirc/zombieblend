# Neon Boneyard (wave 9): notes for the builders

Style key `neon`, code in `art/kit-next/lib/styles/neon.py`. Every helper below has its settings in its own description there. Write `E = styles.neon` at the top of your script.

Pictures: `recipes.png` (Blender, 28 pixels per stud), `dark.png` (the same at night, and at the size seen from 30 studs), `beside.png` (next to the earlier styles), `shapes.png`, `rigs.png`, `swatches.png` (all roles). `shapes.png` and `rigs.png` still show the older, silvery `zinc` and `concrete`.

**The look:** a black, simple body that you hardly see, and its features drawn on it in a few glowing lines. Draw the eyes, ears, jaw and backbone with `tube`. Pick one main gas per creature (pink, lime or blue) and one other for the accent. If everything is lit, nothing reads.

## Surfaces

| role or recipe | what it is | use it for |
|---|---|---|
| `skin` (sheet) | black bolted sheet metal with pink and blue light smeared down it | bodies, boxes. On round bodies `("skin", dict(panel=None))` leaves the seams out |
| `skin2` (dusk) | violet-black; the shoulder of each shape catches pink light from above, the underside blue | plain round bodies, legs, hands. `spread` is how much the light covers: .22 keeps a body black, .5 suits a face by itself but turns a whole body pink |
| `plate` (signface) | sun-bleached sign panel with the tracks of torn-off tubes, peeling to black iron | sign faces, armour. `base` and `line` take `"pink"`, `"lime"`, `"blue"` or a hex colour |
| `trim` (temper) | grey steel, silver weld seams, heat colours beside them | frames, brackets, ladders, the welder's work |
| `zinc` | violet-grey crystals, some catching pink or blue | poles, clamps, ladders. `glint` is the share of coloured ones; at 0 it looks like the plain silver of the Hall of Mirrors |
| `flashover` | cold grey enamel with black burnt branches, pink hot where it struck | the transformer. Give `hits=[(x, y, z)]` on the surface |
| `apron` | mauve suede with burn bursts and orange sparks | the welder |
| `cloth` (carpet) | midnight purple arcade carpet with squiggles, rings and bars | costume of the cashier, of Vera |
| `rope` (cable) | black rubber, lime tracer, pink and blue tape | with `lead`, or with `path=` for any swept shape |
| `claw` (copper) | twisted copper strands | claws, frayed ends, screw caps |
| `bone` (dead) | milky dead tube, black at the ends | teeth, splinters, dead tubes |
| `lacquer` | painted bulb glass, chipped | bulbs, insulators |
| `concrete` | smooth lump, pebbles where it broke | feet |
| `glow`, `eye` (neon) | a window of hairpin tubes, or one tube with `path=` | anything lit. `gas="pink"`, `"lime"`, `"blue"` |
| `arc` | loose electricity | weak spots, torch, burst transformer. `at=[(x, y, z)]` says where it starts |
| `filament`, `lamp` | hot coil, small lit bulb | made for you by `bulb` and `lamps` |

`path`, `at`, `hits`, `hub`, `gap` and `long` are real studs. Other patterns grow with the creature.

## Shapes

`tube`, `sign`, `beam`, `lamps`, `bulb`, `lead` and `insulator` give a bundle of meshes with their paints. Move it with `.at(place, rotation, scale)`, mirror it with `.flip()`, join with `+`, and add it with `.put(cr, part, light="Glow_Name")`: what is lit goes to the mesh named by `light`, the rest to the part. A `*` in both names makes a pair.

```python
E.tube([(-1, 1.6, 5), (-1, 1.6, 7), (1, 1.6, 7), (1, 1.6, 5)], .12, "pink", posts=.3).put(cr, "UpperTorso", "Glow_Lines")     # corners get rounded
E.tube(E.loop((.5, 1.2, 9.6), .3), .09, "lime", bend=0).put(cr, "Head", "Glow_Eyes")                                          # an eye
E.tube(E.ear((.5, 0, 10), (.8, 0, 11.6), .8), .10, "pink", bend=0, broken=.6).put(cr, "Head", "Glow_Eyes")                    # an ear, snapped
E.tube(E.trace(body, corners, .16), .10, "blue", bend=0, posts=.16, hub=middle).put(cr, "UpperTorso", "Glow_Lines")           # laid on a sculpted surface body(P)
E.sign(E.glyph("H", 2.8, 4.6), 1.7, both=True, bulbs=1.2, size=.2).at(place, rot(0, 0, -90)).put(cr, "Chest", "Glow_Bulbs")   # a letter seen from the side
E.beam(knee, hip, .85, .6, face=(1, 0, 0)).put(cr, "*FrontUpper")                                                             # an upright that is a leg
cr.pair("*LowerLeg", E.pole(rig, "RightLowerLeg", .3), ("zinc", {})); cr.pair("*Foot", E.footing(rig, "RightFoot", .8), ("concrete", {}))
```

- `tube`: 20 triangles for a straight one, 48 more for every corner, 40 for the two black ends (`caps=False` leaves them out). Thickness about .009 of a boss's height, .025 of a dog's shoulder. Thinner lines are gone at 30 studs.
- `sign`: about 15 triangles per corner of the outline (23 with `both`), and 22 for every bulb. Two letters with bulbs all round, on both sides, already take more than a third of an XL dog.
- `bulb`: 680 triangles, 430 with `coil=False`. `tilt` lowers the break towards `front`, so that the coil shows. `lead`: cable with a torn copper end; `hang(a, b, sag)` gives its points.
- `folded`: hull of cut and seamed sheet metal, good for skulls and muzzles. `insulator`: stack of glass skirts for spines, horns and shoulders.

## Rigs

- `E.arrow(height=12.5)`: three hinges in a row on two short legs, no arms. `fold_over` is the slam, `swat` the sweep. The points of the arrow are in `rig.size["path"]`; use `beam` between them and `sign(glyph("HEAD", ...)).at(*E.along(bend, tip))` for the head. At 10.5 studs with `legs=.15` the feet slid in the walk; 12.5 to 13.5 studs with .17 to .21 passed.
- `E.booth(height=12.5)`: box on four poles with somebody leaning out. Build round `rig.size["booth"]` and cut the window at `rig.size["window"]`. Keep `legs` at .34 or less, or the death goes wrong.

Start with `kit.sh new <folder> arrow --style neon` (or `booth`). Both bring their attacks with them; in `clips=` give only what you want to change.

## Who needs what

These proportions passed the checks on rough stand-ins.

| creature | start with |
|---|---|
| Buzzbark | `quadruped(4.2, width=.85, leg=.74, neck_up=8, head=1.05, bulk=.85)`; small `skin2` core, ribs and outline in `tube`, `ear(broken=...)` |
| Marquee | `quadruped(8.0, length=1.25, width=.78, stance="column", neck=.75, neck_up=6, tail=False, bulk=.9)`; `sign` with `both=True`, legs from `beam`, head from `folded`. It measures 6.6 at the shoulder |
| Filament | `quadruped(2.7, length=1.15, width=.62, leg=.76, neck=1.05, neck_up=14, head=1.05, bulk=.62, paw=.8, tail=False)`, then `rig.add("Tail", "Spine", (0, -1.35, 2.05), limits=dict(x=(-30, 30), y=(-12, 12), z=(-14, 14)), r=.12)`. Glass of the bulb .85, its middle 5.4 above the floor at most: 6.5 is the limit |
| Breaker | `quadruped(5.2, length=1.05, width=.80, stance="bear", neck=.8, neck_up=-10, head=1.05)`; drum in `flashover`, mane and tail from `lead`, one or two `insulator`s |
| Big Arrow | `arrow`, one weak spot as a big `tube` on the shaft |
| The Signwright | `humanoid(11.8, shoulders=1.28, legs=.34, arms=1.05, hunch=.65, head=.92, stance=1.2, bulk=1.25)`; `apron`, ladder in `trim`, torch with `arc` |
| Voltage Vera | `humanoid(12.6, shoulders=.78, legs=.60, arms=.86, hunch=.15, head=.82, stance=.8, bulk=.70, foot=.6)`; `pole` legs, outline with `trace`, parasol ribs in `tube` |
| The Night Cashier | `booth`, arms in `bone` or `skin2`, waistcoat in `cloth` |

`example/late-show` is a finished dog: folded skull, tubes as ribs, ears and eyes, cable tail.

## Watch out

- Letters: check that a row spells nothing. The first try read HEN, the second NAH. With `both=True` the other side shows them mirrored.
- `skin` on thin legs can turn all blue or all pink. Change `seed`, lower `glare`, or use `dark`.
- Patterns are laid out per side of the body. On round bodies there is a cut where one side meets the next: turn it away from the front, or use `path`, `at` or `hits`.
- Burn marks can look like letters or a star. Look at every one and change `seed`.
- `dark`, `wood` and `concrete` nearly vanish at night. Let a tube carry the outline there.
- Pink next to white is close to Hall of Mirrors. Keep the tubes on black, never on silver.
- Lime alone is Thornwood's glow, blue alone is the pier's. Show it as lines, not as a glowing area.
