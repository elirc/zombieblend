# Report 04 - map, lighting and atmosphere

Everything in the brief is built and passes its Edit-mode checks. **No playtest was run**, so nothing here is proven with a real player, a real zombie or the running `MapRuntime` script.

## Follow-ups you sent

1. **W2 crates: fixed, but the crates were only part of it.**
   - Your numbers held up: W2 to the carousel's south side was 168 studs. I removed both crates and it was still 167.
   - The rest of the cause was a break in the navmesh beside my striped carousel barrier, although the gap there is about 9 studs wide. Turning the barrier ring by a quarter panel closed the break.
   - The route is now 46 studs, and W2 to W1 is 71.
   - The same comparison showed my wagons and other crates forcing detours from W1 and W3, and one wagon sealing off a Back Lot pocket players could stand in. I moved them. Two detours remain: M1 to the south-east corner (16 studs) and W1 to the west fence (about 14).
2. **Collision groups:** registered in the saved place, and `MapRuntime` registers them again at server start. The Edit-mode matrix is correct. The script compiles but has not been run.
3. **Clearance for an R15 zombie** (swept with a 2.2-stud-wide body, because R15 arms and legs do not collide):

| Place | Result |
|---|---|
| 8 barricade openings | Clear from all 16 spawns in 3 lanes (centre and 1.5 studs either side): 48 of 48. A 2.6-wide body touches the neighbouring fence post in one W1 lane |
| M2 stairs | Clear; biggest step 1.1 studs |
| Stage stair | Paths used to cut across the side posts. Invisible side rails now keep them on the steps |
| Lighthouse arch | Paths used to cross the entry steps and posts. The steps are now filled and boarded up with a KEEP OUT sign |

## Fixtures

All 8 barricades have 6 boards and 2 spawns. Position is `Root` (x, ground y, z), except where noted. "Moved" is the distance from the section 9 target.

| Fixture | Zone | Position | Faces | Moved |
|---|---|---|---|---|
| Barricade_M1 | Midway | -446.0, 9.80, 68.0 | +X | 0 |
| Barricade_M2 | Midway | -268.0, 10.40, 112.0 | -X | 0 |
| Barricade_M3 | Midway | -446.1, 11.00, 30.0 | +X | 4.4 |
| Barricade_W1 | WheelYard | -359.0, 9.28, 188.1 | -Z | 4.0 |
| Barricade_W2 | WheelYard | -303.7, 9.32, 144.2 | -X | 0.4 |
| Barricade_W3 | WheelYard | -449.6, 9.99, 137.5 | +X | 3.5 |
| Barricade_B1 | BackLot | -345.0, 9.34, -73.4 | +Z | 0.4 |
| Barricade_B2 | BackLot | -425.9, 9.20, -19.3 | (0.39, 0, 0.92) | 0.3 |
| Door_WheelYard (750) | opens WheelYard | -304.0, 10.43, 121.0 | -X | 0 |
| Door_BackLot (1000) | opens BackLot | -397.5, 9.22, 18.0 | -Z | 4.3 |
| WallBuy_midway_carbine | Midway | -284.4, 10.39, 60.0 | -X | 2.0 |
| WallBuy_ringmaster_12 | Midway | -350.0, 9.20, 104.6 | -Z | 0.4 |
| WallBuy_rattler_smg | WheelYard | -410.0, 9.91, 107.4 | +Z | 0.1 |
| WallBuy_coaster_ar | BackLot | -370.0, 9.27, -46.0 | -Z | 0 |
| Perk_SecondAct | Midway | -290.0, 9.80, 74.5 | -Z (target -X) | 5.5 |
| Perk_StrongmanTonic | WheelYard | -340.0, 10.24, 179.0 | -Z | 5.8 |
| Perk_JitterFizz | BackLot | -420.0, 9.20, -7.0 | -Z | 1.0 |
| Perk_BarkersBrew | BackLot | -355.5, 9.67, -70.0 | +Z | 4.6 |
| LuckyDip (950) | WheelYard | -378.0, 9.55, 140.0 | +Z | 0 |
| PowerSwitch | BackLot | -314.6, 9.28, -57.5 | -X | 0.8 |
| PlayerSpawn1 / 2 (centre) | Midway | -314, 12.55, 55 / -299, 12.24, 53 | -X | 5.4 / 3.2 |
| PlayerSpawn3 / 4 (centre) | Midway | -315, 12.20, 66 / -299, 12.55, 66 | -X | 3.0 / 1.0 |
| SpectatorCam | - | -300, 62, 118 | at (-360, 10, 68) | 14 ("about" target) |

