--!strict
-- MM_WeaponsClient.Viewmodel
-- First-person weapon: a clone of the weapon model under CurrentCamera, posed from the camera each
-- frame. Handle is anchored and carries everything else by welds.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")
local WeaponConfig = require(ReplicatedStorage.MM_Weapons.WeaponConfig)
local WeaponModels = require(ReplicatedStorage.MM_Weapons.WeaponModels)

export type Feel = {
	Hip: Vector3, -- grip position in camera space
	EyeRelief: number, -- studs from the eye to Sight when aiming
	AimFov: number,
	RecoilPitch: number, -- degrees per shot
	RecoilYaw: number,
	KickBack: number, -- studs per shot
}

local FEEL: { [string]: Feel } = {
	ticket_puncher = { Hip = Vector3.new(0.65, -0.8, -1.8), EyeRelief = 1.5, AimFov = 60, RecoilPitch = 1.0, RecoilYaw = 0.3, KickBack = 0.16 },
	midway_carbine = { Hip = Vector3.new(0.7, -0.85, -1.35), EyeRelief = 0.9, AimFov = 48, RecoilPitch = 1.6, RecoilYaw = 0.4, KickBack = 0.2 },
	rattler_smg = { Hip = Vector3.new(0.65, -0.85, -1.4), EyeRelief = 0.9, AimFov = 58, RecoilPitch = 0.5, RecoilYaw = 0.35, KickBack = 0.09 },
	ringmaster_12 = { Hip = Vector3.new(0.7, -0.9, -1.3), EyeRelief = 0.9, AimFov = 58, RecoilPitch = 3.4, RecoilYaw = 0.7, KickBack = 0.4 },
	coaster_ar = { Hip = Vector3.new(0.7, -0.9, -1.35), EyeRelief = 0.9, AimFov = 50, RecoilPitch = 0.65, RecoilYaw = 0.35, KickBack = 0.12 },
	high_striker = { Hip = Vector3.new(0.65, -0.85, -1.8), EyeRelief = 1.5, AimFov = 56, RecoilPitch = 4.2, RecoilYaw = 0.8, KickBack = 0.35 },
	calliope_lmg = { Hip = Vector3.new(0.75, -1.0, -1.3), EyeRelief = 0.9, AimFov = 54, RecoilPitch = 0.7, RecoilYaw = 0.45, KickBack = 0.13 },
}

local SLEEVE = Color3.fromRGB(84, 30, 34)
local GLOVE = Color3.fromRGB(58, 44, 34)

local Viewmodel = {}

local cache: { [string]: Model } = {}
local current: Model? = nil
local currentId = ""
local equipAt = 0
local meleeAt = -10
local kick = 0
local bobPhase, bobAmount = 0, 0
local sprintAlpha = 0
local sway = Vector2.zero
local lastLook: CFrame? = nil

function Viewmodel.feel(weaponId: string): Feel
	return FEEL[weaponId] or FEEL[WeaponConfig.Starter]
end

-- Handle pose in camera space. At aimAlpha 1 the Sight attachment sits exactly on the view axis.
function Viewmodel.basePose(feel: Feel, sight: CFrame, aimAlpha: number): CFrame
	local hip = CFrame.new(feel.Hip) * CFrame.Angles(math.rad(1), math.rad(2), 0)
	local aimed = CFrame.new(0, 0, -feel.EyeRelief) * sight:Inverse()
	return hip:Lerp(aimed, aimAlpha)
end

local function armPart(size: Vector3, color: Color3, pose: CFrame, handle: BasePart, parent: Instance)
	local part = Instance.new("Part")
	part.Name = "Arm"
	part.Size = size
	part.Color = color
	part.Material = Enum.Material.Fabric
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.Massless = true
	part.CFrame = handle.CFrame * pose
	local weld = Instance.new("WeldConstraint")
	weld.Part0 = handle
	weld.Part1 = part
	weld.Parent = part
	part.Parent = parent
end

-- A glove at the grip and a sleeve running back toward the player's shoulder.
local function addArm(model: Model, handle: BasePart, grip: Vector3, towardElbow: Vector3)
	armPart(Vector3.new(0.34, 0.4, 0.42), GLOVE, CFrame.new(grip), handle, model)
	local direction = towardElbow.Unit
	armPart(Vector3.new(0.38, 0.38, 1.7), SLEEVE, CFrame.lookAlong(grip + direction * 1.0, direction), handle, model)
end

