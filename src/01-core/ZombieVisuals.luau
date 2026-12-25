--!strict
-- ZombieVisuals: how a zombie looks and animates. Apply() is the single swap point for the Blender skins
-- (ARCHITECTURE.md section 10.1). Hit detection always uses the rig parts, never the skin.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
local Workspace = game:GetService("Workspace")

local ZombieConfig = require(ReplicatedStorage.MM_Core.ZombieConfig)

local ZombieVisuals = {}

export type Tracks = {
	Idle: AnimationTrack?,
	Walk: AnimationTrack?,
	Run: AnimationTrack?,
	Attack: AnimationTrack?,
	motion: string,
	playbackSpeed: number,
}

type Palette = { skin: Color3, shirt: Color3, trousers: Color3 }

ZombieVisuals.PartNames = {
	"Head", "UpperTorso", "LowerTorso",
	"LeftUpperArm", "LeftLowerArm", "LeftHand",
	"RightUpperArm", "RightLowerArm", "RightHand",
	"LeftUpperLeg", "LeftLowerLeg", "LeftFoot",
	"RightUpperLeg", "RightLowerLeg", "RightFoot",
}

-- 1 carny, 2 clown, 3 patron
local PALETTES: { Palette } = {
	{ skin = Color3.fromRGB(116, 150, 98), shirt = Color3.fromRGB(150, 42, 40), trousers = Color3.fromRGB(86, 70, 58) },
	{ skin = Color3.fromRGB(186, 200, 176), shirt = Color3.fromRGB(116, 72, 146), trousers = Color3.fromRGB(52, 112, 104) },
	{ skin = Color3.fromRGB(134, 150, 126), shirt = Color3.fromRGB(86, 104, 138), trousers = Color3.fromRGB(92, 84, 72) },
}

-- Everything not listed is skin. The engine draws each whole arm and leg in one colour (that of its
-- upper part), so sleeves or shoes in a different colour would not show.
local ROLE: { [string]: string } = {
	UpperTorso = "shirt",
	LowerTorso = "trousers",
	LeftUpperLeg = "trousers", LeftLowerLeg = "trousers", LeftFoot = "trousers",
	RightUpperLeg = "trousers", RightLowerLeg = "trousers", RightFoot = "trousers",
}

-- Ground speed (studs/s) at which each clip looks right at playback speed 1. By id, not by motion, so that
-- changing a clip in ZombieConfig, or falling back to another one, keeps the feet matched to the floor.
local NATURAL_SPEED: { [string]: number } = {
	["rbxassetid://616168032"] = 6.4, -- Zombie_Walk
	["rbxassetid://616163682"] = 12.8, -- Zombie_Run
	["rbxassetid://507777826"] = 6.4, -- R15Walk
	["rbxassetid://507767714"] = 12.8, -- R15Run
}
local PROBE_SECONDS = 5

local animations: { [string]: Animation } = {}
local brokenIds: { [string]: boolean } = {}
local probed = false

-- A resting rig's frame under the soles of its feet, facing its LookVector. HipHeight is no use here:
-- it puts the ground 0.19 studs below the soles, and skins are built with the soles at height 0.
local function rigGround(rig: Model): CFrame
	local root = rig:FindFirstChild("HumanoidRootPart") :: BasePart
	local foot = rig:FindFirstChild("LeftFoot") :: BasePart
	return root.CFrame * CFrame.new(0, root.CFrame:PointToObjectSpace(foot.Position).Y - foot.Size.Y / 2, 0)
end

-- A skin is assembled in rest pose. Its ground frame is the optional CFrame attribute "RigOrigin",
-- else the point on the ground midway between its feet with no rotation (assembled facing -Z).
local function skinGround(skin: Model): CFrame?
	local origin = skin:GetAttribute("RigOrigin")
	if typeof(origin) == "CFrame" then
		return origin
	end
	local left, right = skin:FindFirstChild("LeftFoot", true), skin:FindFirstChild("RightFoot", true)
	if not (left and right and left:IsA("BasePart") and right:IsA("BasePart")) then
		return nil
	end
	local middle = (left.Position + right.Position) / 2
	local bottom = math.min(left.Position.Y - left.Size.Y / 2, right.Position.Y - right.Size.Y / 2)
	return CFrame.new(middle.X, bottom, middle.Z)
end

