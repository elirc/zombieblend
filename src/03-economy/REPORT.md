# Builder 03 report: economy, interactables, player life

Everything is installed in Studio and matches `src`. The first version passed the lead's first playtest. **The two updates below have only been tested in Edit mode, not in Play.**

## Update: downed pose and continuous repair
**Downed pose.** Teammates now see a downed or self-reviving player sat back on the ground, propped on one arm with one knee up: about 3.2 studs tall instead of 5.2, and over 4 studs long.
- Each client poses the other players' joints itself, from the replicated `LifeState`. Roblox's docs recommend this, because joint transforms do not replicate. It also covers late joiners and characters that stream in.
- I did not use the suggested `HipHeight` change. The pose lowers only the visible body, so the character's root, physics and camera stay as they were. The -2 camera offset therefore stays too.
- It ends by itself on revive, respawn, new game or leaving, because it only follows `LifeState`. The server has nothing to undo.
- The downed player's own body is not posed on their own screen, where it is invisible in first person.
- I added no marker. Builder 05's "DOWN" marker already covers this. It stays at standing height, so it floats above the lowered body.
- `WalkSpeed` and `JumpHeight` are untouched.

**Repair.** Holding F now adds a board every 0.9 s until release.
- The prompt's own hold earns the first board. `ProximityPrompt.TriggerEnded`, which Roblox's docs describe for this kind of long hold, ends the job.
- The server's clock adds every later board and re-checks each frame. It stops when the player is out of reach (9 studs plus the usual 4 of slack), not Alive or gone, when the barricade is full, and on a new game.
- Spamming the prompt cannot beat the pace, and the cap of 50 points a round still applies.
- After a barricade fills up, repairing again needs a new press.

**Files changed:** `Barricades.luau`, `MM_EconomyClient.client.luau`, `Tests\FixtureKit.luau`, `Tests\Interactables_Test.luau`. **New:** `DownedPose.luau`, `Tests\DownedPose_Test.luau`.

**Checks in Studio, Edit mode, on the installed code**
- Before replacing anything, all 18 of my scripts in Studio were identical to my last version. Afterwards all 20 compile and match `src`.
- Unit tests: 93 run, 0 failed. This includes the board collision test that could not run outside Studio.
- 8 real barricades with my installed repair code and 01's installed tearing code: 48 tears, 48 held repairs, 0 wrong boards.
- Pose on 01's real R15 rig: all 15 joints recognised, 3.3 studs tall instead of 5.5, touching the ground, and fully upright again after a revive. Drawn from those measurements at 40 studs, it reads clearly as down.
- With 02's installed `MovementLock`: 6 of 6 passed. Both sides agree on which states are down, and the lock does not undo the Reset button, a new game or a revive.
- Outside Studio, 19 deliberate faults in the new code were all caught.

**No name clash with builder 02 or `ARCHITECTURE.md`.** Both sides use only `LifeState`, with "Downed" and "SelfReviving" meaning down. `HoldPose` stops its arm animation while down, so it does not fight the pose. `MovementLock` writes `WalkSpeed` and `JumpHeight`, which I never touch.

**Playtest steps** (two clients, unless noted)
1. Solo: tear a barricade down to 0 boards, or let zombies do it. Hold F for 3.5 s. Expect 3 boards, then none after release.
2. Keep holding F. Expect a board about every 0.9 s until 6, then nothing more until F is pressed again.
3. Hold F and walk away. Repairing stops.
4. Note what the prompt shows while F stays down. Roblox's default prompt may hide after the first board.
5. Let a zombie down player A while player B watches from about 40 studs. B sees A sat back on the ground with 05's "DOWN" marker above. A's own view stays low and steady with no body in the way.
6. B revives A by holding F for 3 s. A stands up at once on B's screen, holds the weapon normally and can walk.
7. Down A again and let the 30 s run out. A's body disappears. At the next intermission A is back, standing.
8. Down both players. After the game over, both stand at their spawns in the new game.
9. Down A, then use Reset in A's menu. A goes to the spectator camera.
10. Repeat step 5 with a tall or unusual avatar if you can. The pose is only measured on the standard body.

