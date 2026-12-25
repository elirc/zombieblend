--!strict
-- RoundConfig: round pacing constants and pure formulas (ARCHITECTURE.md section 8.1).

local RoundConfig = {}

RoundConfig.FirstIntermission = 12
RoundConfig.Intermission = 10
RoundConfig.GameOverTime = 12
RoundConfig.HardMaxAlive = 18

local MAX_ZOMBIES_PER_ROUND = 120
local LINEAR_ROUNDS = 10

-- 100 + 80 per round up to round 10, then x1.1 per round.
function RoundConfig.zombieHealth(round: number): number
	local r = math.max(1, math.floor(round))
	if r <= LINEAR_ROUNDS then
		return 100 + 80 * (r - 1)
	end
	local base = 100 + 80 * (LINEAR_ROUNDS - 1)
	return math.round(base * 1.1 ^ (r - LINEAR_ROUNDS))
end

-- How many zombies the round spawns in total.
function RoundConfig.zombieTotal(round: number, players: number): number
	local r = math.max(1, math.floor(round))
	local p = math.max(1, math.floor(players))
	return math.min(MAX_ZOMBIES_PER_ROUND, math.floor((6 + 2.5 * r) * (1 + 0.5 * (p - 1))))
end

-- How many zombies may be alive at once.
function RoundConfig.maxAlive(players: number): number
	local p = math.max(1, math.floor(players))
	return math.min(RoundConfig.HardMaxAlive, 10 + 2 * p)
end

-- Seconds between spawns.
function RoundConfig.spawnInterval(round: number): number
	return math.max(0.6, 2.2 - 0.12 * math.max(1, round))
end

-- roll in [0, 1). Returns a key of ZombieConfig.Speeds.
function RoundConfig.speedTier(round: number, roll: number): string
	if round >= 8 and roll < math.min(0.4, (round - 7) * 0.08) then
		return "Sprint"
	elseif roll < math.clamp((round - 2) * 0.15, 0, 0.9) then
		return "Run"
	end
	return "Walk"
end

return RoundConfig
