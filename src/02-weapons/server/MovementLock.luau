--!strict
-- ServerScriptService.MM_Weapons.MovementLock
-- Keeps downed players still from the server. Zero WalkSpeed replicates and stops an honest client;
-- a tampered client simulates its own character and can ignore it, so the server also watches how far
-- a downed character travels and puts it back. Only sideways travel counts; falling
-- is left alone.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local PlayerRules = require(ReplicatedStorage.MM_Weapons.PlayerRules)

local MovementLock = {}

MovementLock.CheckSeconds = 0.2
MovementLock.SettleSeconds = 1 -- time for sprint momentum, a jump and network delay to run out
MovementLock.SettleRadius = 12 -- studs allowed while settling
MovementLock.HoldRadius = 4 -- studs allowed after that; a zombie may still nudge the body

export type Hold = { position: Vector3, settleAt: number, settled: boolean }

local holds: { [any]: Hold } = {}

-- Pure rules -----------------------------------------------------------------------------------

function MovementLock.newHold(position: Vector3, now: number): Hold
	return { position = position, settleAt = now + MovementLock.SettleSeconds, settled = false }
end

-- Where to put the character back, or nil if it is close enough to where it went down.
function MovementLock.check(hold: Hold, position: Vector3, now: number): Vector3?
	local sideways = (position - hold.position) * Vector3.new(1, 0, 1)
	local limit = if hold.settled then MovementLock.HoldRadius else MovementLock.SettleRadius
	if sideways.Magnitude > limit then
		return hold.position
	end
	if not hold.settled and now >= hold.settleAt then
		hold.settled = true
		hold.position = position
	end
	return nil
end

-- Engine side ----------------------------------------------------------------------------------

-- Sprint and aim speeds stay with the client; the server only ever sets walking pace or nothing.
function MovementLock.setSpeeds(humanoid: Humanoid, canAct: boolean)
	humanoid.WalkSpeed = PlayerRules.speedFor(canAct, false, false)
	humanoid.JumpHeight = PlayerRules.jumpFor(canAct)
end

function MovementLock.release(player: any)
	holds[player] = nil
end

-- Watches the character the player went down with until they get up, leave or get a new one.
function MovementLock.hold(player: any, character: Model)
	local root = character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not root then
		return
	end
	local hold = MovementLock.newHold(root.Position, os.clock())
	holds[player] = hold
	task.spawn(function()
		while true do
			task.wait(MovementLock.CheckSeconds)
			if
				holds[player] ~= hold
				or player.Character ~= character
				or root.Parent ~= character
				or not PlayerRules.isDown(player:GetAttribute("LifeState"))
			then
				break
			end
			local back = MovementLock.check(hold, root.Position, os.clock())
			if back then
				character:PivotTo(character:GetPivot() + (back - root.Position))
				root.AssemblyLinearVelocity = Vector3.zero
			end
		end
		if holds[player] == hold then
			holds[player] = nil
		end
	end)
end

return MovementLock
