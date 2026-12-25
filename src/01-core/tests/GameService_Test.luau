-- Tests for the GameService state machine (ARCHITECTURE.md section 4.1), driven with a fake clock.
return function(t)
	local GameService = require(game:GetService("ServerScriptService").MM_Core.GameService)
	local expect = t.expect

	-- A machine plus a log of everything it published and called.
	local function setup()
		local world = { state = {}, log = {}, rounds = {}, clears = 0 }
		world.machine = GameService.NewMachine({
			publish = function(name, value)
				world.state[name] = value
				table.insert(world.log, name)
			end,
			beginRound = function(round, players)
				table.insert(world.rounds, { round = round, players = players })
			end,
			clearZombies = function()
				world.clears += 1
			end,
		})
		function world.step(now, inGame, alive, standing, cleared)
			world.machine:step(now, { inGame = inGame, alive = alive, standing = standing or alive, cleared = cleared or false })
		end
		return world
	end

	-- Nobody ready means nothing starts.
	t.test("stays waiting while nobody is in the game", function()
		local world = setup()
		world.step(0, 0, 0)
		expect.equal(#world.log, 0)
	end)

	-- GameId must be visible before Phase changes.
	t.test("new game publishes GameId before Phase and waits 12 s", function()
		local world = setup()
		world.step(100, 1, 1)
		expect.equal(world.state.GameId, 1)
		expect.equal(world.state.Round, 0)
		expect.equal(world.state.Phase, "Intermission")
		expect.equal(world.state.PhaseEndsAt, 112)
		expect.truthy(table.find(world.log, "GameId") < table.find(world.log, "Phase"))
		expect.equal(world.log[#world.log], "Phase")
	end)

	-- The round starts when the intermission ends.
	t.test("round 1 starts after the first intermission", function()
		local world = setup()
		world.step(0, 2, 2)
		world.step(11.9, 2, 2)
		expect.equal(world.state.Phase, "Intermission")
		world.step(12, 2, 2)
		expect.equal(world.state.Phase, "InRound")
		expect.equal(world.state.Round, 1)
		expect.equal(world.state.PhaseEndsAt, 0)
		expect.deepEqual(world.rounds, { { round = 1, players = 2 } })
	end)

	-- Spawning waits for an Alive player, but not forever.
	t.test("spawning waits at most 15 s for an alive player", function()
		local world = setup()
		world.step(0, 1, 0)
		world.step(12, 1, 0)
		world.step(26.9, 1, 0)
		expect.equal(#world.rounds, 0)
		expect.equal(world.state.Phase, "InRound")
		world.step(27, 1, 0)
		expect.equal(#world.rounds, 1)
	end)

	-- Clearing the round leads to a 10 s intermission in the same game.
	t.test("cleared round goes to a 10 s intermission and then the next round", function()
		local world = setup()
		world.step(0, 1, 1)
		world.step(12, 1, 1)
		world.step(60, 1, 1, 1, true)
		expect.equal(world.state.Phase, "Intermission")
		expect.equal(world.state.PhaseEndsAt, 70)
		expect.equal(world.state.GameId, 1)
		world.step(70, 1, 1, 1, true)
		expect.equal(world.state.Round, 2)
		expect.equal(#world.rounds, 2)
	end)

	-- A wipe needs a full second, and one standing player resets it.
	t.test("wipe needs one continuous second with nobody standing", function()
		local world = setup()
		world.step(0, 1, 1)
		world.step(12, 1, 1)
		world.step(20, 1, 0, 0)
		world.step(20.9, 1, 0, 0)
		world.step(20.95, 1, 1, 1)
		world.step(21.5, 1, 0, 0)
		expect.equal(world.state.Phase, "InRound")
		world.step(22.5, 1, 0, 0)
		expect.equal(world.state.Phase, "GameOver")
		expect.equal(world.state.PhaseEndsAt, 34.5)
	end)

	-- SelfReviving counts as standing.
	t.test("a self-reviving player prevents the wipe", function()
		local world = setup()
		world.step(0, 1, 1)
		world.step(12, 1, 1)
		world.step(20, 1, 0, 1)
		world.step(25, 1, 0, 1)
		expect.equal(world.state.Phase, "InRound")
	end)

	-- Game over clears zombies, then a fresh game starts at round 0.
	t.test("game over clears zombies and restarts with a new GameId", function()
		local world = setup()
		world.step(0, 1, 1)
		world.step(12, 1, 1)
		local clearsBefore = world.clears
		world.step(20, 1, 0, 0)
		world.step(21, 1, 0, 0)
		expect.equal(world.clears, clearsBefore + 1)
		world.step(32.9, 1, 0, 0)
		expect.equal(world.state.GameId, 1)
		world.step(33, 1, 0, 0)
		expect.equal(world.state.GameId, 2)
		expect.equal(world.state.Round, 0)
		expect.equal(world.state.Phase, "Intermission")
	end)

	-- Everyone leaving returns to Waiting from any phase.
	t.test("everyone leaving returns to waiting", function()
		local world = setup()
		world.step(0, 1, 1)
		world.step(12, 1, 1)
		world.step(13, 0, 0)
		expect.equal(world.state.Phase, "Waiting")
		expect.equal(world.state.Round, 0)
		expect.equal(world.state.PhaseEndsAt, 0)
		world.step(14, 1, 1)
		expect.equal(world.state.GameId, 2)
	end)
end
