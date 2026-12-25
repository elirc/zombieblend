# Builder 01 report: core rounds and zombies

The round loop, spawning, zombie AI, damage and death code, placeholder zombie and skin swap point are built and in Studio. The lead's first playtest ran rounds 1 to 3, break-ins, purchases, going down and restarting. My own checks were in Edit mode or outside Studio, where humanoid physics and animation don't run.

**`src` is ahead of Studio.** Update 3 (the queue for hits) is not installed yet: `HitTurns`, `ZombieAI` and `HitTurns_Test` differ from Studio, and must be installed together. Update 2 is installed and passes its Edit-mode checks. Neither has run in a playtest.

## Update 3: a first-come queue for hits
Attackers on one player now queue. Whoever has waited longest goes next, whatever kind of enemy it is and whatever order the enemies are stepped in. `HitTurns` has new functions: `Ask`, `Reserve`, `Land`, `Finish`, `Forget`, `Sweep`. `NextStrike` and `Begin` are gone.

- **Long wind-ups.** `Ask` gives a landing time at least one wind-up ahead. Quicker attackers may still land before it if they fit, so a boss does not freeze the pack.
- **Dropping out.** An attacker that stops asking, or misses its booked time, loses its place after 0.5 s. `Finish` frees it at once.
- **Area attacks.** The boss queues for its target, then reserves the same time with every other player nearby. That lets a slam jump the queue of those other players; otherwise it could not land on everybody at once.
- **A slam on a player who was just hit** does nothing to that player and full damage to everybody else. It is never delayed or saved up: a blow that hurts after the slam is over looks like a bug, and two hits closer than 0.75 s would break the 1.5 s promise. It rarely comes up: others keep clear of a reserved time, so in the simulation every reserved player was hit. It can happen to someone who runs in from outside the reserve radius, or when two bosses slam together.
- **Leftovers.** Entries of players who are down or gone are cleared within 2 s. A slam already booked on them goes at most 1.5 s after it was due.
- **Zombies.** They give up their place at once when they leave reach, change target, or die. If a blow is put off, the swing is shown again before it lands.

**Simulated fights** (`tests/offline`): the real `ZombieAI` and `HitTurns`, with dogs and a boss running the example code below. 720 fights of 90 s: 1 to 4 dogs, 1 boss, 5 step orders, half of them with server hitches of 0.34 s, 3 seeds. Each cell lists zombie / dog / boss.

| Players | Zombies | Longest wait (s) | Hits per minute | Shortest gap (s) | 100 to 0, median (fastest) |
|---|---|---|---|---|---|
| 1 | 6 | 9.6 / 8.4 / 7.0 | 46 / 18 / 6 | 0.750 | 1.67 (1.52) |
| 1 | 12 | 14.7 / 13.9 / 12.4 | 56 / 11 / 4 | 0.751 | 1.65 (1.52) |
| 1 | 24 | 25.3 / 24.4 / 23.0 | 63 / 6 / 2 | 0.750 | 1.64 (1.54) |
| 2 | 6 | 7.6 / 6.4 / 4.8 | 80 / 33 / 20 | 0.751 | 1.69 (1.53) |
| 2 | 12 | 11.2 / 10.6 / 7.4 | 103 / 22 / 14 | 0.750 | 1.67 (1.52) |
| 2 | 24 | 17.9 / 16.5 / 15.1 | 120 / 12 / 9 | 0.750 | 1.64 (1.53) |
| 3 | 6 | 7.1 / 6.0 / 4.2 | 99 / 43 / 35 | 0.750 | 1.74 (1.54) |
| 3 | 12 | 10.9 / 9.0 / 5.7 | 143 / 31 / 28 | 0.751 | 1.67 (1.52) |
| 3 | 24 | 17.4 / 14.9 / 12.4 | 172 / 19 / 18 | 0.750 | 1.65 (1.51) |
| 4 | 6 | 5.8 / 4.2 / 2.2 | 116 / 47 / 50 | 0.750 | 1.85 (1.52) |
| 4 | 12 | 8.3 / 7.3 / 4.9 | 176 / 36 / 43 | 0.750 | 1.69 (1.52) |
| 4 | 24 | 16.2 / 15.5 / 11.8 | 221 / 23 / 31 | 0.750 | 1.66 (1.54) |

