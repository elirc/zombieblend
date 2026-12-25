-- Tests for MovementLock: server-side speeds, and holding a downed character in place.
return function(t)
	local MovementLock = require(game:GetService("ServerScriptService").MM_Weapons.MovementLock)
	local expect = t.expect

	t.test("sets speeds for both states", function()
		local humanoid = { WalkSpeed = 20, JumpHeight = 4.5 }
		MovementLock.setSpeeds(humanoid :: any, false)
		expect.equal(humanoid.WalkSpeed, 0)
		expect.equal(humanoid.JumpHeight, 0)
		MovementLock.setSpeeds(humanoid :: any, true)
		expect.equal(humanoid.WalkSpeed, 14)
		expect.near(humanoid.JumpHeight, 4.5)
	end)

	-- Sprint momentum and lag right after going down are not punished; the body is held where it stops.
	t.test("lets the player come to rest", function()
		local hold = MovementLock.newHold(Vector3.new(0, 3, 0), 100)
		expect.equal(MovementLock.check(hold, Vector3.new(6, 3, 0), 100.4), nil)
		expect.equal(MovementLock.check(hold, Vector3.new(8, 3, 0), 101), nil)
		expect.equal(hold.position, Vector3.new(8, 3, 0))
		expect.equal(MovementLock.check(hold, Vector3.new(8, 3, 3), 110), nil)
	end)

	-- Walking off is undone, both while settling and afterwards.
	t.test("puts a wandering body back", function()
		local start = Vector3.new(0, 3, 0)
		local early = MovementLock.newHold(start, 100)
		expect.equal(MovementLock.check(early, Vector3.new(13, 3, 0), 100.6), start)
		local late = MovementLock.newHold(start, 100)
		expect.equal(MovementLock.check(late, start, 101), nil)
		expect.equal(MovementLock.check(late, Vector3.new(0, 3, 5), 102), start)
	end)

	-- Creeping in small steps gains nothing, because the hold does not follow the body.
	t.test("creeping does not move the hold", function()
		local hold = MovementLock.newHold(Vector3.zero, 100)
		MovementLock.check(hold, Vector3.zero, 101)
		for step = 1, 4 do
			expect.equal(MovementLock.check(hold, Vector3.new(step, 0, 0), 101 + step), nil)
		end
		expect.equal(MovementLock.check(hold, Vector3.new(5, 0, 0), 106), Vector3.zero)
	end)

	-- A fall or a lower stance changes only the height.
	t.test("ignores height", function()
		local hold = MovementLock.newHold(Vector3.new(0, 3, 0), 100)
		expect.equal(MovementLock.check(hold, Vector3.new(0, 1, 0), 101), nil)
		expect.equal(MovementLock.check(hold, Vector3.new(0, -400, 0), 102), nil)
	end)
end
