--!nonstrict
-- Points: balances never go negative, never double-charge, and pay the right amounts.
return function(t)
	local expect = t.expect
	local Kit = require(script.Parent.FixtureKit)("kit")

	local function setup()
		local sandbox = Kit.sandbox()
		return sandbox, sandbox.Points, sandbox:player("Ann")
	end

	t.test("a new player has 500 points and zero stats", function()
		local _, Points, ann = setup()
		expect.equal(Points.Get(ann), 500)
		for _, stat in { "Kills", "Headshots", "Downs", "Revives" } do
			expect.equal(ann:GetAttribute(stat), 0)
		end
	end)

	t.test("spending more than the balance changes nothing", function()
		local _, Points, ann = setup()
		expect.equal(Points.TrySpend(ann, 501, "test"), false)
		expect.equal(Points.Get(ann), 500)
	end)

	t.test("the whole balance can be spent, once", function()
		local _, Points, ann = setup()
		expect.equal(Points.TrySpend(ann, 500, "test"), true)
		expect.equal(Points.Get(ann), 0)
		expect.equal(Points.TrySpend(ann, 500, "test"), false)
		expect.equal(Points.Get(ann), 0)
	end)

	t.test("two spends in a row that do not both fit: only the first passes", function()
		local _, Points, ann = setup()
		expect.equal(Points.TrySpend(ann, 300, "test"), true)
		expect.equal(Points.TrySpend(ann, 300, "test"), false)
		expect.equal(Points.Get(ann), 200)
	end)

	t.test("bad amounts are refused and do not touch the balance", function()
		local _, Points, ann = setup()
		for _, bad in { -100, 0 / 0, math.huge, -math.huge, 10.5, "50" } do
			expect.equal(Points.TrySpend(ann, bad, "test"), false)
		end
		for _, bad in { 0 / 0, math.huge, 10.5, "50" } do
			Points.Add(ann, bad, "test")
		end
		expect.equal(Points.Get(ann), 500)
	end)

	t.test("a negative add stops at zero", function()
		local _, Points, ann = setup()
		Points.Add(ann, -9999, "test")
		expect.equal(Points.Get(ann), 0)
	end)

	t.test("hits and kills pay and count", function()
		local _, Points, ann = setup()
		local kill = { applied = true, killed = true, healthLeft = 0 }
		Points.onZombieHit(ann, nil, { weaponId = "x", headshot = false, melee = false }, { applied = true, killed = false, healthLeft = 5 })
		expect.equal(Points.Get(ann), 510)
		Points.onZombieHit(ann, nil, { weaponId = "x", headshot = true, melee = false }, kill)
		expect.equal(Points.Get(ann), 600)
		Points.onZombieHit(ann, nil, { weaponId = "melee", headshot = false, melee = true }, kill)
		expect.equal(Points.Get(ann), 720)
		expect.equal(ann:GetAttribute("Kills"), 2)
		expect.equal(ann:GetAttribute("Headshots"), 1)
	end)

	t.test("no attacker, or one who left, earns nothing", function()
		local _, Points, ann = setup()
		local kill = { applied = true, killed = true, healthLeft = 0 }
		Points.onZombieHit(nil, nil, { headshot = false, melee = false }, kill)
		ann.Parent = nil
		Points.onZombieHit(ann, nil, { headshot = false, melee = false }, kill)
		expect.equal(Points.Get(ann), 500)
		expect.equal(ann:GetAttribute("Kills"), 0)
	end)
end
