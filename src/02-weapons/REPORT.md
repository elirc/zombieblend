# Builder 02 report: weapons, combat, movement, input

All seven weapons, server-checked combat, client prediction, viewmodel, effects, movement and input are built and in Studio. The lead's first playtest confirmed firing, automatic fire, aiming, sprint, switching, reload and auto-reload with real input.

**`src` and Studio match** (30 scripts). The two follow-ups below, the melee wall check and the downed-player fix, are installed in Edit mode but have not been playtested.

## Follow-up: melee wall check (installed, not playtested)
A swing now needs a clear line to the zombie, by the same rule as a bullet (`BulletCast`).

**How it works**
- `BulletCast.swingReaches` (new function) casts from the player's upper chest (root +1.0) and eyes (root +1.5) to the middle and both sides of the zombie's torso, and to its head. One clear line is enough.
- The server refuses a blocked swing. The client uses the same function to choose its target, so a nearer zombie behind a wall is skipped for one that can be reached.
- Zombies, characters and invisible walls never block a swing.

**Why more lines than chest to torso and head**
- Eyes: with the top board gone, chest-only swings landed in about 10% of positions where bullets landed in 95%.
- Upper chest, not mid chest: at root +0.5 the line slipped through a crack between full boards that no bullet could use.
- Torso sides: a zombie half hidden by a window post, about 40% in view, could not be hit.

**Do shots and swings pass through boards?** Raised boards stop both. Torn boards stop neither.

| Boards up | Positions tried | Some bullet hits | Swing hits | Swing hits but no bullet found | Bullet only |
|---|---|---|---|---|---|
| 0 | 1440 | 1440 | 1440 | 0 | 0 |
| 4 | 1440 | 1440 | 1440 | 0 | 0 |
| 5 | 1440 | 1352 | 1144 | 0 | 208 |
| 6 | 1440 | 946 | 720 | 8 | 234 |

- Measured on copies of all 8 barricades, with the zombie at most 1 stud to the side of the player.
- With all 6 boards up, the window is not sealed. Boards 5 and 6 tilt opposite ways, which leaves a wedge-shaped gap at eye level on the player's right, seen from inside. Shots and swings both pass there. On the left both are stopped.
- In the "Bullet only" cases about 3 to 4% of the zombie is in view. A careful shot hits it; a swing does not.

**On the rest of the map:** 1440 random standing pairs at 24 places. 1413 could be hit by a bullet and 1408 by a swing; the 5 missed swings had about 6% of the zombie in view.

**For builder 04, not changed by me**
- To seal a full barricade, change the height or tilt of boards 5 and 6.
- Both closed gates have a crack 0.05 studs wide between the leaves, above the chain. Bullets and swings pass it only when lined up almost exactly: 9 of 2000 random positions let some bullet through and none let a swing through. Leaves 6.0 wide instead of 5.95 would close it.

**Installed:** changed `BulletCast`, `CombatCore`, `WeaponService`, `MM_WeaponsClient.Combat`, and tests `CombatCore_Test` and `ClientDowned_Test`; new test `MeleeReach_Test`. Before installing, all 29 of my scripts in Studio matched the previous version.

**Checks in Studio, Edit mode, after installing**
- All 30 scripts compile and match `src`.
- Unit tests: 91 passed, 0 failed.
- Real client `Combat`, real server and 01's `ZombieService` together, with copies of the real gates and a barricade: 56 passed, 0 failed. My first run of this had 6 failures, all from testing exactly on the gate crack above; the final run tests each gate at four other positions.
- 240 random swings at 3 to 6 boards: 195 shown as hits, none of them refused by the server.

## Follow-up: downed players (installed, not playtested)
**Problem:** a downed player kept speed 14 and could move.

**Cause:** partly known. The client already set speed 0, but that never reaches the server, so the server's copy stayed at 14. I found nothing in `src` that explains the player really moving.

**Changes**
- `PlayerRules` (new, shared): one rule for who can act, and all speeds. Client and server both use it.
- `MovementLock` (new, server): sets speed and jump to 0 when not Alive and back to 14 and 4.5 when Alive. While Downed or SelfReviving it also checks position every 0.2 s and puts the body back if it strays: over 12 studs in the first second, over 4 after that. Sideways only.
- `WeaponService`: calls `MovementLock` on every `LifeState` change and new character.
- Client `Movement`: also turns the Jumping state off while not Alive.
- Client `HoldPose`: the raised-arm animation stops while down, so it does not fight 03's `DownedPose`.
- Client `Combat`: leftover recoil is cleared while down. `Start` now takes the player and remotes, and `MM_WeaponsClient` runs `Combat.Step`, so tests can drive it.
- No clash with 03's `DownedPose`: both use the contract's `LifeState` values. It poses only other players' joints and never writes `WalkSpeed`, `JumpHeight` or `HipHeight`. Mine never writes `CameraOffset`.