**Balance to watch:** one player adds 1.1 boards a second and two zombies tear 1.25. One zombie alone cannot get through while someone keeps repairing.

## Builder 01's request: boards
Boards show, hide and change collision with the `Boards` attribute in both directions. I bound clones of all 8 real barricades with my real code and tore them down with 01's real `stepBreaching`:
- 48 tears (6 to 0) and 48 repairs (0 to 6), 0 wrong boards.
- 01's own walk check found the way shut at 1 to 6 boards and open at 0, on every barricade.
- In the live map, with boards ignored, nothing else blocks a zombie at any of the 8 openings.
- For the clones I removed `PlayerClip`, because the private test world ignores collision groups. The live-map check used the real groups.

This is now a permanent unit test. `KillAll` awards no points on my side either: I pay only on `ZombieHit` with an attacker.

## Checks and results (first version, in Edit mode)
| Check | Result |
|---|---|
| Compile, all 18 scripts | Pass. Length and hash of each match `src` |
| Unit tests, final code, stand-in harness | 79 run, 0 failed |
| Downed, revive and wipe against 01's real `GameService` state machine | 13 of 13 passed: solo wipe twice, solo self-revive, bled out + leaving while downed + last one down, last standing player leaving, empty server then a newcomer, round cleared as the last player drops |
| Random play, same setup: 60 seeds, 150,000 steps | First run found a bug (below). After the fix: 0 problems over 975 downs, 659 revives, 197 bleed-outs, 292 games, 941 leaves, 448 slow character loads |
| Points | Never negative or fractional in random play. Unit tests cover double triggers and a purchase that yields: charged once |
| Binding to clones of 04's real fixtures | Pass: 8 barricades, 2 doors, 4 wall buys, 4 perks, Lucky Dip, power switch. Run earlier; that code has not changed since |
| Contract check | Pass: tree, `State` defaults, `Notify`, no duplicate names, no prompts left in the map |
| Deliberate faults added to private copies | Most were caught. Four are not: two guards for overlapping character loads in `PlayerLife`, and two harmless redundancies. I did not run random play against them |
| Studio console | Only warnings my tests provoke on purpose, and two errors from my own probe commands |

## Bugs found and fixed
- A character load finishing after its 20 s timeout could leave an Alive player permanently immune, through the spawn ForceField. Fixed, with a regression test.
- A dead old body could be accepted as a successful reload.
- A stray or hung character load could leave a player stuck. Loads now time out and retry every 3 s.
- One player's error could stop the others from being reset. Errors are now isolated per player.

