--!strict
-- GameService: the game state machine (ARCHITECTURE.md section 4.1). Only writer of Phase, Round, GameId
-- and PhaseEndsAt on ReplicatedStorage.MM_Core.State.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")
local Workspace = game:GetService("Workspace")

local RoundConfig = require(ReplicatedStorage.MM_Core.RoundConfig)
local PlayerStates = require(ServerScriptService.MM_Core.PlayerStates)
local SpawnDirector = require(ServerScriptService.MM_Core.SpawnDirector)
local ZombieAI = require(ServerScriptService.MM_Core.ZombieAI)
local ZombieService = require(ServerScriptService.MM_Core.ZombieService)

local GameService = {}

export type Hooks = {
	publish: (name: string, value: any) -> (),
	beginRound: (round: number, players: number) -> (),
	clearZombies: () -> (),
}

-- What the machine needs to know each step.
export type Snapshot = {
	inGame: number, -- players with a LifeState
	alive: number, -- "Alive"
	standing: number, -- "Alive" or "SelfReviving"
	cleared: boolean, -- every zombie of the started round is dead
}

export type Machine = {
	step: (self: Machine, now: number, snapshot: Snapshot) -> (),
}

local TICK = 0.1
local WAIT_FOR_ALIVE_SECONDS = 15
local WIPE_SECONDS = 1

-- The state machine on its own: no services and no clock, so tests can drive it.
function GameService.NewMachine(hooks: Hooks): Machine
	local phase = "Waiting"
	local round = 0
	local gameId = 0
	local endsAt = 0
	local spawning = false -- the round's zombies have been released
	local waitAliveUntil = 0
	local wipedSince: number? = nil

	-- Phase is always written last, so listeners see the other values already in place.
	local function setPhase(newPhase: string, newEndsAt: number)
		phase = newPhase
		endsAt = newEndsAt
		hooks.publish("PhaseEndsAt", newEndsAt)
		hooks.publish("Phase", newPhase)
	end

	local function setRound(newRound: number)
		round = newRound
		hooks.publish("Round", newRound)
	end

	local function newGame(now: number)
		hooks.clearZombies()
		gameId += 1
		hooks.publish("GameId", gameId)
		setRound(0)
		setPhase("Intermission", now + RoundConfig.FirstIntermission)
	end

	local machine = {}

	function machine.step(_self: Machine, now: number, snapshot: Snapshot)
		if snapshot.inGame == 0 then
			if phase ~= "Waiting" then
				hooks.clearZombies()
				setRound(0)
				setPhase("Waiting", 0)
			end
			return
		end

		if phase == "Waiting" then
			newGame(now)
		elseif phase == "Intermission" then
			if now >= endsAt then
				spawning = false
				wipedSince = nil
				waitAliveUntil = now + WAIT_FOR_ALIVE_SECONDS
				setRound(round + 1)
				setPhase("InRound", 0)
			end
		elseif phase == "GameOver" then
			if now >= endsAt then
				newGame(now)
			end
		end

		if phase ~= "InRound" then
			return
		end
		if not spawning then
			if snapshot.alive == 0 and now < waitAliveUntil then
				return
			end
			spawning = true
			hooks.beginRound(round, snapshot.inGame)
			return
		end

		if snapshot.standing > 0 then
			wipedSince = nil
		elseif not wipedSince then
			wipedSince = now
		end
		if wipedSince and now - wipedSince >= WIPE_SECONDS then
			hooks.clearZombies()
			setPhase("GameOver", now + RoundConfig.GameOverTime)
		elseif snapshot.cleared then
			setPhase("Intermission", now + RoundConfig.Intermission)
		end
	end

	return machine
end

local started = false

function GameService.Start()
	if started then
		return
	end
	started = true
	ZombieService.Start()
	SpawnDirector.Start()
	ZombieAI.Start()

	local state = ReplicatedStorage.MM_Core.State
	local machine = GameService.NewMachine({
		publish = function(name, value)
			state:SetAttribute(name, value)
		end,
		beginRound = function(round, players)
			SpawnDirector.Begin(round, players, os.clock())
		end,
		clearZombies = function()
			SpawnDirector.Stop()
			ZombieService.KillAll()
		end,
	})

	local function step()
		PlayerStates.Update(os.clock())
		local inGame, alive, standing = PlayerStates.Count()
		machine:step(Workspace:GetServerTimeNow(), {
			inGame = inGame,
			alive = alive,
			standing = standing,
			cleared = SpawnDirector.IsRoundCleared(),
		})
		SpawnDirector.Step(math.max(1, inGame), os.clock())
	end

	task.spawn(function()
		local lastError = ""
		while true do
			local ok, message = pcall(step)
			if not ok and tostring(message) ~= lastError then
				lastError = tostring(message)
				warn("[MM_Core] Round loop error: " .. lastError)
			end
			task.wait(TICK)
		end
	end)
end

return GameService