Zombie spawns (x, z), each centred 3 studs above the ground:

| Barricade | Spawn 1 | Spawn 2 |
|---|---|---|
| M1 | -470, 62 | -472, 74 |
| M2 | -244, 110 | -238, 114 |
| M3 | -466, 26 | -466, 35 |
| W1 | -360, 200 | -372, 199 |
| W2 | -286, 149 | -282, 142 |
| W3 | -468, 133 | -468, 141 |
| B1 | -350, -84 | -361, -82 |
| B2 | -443, -31 | -450, -21 (moved 7.3, over the 6 allowed) |

## Checks and results

| Check | Result |
|---|---|
| Contract check over `MM_Map`, collision matrix, `MapRuntime` compile | 1,927 assertions, 0 failures |
| Path computations: gates shut, each open, both open, then restored | 61 of 61 as expected |
| Big Top roof | No route goes above y 14.7 (the mound inside M3). A path to the roof returned NoPath before the final changes |
| Zones | Both NoPath with gates shut, also with jumping allowed. Each opens only with its own gate. Both gates restored and re-checked |
| Outside the perimeter (W, S, NW, village) | NoPath, also with jumping allowed |
| Everywhere a sprinting, jumping player could stand | Stays inside the fence with gates shut and with gates ignored. Gates shut: neither locked zone reached |
| Navmesh route to 714 sampled standing points | 24 failed. 6 were inside or on top of my crates, where a player is still in reach; the other 18 have a routed point within 2 studs |
| Bullets (02's `BulletCast`) | Stopped by the tent at y 14. At y 17 and above they pass through it |

The jump check found real problems, now fixed:
- **Escape:** booth roof to Ferris wheel to gondolas, then over the 40-stud wall.
- **Safe spots:** the Ferris wheel deck, booth interiors and roofs, and the top of the Second Act machine. Four small points on the wheel's sloping legs remain.

| Budget | Used | Limit |
|---|---|---|
| BaseParts | 709 | 900 |
| Lights | 34 | 40 |
| Shadow lights | 3 | 6 |
| Particle emitters | 7, at Rate 2 | 12, at Rate 20 |

After the contract check I moved the 48 boards back to their original depth, because 01 now reads the board position itself. I re-checked only the boards.

### Screenshots
- **Spawn, night:** reads as a grim, foggy, abandoned carnival; wheel, arch and lighthouse fade into the fog.
- **Zombie-sized dummies:** clear when close. At about 58 studs in an unlit spot, visible as a low-contrast silhouette. In an earlier Wheel Yard view, one at about 93 studs was not clearly visible. Dummies removed.
- **Barricades M1, M2, W3, B2:** boards and gaps readable under their lamps. The W3 shot is half hidden by a wheel leg.
- **Both gates, Lucky Dip, power switch, carbine sign, Second Act, Jitter Fizz, Barker's Brew:** signs readable. Grass covers the lower part of the Lucky Dip.
- **Big Top, two sides:** no black blocker shows through.
- **Spectator view, power off and on:** shows the stage, spawn and arch.
- **Power-on preview:** strings, wheel, carousel and lighthouse lit. Off look restored. I then made Barker's Brew more orange and dimmed the three perk lamps, and did not re-capture that.

## Template changes

**Parked in `ServerStorage.MM_Parked`:** seven `OB_Fence_15_a`, each with `MM_OrigParent` and `MM_ParkedWhy`.
- From `Workspace.Architectural.Fence`: (-355,188) for W1, (-304,144) W2, (-450,134) W3, (-345,-73) B1, (-426,-19) B2
- From `Workspace.Architectural.Fence.Folder`: (-446,39) and (-446,24) for M3

**Disabled:** `ListenForReset`, `ProcessTargetHit`, `ListenForTargetHit`, and the dust emitter `Workspace.VFX.VFX_DustMotes.Emitter_DustMotes` (it ran at Rate 500).

**Changed, originals saved as `MM_Orig_*`:**
- `OB_Bigtop_fabric_a`: CanCollide true -> false
- 10 bulb meshes (carousel, lighthouse, 8 on the wheel): dark until power, tagged `MM_Powered`
- Spotlight at (-439,85): Brightness 3 -> 1.6
- Spotlights at (-403,22) and (-423,39): off until power, tagged `MM_Powered`

**Lighting, old -> new**

| Property | Old | New |
|---|---|---|
| ClockTime | 13.8 | 0.6 |
| Brightness | 2.5 | 1.1 |
| Ambient | 99,92,77 | 42,48,52 |
| OutdoorAmbient | 143,116,93 | 88,98,102 |
| EnvironmentDiffuseScale / SpecularScale | 1 / 1 | 0.15 / 0.2 |
| ExposureCompensation | 0 | 0.25 |
| Atmosphere Density / Offset / Glare / Haze | 0.336 / 0.65 / 0.75 / 2 | 0.62 / 0 / 0 / 4 |
| Atmosphere Color / Decay | 255,240,193 / 152,77,70 | 122,132,122 / 52,58,54 |
| ColorCorrection Brightness / Contrast / Saturation | 0 / 0.05 / 0 | 0.01 / 0.1 / -0.38 |
| ColorCorrection TintColor | 255,255,255 | 232,240,226 |
| Bloom Intensity / Size / Threshold | 1.5 / 56 / 2 | 0.5 / 24 / 1.4 |
| SunRays, DepthOfField Enabled | true | false |
| Sky StarCount | 0 | 300 |

## DEVIATIONS

1. **Tent:** its own collision is off, because its collision shape included the guy ropes, which formed the ramps onto the roof. Three invisible cylinders replace it. Three hidden solid cylinders inside stop bullets, because 02 lets bullets pass anything with `CanQuery = false`.
2. **Areas closed to players beyond the contract:** carousel, Ferris wheel deck, lighthouse steps and slide, the three booths, and the strip east of the tent.
3. **Invisible player ceiling at y 22** over the whole plaza. It is what stops the climb-out.
4. **`Partition_BackLot`** is longer than specified: the tent wall is about 21 studs from the gate, not 16.
5. **`Perk_SecondAct`** faces -Z instead of -X, because a mound is in the way.
6. **`ZSpawn_B2_2`** moved 7.3 studs, over the 6 allowed.
7. **M3** parks two fences instead of one.
8. **Wall-buy signs** have an extra "ammo N" line.
9. **Lights do not flicker:** the brief asks for it, but also says `MapRuntime` does nothing else.
10. **Second Act's `Glow`** waits for power although the perk does not, so it has its own always-on lamp.
11. **Template bulbs, dust emitter and tent collision** were changed, which goes slightly past the brief's list of allowed edits.

## RISKS to test in Play

1. `MapRuntime`: collision groups, and lights switching on with power and off on a new game.
2. Zombies brushing corners. Some computed paths pass close to the stage rim, wheel supports and Strongman machine; a 2.2-wide body touched them on over 20 of 59 routes, usually for 1-3 studs. The worst runs along the stage rim. They should slide past, but watch for sticking.
3. Darkness on the user's own screen, mainly the Midway between spawn and stage, and beside the tent. Raise `ExposureCompensation` first.
4. The y 22 ceiling: jumping on the stage or on crates should not feel blocked.
5. Climb-outs near the Ferris wheel and booths, in case real movement beats my jump model.
6. Zombies crossing the mound inside M3, and coming down the M2 stairs.
7. Frame rate with the fog emitters and three shadow lights on integrated graphics. Not measured.

## Settings only the user can change

Nothing new beyond section 13: `PlayerScriptsUseInputActionSystem`, max players 4, R15 avatars, Server Authority later.

## Housekeeping

- The Studio window was minimized, which made every capture pure white. I restored it, and it is still open.
- My last changes are unsaved. Please save the place.
- Build code is in `c:\Users\elirc\OneDrive\Pictures\robloxxombie\src\04-map\build\`: `00`-`07` build the map; `90`, `91` and `92` are the checks. Late fixes were run as snippets and copied into those files, so a full rebuild from the files is untested.
- Temporary dummies, helper modules and preview attributes are removed.