## What exists
**Instances created**
- `ReplicatedStorage.MM_Economy`: `EconomyConfig`, `DownedPose`, `State` (`PowerOn` false, `Zone_Midway` true, `Zone_WheelYard` false, `Zone_BackLot` false), `Remotes.Notify`
- `ServerScriptService.MM_Economy`: `Main`, `Interact`, `Points`, `PlayerLife`, `Barricades`, `Doors`, `WallBuys`, `LuckyDip`, `Perks`, `Power`
- `ServerStorage.MM_Economy.Tests`: `FixtureKit`, `EconomyRules_Test`, `Points_Test`, `PlayerLife_Test`, `Interactables_Test`, `DownedPose_Test`
- `StarterPlayer.StarterPlayerScripts.MM_EconomyClient`
- `StarterPlayer.StarterCharacterScripts.Health` (empty on purpose; it replaces Roblox's default regeneration)

**Changed:** `Players.CharacterAutoLoads`, old value **true**, now **false**.

**Files in `c:\Users\elirc\OneDrive\Pictures\robloxxombie\src\03-economy\`**
- `EconomyConfig.luau`, `DownedPose.luau`, `Interact.luau`, `Points.luau`, `PlayerLife.luau`, `Barricades.luau`, `Doors.luau`, `WallBuys.luau`, `LuckyDip.luau`, `Perks.luau`, `Power.luau`
- `Main.server.luau`, `Health.server.luau`, `MM_EconomyClient.client.luau`, `REPORT.md`
- `Tests\`: `FixtureKit.luau`, `EconomyRules_Test.luau`, `Points_Test.luau`, `PlayerLife_Test.luau`, `Interactables_Test.luau`, `DownedPose_Test.luau`

## DEVIATIONS
**Structure**
1. Extra module `Interact`: shared prompt creation, server checks, purchase lock, `Notify` and fixture binding.
2. `EconomyConfig` has extra values (`Life.TonicMaxHealth`, `Life.RegenTime`, `Life.FastReviveTime`, `PerkOrder`, `SoloSecondActLimit`) and helpers (`perkCost`, `ammoCost`, `priceText`), so the server and client share them.
3. Test fixtures are built in code by `FixtureKit`, not stored, so they never appear in other builders' tag queries.

**Player life**
4. On a new game, players with a working character are healed, stripped of perks and moved to their spawn. Only spectators and broken characters are reloaded.
5. Anyone Downed or Spectating for over 1 s between rounds is revived or respawned, not only at the moment the phase changes. This covers falls during an intermission.
6. Joining during GameOver starts as Spectating.
7. `LifeState` becomes Alive only when the character is ready, and nil when a player leaves.
8. An intermission does not cut a self-revive short.
9. Immunity is an invisible ForceField, `MM_Immunity`. Other ForceFields on characters are removed.
10. `Player.ReplicationFocus` points at the spectator camera part while spectating.
11. The Reset button is replaced: it drops the player out of the world, which counts as bleeding out.
12. A fall is not counted in `Downs`. The three-purchase Second Act limit counts solo purchases only.

**Prompts and messages**
13. Purchase prompts need a 0.25 s hold; the contract gives no value.
14. `Denied` reasons are reused: full ammo gives "AlreadyOwned"; the solo Second Act limit, a missing `WeaponService` or a failed hand-over gives "Busy". Out of reach gives no message.
15. Some prompts show text instead of a price: "Barricade", "Free", "Lucky Dip", "Owned", "Needs power", "Buy ammo".
16. While a Lucky Dip prize waits, other players see no prompt instead of "Busy". `TakePrompt` has an extra `BuyerId` attribute, and a `LuckyDipPreview` model is added to the fixture at runtime.
17. Prompts are hidden while the player is not Alive, and the camera sits 2 studs lower while down.

**Scoring and extras**
18. `Headshots` counts headshot kills only. A headshot kill takes priority over melee for points.
19. Extra client module `DownedPose`, which poses other players' downed characters.
20. Repair continues while the button is held; the contract describes one board per hold.

## Incomplete
- No "sold out" text for Second Act; the player sees the "Busy" message.
- If a revived player's body needs reloading, the "revived" message arrives before the new character does.

## RISKS to test in Play
The lead's first playtest already confirmed purchases, gates, power, perks, the Lucky Dip, repairs, solo self-revive, game over and the new-game reset.
1. **No-death mechanism:** health hits 0, the player goes Downed at 1 health, and the character stays intact. This relies on the disabled Dead state working in a live simulation.
2. **Character loading with `CharacterAutoLoads` = false:** first join, late join, respawn at intermission, and any brief spawn at the template SpawnLocation.
3. **Prompts in first person:** hold F at each fixture. Check that hold events reach the server and the text is correct.
4. **New-game reset:** 500 points, no perks, 6 boards, doors shut, power off, everyone alive.
5. **Two clients:** revive takes 3 s, or 1.5 s with Second Act; also test releasing early, the reviver going down, and the downed player leaving.
6. **Full wipe with two clients,** including one player already spectating.
7. **Reset button** while Alive and while Downed.
8. **Boards and doors:** zombies physically get through at 0 boards, and repaired boards stop them.
9. **Lucky Dip:** lid movement, prize display, and only the buyer able to take it.

## Settings only the user can change
- Section 13, as written: max players 4, avatar type R15, `Workspace.PlayerScriptsUseInputActionSystem` = Enabled.
- Nothing new from me.
