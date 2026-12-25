# Patchwork Prizes (wave 10): notes for the builders

Style key `patchwork`, code in `art/kit-next/lib/styles/patchwork.py`. Every helper below has its settings in its own description there. Write `Q = styles.patchwork` at the top of your script.

Pictures: `swatches.png` (Blender, every surface on a ball and a plate), `dark.png` (the same in the dark, and as small as at 30 studs), `board.png` (all roles, from `kit.sh swatches`), `shapes.png`, `rigs.png` (test pieces on every rig), `worn.png` (the cloths on a test dog in Blender). The last three were made before the scraps of `patchwork` got bigger and before `skin` and `skin2` changed places.

**The look:** fat cloth pulled in at coarse seams, faded pastels gone grey, plum-brown in every crease. A pale rose night light shows only where a seam has split. Dim and few: one or two splits per creature. Everything is round. Only needles, pins and claws are sharp.

## Surfaces

| role or recipe | what it is | use it for |
|---|---|---|
| `skin` (corduroy) | bold lilac ribs, worn bald in patches | bodies, legs, ears, backs. `grain` is the way the ribs run |
| `skin2` (patchwork) | scraps of six cloths, big pale stitches, some seams lit rose | one or two big parts per creature. On a head or a thin leg it turns into camouflage |
| `bone` (felt, plain) and `felt` | smooth cloth with darned squares and moth holes | heads, faces, prizes. Any colour: `base=Q.SAGE`. `holes=0, darns=0` leaves it plain |
| `quilt` | padded diamonds, running stitch, a knot at every corner | Aunt Treadle. On the same shape use `quilted()`, with the same settings |
| `plush` | combed pile, worn through to canvas | old toys, Slipgrip, Grand Prize |
| `stuffing` | grey-white clumps, rose in the hollows | only with `wad()` or inside a split |
| `knit` | fat V stitches in bands | sleeves, socks, tongues |
| `cloth` (calico) | print: `kind="check"`, `"stripe"`, `"dot"`, `"sprig"`, `"cord"` | linings, shirts, small prizes |
| `satin` | long folds with a pale sheen | ribbon, pincushion, linings |
| `button` | marbled plastic | `sew_on()` sets it up. By hand give `c0`, `axis` and `r` |
| `plate` (iron) | black enamel with gold curls, chipped | the sewing machine |
| `trim` (thimble) | rows of dimples | the thimble head, crane fittings |
| `claw`, `rope`, `wood`, `dark` | dull steel, cream cord, dark wood, inside of a mouth | needles and claws, stitches and piping, the table |
| `glow`, `eye` (nightlight) | rose light through cotton; eyes without the weave | `Glow_` parts |

On limbs, sleeves and round bodies give `corduroy`, `quilt`, `calico`, `knit` and `thimble` an `about=(x, y, z)` and `n=`: the pattern then runs a whole number of times round that line, without a break. `about`, `c0` and `r` are real studs. All other patterns grow with the creature.

## Shapes

```python
# a split seam with light in it, last threads across it, and wadding pushed out at the ends
c = (0, r.size["chest_y"], 3.0); f = shapes.dog_chest(r); b = Q.burst(f, Q.loop(f, c, (1, .2, 0), a=(25, 115)))
cr.add("Chest", b, "skin"); b.dress(cr, "Chest", "Glow_Seam")

# fat between its seams, with light leaking out of them, and buttons pulled tight
f = shapes.dog_hips(r); c = np.array([0, r.size["hip_y"], 2.9]); cuts = [(c, (1, 0, 0)), (c, (0, 1, .3))]
P = [c + (.62, -.25, .55), c + (-.70, .30, .35)]
g = Q.tufted(Q.seamed(f, *cuts, deep=.12), P, .34); cr.add("Hips", g, Q.sewn(st("felt", 3, base=Q.SAGE), *cuts, leak=Q.LEAK))
for i, p in enumerate(P): Q.sew_on(g, p, .34, look=i).put(cr, "Hips")

# one stiff piece of a long ear, from joint to joint (rig: r = Q.long_ears(quadruped(...)))
E = r.size["ears"]["Right"]
for i in range(3): e = Q.strap(E[i], E[i + 1], .34 + .1 * i, .44 + .1 * i, fat=.13, seed=i); cr.pair("*Ear%d" % (i + 1), e, e.hem(st("skin", 3), lining=st("cloth", 3)))
```