**Installed as one set**
- New: `ReplicatedStorage.MM_Weapons.PlayerRules`, `ServerScriptService.MM_Weapons.MovementLock`, and tests `PlayerRules_Test`, `MovementLock_Test`, `ClientDowned_Test`
- Changed: `WeaponService`, `MM_WeaponsClient`, its children `Combat`, `Movement`, `HoldPose`, and test `CombatCore_Test`
- Before installing, all 24 of my scripts in Studio still matched the first delivery.

**Checks in Studio, Edit mode, right after that install**
- All 29 scripts compile and match `src`.
- Unit tests: 81 passed, 0 failed.
- Installed `WeaponService` and `MovementLock` with 01's `ZombieService`, real rigs, a fake player and a fake clock: 14 passed, 0 failed. Includes a downed player who keeps walking.
- Earlier, outside Studio: I put 10 bugs back on purpose and 9 made a test fail. The tenth removed a backup check in `MovementLock` that another line already covers.

My calls match builder 01's real `ZombieService`: I ran its live source with my real server code (check 4). `KillAll` awards no points and sends no hit confirm on my side either.

## Checks and results
These are from the first delivery, before both follow-ups above.

| # | Check | Result |
|---|---|---|
| 1 | Compile, all 24 scripts | Pass. Length and hash of each match `src` |
| 2 | Unit tests, current source, stand-in harness | 64 passed, 0 failed |
| 3 | Contract check: actions, remotes, `ClientState`, models, flags, StarterPlayer, duplicate names | 177 checks, 0 failed; all four attachments on all seven models. An earlier 351-check run also covered config values, keycodes, welds and lengths, 0 failed; those are unchanged since |
| 4 | Server wiring: real `WeaponService`, `CombatCore`, `BulletCast` and 01's `ZombieService`, a clone of 01's zombie, fake players, remotes and clock | 35 of 37 passed. The 2 failures were wrong expectations in my check, not code faults; the lead confirmed this |
| 5 | Client modules with real `CombatCore` and a simulated 30-80 ms network | First run: 1 failure and a crash (see Bugs). Second run: 0 failed. No game code changed between that run and the first delivery |
| 6 | Rattler on a simulated 80-200 ms link | 24 shots fired, 1 rejected; client and server ammo agreed afterwards |
| 7 | Screenshots | Line-up of seven reads clearly. First-person views checked: pistol hip and aim, AR hip and aim, LMG aim, SMG hip. The other views were not looked at |

**The 2 failures in check 4**
- I expected a pistol body shot to leave 80 health from 100. It left 75, which is correct: the contract's damage is 25.
- I expected `ZombiesAlive` to change on `_Register`. 01 publishes it from `_SetQueued` instead.

**What check 4 covered:** head, body and killing shots; `ZombieHit` arguments; hit confirms; bullets passing corpses; forged hits on corpses; melee; `KillAll`; `GiveWeapon`, `HasWeapon` and `RefillAmmo`; downed and revive; loadout reset on a new `GameId` and on Spectating to Alive; a player leaving; and running without `ZombieService` or `LifeState`.

I also read 03's and 05's code that uses my API, events, `ClientState` and touch buttons. Names and fields match. That was reading only, not a run together.

## Bugs found and fixed
- Bullets stopped at invisible colliding walls. The engine ignores `CanQuery = false` while `CanCollide = true`, so section 7's assumption is wrong for those parts. `BulletCast` now skips them on client and server.
- Melee had an unnecessary Workspace check that crashed the first client run. Removed.
- A test used a Call of Duty weapon name as an unknown id. Renamed.

## DEVIATIONS
1. **Fire rate:** tolerance is the larger of 15% of the interval or 0.1 s, because 15% on the 720 RPM Rattler is only 12.5 ms. Sustained rate is capped at exactly the weapon's RPM.
2. **Shotgun:** pellets are summed into one `Damage` call, so one `ZombieHit` and one hit reward per zombie per trigger pull. It counts as a headshot if at least half the pellets on that zombie hit the head.
3. **`Sync`** has an extra field `acked`, used for prediction, and is also sent when a reload or switch is refused.
4. **Extra modules** in `ReplicatedStorage.MM_Weapons`: `WeaponMath`, `WeaponModels`, `BulletCast`, `PlayerRules`. Extra attribute there: `LifeStateFallback`, set only if no player gets a `LifeState` within 20 s.
5. **Extra server checks:**
   - A hit must lie within 1 stud of its own ray, and `part` requires `pos`.
   - An origin over 3 studs from the head needs line of sight.
   - Equipping takes 0.3 s, and the old weapon's cooldown carries over a switch.
   - A shot in the last 0.15 s of a reload completes the reload.
