--!strict
-- ZombieService: registry, health, damage and death of zombies (ARCHITECTURE.md section 5.1).
-- Damage() is the only way a zombie loses health. Functions starting with "_" are for MM_Core only.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
local Workspace = game:GetService("Workspace")

local ZombieConfig = require(ReplicatedStorage.MM_Core.ZombieConfig)

local ZombieService = {}

export type DamageInfo = {
	weaponId: string,
	headshot: boolean,
	melee: boolean,
	hitPart: BasePart?,
	hitPosition: Vector3?,
}
export type DamageResult = { applied: boolean, killed: boolean, healthLeft: number }

type Record = {
	model: Model,
	humanoid: Humanoid,
	root: BasePart,
	health: number,
}

local TAG = "MM_Zombie"

local records: { [Model]: Record } = {}
local aliveCount = 0
local queuedCount = 0
local started = false

local function publish()
	local state = ReplicatedStorage.MM_Core.State
	if state:GetAttribute("ZombiesAlive") ~= aliveCount then
		state:SetAttribute("ZombiesAlive", aliveCount)
	end
	local remaining = aliveCount + queuedCount
	if state:GetAttribute("ZombiesRemaining") ~= remaining then
		state:SetAttribute("ZombiesRemaining", remaining)
	end
end

local function die(record: Record)
	local model = record.model
	records[model] = nil
	aliveCount -= 1

	model:SetAttribute("State", "Dead")
	CollectionService:RemoveTag(model, TAG)

	-- The state machine would keep switching torso collision back on.
	record.humanoid.EvaluateStateMachine = false
	-- Anchored so the non-colliding corpse stays put; MM_CoreClient topples and fades it.
	record.root.Anchored = true
	for _, descendant in model:GetDescendants() do
		if descendant:IsA("BasePart") then
			descendant.CanCollide = false
			descendant.CanQuery = false
			descendant.CanTouch = false
		end
	end
	local animator = record.humanoid:FindFirstChildOfClass("Animator")
	if animator then
		for _, track in animator:GetPlayingAnimationTracks() do
			track:AdjustSpeed(0)
		end
	end

	task.delay(ZombieConfig.CorpseSeconds, function()
		model:Destroy()
	end)
end

function ZombieService.Start()
	if started then
		return
	end
	started = true
	Workspace.MM_Zombies:ClearAllChildren()
	publish()
end

-- amount is final (the caller already applied the head multiplier).
function ZombieService.Damage(zombie: Model, amount: number, attacker: Player?, info: DamageInfo): DamageResult
	local record = records[zombie]
	if not record or type(amount) ~= "number" or not (amount > 0) then
		return { applied = false, killed = false, healthLeft = if record then record.health else 0 }
	end

	record.health = math.max(0, record.health - amount)
	local killed = record.health <= 0
	if killed then
		die(record)
		publish()
	else
		record.humanoid.Health = record.health
	end

	local result: DamageResult = { applied = true, killed = killed, healthLeft = record.health }
	ServerStorage.MM_Core.Signals.ZombieHit:Fire(attacker, zombie, info, result)
	return result
end

-- Any descendant of a live zombie (or the zombie itself) -> that zombie, else nil.
function ZombieService.GetZombieFromPart(part: Instance): Model?
	local node: Instance? = part
	while node do
		if records[node :: Model] then
			return node :: Model
		end
		node = node.Parent
	end
	return nil
end

function ZombieService.GetAlive(): { Model }
	local alive = {}
	for model in records do
		table.insert(alive, model)
	end
	return alive
end

-- Kills every live zombie with no attacker and no ZombieHit (no points). Used on game over and new game.
function ZombieService.KillAll()
	for _, model in ZombieService.GetAlive() do
		die(records[model])
	end
	publish()
end

-- MM_Core only: starts tracking a spawned zombie. Tags it and sets its health.
function ZombieService._Register(model: Model, humanoid: Humanoid, root: BasePart, health: number)
	records[model] = { model = model, humanoid = humanoid, root = root, health = health }
	aliveCount += 1
	humanoid.MaxHealth = health
	humanoid.Health = health
	CollectionService:AddTag(model, TAG)
end

-- MM_Core only: removes a zombie that got stuck or lost, without counting it as a kill.
function ZombieService._Discard(model: Model)
	if records[model] then
		records[model] = nil
		aliveCount -= 1
		CollectionService:RemoveTag(model, TAG)
	end
	model:Destroy()
end

function ZombieService._IsAlive(model: Model): boolean
	return records[model] ~= nil
end

function ZombieService._AliveCount(): number
	return aliveCount
end

-- MM_Core only: how many zombies are still to spawn this round. Publishes both counters.
function ZombieService._SetQueued(count: number)
	queuedCount = count
	publish()
end

return ZombieService