- Waits are long because hits on one player cannot come faster than one per 0.75 s. With 24 zombies, 4 dogs and a boss on one player, the last in line has 28 ahead of it.
- All 23464 slam hits on reserved players landed.
- With everybody stepped every server step, nobody was overtaken by an equal or slower attacker that asked later. It also happened 3 times in one run where dogs were stepped only every 0.15 to 0.2 s. With hitches it happened in about 1% of blows, nearly always a slam, which cannot be put off.
- A blow was put off by more than 0.4 s in 0.2% of cases on a steady server and 1.5% with hitches.
- Zombies only: medians over 6 seeds are 1.61 to 1.62 s for 4, 8 and 12 zombies (1.61 to 1.63 before).
- Cost with 24 attackers on one player: about 0.05 ms per step for all of them together, and 0.2 to 0.3 ms if all 24 had different long wind-ups (Luau command-line tool on this PC).

### Rules for dogs and bosses
1. Pass `os.clock()` as `now` everywhere, because `ZombieAI` does.
2. Step every enemy every server step (0.1 s at most). `Ask` must be called each step while the enemy is ready, in reach and sees the player.
3. When `Ask` returns a time, start the wind-up and land the blow at that time. It is the wind-up from now, or up to about 0.1 s more, so hold the pose or slow the clip a little. Keep the same target until then.
4. Right before damage, check reach and health again, then call `Land`. `nil` means deal the damage now. A time means hold until then and check again; an area attack skips that player instead.
5. Call `Finish(enemy)` after a miss, after every area attack, and when the enemy dies or is removed.
6. **Damage:** the two hardest hits that can reach one player must add up to less than 100. Next to zombies (34) that allows 65 for a boss, or 49 each if two such attackers can meet. Tested: a slam of 65 keeps the 1.5 s, 66 brings it down to 0.78 s.
7. **Wind-ups:** an area attack needs at least 0.75 s, or a player can be hit just before it. Next to dogs with a 0.8 s wind-up, about 1.7 s or more also avoids putting off bites that were already booked.

The simulation runs this exact code.

```lua
local ServerScriptService = game:GetService("ServerScriptService")
local HitTurns = require(ServerScriptService.MM_Core.HitTurns)
local PlayerStates = require(ServerScriptService.MM_Core.PlayerStates)

-- Yours to write: distance(enemy, target) in studs, canHit(enemy, target) (health above 0, in reach, nothing in
-- between) and play(enemy, clipName). A target is an entry of PlayerStates.GetTargets(), or nil.

-- One bite, one player. Call it every server step for every dog.
local BITE_DAMAGE, BITE_WINDUP, BITE_COOLDOWN = 34, 0.8, 1.6

local function stepBite(dog, target, now)
	local ready = target ~= nil and canHit(dog, target)
	if not dog.strikeAt then
		if ready and now >= dog.readyAt then
			dog.strikeAt = HitTurns.Ask(target.player, dog, BITE_WINDUP, now)
			if dog.strikeAt then
				play(dog, "bite")
			end
		else
			HitTurns.Finish(dog) -- out of reach: gives up its place in the queue
		end
	elseif now >= dog.strikeAt then
		if ready then
			local retryAt = HitTurns.Land(target.player, dog, now)
			if retryAt then
				dog.strikeAt = retryAt -- hold the pose until then
				return
			end
			target.humanoid:TakeDamage(BITE_DAMAGE)
		end
		HitTurns.Finish(dog)
		dog.strikeAt = nil
		dog.readyAt = now + BITE_COOLDOWN
	end
end

-- One slam, everybody within SLAM_RADIUS. Call it every server step for the boss.
local SLAM_DAMAGE, SLAM_WINDUP, SLAM_COOLDOWN, SLAM_RADIUS = 60, 1.5, 3, 12
local RESERVE_RADIUS = SLAM_RADIUS + 10 -- also those who could still run into it

local function stepSlam(boss, target, now)
	if not boss.strikeAt then
		if target ~= nil and canHit(boss, target) and now >= boss.readyAt then
			boss.strikeAt = HitTurns.Ask(target.player, boss, SLAM_WINDUP, now)
			if boss.strikeAt then
				play(boss, "slam")
				for _, other in PlayerStates.GetTargets() do -- the target itself as well
					if distance(boss, other) <= RESERVE_RADIUS then
						HitTurns.Reserve(other.player, boss, boss.strikeAt, now)
					end
				end
			end
		else
			HitTurns.Finish(boss)
		end
	elseif now >= boss.strikeAt then
		for _, other in PlayerStates.GetTargets() do
			local caught = other.humanoid.Health > 0 and distance(boss, other) <= SLAM_RADIUS
			if caught and HitTurns.Land(other.player, boss, now) == nil then
				other.humanoid:TakeDamage(SLAM_DAMAGE)
			end
		end
		HitTurns.Finish(boss)
		boss.strikeAt = nil
		boss.readyAt = now + SLAM_COOLDOWN
	end
end

-- When a dog or boss dies or is removed: HitTurns.Finish(enemy)
```

