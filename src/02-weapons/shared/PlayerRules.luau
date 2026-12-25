--!strict
-- ReplicatedStorage.MM_Weapons.PlayerRules
-- Who may act in which LifeState, and how fast they move. Used by both sides so they cannot disagree.

local PlayerRules = {}

PlayerRules.WalkSpeed = 14
PlayerRules.SprintSpeed = 20
PlayerRules.AimSpeed = 8
PlayerRules.JumpHeight = 4.5

-- Fire, reload, switch, melee, move and jump all need this. fallback is the answer while there is no
-- LifeState at all: false at first, true once the server decides the economy system is absent.
function PlayerRules.canAct(lifeState: any, fallback: boolean): boolean
	if lifeState == nil then
		return fallback
	end
	return lifeState == "Alive"
end

-- On the ground, waiting for a revive.
function PlayerRules.isDown(lifeState: any): boolean
	return lifeState == "Downed" or lifeState == "SelfReviving"
end

function PlayerRules.speedFor(canAct: boolean, aiming: boolean, sprinting: boolean): number
	if not canAct then
		return 0
	elseif aiming then
		return PlayerRules.AimSpeed
	end
	return if sprinting then PlayerRules.SprintSpeed else PlayerRules.WalkSpeed
end

function PlayerRules.jumpFor(canAct: boolean): number
	return if canAct then PlayerRules.JumpHeight else 0
end

return PlayerRules