- `pad`: any flat, stuffed outline; `slack=1` is an empty skin. `.piping()` puts a cord round the edge.
- `link` and `tie`: a stuffed length between two joints, and the cord round its neck.
- `stitches`: raised thread, 20 triangles each. The stitches painted by `sewn` are free, so use raised ones on the face and the big seams only.
- `burst().dress()` about 300 to 500 triangles, `sew_on` 116, `patch` 260, `pins` 70 a pin, `needle` 140, `bow` 270, `rosette` 380.
- `prize(kind)`: small prizes with a sculpted body, for Top Shelf's crowds. `button_eyes(rig)`: lamps shaped like buttons, for dogs.

## Rigs

| rig | what it does | its own clips |
|---|---|---|
| `Q.sitter(shoulder=7.8)` | sits; root is Hips; walks by planting its fists and hitching its bottom after them | walk, bite, howl, death |
| `Q.slack(shoulder=5.2)` | two front legs, then flat pads `Slack1` to `Slack3` that slide behind like a rope. Points in `rig.size["slack"]` | none |
| `Q.treadle(height=12.5)` | table on four iron legs, flywheel and pedal that turn by themselves, a figure on top | death |
| `Q.flails(height=11)` | three swinging links after each hand. Points in `rig.size["links"]["Right"]` | slam |
| `Q.crane(height=10.5)` | four stout legs, boom, chain, claw with prongs that open and shut. Points in `rig.size["boom"]` and `["prongs"]` | slam and sweep with the claw |
| `Q.long_ears(rig)` | adds ears down to the floor, three swinging pieces each | none |
| `Q.gullet(rig)` | adds the part `Throat`, which drops open with the jaw | none |

- The clips come with the rigs. In `clips=` give only what you want to change.
- `crane` has four legs, so the kit takes it for a dog: write `Creature(..., kind="boss")`.
- `treadle`: sculpt the four feet down to the floor. The filler stops 0.23 studs above it, and the precheck says so.
- `sitter`: in the walk the motion check also measures how far its bottom slides. Up to 0.35 studs of rocking is allowed; the filler gives 0.24.

`example/old-threadbare` is a finished boss: a split that runs across the belly on a slant, tied-off arms and legs, felt face, needle, patch and buttons.

## Who needs what

| creature | start with |
|---|---|
| Buttonjaw | `gullet(long_ears(quadruped(...)))`, `strap` ears, a row of `sew_on` down one edge of the throat, `Glow_` on Neck behind it |
| Slackstitch | `slack`; `seamed` and `tufted` front half, `strap(..., face=(0, 0, 1), slack=1)` pads with two flat hind feet sewn on |
| Grand Prize | `sitter`, `plush` or `corduroy`, a `rosette` on the chest, one `burst` on a slant over one side of the belly |
| Pincushion | `quadruped` with a high `leg` and a small `paw`, one ball for Chest and Hips in `satin`, `pins(..., long=(1, 2))` |
| Aunt Treadle | `treadle`, `quilted` with `quilt`, thimble head, `needle` on `RightHand` about 4 studs past the wrist so that the slam reaches the floor |
| Top Shelf | `humanoid(shoulders=1.3)`, `prize` in crowds, sunk into each other by a quarter; vary `kind` and size |
| Uncle Stuffing | `flails`, `patchwork` body, `link` and `tie` sleeves, `burst` across the belly |
| Slipgrip | `crane`, `plush` in grey-rose or lilac, `pad` ears, corduroy boom |

## Watch out

- **Splits on a belly:** run them across or on a slant, with buttons or stitches still holding one end, never straight up and down in the middle. A pink slit low on an upright body looks like anatomy. The first test boss had one. For an upright body: `Q.loop(f, c, (.55, 0, .84), a=(-46, 34))`. This goes for Uncle Stuffing, Grand Prize, Blast and Hard-Luck Lop's hip. Look at it from the front.
- No doll face and no button eyes on Aunt Treadle, and no button eyes on any person. Slipgrip is not blue and has neither a zip nor a wide empty grin.
- No round head with two round ears on top of it, or it looks like a famous mouse. `prize("bear")` is kept small, with ears low on the sides.
- Two buttons above a third make a face. Sew them on in a row or a slant.
- Buttons under .25 studs lose their holes. Pins thinner than .04 vanish in the dark.
- Rose painted into a seam does not shine. Use `burst` with a `Glow_` part where light has to show.
- Keep the shoulders of `sitter` narrow, or the arms sink into the knees in the bite. On `flails`, links fatter than about .85 dip into the floor in the slam.
- `patchwork` next to `patchwork` hides where one part ends. Put a plain cloth beside it.
