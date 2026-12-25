-- Tests for choosing a zombie's place around its target. Behaviour in a moving pack: src/01-core/tests/offline.
return function(t)
	local ZombieAI = require(game:GetService("ServerScriptService").MM_Core.ZombieAI)
	local expect = t.expect

	local function free(): boolean
		return true
	end

	-- Each zombie goes round to its own side.
	t.test("a zombie takes the side its spread points to", function()
		expect.near(ZombieAI._PickPlace(1, 1, free), 1 + math.pi / 2)
		expect.near(ZombieAI._PickPlace(1, -0.5, free), 1 - math.pi / 4)
		expect.equal(ZombieAI._PickPlace(1, 0, free), 1)
	end)

	-- Blocked on its own side, it tries the other one.
	t.test("a blocked side sends it to the other side", function()
		expect.near(ZombieAI._PickPlace(0, 1, function(angle)
			return angle < 0
		end), -math.pi / 2)
	end)

	-- In a corner it comes straight in.
	t.test("with nothing free it goes straight in", function()
		expect.equal(ZombieAI._PickPlace(2, 1, function()
			return false
		end), 2)
	end)

	-- Walking at a zombie must not push it back.
	t.test("backing away from the target counts as a retreat", function()
		local target = Vector3.new(0, 0, 0)
		expect.equal(ZombieAI._WouldRetreat(Vector3.new(2, 0, 0), target, Vector3.new(3.5, 0, 0), 3.5), true)
		expect.equal(ZombieAI._WouldRetreat(Vector3.new(2, 0, 0), target, Vector3.new(0, 0, 3.5), 3.5), false)
		expect.equal(ZombieAI._WouldRetreat(Vector3.new(6, 0, 0), target, Vector3.new(3.5, 0, 0), 3.5), false)
	end)
end
