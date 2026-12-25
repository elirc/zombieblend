--!strict
-- ReplicatedStorage.MM_Weapons.BulletCast
-- One rule for what stops a bullet or a melee swing, used by client and server alike: the visible world
-- does, invisible walls (CanQuery = false) do not. The engine ignores CanQuery = false on parts that
-- still collide, so those hits are skipped here.

local Workspace = game:GetService("Workspace")

local MAX_SKIPS = 6

local BulletCast = {}

BulletCast.EndMargin = 0.75 -- studs before the target point that no longer count as blocking

-- Where a swing starts, above the player's root. Bullets start at the eyes, so without that line a swing
-- would fail over a barricade missing its top board, where a shot gets through. A lower chest line slips
-- through cracks between full boards that no bullet can use.
local SWING_FROM = { Vector3.new(0, 1, 0), Vector3.new(0, 1.5, 0) } -- upper chest, eyes

-- exclude may grow: invisible walls found on the way are added so later casts skip them at once.
function BulletCast.cast(origin: Vector3, displacement: Vector3, exclude: { Instance }): RaycastResult?
	local params = RaycastParams.new()
	params.IgnoreWater = true
	for _ = 1, MAX_SKIPS do
		params.ExcludeInstances = exclude
		local result = Workspace:Raycast(origin, displacement, params)
		if not result or result.Instance.CanQuery then
			return result
		end
		table.insert(exclude, result.Instance)
	end
	return nil
end

function BulletCast.isBlocked(from: Vector3, to: Vector3, exclude: { Instance }): boolean
	local offset = to - from
	local distance = offset.Magnitude - BulletCast.EndMargin
	return distance > 0 and BulletCast.cast(from, offset.Unit * distance, exclude) ~= nil
end

-- True if any line from the player's upper chest or eyes to the zombie's torso (middle or either side) or head
-- is clear. One is enough, because a false miss feels worse than a rare hit round a corner. exclude must hold
-- every zombie and character, so that only the world can block.
function BulletCast.swingReaches(root: Vector3, zombie: Model, exclude: { Instance }): boolean
	local aims: { Vector3 } = {}
	local torso, head = zombie.PrimaryPart, zombie:FindFirstChild("Head")
	if torso then
		local side = torso.CFrame.RightVector * torso.Size.X * 0.45
		aims = { torso.Position, torso.Position + side, torso.Position - side }
	end
	if head and head:IsA("BasePart") then
		table.insert(aims, head.Position)
	end
	for _, aim in aims do
		for _, offset in SWING_FROM do
			local from = root + offset
			if BulletCast.cast(from, aim - from, exclude) == nil then
				return true
			end
		end
	end
	return false
end

return BulletCast
