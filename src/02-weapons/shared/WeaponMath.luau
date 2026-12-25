--!strict
-- ReplicatedStorage.MM_Weapons.WeaponMath
-- Pure weapon formulas used by both sides, so the client predicts exactly what the server enforces.

local WeaponConfig = require(script.Parent.WeaponConfig)
type WeaponDef = WeaponConfig.WeaponDef

local WeaponMath = {}

WeaponMath.EquipTime = 0.3 -- seconds before a freshly drawn weapon can fire
WeaponMath.MovingSpreadFactor = 1.3 -- hip spread multiplier while walking
WeaponMath.JitterFizzReload = 0.5
WeaponMath.BarkersBrewInterval = 0.75

function WeaponMath.fireInterval(def: WeaponDef, hasBarkersBrew: boolean): number
	return 60 / def.RPM * (if hasBarkersBrew then WeaponMath.BarkersBrewInterval else 1)
end

function WeaponMath.reloadTime(def: WeaponDef, hasJitterFizz: boolean): number
	return def.ReloadTime * (if hasJitterFizz then WeaponMath.JitterFizzReload else 1)
end

-- Wall price of an ammo refill: half the weapon's cost, rounded up to 50. nil if it is not sold.
function WeaponMath.ammoCost(def: WeaponDef): number?
	local cost = def.Cost
	return if cost then math.ceil(cost / 2 / 50) * 50 else nil
end

-- Rounds after a reload: returns new mag, new reserve.
function WeaponMath.reloadTransfer(magSize: number, mag: number, reserve: number): (number, number)
	local moved = math.clamp(magSize - mag, 0, reserve)
	return mag + moved, reserve - moved
end

function WeaponMath.isFiniteVector(value: any): boolean
	if typeof(value) ~= "Vector3" then
		return false
	end
	local limit = 1e5
	-- Comparisons with NaN are false, so NaN fails here as well as infinity.
	return math.abs(value.X) < limit and math.abs(value.Y) < limit and math.abs(value.Z) < limit
end

function WeaponMath.angleBetween(a: Vector3, b: Vector3): number
	return math.deg(math.acos(math.clamp(a.Unit:Dot(b.Unit), -1, 1)))
end

-- Half-angle of the current cone. aimAlpha is 0 at the hip and 1 fully aimed.
function WeaponMath.currentSpread(def: WeaponDef, aimAlpha: number, moving: boolean): number
	local hip = def.HipSpread * (if moving then WeaponMath.MovingSpreadFactor else 1)
	return hip + (def.AimSpread - hip) * math.clamp(aimAlpha, 0, 1)
end

-- A direction inside the cone around look. Both rolls are in [0, 1).
function WeaponMath.spreadDirection(look: Vector3, spreadDegrees: number, radiusRoll: number, turnRoll: number): Vector3
	local tilt = math.rad(spreadDegrees) * math.sqrt(radiusRoll)
	local frame = CFrame.lookAlong(Vector3.zero, look)
		* CFrame.Angles(0, 0, turnRoll * 2 * math.pi)
		* CFrame.Angles(tilt, 0, 0)
	return frame.LookVector
end

return WeaponMath
