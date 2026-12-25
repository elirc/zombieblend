--!strict
-- MM_CoreClient: visual polish only. Topples and fades a zombie's corpse on this client.
-- The server anchors the corpse, stops its collisions and destroys it after ZombieConfig.CorpseSeconds.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local core = ReplicatedStorage:WaitForChild("MM_Core", 10)
local configModule = core and core:WaitForChild("ZombieConfig", 10)
if not configModule then
	warn("[MM_CoreClient] MM_Core.ZombieConfig is missing; corpses will not topple.")
	return
end
local ZombieConfig = require(configModule) :: any

type Corpse = { model: Model, parts: { BasePart }, ground: CFrame, height: number, angle: number, startedAt: number }

local TAG = "MM_Zombie"
local FALL_SECONDS = 0.45
local FADE_SECONDS = 0.5
local LYING_HEIGHT = 0.5 -- half a body's thickness, so it rests on the floor

local corpses: { Corpse } = {}
local watched: { [Model]: RBXScriptConnection } = {}
local updateConnection: RBXScriptConnection? = nil

local function update()
	local now = os.clock()
	for index = #corpses, 1, -1 do
		local corpse = corpses[index]
		local elapsed = now - corpse.startedAt
		if not corpse.model.Parent or elapsed > ZombieConfig.CorpseSeconds + 1 then
			table.remove(corpses, index)
			continue
		end
		local fall = math.clamp(elapsed / FALL_SECONDS, 0, 1)
		if fall < 1 or elapsed < FALL_SECONDS + 0.1 then
			fall *= fall
			corpse.model:PivotTo(
				corpse.ground
					* CFrame.new(0, LYING_HEIGHT * fall, 0)
					* CFrame.Angles(corpse.angle * fall, 0, 0)
					* CFrame.new(0, corpse.height, 0)
			)
		end
		local fade = math.clamp((elapsed - (ZombieConfig.CorpseSeconds - FADE_SECONDS)) / FADE_SECONDS, 0, 1)
		if fade > 0 then
			for _, part in corpse.parts do
				part.LocalTransparencyModifier = fade
			end
		end
	end
	if #corpses == 0 and updateConnection then
		updateConnection:Disconnect()
		updateConnection = nil
	end
end

local function startFall(model: Model)
	local root = model:FindFirstChild("HumanoidRootPart")
	if not (root and root:IsA("BasePart")) then
		return -- not streamed in here
	end
	local pivot = model:GetPivot()
	local params = RaycastParams.new()
	params.ExcludeInstances = { model }
	params.RespectCanCollide = true
	local hit = Workspace:Raycast(pivot.Position, Vector3.new(0, -20, 0), params)
	local height = if hit then hit.Distance else 3.2

	local parts = {}
	for _, descendant in model:GetDescendants() do
		if descendant:IsA("BasePart") then
			table.insert(parts, descendant)
		end
	end
	table.insert(corpses, {
		model = model,
		parts = parts,
		ground = pivot * CFrame.new(0, -height, 0),
		height = math.min(height, 3.2),
		angle = if math.random() < 0.7 then math.rad(88) else -math.rad(88), -- mostly backward
		startedAt = os.clock(),
	})
	if not updateConnection then
		updateConnection = RunService.PreSimulation:Connect(update)
	end
end

local function unwatch(model: Model)
	local connection = watched[model]
	if connection then
		connection:Disconnect()
		watched[model] = nil
	end
end

local function watch(instance: Instance)
	if not instance:IsA("Model") or watched[instance] then
		return
	end
	local model = instance
	watched[model] = model:GetAttributeChangedSignal("State"):Connect(function()
		if model:GetAttribute("State") == "Dead" then
			unwatch(model)
			startFall(model)
		end
	end)
	model.Destroying:Once(function()
		unwatch(model)
	end)
end

CollectionService:GetInstanceAddedSignal(TAG):Connect(watch)
for _, instance in CollectionService:GetTagged(TAG) do
	watch(instance)
end
