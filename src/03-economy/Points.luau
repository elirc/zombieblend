--!nonstrict
-- MM_Economy.Points (owner: 03). ARCHITECTURE.md section 5.3.
-- The only writer of the Points, Kills and Headshots player attributes.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")

local EconomyConfig = require(ReplicatedStorage:WaitForChild("MM_Economy"):WaitForChild("EconomyConfig"))

local Points = {}

-- Whole, finite, sane numbers only. NaN or inf would otherwise poison a balance for good.
local function isAmount(value: any): boolean
	return type(value) == "number" and value == value and math.abs(value) < 1e9 and value % 1 == 0
end

-- Points earned for one applied hit (section 8.4).
function Points.awardFor(info, result): number
	if not result or not result.applied then
		return 0
	end
	if not result.killed then
		return EconomyConfig.Points.Hit
	end
	if info and info.headshot then
		return EconomyConfig.Points.HeadshotKill
	end
	if info and info.melee then
		return EconomyConfig.Points.MeleeKill
	end
	return EconomyConfig.Points.Kill
end

function Points.Get(player: Player): number
	return player:GetAttribute("Points") or 0
end

function Points.Add(player: Player, amount: number, _reason: string)
	if not isAmount(amount) then
		warn("[MM_Economy] Points.Add ignored a bad amount: " .. tostring(amount))
		return
	end
	if amount ~= 0 then
		player:SetAttribute("Points", math.max(0, Points.Get(player) + amount))
	end
end

-- Check and subtract without yielding, so two spends can never both pass on the same balance.
function Points.TrySpend(player: Player, amount: number, _reason: string): boolean
	if not isAmount(amount) or amount < 0 then
		return false
	end
	local balance = Points.Get(player)
	if balance < amount then
		return false
	end
	if amount > 0 then
		player:SetAttribute("Points", balance - amount)
	end
	return true
end

function Points.bump(player: Player, stat: string)
	player:SetAttribute(stat, (player:GetAttribute(stat) or 0) + 1)
end

-- Start-of-game points and stats.
function Points.ResetForGame(player: Player)
	player:SetAttribute("Points", EconomyConfig.StartPoints)
	for _, stat in { "Kills", "Headshots", "Downs", "Revives" } do
		player:SetAttribute(stat, 0)
	end
end

function Points.onZombieHit(attacker: Player?, _zombie: Model?, info, result)
	if attacker == nil or attacker.Parent == nil then
		return
	end
	local award = Points.awardFor(info, result)
	if award == 0 then
		return
	end
	Points.Add(attacker, award, "Zombie")
	if result.killed then
		Points.bump(attacker, "Kills")
		if info and info.headshot then
			Points.bump(attacker, "Headshots")
		end
	end
end

function Points.Start()
	local core = ServerStorage:WaitForChild("MM_Core", 10)
	local signals = core and core:WaitForChild("Signals", 10)
	local zombieHit = signals and signals:WaitForChild("ZombieHit", 10)
	if zombieHit == nil then
		warn("[MM_Economy] MM_Core.Signals.ZombieHit is missing; hits and kills will not pay out")
		return
	end
	zombieHit.Event:Connect(Points.onZombieHit)
end

return Points
