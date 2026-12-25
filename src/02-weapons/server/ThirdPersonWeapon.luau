--!strict
-- ServerScriptService.MM_Weapons.ThirdPersonWeapon
-- Puts a copy of the active weapon in a character's right hand for other players to see.
-- Uses the rig's own RightGripAttachment and a RigidConstraint; no joint or attachment is moved.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local WeaponModels = require(ReplicatedStorage.MM_Weapons.WeaponModels)

local HELD_NAME = "MM_HeldWeapon"

local ThirdPersonWeapon = {}

function ThirdPersonWeapon.detach(character: Model)
	local held = character:FindFirstChild(HELD_NAME)
	if held then
		held:Destroy()
	end
end

-- Returns false when the hand or the weapon model is not available.
function ThirdPersonWeapon.attach(character: Model, weaponId: string): boolean
	ThirdPersonWeapon.detach(character)
	local grip = character:FindFirstChild("RightGripAttachment", true)
	if not grip or not grip:IsA("Attachment") then
		return false
	end
	local model = WeaponModels.clone(weaponId)
	local handle = model and model.PrimaryPart
	if not model or not handle then
		return false
	end
	model.Name = HELD_NAME
	model:PivotTo(grip.WorldCFrame)
	handle.Anchored = false

	local handleGrip = Instance.new("Attachment")
	handleGrip.Name = "Grip"
	handleGrip.Parent = handle

	local constraint = Instance.new("RigidConstraint")
	constraint.Name = "HandConstraint"
	constraint.Attachment0 = grip
	constraint.Attachment1 = handleGrip
	constraint.Parent = model

	model.Parent = character
	return true
end

return ThirdPersonWeapon