6. **Invisible colliding walls:** `BulletCast` skips parts with `CanQuery = false`.
7. **Movement:** hip spread is x1.3 while moving. `JumpHeight` is 0 and the Jumping state is off when not Alive. The server sets speeds as well as the client, and holds downed players in place. Gamepad sprint is click-to-toggle.
8. **Ammo and slots:** `RefillAmmo` fills magazine and reserve. Loadout and `Sync` always have two slots, `""` when empty.
9. **Models:** each asset's `Handle` is anchored so clones stay put; the held copy unanchors itself. The viewmodel adds four placeholder arm parts.
10. **`ReloadEnd`** also fires when a reload is cancelled.

## Playtest steps
Tests A to D: solo, press Play and wait for `ReplicatedStorage.MM_Core.State` attribute `Phase` to be `InRound`. Run snippets in the command bar or `execute_luau`, in the datamodel named.

**A. Going down stops you**
1. Hold W and Shift so you are sprinting.
2. Server: `game.Players:GetPlayers()[1].Character.Humanoid:TakeDamage(1000)`
3. Run on **both** Server and Client: `local h = game.Players:GetPlayers()[1].Character.Humanoid print(h.WalkSpeed, h.JumpHeight)`. Expect `0 0` on both.
4. Try WASD, Shift, Space, click, right-click, R, Q and V. Expect no movement, no hop, no weapon on screen, no shots and no sounds. Looking around still works.
5. Expect no visible snap backwards as you stop. Repeat once while jumping.
6. Without Second Act this ends in Game Over after about 1 s, and a new game starts about 12 s later. Expect `WalkSpeed` 14 and working controls then.

**B. Self-revive**
1. Server: `game.Players:GetPlayers()[1]:SetAttribute("Perk_SecondAct", true)`, then the `TakeDamage` line from A.
2. Expect `LifeState` `SelfReviving` and the same frozen controls for 6 s.
3. Then expect `WalkSpeed` 14 on both sides, and sprint, jump, fire, reload, switch and melee all working.
4. Hold the mouse button with an automatic weapon while getting up. Firing should start only once the weapon is drawn.

**C. The server stops a cheater**
1. Go down as in B.
2. Client: `game:GetService("RunService"):UnbindFromRenderStep("MM_WeaponsClient") game.Players.LocalPlayer.Character.Humanoid.WalkSpeed = 14`
3. Walk. Expect to be pulled back each time you get more than about 4 studs away (12 in the first second).
4. Stop the playtest afterwards, because this breaks the weapons client on purpose.

**D. Melee**
1. Wait until a zombie's `State` attribute is `Chasing`.
2. Client:
```lua
game.ReplicatedStorage.MM_Weapons.ClientEvents.WeaponEvent.Event:Connect(function(n, d)
	if n == "Melee" or n == "Hit" then print("CLIENT", n, d.hit, d.killed) end
end)
```
3. Server, then press V within about a second:
```lua
local root = game.Players:GetPlayers()[1].Character.HumanoidRootPart
for _, z in game:GetService("CollectionService"):GetTagged("MM_Zombie") do
	if z:GetAttribute("State") == "Chasing" then
		game.ServerStorage.MM_Core.Signals.ZombieHit.Event:Once(function(_, _, info, result)
			print("SERVER", info.weaponId, info.melee, result.killed, result.healthLeft)
		end)
		z:PivotTo(root.CFrame * CFrame.new(0, 0, -5.5) * CFrame.Angles(0, math.pi, 0))
		break
	end
end
```
4. In round 1 expect `CLIENT Melee true nil`, `SERVER melee true true 0` and `CLIENT Hit nil true`. In round 2 the first hit leaves 60 health.
5. If it fails:
   - No `Melee` line: input, or you are not Alive.
   - `Melee false`: the client can't see the zombie's tag, it is over 6.5 studs away, or something solid is in the way.
   - `Melee true` but no `SERVER` line: the server refused the facing, the range or the line to the zombie.
   - `SERVER` but no `Hit`: the hit confirm message.
