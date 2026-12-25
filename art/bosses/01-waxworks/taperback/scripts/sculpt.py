"""Taperback"""
from kit import *


def make():
    rig = multileg(height=11.5, legs=6)
    cr = Creature("Taperback", rig, "waxworks", asym="TODO: what is only on one side, and which side")
    # sculpt here: cr.add(part, shape, paint), cr.pair("*FrontPaw", shape, paint), cr.add("Glow_Eyes", ..., on="Head")
    cr.fill()                                   # plain flesh for every part you have not sculpted yet
    return cr
