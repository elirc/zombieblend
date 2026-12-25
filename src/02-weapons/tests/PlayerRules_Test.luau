-- Tests for PlayerRules: who may act in each LifeState, and the matching speeds.
return function(t)
	local PlayerRules = require(game:GetService("ReplicatedStorage").MM_Weapons.PlayerRules)
	local expect = t.expect

	-- Only Alive may act; an unknown value counts as not alive.
	t.test("only Alive can act", function()
		expect.equal(PlayerRules.canAct("Alive", false), true)
		for _, life in { "Downed", "SelfReviving", "Spectating", "Nonsense", "" } do
			expect.equal(PlayerRules.canAct(life, true), false)
		end
	end)

	-- The fallback answers only while there is no LifeState at all.
	t.test("fallback applies only without a LifeState", function()
		expect.equal(PlayerRules.canAct(nil, false), false)
		expect.equal(PlayerRules.canAct(nil, true), true)
	end)

	t.test("down means Downed or SelfReviving", function()
		expect.equal(PlayerRules.isDown("Downed"), true)
		expect.equal(PlayerRules.isDown("SelfReviving"), true)
		expect.equal(PlayerRules.isDown("Alive"), false)
		expect.equal(PlayerRules.isDown("Spectating"), false)
		expect.equal(PlayerRules.isDown(nil), false)
	end)

	-- The speeds of ARCHITECTURE.md section 8.3; not being able to act beats aiming and sprinting.
	t.test("speeds match the design", function()
		expect.equal(PlayerRules.speedFor(true, false, false), 14)
		expect.equal(PlayerRules.speedFor(true, false, true), 20)
		expect.equal(PlayerRules.speedFor(true, true, false), 8)
		expect.equal(PlayerRules.speedFor(false, true, true), 0)
		expect.near(PlayerRules.jumpFor(true), 4.5)
		expect.equal(PlayerRules.jumpFor(false), 0)
	end)
end
