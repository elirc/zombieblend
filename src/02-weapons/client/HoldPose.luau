--!strict
-- MM_WeaponsClient.HoldPose
-- Raises the local character's right arm so other players see the held weapon pointing forward.
-- Played by the owning client on its own Animator, which replicates it. Stops while the player is down,
-- so it never fights the downed pose.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local PlayerRules = require(ReplicatedStorage.MM_Weapons.PlayerRules)

-- Roblox's stock R15 one-handed tool pose: looped, moves only the upper torso and right arm.
local HOLD_ANIMATION = "rbxassetid://507768375"

local HoldPose = {}

local current: AnimationTrack? = nil

function HoldPose.refresh(track: any, lifeState: any)
	local wanted = not PlayerRules.isDown(lifeState)
	if wanted and not track.IsPlaying then
		track:Play()
	elseif not wanted and track.IsPlaying then
		track:Stop()
	end
end

local function load(player: Player, character: Model)
	current = nil
	local humanoid = character:WaitForChild("Humanoid", 10)
	local animator = humanoid and humanoid:WaitForChild("Animator", 10)
	if not animator or not animator:IsA("Animator") or player.Character ~= character then
		return
	end
	local animation = Instance.new("Animation")
	animation.AnimationId = HOLD_ANIMATION
	local ok, track = pcall(function()
		return animator:LoadAnimation(animation)
	end)
	if ok then
		track.Priority = Enum.AnimationPriority.Action
		track.Looped = true
		current = track
		HoldPose.refresh(track, player:GetAttribute("LifeState"))
	end
end

function HoldPose.Start(player: Player)
	player.CharacterAdded:Connect(function(character)
		load(player, character)
	end)
	player:GetAttributeChangedSignal("LifeState"):Connect(function()
		if current then
			HoldPose.refresh(current, player:GetAttribute("LifeState"))
		end
	end)
	if player.Character then
		task.spawn(load, player, player.Character)
	end
end

return HoldPose
