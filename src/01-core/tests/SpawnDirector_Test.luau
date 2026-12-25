-- Tests for the pure spawn choices in SpawnDirector and the safe no-op paths of ZombieService.
return function(t)
	local core = game:GetService("ServerScriptService").MM_Core
	local SpawnDirector = require(core.SpawnDirector)
	local ZombieService = require(core.ZombieService)
	local expect = t.expect

	-- Zombies favour barricades near the players.
	t.test("nearer barricades weigh more", function()
		expect.truthy(SpawnDirector.Weight(10, 0) > SpawnDirector.Weight(100, 0))
	end)

	-- Crowded barricades lose weight.
	t.test("crowded barricades weigh less", function()
		expect.truthy(SpawnDirector.Weight(10, 0) > SpawnDirector.Weight(10, 6))
	end)

	-- The roll maps onto the weights in order.
	t.test("pick follows the weights", function()
		expect.equal(SpawnDirector.PickIndex({ 1, 3 }, 0), 1)
		expect.equal(SpawnDirector.PickIndex({ 1, 3 }, 0.24), 1)
		expect.equal(SpawnDirector.PickIndex({ 1, 3 }, 0.26), 2)
		expect.equal(SpawnDirector.PickIndex({ 1, 3 }, 0.999999), 2)
	end)

	-- Nothing to pick is nil, not an error.
	t.test("pick returns nil with no candidates", function()
		expect.equal(SpawnDirector.PickIndex({}, 0.5), nil)
	end)

	-- The start zone needs no economy state.
	t.test("midway is always open", function()
		expect.truthy(SpawnDirector.IsZoneOpen("Midway"))
	end)

	-- Damage on something that is not a live zombie changes nothing.
	t.test("damage on an unknown model is not applied", function()
		local stranger = Instance.new("Model")
		local result = ZombieService.Damage(stranger, 50, nil, { weaponId = "melee", headshot = false, melee = true })
		expect.equal(result.applied, false)
		expect.equal(result.killed, false)
	end)

	-- Parts outside any zombie resolve to nil.
	t.test("a part outside any zombie resolves to nil", function()
		expect.equal(ZombieService.GetZombieFromPart(Instance.new("Part")), nil)
	end)
end
