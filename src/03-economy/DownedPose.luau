--!nonstrict
-- MM_Economy.DownedPose (owner: 03). Client only: makes downed players look downed to everyone else.
--
-- Joint transforms do not replicate, so each client poses the characters it can see from the LifeState
-- attribute, which does. That also covers late joiners and characters that stream in. Nothing about the
-- character itself changes (no HipHeight, no Sit), so the downed player's own camera, physics and
-- movement are untouched, and there is no server state to undo.

local DownedPose = {}

local BLEND = 0.25 -- seconds to fall into the pose
local RESCAN = 0.5 -- seconds between looking for joints that streamed in or were replaced
local HIP_DROP = 0.7 -- the pelvis sinks by this share of the standing hip height

local function turn(x: number, z: number?): CFrame
	return CFrame.Angles(math.rad(x), 0, math.rad(z or 0))
end

-- Sat back on the ground, propped on the left arm, right knee up. Keyed by the part each joint moves,
-- because that is the same for AnimationConstraint and Motor6D rigs. Positive x swings a limb forward
-- and leans the body back.
DownedPose.Pose = {
	LowerTorso = turn(38),
	UpperTorso = turn(16),
	Head = turn(-32),
	LeftUpperArm = turn(-78, -14),
	LeftLowerArm = turn(6),
	LeftHand = turn(0),
	RightUpperArm = turn(20, -6),
	RightLowerArm = turn(30),
	RightHand = turn(0),
	LeftUpperLeg = turn(50, 6),
	LeftLowerLeg = turn(-4),
	LeftFoot = turn(0),
	RightUpperLeg = turn(92, -6),
	RightLowerLeg = turn(-88),
	RightFoot = turn(0),
}

local active = {} -- [player] = { character, joints = { [joint] = { from, target, since, written } }, nextScan }

function DownedPose.isDown(lifeState: string?): boolean
	return lifeState == "Downed" or lifeState == "SelfReviving"
end

local function targetFor(partName: string, humanoid: Humanoid?): CFrame?
	local pose = DownedPose.Pose[partName]
	if pose and partName == "LowerTorso" then
		local hipHeight = if humanoid then humanoid.HipHeight else 2
		return CFrame.new(0, -HIP_DROP * hipHeight, 0) * pose
	end
	return pose
end

local function scan(entry, now: number)
	entry.nextScan = now + RESCAN
	local humanoid = entry.character:FindFirstChildOfClass("Humanoid")
	for _, joint in entry.character:GetDescendants() do
		if entry.joints[joint] == nil and (joint:IsA("AnimationConstraint") or joint:IsA("Motor6D")) then
			local target = joint.Part1 and targetFor(joint.Part1.Name, humanoid)
			if target then
				entry.joints[joint] = { from = joint.Transform, target = target, since = now }
			end
		end
	end
end

-- The Animator rewrites every joint its animations use. Only joints nobody has touched since our last
-- write still need to be put back by hand.
local function release(entry)
	for joint, state in entry.joints do
		if state.written and joint.Transform:FuzzyEq(state.written) then
			joint.Transform = CFrame.identity
		end
	end
end

-- Call every PreSimulation: after the Animator has written its pose, before parts move. skip is the local
-- player, whose body stays standing: it is invisible in first person and its collisions are simulated here.
function DownedPose.step(players: { any }, skip: any?, now: number)
	for player, entry in active do
		if
			player.Parent == nil
			or player.Character ~= entry.character
			or not DownedPose.isDown(player:GetAttribute("LifeState"))
		then
			release(entry)
			active[player] = nil
		end
	end
	for _, player in players do
		local character = player.Character
		if character and player ~= skip and DownedPose.isDown(player:GetAttribute("LifeState")) then
			local entry = active[player]
			if entry == nil then
				entry = { character = character, joints = {}, nextScan = 0 }
				active[player] = entry
			end
			if now >= entry.nextScan then
				scan(entry, now)
			end
			for joint, state in entry.joints do
				state.written = state.from:Lerp(state.target, math.min(1, (now - state.since) / BLEND))
				joint.Transform = state.written
			end
		end
	end
end

return DownedPose
