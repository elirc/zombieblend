--!strict
-- MM_WeaponsClient.Movement
-- The only client code that writes Humanoid.WalkSpeed and JumpHeight. Everything about sprint lives here
-- so it can move to a Character Controller Library ability later. CameraOffset belongs to MM_EconomyClient
-- and is never touched here.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")
local PlayerRules = require(ReplicatedStorage.MM_Weapons.PlayerRules)
local Input = require(script.Parent.Input)

local FORWARD_DOT = 0.5 -- move direction must be mostly where the camera looks

local Movement = {}

-- On gamepad a click of the stick toggles sprint until something cancels it; on keyboard it is held.
local latched = false

function Movement.Start()
	Input.OnPressed("Sprint", function()
		if UserInputService.PreferredInput == Enum.PreferredInput.Gamepad then
			latched = not latched
		end
	end)
end

function Movement.isForward(moveDirection: Vector3, look: Vector3): boolean
	local flat = Vector3.new(look.X, 0, look.Z)
	return moveDirection.Magnitude > 0.1 and flat.Magnitude > 0.01 and moveDirection.Unit:Dot(flat.Unit) > FORWARD_DOT
end

-- Applies this frame's speed. blocked is true while firing, reloading or using melee.
-- Returns sprinting, moving.
function Movement.Update(humanoid: Humanoid?, canAct: boolean, aiming: boolean, blocked: boolean, look: Vector3): (boolean, boolean)
	if not humanoid then
		latched = false
		return false, false
	end
	local canSprint = canAct and not aiming and not blocked and Movement.isForward(humanoid.MoveDirection, look)
	if not canSprint then
		latched = false
	end
	local keyHeld = Input.IsDown("Sprint") and UserInputService.PreferredInput ~= Enum.PreferredInput.Gamepad
	local sprinting = canSprint and (keyHeld or latched)

	local speed = PlayerRules.speedFor(canAct, aiming, sprinting)
	local jump = PlayerRules.jumpFor(canAct)
	if humanoid.WalkSpeed ~= speed then
		humanoid.WalkSpeed = speed
	end
	if math.abs(humanoid.JumpHeight - jump) > 0.01 then
		humanoid.JumpHeight = jump
	end
	-- Height 0 still enters the Jumping state, which would make a downed body hop.
	if humanoid:GetStateEnabled(Enum.HumanoidStateType.Jumping) ~= canAct then
		humanoid:SetStateEnabled(Enum.HumanoidStateType.Jumping, canAct)
	end
	return sprinting, canAct and humanoid.MoveDirection.Magnitude > 0.1
end

return Movement
