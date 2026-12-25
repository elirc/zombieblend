--!strict
-- SpawnDirector: feeds one round's zombies into the map through barricades in open zones.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")
local ServerStorage = game:GetService("ServerStorage")
local Workspace = game:GetService("Workspace")

local RoundConfig = require(ReplicatedStorage.MM_Core.RoundConfig)
local ZombieConfig = require(ReplicatedStorage.MM_Core.ZombieConfig)
local PlayerStates = require(ServerScriptService.MM_Core.PlayerStates)
local ZombieAI = require(ServerScriptService.MM_Core.ZombieAI)
local ZombieService = require(ServerScriptService.MM_Core.ZombieService)
local ZombieVisuals = require(ServerScriptService.MM_Core.ZombieVisuals)

local SpawnDirector = {}

export type SpawnPoint = { part: BasePart, barricade: Model, barricadeId: string, position: Vector3, zone: string }

local COLLISION_GROUP = "MM_Zombie"
local RETRY_SECONDS = 1
local HOME_ZONE = "Midway"
-- Set on every spawn because Clone() does not copy SetStateEnabled. Dead is off so that only
-- ZombieService decides when a zombie dies.
local DISABLED_STATES = {
	Enum.HumanoidStateType.Dead,
	Enum.HumanoidStateType.FallingDown,
	Enum.HumanoidStateType.Ragdoll,
	Enum.HumanoidStateType.GettingUp,
	Enum.HumanoidStateType.Climbing,
	Enum.HumanoidStateType.Seated,
	Enum.HumanoidStateType.PlatformStanding,
	Enum.HumanoidStateType.Flying,
}

local active = false
local round = 0
local queued = 0
local nextSpawnAt = 0
local spawnPoints: { SpawnPoint } = {}
local lastPart: BasePart? = nil
local warnedNoSpawns = false
local started = false

-- Higher for barricades near a living player, lower for ones already crowded.
function SpawnDirector.Weight(distance: number, crowd: number): number
	return 1 / ((25 + distance) ^ 2 * (1 + crowd / 4))
end

-- Index of the weight that roll in [0, 1) lands on, or nil when there is nothing to pick.
function SpawnDirector.PickIndex(weights: { number }, roll: number): number?
	local total = 0
	for _, weight in weights do
		total += weight
	end
	if total <= 0 then
		return nil
	end
	local mark = roll * total
	for index, weight in weights do
		mark -= weight
		if mark < 0 then
			return index
		end
	end
	return #weights
end

function SpawnDirector.IsZoneOpen(zone: string): boolean
	if zone == HOME_ZONE then
		return true
	end
	local economy = ReplicatedStorage:FindFirstChild("MM_Economy")
	local state = economy and economy:FindFirstChild("State")
	return state ~= nil and state:GetAttribute("Zone_" .. zone) == true
end

-- Every usable spawn part in Workspace, matched to its barricade. Tagged copies elsewhere are ignored.
local function readSpawnPoints(): { SpawnPoint }
	local barricades: { [string]: Model } = {}
	for _, model in CollectionService:GetTagged("MM_Barricade") do
		local id = model:GetAttribute("BarricadeId")
		local root = model:FindFirstChild("Root")
		if model:IsA("Model") and model:IsDescendantOf(Workspace) and type(id) == "string"
			and root and root:FindFirstChild("Inside") and root:FindFirstChild("Outside") then
			barricades[id] = model
		end
	end
	local points: { SpawnPoint } = {}
	for _, part in CollectionService:GetTagged("MM_ZombieSpawn") do
		local id = part:GetAttribute("BarricadeId")
		local zone = part:GetAttribute("Zone")
		local barricade = if type(id) == "string" then barricades[id] else nil
		if part:IsA("BasePart") and part:IsDescendantOf(Workspace) and barricade and type(zone) == "string" then
			table.insert(points, {
				part = part,
				barricade = barricade,
				barricadeId = id :: string,
				position = (barricade:FindFirstChild("Root") :: BasePart).Position,
				zone = zone,
			})
		end
	end
	return points
end