## Update 2: places around the target, hit pacing, step cost
Review of the lead's ring placement and `HitGrace`, tested outside Studio by running the real `ZombieAI` source against a small stand-in for the engine (`tests/offline`). The lead's version failed 16 of 69 checks. The new one passes all 69, on 11 random seeds.

**Problems found in the ring, all fixed**
- A place kept its world direction, so when the target ran to an opening the place could end up outside the fence. Zombies walked out through the gap, and a repair shut them out (38 re-queued in 20 trials).
- A place could be inside or behind a wall the target leaned on, because `Blockcast` ignores what it already touches at the start.
- A place could be over the edge of a stage.
- Zombies backed away from a target that walked at them, and backed out of an opening.
- One stuck moment set a zombie's spread to 0 for good, so stacking would slowly have come back.
- A place chosen for one player was kept when the zombie switched to another.

**Problems found in the grace, all fixed**
- A swing that missed still cost its full cooldown, which locks a pack in step.
- When swings were out of step, two hits could land 0.76 s apart, and two hits were enough to go down.

**How hits work.** All melee hits go through the new module `HitTurns`: hits on one player land at least `HitGrace` apart, even when the server runs late. Update 3 replaced its turn-taking with a queue.

**`AttackDamage` is 34 instead of the contract's 50.** With 50, two hits are enough, so a 1.5 s minimum makes a pack no deadlier than one zombie. `HitGrace` is now worked out from `AttackDamage` and `MinDownSeconds`, so changing the damage keeps the 1.5 s promise.

Median seconds from the first hit to 0 health, player standing still, simulated:

| Zombies | 34 damage (now) | 25 damage | 50 damage | Lead's version (fastest to slowest) |
|---|---|---|---|---|
| 1 | 3.2 | 4.8 | 1.6 | 1.6 (1.6 to 1.8) |
| 2 | 1.7 | 2.2 | 1.6 | 1.6 (0.8 to 1.8) |
| 4 | 1.6 | 1.7 | 1.6 | 1.3 (0.8 to 1.8) |
| 8 | 1.6 | 1.7 | 1.6 | 1.0 (0.9 to 1.8) |

The fastest single result with 34 damage was over 1.5 s in every trial.

**Run clip.** The clip's natural speed is now looked up by animation id, so putting `Zombie_Run` back is one line in `ZombieConfig`. Until then feet slide: the 1.8x limit is about 11% too slow for runners and 32% for sprinters.

**Slow steps: no single cause found by reading.** The AI script is unlikely to be it: 18 zombies cost about 1 ms per AI step in Edit mode, 20 times a second. What I found and changed:
- After any hitch every zombie was due to think in the same step, and they stayed locked together. Thinks are now spread at random, and far zombies think half as often.
- A target nobody can reach caused 19 path searches a second for 12 zombies, each of the slowest kind. Now about 8. At most 3 searches run at once.
- The new place checks add casts: about 148 a second against 55, though they sweep less distance (555 studs against 674). Worst step 22 casts against 14.

Suspects outside the AI step, not measured:
1. Path searches after a board changes. `Barricades` switches `CanCollide` on an anchored part for every board torn or repaired, which probably makes the engine rebuild that part of its walking map. The first search in Edit mode took 4.4 s.
2. Server physics and animation for 12 R15 rigs. Zombies stacked on the player also touch the player's body with every collider; the ring removes that.
3. Each spawn clones the rig, welds up to 15 skin parts and loads 4 animations in one step.

A MicroProfiler capture during a round would settle it.

## What I built
**Studio**
- `ReplicatedStorage.MM_Core`: `State` (six attributes at initial values), `RoundConfig`, `ZombieConfig`
- `ServerScriptService.MM_Core`: `Main`, `HitTurns`, `GameService`, `SpawnDirector`, `ZombieService`, `ZombieAI`, `ZombieVisuals`, `PlayerStates` (extra helper)
- `ServerStorage.MM_Core`:
  - `Signals.ZombieHit`
  - `Assets.ZombieTemplate`, and `Assets.ZombieSkins` (empty)
  - `Tests`: `RoundConfig_Test`, `GameService_Test`, `SpawnDirector_Test`, `ZombieAI_Test`, `HitTurns_Test`, `ZombiePlaces_Test`
