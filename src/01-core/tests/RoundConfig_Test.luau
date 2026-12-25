-- Tests for ReplicatedStorage.MM_Core.RoundConfig and ZombieConfig against ARCHITECTURE.md section 8.
return function(t)
	local core = game:GetService("ReplicatedStorage").MM_Core
	local RoundConfig = require(core.RoundConfig)
	local ZombieConfig = require(core.ZombieConfig)
	local expect = t.expect

	-- Linear up to round 10.
	t.test("zombie health is linear through round 10", function()
		expect.equal(RoundConfig.zombieHealth(1), 100)
		expect.equal(RoundConfig.zombieHealth(5), 420)
		expect.equal(RoundConfig.zombieHealth(10), 820)
	end)

	-- Ten percent per round after that, rounded.
	t.test("zombie health grows ten percent per round after 10", function()
		expect.equal(RoundConfig.zombieHealth(11), 902)
		expect.equal(RoundConfig.zombieHealth(12), 992)
	end)

	-- Solo totals from the design table.
	t.test("solo zombie totals match the design", function()
		expect.equal(RoundConfig.zombieTotal(1, 1), 8)
		expect.equal(RoundConfig.zombieTotal(5, 1), 18)
		expect.equal(RoundConfig.zombieTotal(10, 1), 31)
	end)

	-- Each extra player adds half the solo amount.
	t.test("zombie totals scale with players", function()
		expect.equal(RoundConfig.zombieTotal(1, 2), 12)
		expect.equal(RoundConfig.zombieTotal(1, 4), 21)
	end)

	-- Late rounds stay finite.
	t.test("zombie totals are capped at 120", function()
		expect.equal(RoundConfig.zombieTotal(200, 4), 120)
	end)

	-- Twelve to eighteen, never above the hard cap.
	t.test("alive cap grows with players up to the hard cap", function()
		expect.equal(RoundConfig.maxAlive(1), 12)
		expect.equal(RoundConfig.maxAlive(2), 14)
		expect.equal(RoundConfig.maxAlive(3), 16)
		expect.equal(RoundConfig.maxAlive(4), 18)
		expect.equal(RoundConfig.maxAlive(12), 18)
	end)

	-- Spawns speed up, with a floor.
	t.test("spawn interval shrinks to a floor of 0.6 s", function()
		expect.near(RoundConfig.spawnInterval(1), 2.08)
		expect.near(RoundConfig.spawnInterval(50), 0.6)
	end)

	-- Rounds 1 and 2 are walkers only.
	t.test("early rounds only walk", function()
		expect.equal(RoundConfig.speedTier(1, 0), "Walk")
		expect.equal(RoundConfig.speedTier(2, 0), "Walk")
	end)

	-- Runners appear in round 3 at 15 percent.
	t.test("runners start in round 3", function()
		expect.equal(RoundConfig.speedTier(3, 0.149), "Run")
		expect.equal(RoundConfig.speedTier(3, 0.151), "Walk")
	end)

	-- Sprinters appear in round 8 at 8 percent and cap at 40 percent.
	t.test("sprinters start in round 8 and cap at 40 percent", function()
		expect.equal(RoundConfig.speedTier(7, 0), "Run")
		expect.equal(RoundConfig.speedTier(8, 0.079), "Sprint")
		expect.equal(RoundConfig.speedTier(8, 0.081), "Run")
		expect.equal(RoundConfig.speedTier(30, 0.399), "Sprint")
		expect.equal(RoundConfig.speedTier(30, 0.401), "Run")
	end)

	-- Some zombies always walk.
	t.test("ten percent keep walking in late rounds", function()
		expect.equal(RoundConfig.speedTier(30, 0.95), "Walk")
	end)

	-- Every tier maps to a speed.
	t.test("every speed tier has a speed", function()
		for _, tier in { "Walk", "Run", "Sprint" } do
			expect.truthy(ZombieConfig.Speeds[tier])
		end
	end)
end