local function build(weaponId: string): Model?
	local model = WeaponModels.clone(weaponId)
	local handle = model and model.PrimaryPart
	if not model or not handle then
		warn("[MM_Weapons] No model for weapon " .. weaponId)
		return nil
	end
	handle.Anchored = true
	model.Name = "MM_Viewmodel"
	addArm(model, handle, Vector3.new(0, -0.18, 0.05), Vector3.new(0.35, -0.75, 1))
	local leftGrip = handle:FindFirstChild("LeftGrip")
	if leftGrip and leftGrip:IsA("Attachment") then
		addArm(model, handle, leftGrip.Position, Vector3.new(-0.55, -0.8, 1))
	end
	return model
end

function Viewmodel.SetWeapon(weaponId: string)
	if current then
		current.Parent = nil
		current = nil
	end
	currentId = weaponId
	if weaponId == "" then
		return
	end
	local model = cache[weaponId]
	if not model then
		local built = build(weaponId)
		if not built then
			return
		end
		cache[weaponId] = built
		model = built
	end
	current = model
	equipAt = os.clock()
	kick = 0
end

function Viewmodel.Kick()
	kick = math.min(kick + Viewmodel.feel(currentId).KickBack, 0.6)
end

function Viewmodel.Melee()
	meleeAt = os.clock()
end

function Viewmodel.MuzzlePosition(): Vector3?
	local handle = current and current.Parent and current.PrimaryPart
	local muzzle = handle and handle:FindFirstChild("Muzzle")
	return if muzzle and muzzle:IsA("Attachment") then muzzle.WorldPosition else nil
end

export type Frame = {
	visible: boolean,
	aimAlpha: number,
	sprinting: boolean,
	speed: number, -- horizontal studs per second
	reloadProgress: number?, -- 0..1 while reloading
	equipTime: number,
}

function Viewmodel.Update(camera: Camera, dt: number, frame: Frame)
	local model = current
	local handle = model and model.PrimaryPart
	if not model or not handle then
		return
	end
	if not frame.visible then
		model.Parent = nil
		lastLook = nil
		return
	end
	if model.Parent ~= camera then
		model.Parent = camera
	end

	local now = os.clock()
	local steady = 1 - 0.85 * frame.aimAlpha
	local sight = handle:FindFirstChild("Sight")
	local pose = Viewmodel.basePose(
		Viewmodel.feel(currentId),
		if sight and sight:IsA("Attachment") then sight.CFrame else CFrame.identity,
		frame.aimAlpha
	)

	-- Sway: the weapon lags a little behind camera turns.
	local look = camera.CFrame.Rotation
	if lastLook then
		local pitch, yaw = lastLook:ToObjectSpace(look):ToEulerAnglesYXZ()
		sway += Vector2.new(math.clamp(yaw, -0.1, 0.1), math.clamp(pitch, -0.1, 0.1)) * 0.5
	end
	lastLook = look
	sway *= math.exp(-12 * dt)
	pose = CFrame.Angles(-sway.Y * steady * 0.6, -sway.X * steady * 0.6, 0) * pose

	-- Walk bob.
	bobAmount += (math.clamp(frame.speed / 20, 0, 1) - bobAmount) * math.min(1, dt * 8)
	bobPhase += dt * (6 + frame.speed * 0.35)
	pose = CFrame.new(math.sin(bobPhase) * 0.05 * bobAmount * steady, -math.abs(math.cos(bobPhase)) * 0.06 * bobAmount * steady, 0) * pose

	sprintAlpha += ((if frame.sprinting then 1 else 0) - sprintAlpha) * math.min(1, dt * 12)
	pose *= CFrame.new(-0.15 * sprintAlpha, -0.3 * sprintAlpha, 0.1 * sprintAlpha)
		* CFrame.Angles(math.rad(-18) * sprintAlpha, math.rad(32) * sprintAlpha, 0)

	if frame.reloadProgress then
		local dip = math.min(1, math.sin(math.pi * math.clamp(frame.reloadProgress, 0, 1)) * 2)
		pose *= CFrame.new(0, -0.35 * dip, 0.1 * dip) * CFrame.Angles(math.rad(-22) * dip, 0, math.rad(28) * dip)
	end

	local raise = 1 - math.clamp((now - equipAt) / frame.equipTime, 0, 1)
	pose = CFrame.new(0, -1.1 * raise * raise, 0) * pose * CFrame.Angles(math.rad(-35) * raise * raise, 0, 0)

	local swing = math.sin(math.pi * math.clamp((now - meleeAt) / 0.32, 0, 1))
	pose = CFrame.new(-0.35 * swing, 0.15 * swing, -1.1 * swing) * pose * CFrame.Angles(math.rad(8) * swing, math.rad(35) * swing, 0)

	kick *= math.exp(-14 * dt)
	pose *= CFrame.new(0, 0, kick) * CFrame.Angles(kick * 0.25, 0, 0)

	handle.CFrame = camera.CFrame * pose
end

return Viewmodel