- `StarterPlayerScripts.MM_CoreClient`: corpse topple and fade only
- `Workspace.MM_Zombies` (empty)

**Backup**, in `c:\Users\elirc\OneDrive\Pictures\robloxxombie\src\01-core\` (the brief's folder name):
- One `.luau` per script; `Main` and `MM_CoreClient` are saved as `Main.server.luau` and `MM_CoreClient.client.luau`.
- `tests\offline\` runs `ZombieAI` and `HitTurns` without Studio: `python run.py <luau.exe>`, with the official Luau command-line tool.
- `tests\` holds the six test modules, plus `breach_edit_check.luau`, which is not in Studio: its text is run through `execute_luau` in Edit mode.
- `build\setup_tree.luau` rebuilds the tree and template. The saved file was edited after I ran it and has not been re-run in its final form.

## Update: repairs while a zombie is in the opening
Builder 03 found that `ZombieAI` treated a zombie as past the boards at a fixed local Z of 1.2, while the boards stood at about -0.75. A zombie between the two stopped tearing and walked at solid boards until the 8 s stuck check re-queued it.

**The fix, all in `ZombieAI`:**
- The board plane is measured from each barricade's `Boards` parts when a zombie is added. The fixed 1.2 is gone.
- A zombie in front of boards tears them from where it stands. If two others are already tearing, it queues.
- If boards go up around a zombie that is just past their middle, it keeps pushing in and tears as well.
- Whether a player in the opening can be hit no longer depends on where the boards are.
- A zombie that stopped in the opening to hit a player goes back to breaching if boards go up in front of it, or if the player steps out of reach. This was a second way to cause the same stall, not in 03's report.

**The boards moved during this work.** Builder 04 moved them to +0.75 as a workaround for this bug, then they went back to -0.75, where they are now. The fix works with either, so 04's workaround isn't needed.

**Regression check** (`tests/breach_edit_check.luau`): real `ZombieAI` code, copies of all 8 barricades, simplified movement with no physics. Each layout has 640 repairs at 16 depths on both sides of the boards and 104 other cases: player in the opening, player leaving it, zombie led along the fence, repair just after the last board falls, one repair a second.

| Logic | Boards at -0.75 (current) | Boards at +0.75 |
|---|---|---|
| New | 0 of 744 failed | 0 of 744 failed |
| Old (rebuilt in memory) | 342 of 744 failed | 56 of 744 failed |

Not tested: how real physics moves a zombie when a board becomes solid around it. The check covers four outcomes (pushed to the nearer side, always in, always out, held fast).

## Checks and results
All run in Studio in Edit mode after update 2 was installed, before update 3: the installed code, on the real map, with a fake clock, players and economy, and simplified movement.

| Check | Result |
|---|---|
| Compile, all 17 scripts | Pass. Length and checksum of each match `src` |
| `require` on clones of all 9 modules | Pass |
| Unit tests | 42 passed, 0 failed, run with a stand-in harness |
| Repairs while a zombie is in the opening | 0 of 744 failed in each board layout |
| Contract check | Pass: 15 AnimationConstraints, no Motor6D, all 16 parts in group `MM_Zombie` |
| `ZombieVisuals` | Placeholder variants 1-3 pass. Skin branch passes with a fake 15-part skin, offset 0.0000. Run plays the walk clip at 1.8x |
| Path (-305,10,58) to (-420,10,100) | Success, 19 waypoints, 54 ms |
| 16 spawn-to-`Outside` lines | All clear along the real floor |
| Damage rules | Pass: partial, kill, NaN, negative, already dead, `KillAll`, counters |
| Player must be Alive | Pass: no damage while Downed, SelfReviving or Spectating with 15 zombies adjacent; Alive players are hit |
| Pack around one player, 100 to 0 (median) | 3.10 s for 1 zombie, 1.55 for 2, 1.50 for 4, 1.70 for 8. Fastest 1.50 s, never less than 0.75 s between hits |
| AI cost, start zone only | 12 zombies: 0.22 ms per step on average, worst 1.34. 18 zombies: 0.32 ms, worst 1.27. No zombie re-queued in 80 s |
| AI cost, 18 zombies, some behind closed doors | 0.37 to 0.54 ms on average, worst 5.39 |

**Simulated game.** The sequence ran correctly: intermission, round 1 (8 zombies), boards torn, climb in, chase, hit, cleared, round 2, Downed on the third hit, GameOver, new `GameId`. There were never more than 2 tearers per barricade, and a deliberately frozen zombie was re-queued with the count intact.

**Zones.** With zombies and player in the same zone, they reached all 10 test spots with none re-queued. In one test the zones were marked open while the two doors stood closed. Zombies behind the doors were re-queued after 8 s, as designed; in a real game they would not spawn there.

**Animation ids.** All seven in the design are confirmed as Roblox-owned Animation assets whose clip data downloads:

| Slot | Id | Asset name |
|---|---|---|
| Walk | 616168032 | Zombie_Walk |
| Run | 616163682 | Zombie_Run |
| Idle | 616158929 | Zombie_Idle |
| Attack | 522635514 | R15 Sword Slash (0.5 s, right arm only) |
| FallbackWalk | 507777826 | R15Walk |
| FallbackRun | 507767714 | R15Run |
| FallbackIdle | 507766388 | R15Idle |

Not confirmed: that they play on the rig. `AnimationTrack.Length` stayed 0 for all seven in Edit.

## Bugs found and fixed
- `SetStateEnabled` is lost on `Clone()`, so it is now set at each spawn.
- A tearing zombie could hang if a player repaired at the wrong moment.
- A player could plug an opening without being hit.
- Zombies stopped tearing if a player repaired while they were in the opening (see the update above).
- Skins would have sat 0.19 studs too low.
- My check for broken clips could have wrongly dropped the attack animation.

## DEVIATIONS
1. Extra module `ServerScriptService.MM_Core.PlayerStates`: the only place core reads `LifeState`, plus the 20 s fallback.
2. `ZombieService` has extra core-only functions: `_Register`, `_Discard`, `_IsAlive`, `_AliveCount`, `_SetQueued`. The public API is unchanged.
3. `KillAll` does not fire `ZombieHit`, so it awards no points.
4. Paths avoid jumps; a jump path is computed only when no walking route exists. In that case one request does two computations, and the zombie waits 1.2 s instead of 0.6 s.
5. Attack reach is 4.5 studs measured horizontally, with up to 4.5 studs of height difference and a clear line.
6. The rig uses `CreateHumanoidModelFromDescriptionAsync`, because the design's call is deprecated.
7. Optional skin attribute `RigOrigin` (CFrame). Without it, the skin lines up on its feet and must face -Z.
8. Arms are all skin colour and shoes match the trousers, because the engine draws each limb in one colour. The template's built-in face has a static open jaw.
9. `AttackDamage` is 34 (contract: 50), with new values `MinDownSeconds` and `HitGrace`, and a new module `HitTurns`. See update 2.
10. No stored test fixture: a tagged copy in ServerStorage would show up in other builders' tag queries. I used temporary copies and deleted them.

## Assumptions
- Each barricade keeps its boards as parts in its `Boards` folder. Without them the plane falls back to -0.75.
- 03 shows and hides `Board1..6` to match `Boards`. Without 03, boards never become passable and zombies get stuck outside.
- 04's `MapRuntime` registers the collision groups. Otherwise zombies collide with `PlayerClip`.

## RISKS to playtest
1. Animations actually play, and foot speed looks right (playback scaling is an estimate).
2. Zombies physically get through the 7-stud openings, down the M2 stairs, up the stage stair (thin side posts) and past the lighthouse arch.
3. Routes between zones with the doors open. The doors were closed during my checks, so this is untested.
4. The first path took 4.4 s in Edit. I added a warm-up at server start; check that the first zombie doesn't stall.
5. Feel of the new hit pacing: a pack hits a player once per 0.75 s at most, so most of it stands and waits its turn.
6. `MM_CoreClient` has only been compiled.
7. Server network ownership and performance with 18 real zombies, including the slow steps in update 2. The AI step peaks of 28 to 180 ms from my first checks did not come back.
8. Repairing a barricade while a zombie is halfway through it.

**For builder 04:** two clutter crates near (-316, 160) and (-318, 162) block the short way from W2 around the carousel. Zombies going from W2 to the carousel's south side walk about 150 studs instead of 59.

## Settings
No new user-only settings to recommend beyond section 13.