6. Closed gate: stand about 2.5 studs from it, clearly left or right of the middle, facing it. Repeat step 3, which puts the zombie on the far side. Expect `CLIENT Melee false` and no `SERVER` line. Shooting should not hit either.
7. Barricade: stand about 2.5 studs inside the window, facing out, and set the boards on the server with `workspace.MM_Map.Barricades.Barricade_M1:SetAttribute("Boards", 6)`. Then repeat step 3.
   - 6 boards, left half of the window: no hit. Right half: it may hit through the gap, and so does a shot.
   - 5 boards: usually a hit.
   - 0 boards: always a hit.
8. In normal play, watch for swings that miss a zombie you can clearly see. That is the failure to look for.

**E. Two players** (Test tab, 2 players)
1. Put one player down with the `TakeDamage` line, using that player's name.
2. On the other screen, expect the downed player to sink into the sitting pose and stay there, with the gun still in the right hand and the right arm not raised.
3. Revive them. Expect them to stand, raise the right arm with the gun, and move normally.

## Other risks to playtest
1. The downed-player follow-up, on both client and server (steps A to C and E).
2. Melee on a real zombie, in the open and at gates and barricades (step D). The wall check was tested on still zombies with no lag.
3. Gamepad and touch input, and typing in chat not shooting.
4. Third-person weapon attach, the raised-arm pose (stock animation 507768375), and your own held weapon staying hidden in first person.
5. Hit tolerances with real lag and moving zombies.
6. The no-`LifeState` fallback on a real server.
7. The mouse icon may sit over the crosshair: nobody's `src` set `MouseIconEnabled` when I checked.
8. Raised boards stop bullets and swings. Check that fighting through the gaps feels right.
9. Hits deal no damage until `ZombieService` loads (I wait up to 10 s per step at server start).

## Settings only the user can change
- Recommended now: `Workspace.PlayerScriptsUseInputActionSystem = Enabled` (scripts cannot read it, so its current value is unknown), max players 4, avatar type R15.
- Later: Server Authority and the Character Controller Library.

## StarterPlayer values
| Property | Old | New |
|---|---|---|
| CameraMode | Classic | LockFirstPerson |
| EnableMouseLockOption | true | false |
| CharacterWalkSpeed | 16 | 14 |
| CharacterUseJumpPower | false | false |
| CharacterJumpHeight | 7.2 | 4.5 |

## Instances created (first delivery; the follow-up adds the new ones listed above)
- `ReplicatedStorage.MM_Weapons`
  - Modules: `WeaponConfig`, `WeaponMath`, `WeaponModels`, `BulletCast`
  - `ClientState` (9 attributes)
  - `Inputs.PlayContext`: `Fire`, `Aim`, `Reload`, `SwitchWeapon`, `Melee`, `Sprint`, each with `KeyboardBinding` and `GamepadBinding`
  - `Remotes`: `Fire`, `Reload`, `Switch`, `Melee`, `Sync`, `ShotFx`, `HitConfirm`
  - `ClientEvents.WeaponEvent`
  - `Assets`: `ticket_puncher`, `midway_carbine`, `rattler_smg`, `ringmaster_12`, `coaster_ar`, `calliope_lmg`, `high_striker`
- `ServerScriptService.MM_Weapons`: `Main`, `WeaponService`, `CombatCore`, `LoadoutState`, `ShotRules`, `ThirdPersonWeapon`
- `ServerStorage.MM_Weapons.Tests`: `WeaponConfig_Test`, `ShotRules_Test`, `CombatCore_Test`, `ClientLoadout_Test`, `WeaponService_Test`
- `StarterPlayer.StarterPlayerScripts.MM_WeaponsClient`, with child modules `Combat`, `Effects`, `HoldPose`, `HudState`, `Input`, `Loadout`, `Movement`, `Viewmodel`
- `Workspace.MM_Fx` (empty)

To swap in a Blender weapon, replace the contents of that asset's `Visual`; `WeaponModels` handles welds and collision flags.

## Files in `c:\Users\elirc\OneDrive\Pictures\robloxxombie\src\02-weapons\`
- `shared\`: `WeaponConfig.luau`, `WeaponMath.luau`, `WeaponModels.luau`, `BulletCast.luau`, `PlayerRules.luau`
- `server\`: `Main.server.luau`, `WeaponService.luau`, `CombatCore.luau`, `LoadoutState.luau`, `ShotRules.luau`, `ThirdPersonWeapon.luau`, `MovementLock.luau`
- `client\`: `MM_WeaponsClient.client.luau`, `Combat.luau`, `Effects.luau`, `HoldPose.luau`, `HudState.luau`, `Input.luau`, `Loadout.luau`, `Movement.luau`, `Viewmodel.luau`
- `tests\`: the nine test modules
- `build\`: `01-Setup.luau`, `02-Assets.luau` (rebuild the tree and placeholder models)
- `REPORT.md`
