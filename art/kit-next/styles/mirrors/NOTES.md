# Hall of Mirrors (wave 8): notes for the builders

Style key `mirrors`, code in `art/kit-next/lib/styles/mirrors.py`. Every helper below has its settings in its own description there. Write `M = styles.mirrors` at the top of your script.

Pictures: `swatches.png` (Blender, every surface on a ball and a plate, dog scale), `dark.png` (the same in the dark, and as small as at 30 studs), `board.png` (all roles, from `kit.sh swatches`), `shapes.png`, `rigs.png`. The last two were made when the cracks were a little wider. `example/cloakroom` is a finished boss: chessboard tail coat, a splintered pane as the weak spot, squeezed limbs, a chrome and gilt hat stand.

**The look:** warped, cracked glass in curving gilt; cold silver and black; magenta only where light leaks out. Outlines sway, swell and pinch. No spikes and no blue, or it turns into Frostbite. One big mirror per creature says more than ten small ones.

## Surfaces

| role or recipe | what it is | use it for |
|---|---|---|
| `plate` (mirror) | glass with swimming bands, thin black cracks with magenta deep in them. The glass must stay silver: with a bigger `width` the magenta takes over and it looks like neon tubes | flat or gently curved panes. Always give `hits=[(x, y, z)]` on the surface. `broken=0` is whole glass |
| `lens` | the room squeezed into a round mirror | swollen, round things: foreheads, bellies, weak spots. On something flat give `at=(x, y, z)` and the radius `r` |
| `rope`, `claw` (chrome) | white sky over a black horizon | tubes, rails, pins, claws. Weak on flat sides |
| `trim` (gilt) | gold leaf chipped to red clay and white plaster | frames, curls, collars. `chip=.2` for small carvings |
| `wood` (board) | black paint worn to board and bare silver | backs of mirrors, the inside of a cage, a cut face |
| `skin` (ripple) | grey coat in bent bands | hounds. `band` is the width, `axis` the direction |
| `skin2`, `bone` (foxed) | old silvering with black blooms | faces, hands; `bone` is the clean one for teeth. `age` 0 to 1 |
| `cloth` (check) | bent chessboard | the showman. `about=(x, y), n=14` runs an even number of squares round a body or a sleeve |
| `putty` | blue-grey work clothes with finger smears | the glazier. `smear=1` is solid putty |
| `glow`, `eye` (endless) | magenta frames within frames | light behind glass, eyes. `at` is the middle; without it the light only ripples |

Positions, `width` (of a crack), `spread` and `r` are real studs. All other patterns grow with the creature.

## Shapes

```python
# on the chest: real splinters, frame, board, and light behind (a split pane needs a Glow_ part, a whole one does not)
p = M.pane(2.4, 3.2, split=8, seed=1).at((0, 1.75, 8.6), rot(-6, 0, 0)); p.put(cr, "UpperTorso", light="Glow_Pane")
cr.add("UpperTorso", M.crest(1.8).at((0, 1.95, 10.0)), "trim", crease=60)

# on the back: a whole pane with a figure in it.  Give drawing() the same place and rotation as the pane
at, R = (0, -1.65, 8.4), rot(0, 0, 180)
pic = M.drawing([([(-.4, -1.2), (-.3, 0)], [.13, .25]), ([(.4, -1.2), (.3, 0)], [.13, .25]), ([(0, .2), (.2, 1.1)], [.30, .08])], at=at, R=R)
M.pane(2.4, 3.4, bend=.1, seed=2).at(at, R).put(cr, "UpperTorso", glass=("plate", dict(pattern=pic, broken=0)))
```

- `pane`: 560 triangles flat and whole, 820 with 8 cracks, 1000 to 1270 when bent or curled. They grow with `m`: `m=16` is enough for small panes (320). `broken=(.1, .3)` snaps off part of the frame, `rim=0` leaves the frame out.
- `crest` (570 triangles), `scroll` (160), `bent` rail, `hinge` (put it on the joint, along the line it turns about), `clasp`.
- `squeezed(rig, part, r0, r1)`: a limb that swells and pinches. Keep `waves` off a whole 2 and the ends different, or it looks like a dumbbell.
- `warp`: a bent mirror for a whole body. Sculpt on the plain rig and send rig and shapes through it:

```python
plain = humanoid(12.5, legs=.42); W = M.warp(wide=[(0, 1.25), (6, .55), (12.5, 1.25)]); rig = W.rig(plain)
cr.add("UpperTorso", W(shapes.torso(plain)), "cloth")
```

## Rigs

- `M.tall(shoulder=8.4)`: a dog stretched upwards. Its bite swings the neck down to player height. Its death lies fairly upright (body at about 68% of its standing height).
- `M.arch(height=13)`: seven panels pinned into a gateway, with a walk that passes the 12 stud gates, a `fold` attack and a `topple` death, which all come with the rig. Keep the lower panels under 1.65 wide with a .24 frame, or it gets wider than 9. Nothing may stick out more than about .3 in front or behind, or it does not lie flat when dead. `slam` only drops its weight: give it a second attack of its own.

## Who needs what

| creature | start with |
|---|---|
| Longview | `tall`, `skin`; one narrow pane along the neck, gilt collar |
| Backtrack | `pane(curl=...)` on the chest with a `drawing` of its own rump and tail; keep the glass whole or the picture is lost |
| Sliver | one `pane` as the body, `split` on one side only; ears are two small panes on `hinge` pins |
| Convex | `lens` on forehead and belly, `squeezed` legs, muzzle in `skin` so that it stays readable |
| Mirror Duchess | hinged panes with gaps between them, `board` inside, light in the middle. Different heights and one door ajar, so that it does not close into a bell |
| Glazier | `warp` hourglass, `putty`, chrome cutting wheel, one framed pane as a shield |
| Split Barker | two `warp`s of different size, `W.rig(rig, side=1)`; both cut faces are `plate` or `board` |
| Maze Warden | `arch`, face in the top panel |

## Watch out

- Painted cracks can form letters or stars, and two crossing bands a cross. Look at every pane and change `seed` if they do.
- `pane().put()` makes the painted cracks of a small mirror (narrower than 2.3 studs) thinner by itself. With the full width they filled it with one magenta star.
- `plate` on thin limbs is a mess of bits. Use `skin`, `rope` or `lens` there.
- `skin` sometimes leaves a lone white disc where a muscle bulges. Change `seed`.
- `gilt` on a big plain area is just yellow. Keep it to frames and curls.
- `board` is nearly black in the dark. Let the frame or the light carry the outline.
- `cloth` in straight stripes instead of squares would look like a well-known film character.
