--!strict
-- PlayerStates: the one place MM_Core reads who is in the game and who is alive.
-- Truth is the LifeState attribute written by MM_Economy. If no player ever gets one, a fallback treats
-- a player with a character as in the game, so the round loop still runs without MM_Economy.

local Players = game:GetService("Players")

local PlayerStates = {}

export type Target = {
	player: Player,
	character: Model,
	humanoid: Humanoid,
	root: BasePart,
}

local FALLBACK_SECONDS = 20

local sawLifeState = false
local fallback = false
local characterSeenAt: number? = nil

local function getHumanoid(player: Player): Humanoid?
	local character = player.Character
	return if character then character:FindFirstChildOfClass("Humanoid") else nil
end

-- LifeState, or the fallback's best guess, or nil when the player is not ready.
function PlayerStates.Get(player: Player): string?
	local lifeState = player:GetAttribute("LifeState")
	if type(lifeState) == "string" then
		return lifeState
	end
	if fallback then
		local humanoid = getHumanoid(player)
		if humanoid then
			return if humanoid.Health > 0 then "Alive" else "Spectating"
		end
	end
	return nil
end

-- Turns the fallback on after 20 s of characters without any LifeState, and off for good once one shows up.
function PlayerStates.Update(now: number)
	if sawLifeState then
		return
	end
	local anyCharacter = false
	for _, player in Players:GetPlayers() do
		if player:GetAttribute("LifeState") ~= nil then
			sawLifeState = true
			fallback = false
			return
		end
		if getHumanoid(player) then
			anyCharacter = true
		end
	end
	if fallback then
		return
	end
	if not anyCharacter then
		characterSeenAt = nil
	elseif not characterSeenAt then
		characterSeenAt = now
	elseif now - characterSeenAt >= FALLBACK_SECONDS then
		fallback = true
		warn("[MM_Core] No player has a LifeState after 20 s; treating players with a character as alive.")
	end
end

-- inGame: has a state. alive: "Alive". standing: "Alive" or "SelfReviving" (keeps the game going).
function PlayerStates.Count(): (number, number, number)
	local inGame, alive, standing = 0, 0, 0
	for _, player in Players:GetPlayers() do
		local state = PlayerStates.Get(player)
		if state then
			inGame += 1
			if state == "Alive" then
				alive += 1
				standing += 1
			elseif state == "SelfReviving" then
				standing += 1
			end
		end
	end
	return inGame, alive, standing
end

-- Players a zombie may target right now.
function PlayerStates.GetTargets(): { Target }
	local targets: { Target } = {}
	for _, player in Players:GetPlayers() do
		if PlayerStates.Get(player) == "Alive" then
			local character = player.Character
			local humanoid = getHumanoid(player)
			local root = if character then character:FindFirstChild("HumanoidRootPart") else nil
			if character and humanoid and root and root:IsA("BasePart") then
				table.insert(targets, { player = player, character = character, humanoid = humanoid, root = root })
			end
		end
	end
	return targets
end

return PlayerStates
