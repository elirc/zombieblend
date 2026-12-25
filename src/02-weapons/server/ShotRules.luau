--!strict
-- ServerScriptService.MM_Weapons.ShotRules
-- Pure checks for what a client claims about a shot or a melee swing. No services, no state.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local WeaponConfig = require(ReplicatedStorage.MM_Weapons.WeaponConfig)
local WeaponMath = require(ReplicatedStorage.MM_Weapons.WeaponMath)
type WeaponDef = WeaponConfig.WeaponDef

local ShotRules = {}

ShotRules.MaxShots = 16 -- hard cap before the exact pellet count is known
ShotRules.MaxOriginDistance = 12 -- studs from the head
ShotRules.MaxPartDistance = 10 -- studs from the claimed part
ShotRules.MaxRayOffset = 1 -- studs the claimed hit may sit off its own ray
ShotRules.UnitTolerance = 0.01
ShotRules.EarlyFraction = 0.15
ShotRules.NetworkSlack = 0.1 -- seconds of packet bunching to absorb
ShotRules.MeleeRange = 7.5
ShotRules.MeleeAngle = 70

-- Types and sizes of every field of a Fire payload.
function ShotRules.checkPayload(payload: any): (boolean, string?)
	if type(payload) ~= "table" then
		return false, "BadPayload"
	end
	if type(payload.weaponId) ~= "string" or #payload.weaponId > 64 then
		return false, "BadWeaponId"
	end
	if not WeaponMath.isFiniteVector(payload.origin) then
		return false, "BadOrigin"
	end
	local shots = payload.shots
	if type(shots) ~= "table" then
		return false, "BadShots"
	end
	local count = #shots
	if count < 1 or count > ShotRules.MaxShots then
		return false, "BadShotCount"
	end
	for index = 1, count do
		local shot = shots[index]
		if type(shot) ~= "table" then
			return false, "BadShot"
		end
		if not WeaponMath.isFiniteVector(shot.dir) then
			return false, "BadDirection"
		end
		if shot.pos ~= nil and not WeaponMath.isFiniteVector(shot.pos) then
			return false, "BadPosition"
		end
		if shot.part ~= nil then
			if typeof(shot.part) ~= "Instance" or not shot.part:IsA("BasePart") then
				return false, "BadPart"
			end
			if shot.pos == nil then
				return false, "MissingPosition"
			end
		end
	end
	return true
end

-- Fire-rate limiter. readyAt advances by a full interval per shot, so the sustained rate can never
-- beat the weapon's RPM; the slack only lets shots that the network bunched together through.
function ShotRules.fireSlack(interval: number): number
	return math.max(interval * ShotRules.EarlyFraction, ShotRules.NetworkSlack)
end

function ShotRules.canFireAt(now: number, readyAt: number, interval: number): boolean
	return now >= readyAt - ShotRules.fireSlack(interval)
end

function ShotRules.nextReadyAt(now: number, readyAt: number, interval: number): number
	return math.max(now, readyAt) + interval
end

function ShotRules.checkOrigin(origin: Vector3, headPosition: Vector3): boolean
	return (origin - headPosition).Magnitude <= ShotRules.MaxOriginDistance
end

-- Two pellets can sit on opposite sides of the cone, hence twice the widest half-angle.
function ShotRules.spreadTolerance(def: WeaponDef): number
	return 2 * def.HipSpread * WeaponMath.MovingSpreadFactor + 1
end

function ShotRules.checkDirections(shots: { any }, def: WeaponDef): (boolean, string?)
	if #shots ~= def.Pellets then
		return false, "WrongPelletCount"
	end
	local tolerance = ShotRules.spreadTolerance(def)
	for _, shot in shots do
		if math.abs(shot.dir.Magnitude - 1) > ShotRules.UnitTolerance then
			return false, "NotUnit"
		end
		if WeaponMath.angleBetween(shots[1].dir, shot.dir) > tolerance then
			return false, "SpreadTooWide"
		end
	end
	return true
end

-- True when position lies on the ray the client says it fired, inside the weapon's range.
function ShotRules.isOnRay(origin: Vector3, dir: Vector3, position: Vector3, range: number): boolean
	local along = (position - origin):Dot(dir.Unit)
	if along < 0 or along > range + 1 then
		return false
	end
	return (origin + dir.Unit * along - position).Magnitude <= ShotRules.MaxRayOffset
end

function ShotRules.isNearPart(position: Vector3, partPosition: Vector3): boolean
	return (position - partPosition).Magnitude <= ShotRules.MaxPartDistance
end

function ShotRules.checkMelee(rootCFrame: CFrame, targetPosition: Vector3): (boolean, string?)
	local offset = targetPosition - rootCFrame.Position
	if offset.Magnitude > ShotRules.MeleeRange then
		return false, "TooFar"
	end
	local flat = Vector3.new(offset.X, 0, offset.Z)
	local facing = Vector3.new(rootCFrame.LookVector.X, 0, rootCFrame.LookVector.Z)
	if flat.Magnitude > 0.5 and facing.Magnitude > 0.01 then
		if WeaponMath.angleBetween(flat, facing) > ShotRules.MeleeAngle then
			return false, "NotFacing"
		end
	end
	return true
end

return ShotRules