local function applyPlaceholder(rig: Model, variant: number)
	local palette = PALETTES[(variant - 1) % #PALETTES + 1]
	for _, name in ZombieVisuals.PartNames do
		local part = rig:FindFirstChild(name)
		if part and part:IsA("BasePart") then
			part.Color = (palette :: any)[ROLE[name] or "skin"]
		end
	end
end

-- Clones each skin MeshPart and welds it to the same-named rig part, keeping its assembled offset.
local function applySkin(rig: Model, skin: Model): boolean
	local origin = skinGround(skin)
	if not origin then
		warn("[MM_Core] Zombie skin " .. skin.Name .. " has no feet and no RigOrigin; using the placeholder look.")
		return false
	end
	-- Rest-pose offsets come from the template, because a live rig may be mid-animation.
	local template = ServerStorage.MM_Core.Assets:FindFirstChild("ZombieTemplate") :: Model?
	local restRig = template or rig
	local restGround = rigGround(restRig)

	local holder = Instance.new("Folder")
	holder.Name = "Skin"
	for _, name in ZombieVisuals.PartNames do
		local rigPart = rig:FindFirstChild(name)
		local restPart = restRig:FindFirstChild(name)
		local skinPart = skin:FindFirstChild(name, true)
		if rigPart and rigPart:IsA("BasePart") and restPart and restPart:IsA("BasePart") and skinPart and skinPart:IsA("BasePart") then
			local restOffset = restGround:ToObjectSpace(restPart.CFrame)
			local skinOffset = origin:ToObjectSpace(skinPart.CFrame)
			local offset = restOffset:ToObjectSpace(skinOffset)

			local clone = skinPart:Clone()
			clone.Name = "Skin_" .. name
			clone.Anchored = false
			clone.CanCollide = false
			clone.CanQuery = false
			clone.CanTouch = false
			clone.Massless = true
			clone.CastShadow = rigPart.CastShadow
			clone.CFrame = rigPart.CFrame * offset

			local weld = Instance.new("Weld")
			weld.Part0 = rigPart
			weld.Part1 = clone
			weld.C0 = offset
			weld.Parent = clone
			clone.Parent = holder
			rigPart.Transparency = 1
		end
	end
	holder.Parent = rig
	return true
end

-- Gives a freshly cloned rig its look for this variant.
function ZombieVisuals.Apply(rig: Model, variant: number)
	local skins = ServerStorage.MM_Core.Assets:FindFirstChild("ZombieSkins")
	local skin = if skins then skins:FindFirstChild("Variant" .. variant) else nil
	if skin and skin:IsA("Model") and applySkin(rig, skin) then
		return
	end
	applyPlaceholder(rig, variant)
end

local function animationFor(id: string): Animation
	local animation = animations[id]
	if not animation then
		animation = Instance.new("Animation")
		animation.AnimationId = id
		animations[id] = animation
	end
	return animation
end

local function markBroken(id: string, reason: string)
	if not brokenIds[id] then
		brokenIds[id] = true
		warn(string.format("[MM_Core] Zombie animation %s unusable (%s); using the fallback.", id, reason))
	end
end

local function loadTrack(animator: Animator, key: string): AnimationTrack?
	local ids = ZombieConfig.Animations :: { [string]: string }
	for _, slot in { key, "Fallback" .. key } do
		local id = ids[slot]
		if id and not brokenIds[id] then
			local ok, result = pcall(function()
				return animator:LoadAnimation(animationFor(id))
			end)
			if ok then
				local track = result :: AnimationTrack
				track.Looped = key ~= "Attack"
				track.Priority = if key == "Attack" then Enum.AnimationPriority.Action
					elseif key == "Idle" then Enum.AnimationPriority.Idle
					else Enum.AnimationPriority.Movement
				return track
			end
			markBroken(id, tostring(result))
		end
	end
	return nil
end

-- LoadAnimation succeeds even for ids that never download, so check one zombie's clip lengths once.
-- A clip only counts as broken when others did load; if none did, downloads are just slow or not reported.
local function probe(rig: Model, tracks: Tracks)
	probed = true
	task.delay(PROBE_SECONDS, function()
		local missing: { string } = {}
		local loaded = 0
		if rig:IsDescendantOf(Workspace) then
			for _, key in { "Idle", "Walk", "Run", "Attack" } do
				local track = (tracks :: any)[key] :: AnimationTrack?
				local animation = track and track.Animation
				if track and track.Length > 0 then
					loaded += 1
				elseif animation then
					table.insert(missing, animation.AnimationId)
				end
			end
		end
		if loaded == 0 then
			probed = false -- nothing to judge by; the next zombie tries again
			return
		end
		for _, id in missing do
			markBroken(id, "clip never loaded")
		end
	end)
end

-- Never errors: a track that cannot load is nil and is skipped by the functions below.
function ZombieVisuals.LoadTracks(rig: Model, humanoid: Humanoid): Tracks
	local tracks: Tracks = { motion = "", playbackSpeed = 1 }
	local animator = humanoid:FindFirstChildOfClass("Animator")
	if not animator then
		animator = Instance.new("Animator")
		animator.Parent = humanoid
	end
	tracks.Idle = loadTrack(animator :: Animator, "Idle")
	tracks.Walk = loadTrack(animator :: Animator, "Walk")
	tracks.Run = loadTrack(animator :: Animator, "Run")
	tracks.Attack = loadTrack(animator :: Animator, "Attack")
	if not probed then
		probe(rig, tracks)
	end
	return tracks
end

-- motion: "Idle", "Walk" or "Run". speed: current ground speed, to match the feet to the floor.
function ZombieVisuals.SetMotion(tracks: Tracks, motion: string, speed: number)
	local track = (tracks :: any)[motion] :: AnimationTrack?
	if tracks.motion ~= motion then
		local previous = (tracks :: any)[tracks.motion] :: AnimationTrack?
		if previous then
			previous:Stop(0.2)
		end
		if track then
			track:Play(0.2)
		end
		tracks.motion = motion
		tracks.playbackSpeed = 1
	end
	local animation = track and track.Animation
	local natural = if animation then NATURAL_SPEED[animation.AnimationId] else nil
	if track and natural then
		local playback = math.clamp(speed / natural, 0.6, 1.8)
		if math.abs(playback - tracks.playbackSpeed) > 0.1 then
			tracks.playbackSpeed = playback
			track:AdjustSpeed(playback)
		end
	end
end

function ZombieVisuals.PlayAttack(tracks: Tracks)
	if tracks.Attack then
		tracks.Attack:Play(0.05)
	end
end

return ZombieVisuals
