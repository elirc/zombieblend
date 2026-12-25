-- Tests for the queue that paces melee hits. Uses stand-in players, so nobody real is affected.
-- Whole fights with zombies, dogs and a boss: src/01-core/tests/offline.
return function(t)
	local HitTurns = require(game:GetService("ServerScriptService").MM_Core.HitTurns)
	local ZombieConfig = require(game:GetService("ReplicatedStorage").MM_Core.ZombieConfig)
	local expect = t.expect
	local GRACE = ZombieConfig.HitGrace
	local ZOMBIE, DOG, BOSS = 0.35, 0.8, 1.5 -- wind-ups
	local STEP = 0.05

	local function withPlayer(run: (player: any) -> ())
		local player: any = {}
		run(player)
		HitTurns.Forget(player)
	end

	-- Steps the attackers in the order given and returns who landed, in order, and when.
	-- An attacker is { name, windup, from = when it is first ready, untilTime = when it goes silent }.
	local function play(player: any, attackers: { any }, seconds: number): ({ string }, { number })
		local names, times = {}, {}
		for step = 0, math.round(seconds / STEP) do
			local now = 100 + step * STEP
			for _, a in attackers do
				if a.done or now < 100 + (a.from or 0) or now > 100 + (a.untilTime or math.huge) then
					continue
				elseif not a.strikeAt then
					a.strikeAt = HitTurns.Ask(player, a, a.windup, now)
				elseif now >= a.strikeAt then
					a.strikeAt = HitTurns.Land(player, a, now)
					if not a.strikeAt then
						a.done = true
						table.insert(names, a.name)
						table.insert(times, now)
					end
				end
			end
		end
		return names, times
	end

	-- The promise to the player: 1.5 s from the first hit to the last, whatever the damage is tuned to.
	t.test("a full health bar lasts at least 1.5 s", function()
		local hits = math.ceil(100 / ZombieConfig.AttackDamage)
		expect.truthy(hits >= 2)
		expect.truthy((hits - 1) * GRACE >= 1.5 - 1e-6)
	end)

	-- Whatever happens before, two hits never land closer than the grace.
	t.test("a hit that comes too soon is put off, not lost", function()
		withPlayer(function(player)
			expect.equal(HitTurns.Land(player, "a", 20), nil)
			local retryAt = HitTurns.Land(player, "b", 20.1)
			expect.equal(retryAt, 20 + GRACE)
			expect.equal(HitTurns.Land(player, "b", retryAt :: number), nil)
		end)
	end)

	-- Longest wait first, whatever the enemy and whoever is stepped first.
	t.test("attackers land in the order they asked, not in the order they are stepped", function()
		for _, backwards in { false, true } do
			withPlayer(function(player)
				local attackers = {
					{ name = "zombie", windup = ZOMBIE, from = 0 },
					{ name = "dog", windup = DOG, from = 0.1 },
					{ name = "boss", windup = BOSS, from = 0.2 },
					{ name = "late zombie", windup = ZOMBIE, from = 0.3 },
				}
				if backwards then
					attackers = { attackers[4], attackers[3], attackers[2], attackers[1] }
				end
				local names = play(player, attackers, 6)
				expect.equal(table.concat(names, ", "), "zombie, dog, boss, late zombie")
			end)
		end
	end)

	-- A boss that winds up does not freeze the pack.
	t.test("a quick attacker may land before a long wind-up ends", function()
		withPlayer(function(player)
			local names, times = play(player, {
				{ name = "boss", windup = 2, from = 0 },
				{ name = "zombie", windup = ZOMBIE, from = 0.1 },
			}, 4)
			expect.equal(table.concat(names, ", "), "zombie, boss")
			expect.truthy(times[2] - times[1] >= GRACE - 1e-6)
			expect.truthy(times[2] <= 102.1 + STEP)
		end)
	end)

	-- Dead, gone or distracted attackers do not block anybody.
	t.test("an attacker that goes silent loses its place by itself", function()
		-- Silent while waiting for its turn, and silent in its wind-up. The next one starts half a second later.
		for _, case in { { silentAt = 0.6, latest = 101.55 }, { silentAt = 0.75, latest = 102.1 } } do
			withPlayer(function(player)
				play(player, { { name = "first", windup = ZOMBIE, from = 0 } }, 0.5) -- lands at 100.35
				local names, times = play(player, {
					{ name = "silent", windup = ZOMBIE, from = 0.5, untilTime = case.silentAt },
					{ name = "next", windup = ZOMBIE, from = 0.55 },
				}, 4)
				expect.equal(table.concat(names, ", "), "next")
				expect.truthy(times[1] <= case.latest + 1e-6)
			end)
		end
	end)

	t.test("Finish frees the place at once, with every player", function()
		withPlayer(function(first)
			withPlayer(function(second)
				HitTurns.Reserve(first, "boss", 31, 30)
				HitTurns.Reserve(second, "boss", 31, 30)
				expect.equal(HitTurns.Ask(first, "a", 1, 30), nil)
				HitTurns.Finish("boss")
				expect.equal(HitTurns.Ask(first, "a", 1, 30), 31)
				expect.equal(HitTurns.Ask(second, "b", 1, 30), 31)
			end)
		end)
	end)

	-- Teammates are paced separately.
	t.test("players do not share turns", function()
		withPlayer(function(first)
			withPlayer(function(second)
				expect.equal(HitTurns.Ask(first, "a", ZOMBIE, 50), 50 + ZOMBIE)
				expect.equal(HitTurns.Ask(second, "b", ZOMBIE, 50), 50 + ZOMBIE)
			end)
		end)
	end)

	-- One slam, two players: a hit on one changes nothing for the other.
	t.test("an area attack skips only the player who was just hit", function()
		withPlayer(function(first)
			withPlayer(function(second)
				HitTurns.Reserve(first, "boss", 61.5, 60)
				expect.equal(HitTurns.Land(second, "zombie", 61.2), nil) -- not reserved: walked into the slam
				expect.equal(HitTurns.Land(first, "boss", 61.5), nil)
				expect.truthy(HitTurns.Land(second, "boss", 61.5) ~= nil)
				HitTurns.Finish("boss")
			end)
		end)
	end)

	-- Once reserved, nobody can get in the way of a slam.
	t.test("others keep clear of a reserved slam", function()
		withPlayer(function(player)
			local strikeAt = HitTurns.Ask(player, "zombie", ZOMBIE, 70) :: number
			HitTurns.Reserve(player, "boss", 71, 70)
			local retryAt = HitTurns.Land(player, "zombie", strikeAt)
			expect.equal(retryAt, 71 + GRACE)
			expect.equal(HitTurns.Land(player, "boss", 71), nil)
			expect.equal(HitTurns.Land(player, "zombie", retryAt :: number), nil)
		end)
	end)
end
