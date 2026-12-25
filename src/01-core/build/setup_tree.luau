-- Edit-mode build step: creates every MM_Core instance except script sources. Safe to run again.
-- Run with execute_luau (datamodel Edit). The rig is fetched first because that call yields;
-- everything after it is one non-yielding find-or-create block.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")
local ServerStorage = game:GetService("ServerStorage")
local StarterPlayerScripts = game:GetService("StarterPlayer").StarterPlayerScripts

local rig = Players:CreateHumanoidModelFromDescriptionAsync(Instance.new("HumanoidDescription"), Enum.HumanoidRigType.R15)

local function ensure(parent, className, name)
	local found = parent:FindFirstChild(name)
	if not found then
		found = Instance.new(className)
		found.Name = name
		found.Parent = parent
	end
	assert(found.ClassName == className, found:GetFullName() .. " is a " .. found.ClassName)
	return found
end

local shared = ensure(ReplicatedStorage, "Folder", "MM_Core")
local state = ensure(shared, "Configuration", "State")
for name, value in { Phase = "Waiting", Round = 0, GameId = 0, ZombiesAlive = 0, ZombiesRemaining = 0, PhaseEndsAt = 0 } do
	state:SetAttribute(name, value)
end
ensure(shared, "ModuleScript", "RoundConfig")
ensure(shared, "ModuleScript", "ZombieConfig")

local server = ensure(ServerScriptService, "Folder", "MM_Core")
local newMain = server:FindFirstChild("Main") == nil
local main = ensure(server, "Script", "Main")
if newMain then
	main.Source = "-- filled in by the push step\n"
end
for _, name in { "GameService", "SpawnDirector", "ZombieService", "ZombieAI", "ZombieVisuals", "PlayerStates", "HitTurns" } do
	ensure(server, "ModuleScript", name)
end

local storage = ensure(ServerStorage, "Folder", "MM_Core")
ensure(ensure(storage, "Folder", "Signals"), "BindableEvent", "ZombieHit")
local assets = ensure(storage, "Folder", "Assets")
ensure(assets, "Folder", "ZombieSkins")
ensure(storage, "Folder", "Tests")
ensure(StarterPlayerScripts, "LocalScript", "MM_CoreClient")
ensure(workspace, "Folder", "MM_Zombies")

-- Template rig
for _, child in rig:GetDescendants() do
	if child.Name == "Animate" or child:IsA("BodyColors") or child:IsA("WrapTarget") or child:IsA("HumanoidDescription") then
		child:Destroy()
	end
end
rig.Name = "ZombieTemplate"
rig.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
rig.PrimaryPart = rig.HumanoidRootPart
rig:SetAttribute("ZombieType", "Walker")
rig:SetAttribute("Variant", 1)
rig:SetAttribute("State", "Spawning")
rig:SetAttribute("BarricadeId", "")

local humanoid = rig:FindFirstChildOfClass("Humanoid")
humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
humanoid.HealthDisplayType = Enum.HumanoidHealthDisplayType.AlwaysOff
humanoid.NameDisplayDistance = 0
humanoid.HealthDisplayDistance = 0
humanoid.RequiresNeck = false
humanoid.BreakJointsOnDeath = false
humanoid.UseJumpPower = false
humanoid.JumpHeight = 5
humanoid.WalkSpeed = 7
-- Humanoid states are disabled at spawn (SpawnDirector): Clone() does not copy SetStateEnabled.

local noShadow = { LeftHand = true, RightHand = true, LeftFoot = true, RightFoot = true, LeftLowerArm = true, RightLowerArm = true, LeftLowerLeg = true, RightLowerLeg = true }
for _, part in rig:GetDescendants() do
	if part:IsA("BasePart") then
		part.Anchored = false
		part.Color = Color3.fromRGB(116, 150, 98)
		part.CanTouch = false
		if part.Name == "HumanoidRootPart" then
			part.Transparency = 1
			part.CastShadow = false
		elseif noShadow[part.Name] then
			part.CastShadow = false
		end
		pcall(function()
			part.CollisionGroup = "MM_Zombie"
		end)
	end
end

-- Slack jaw and scowl on the placeholder's built-in face
local face = rig.Head:FindFirstChildOfClass("FaceControls")
if face then
	for _, control in { "JawDrop", "LeftBrowLowerer", "RightBrowLowerer", "LeftUpperLipRaiser", "RightUpperLipRaiser", "LeftLipStretcher", "RightLipStretcher" } do
		face[control] = 1
	end
end

local old = assets:FindFirstChild("ZombieTemplate")
if old then
	old:Destroy()
end
rig:PivotTo(CFrame.new(0, 3.19, 0))
rig.Parent = assets

game:GetService("ChangeHistoryService"):SetWaypoint("MM_Core tree and zombie template")
return "ok"