local function chooseSpawnPoint(): SpawnPoint?
	local targets = PlayerStates.GetTargets()
	local candidates: { SpawnPoint } = {}
	local weights: { number } = {}
	for _, point in spawnPoints do
		if point.part:IsDescendantOf(Workspace) and SpawnDirector.IsZoneOpen(point.zone) then
			local nearest = math.huge
			for _, target in targets do
				nearest = math.min(nearest, (target.root.Position - point.position).Magnitude)
			end
			local distance = if nearest == math.huge then 0 else nearest
			local weight = SpawnDirector.Weight(distance, ZombieAI.CountAtBarricade(point.barricadeId))
			if point.part == lastPart then
				weight *= 0.1 -- avoid two in a row on the same spot
			end
			table.insert(candidates, point)
			table.insert(weights, weight)
		end
	end
	local index = SpawnDirector.PickIndex(weights, math.random())
	return if index then candidates[index] else nil
end

local function spawnZombie(point: SpawnPoint, now: number)
	local model = ServerStorage.MM_Core.Assets.ZombieTemplate:Clone()
	local humanoid = model:FindFirstChildOfClass("Humanoid") :: Humanoid
	local root = model.PrimaryPart :: BasePart
	local variant = math.random(1, ZombieConfig.Variants)
	local speeds = ZombieConfig.Speeds :: { [string]: number }
	local speed = speeds[RoundConfig.speedTier(round, math.random())]

	model.Name = "Zombie"
	model:SetAttribute("ZombieType", "Walker")
	model:SetAttribute("Variant", variant)
	model:SetAttribute("State", "Spawning")
	model:SetAttribute("BarricadeId", point.barricadeId)
	for _, stateType in DISABLED_STATES do
		humanoid:SetStateEnabled(stateType, false)
	end
	ZombieVisuals.Apply(model, variant)
	for _, descendant in model:GetDescendants() do
		if descendant:IsA("BasePart") then
			pcall(function()
				descendant.CollisionGroup = COLLISION_GROUP
			end)
		end
	end

	local position = point.part.Position
	local toBarricade = point.position - position
	model:PivotTo(CFrame.lookAlong(position, Vector3.new(toBarricade.X, 0, toBarricade.Z)))
	ZombieService._Register(model, humanoid, root, RoundConfig.zombieHealth(round))
	model.Parent = Workspace.MM_Zombies
	pcall(function()
		root:SetNetworkOwner(nil)
	end)
	ZombieAI.Add(model, humanoid, root, speed, point.barricade, position, now)
	lastPart = point.part
end

-- Starts feeding a round. Barricades and spawns are read fresh every round.
function SpawnDirector.Begin(newRound: number, players: number, now: number)
	active = true
	round = newRound
	queued = RoundConfig.zombieTotal(newRound, players)
	nextSpawnAt = now
	spawnPoints = readSpawnPoints()
	ZombieService._SetQueued(queued)
end

-- Stops spawning. Live zombies are left to the caller.
function SpawnDirector.Stop()
	active = false
	queued = 0
	ZombieService._SetQueued(0)
end

function SpawnDirector.IsRoundCleared(): boolean
	return active and queued == 0 and ZombieService._AliveCount() == 0
end

function SpawnDirector.Step(players: number, now: number)
	if not active or queued <= 0 or now < nextSpawnAt then
		return
	end
	if ZombieService._AliveCount() >= RoundConfig.maxAlive(players) then
		return
	end
	local point = chooseSpawnPoint()
	if not point then
		if not warnedNoSpawns then
			warnedNoSpawns = true
			warn("[MM_Core] No MM_ZombieSpawn with a matching MM_Barricade in an open zone; retrying every second.")
		end
		spawnPoints = readSpawnPoints()
		nextSpawnAt = now + RETRY_SECONDS
		return
	end
	nextSpawnAt = now + RoundConfig.spawnInterval(round)
	spawnZombie(point, now)
	queued -= 1
	ZombieService._SetQueued(queued)
end

function SpawnDirector.Start()
	if started then
		return
	end
	started = true
	ZombieAI.SetRequeueHandler(function()
		if active then
			queued += 1
		end
		ZombieService._SetQueued(queued)
	end)
end

return SpawnDirector
