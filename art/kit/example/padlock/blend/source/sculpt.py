"""Padlock: the kit's test dog.  A low, front-heavy hound in a padlocked iron collar, dragging its snapped chain."""
from kit import *


def make():
    rig = quadruped(shoulder=4.2, length=.92, width=.92, leg=.66, hip=.80, neck=.85, head=1.25, bulk=1.05, tail=True)
    S, u = rig.size["shoulder"], rig.size["head"]
    neck, head = rig.at("Neck"), rig.at("Head")
    rig.add("Chain", "Neck", neck + v(.42, .42, -.72), limits=dict(x=(-60, 60), z=(-50, 50)), r=.08, dangle=dict(stiff=1.3, damp=.18, hang=.7, max=55), open=True)

    st = style("waxworks", skin=("hide", dict(base="#6b4f46", dark="#1d1413", ash="#b59a86")), plate=("metal", dict(base="#5d5a58", rusty=.8)))
    cr = Creature("Padlock", rig, st, asym="its RIGHT ear is torn off short and the chain hangs from the RIGHT side of the collar",
                  clips=dict(bite=dict(gape=50, shake=10)), hero=dict(clip="bite", t=1.36, yaw=-38))

    # body: starter anatomy plus a hump of matted hair
    chest = shapes.dog_chest(rig, deep=1.05, muscle=1.15, ribs=.03)
    cr.add("Chest", lambda P: smin(chest(P), ellipsoid(P, (0, .75, S - .28), (.55, .95, .42)), .35) + lumps(P, 4, .035, 1.6), "skin")
    spikes = sum((mesh.spike((0, 1.55 - i * .42, S - .02 + .06 * (i % 2) - .05 * i), (0, 1.15 - i * .42, S + .62 - .09 * i), .17, 5) for i in range(5)), None)
    cr.add("Chest", spikes, "bone")

    # head: heavy muzzle, one whole ear and one torn stump
    skull = shapes.dog_head(rig, muzzle=.80, width=1.15, snout=1.15, brow=1.3)
    cr.add("Head", shapes.add(skull, shapes.ears(rig, kind="prick", size=.95, side=-1), shapes.ears(rig, kind="crop", size=.72, side=1)), "skin", detail=2.4)
    cr.layer("Head", lambda P: sphere(P, head + v(0, 1.37, .11) * u, .13 * u), "dark")
    cr.add("Head", shapes.dog_teeth(rig, muzzle=.80, width=1.15, n=5, size=1.05), "bone")
    cr.add("Jaw", shapes.dog_jaw(rig, muzzle=.84, width=1.12, chin=1.25), "skin")
    cr.add("Jaw", shapes.dog_teeth(rig, lower=True, muzzle=.80, width=1.05, n=5), "bone")
    cr.add("Glow_Eyes", shapes.eyes(rig, width=1.15, size=.85), "eye", on="Head")

    # collar: breakable armour, with the lock as its weak spot
    M = frame((0, 1, -.35))
    band = lambda P: smax(onion(length(local(P, neck + v(0, .30, 0), M)[:, :2]) - .88, .10), np.abs(local(P, neck + v(0, .30, 0), M)[:, 2]) - .24, .05)
    cr.add("Armor_Collar", band, "plate", on="Neck", crease=40)
    cr.add("Weak_Lock", mesh.box(neck + v(0, .62, -1.02), (.52, .26, .46), ch=.06, R=rot(-18, 0, 0)), "trim", on="Neck")
    cr.add("Weak_Lock", mesh.ring(neck + v(0, .56, -.76), .17, .055, axis=(0, 1, .3)), "plate")
    top = rig.at("Chain"); cr.add("Chain", mesh.chain_links([top + v(0, 0, -.20 * i) for i in range(6)], L=.24, W=.15, r=.05), "plate")

    cr.fill()                       # hips, neck, tail, legs, paws and claws stay as starter shapes
    return cr
