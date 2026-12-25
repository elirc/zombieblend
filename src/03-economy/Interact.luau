--!nonstrict
-- MM_Economy.Interact (owner: 03, internal helper).
-- Everything the fixture modules share: prompt creation, server-side re-checks, the per-player
-- purchase lock, Notify, tagged-fixture binding, and access to the other owners' pieces.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local Interact = {}

Interact.MaxActivationDistance = 9
Interact.ReachSlack = 4 -- studs of extra reach tolerated by the server check
Interact.WaitTime = 10

-- Tests replace these on a cloned copy of the module; at runtime they stay nil.
Interact.Overrides = {
	notifyPlayer = nil, -- (player, kind, data) -> ()
	notifyAll = nil, -- (kind, data) -> ()
	state = nil, -- stands in for ReplicatedStorage.MM_Economy.State
	coreState = nil, -- stands in for ReplicatedStorage.MM_Core.State (false = missing)
	weaponService = nil,
	weaponConfig = nil,
}

local warned = {}
function Interact.warnOnce(key: string, message: string)
	if not warned[key] then
		warned[key] = true
		warn("[MM_Economy] " .. message)
	end
end

-- Notify -------------------------------------------------------------------------------------

local function notifyRemote(): RemoteEvent?
	local economy = ReplicatedStorage:FindFirstChild("MM_Economy")
	local remotes = economy and economy:FindFirstChild("Remotes")
	local remote = remotes and remotes:FindFirstChild("Notify")
	if remote == nil then
		Interact.warnOnce("notify", "Remotes.Notify is missing; players get no purchase feedback")
	end
	return remote
end

function Interact.notify(player, kind: string, data)
	local override = Interact.Overrides.notifyPlayer
	if override then
		override(player, kind, data)
		return
	end
	if player.Parent == nil then
		return
	end
	local remote = notifyRemote()
	if remote then
		remote:FireClient(player, kind, data)
	end
end

function Interact.notifyAll(kind: string, data)
	local override = Interact.Overrides.notifyAll
	if override then
		override(kind, data)
		return
	end
	local remote = notifyRemote()
	if remote then
		remote:FireAllClients(kind, data)
	end
end

function Interact.deny(player, reason: string, cost: number?)
	Interact.notify(player, "Denied", { reason = reason, cost = cost })
end

function Interact.purchased(player, what: string, id: string, cost: number)
	Interact.notify(player, "Purchased", { what = what, id = id, cost = cost })
end

-- Other owners' pieces (any of them may be missing) --------------------------------------------

function Interact.state(): Instance?
	if Interact.Overrides.state then
		return Interact.Overrides.state
	end
	local economy = ReplicatedStorage:FindFirstChild("MM_Economy")
	return economy and economy:FindFirstChild("State")
end

-- MM_Core.State (01), or nil when it never appears. Waits at most once.
local coreLooked = false
local coreCached = nil
function Interact.coreState(): Instance?
	local override = Interact.Overrides.coreState
	if override ~= nil then
		return override or nil
	end
	if coreCached == nil and not coreLooked then
		local core = ReplicatedStorage:WaitForChild("MM_Core", Interact.WaitTime)
		coreCached = core and core:WaitForChild("State", Interact.WaitTime)
		coreLooked = true
		if coreCached == nil then
			Interact.warnOnce("core", "MM_Core.State is missing; running stand-alone (endless intermission, no rounds)")
		end
	end
	return coreCached
end

function Interact.coreAttribute(name: string)
	local core = Interact.coreState()
	return core and core:GetAttribute(name)
end

function Interact.gameId(): number
	return Interact.coreAttribute("GameId") or 0
end

-- Runs fn every time a new game begins.
function Interact.onNewGame(fn: () -> ())
	local core = Interact.coreState()
	if core then
		core:GetAttributeChangedSignal("GameId"):Connect(fn)
	end
end

local function loadModule(key: string, root: Instance, folderName: string, moduleName: string, effect: string)
	local folder = root:WaitForChild(folderName, Interact.WaitTime)
	local module = folder and folder:WaitForChild(moduleName, Interact.WaitTime)
	if module == nil then
		Interact.warnOnce(key, moduleName .. " is missing; " .. effect)
		return nil
	end
	local ok, result = pcall(require, module)
	if not ok then
		Interact.warnOnce(key, moduleName .. " failed to load (" .. tostring(result) .. "); " .. effect)
		return nil
	end
	return result
end

function Interact.weaponService()
	return Interact.Overrides.weaponService
		or loadModule("weaponService", ServerScriptService, "MM_Weapons", "WeaponService", "weapons cannot be bought")
end

function Interact.weaponConfig()
	return Interact.Overrides.weaponConfig
		or loadModule("weaponConfig", ReplicatedStorage, "MM_Weapons", "WeaponConfig", "weapons cannot be bought")
end

-- Prompts --------------------------------------------------------------------------------------

export type PromptOptions = { Name: string, ActionText: string, ObjectText: string?, HoldDuration: number?, Enabled: boolean? }

-- Finds or creates one prompt under part and gives it the section 6.2 settings.
function Interact.makePrompt(part: Instance, options: PromptOptions): ProximityPrompt
	local prompt = part:FindFirstChild(options.Name)
	if prompt == nil then
		prompt = Instance.new("ProximityPrompt")
		prompt.Name = options.Name
	end
	prompt.KeyboardKeyCode = Enum.KeyCode.F
	prompt.GamepadKeyCode = Enum.KeyCode.ButtonX
	prompt.RequiresLineOfSight = false
	prompt.MaxActivationDistance = Interact.MaxActivationDistance
	prompt.Exclusivity = Enum.ProximityPromptExclusivity.OnePerButton
	prompt.Style = Enum.ProximityPromptStyle.Default
	prompt.ActionText = options.ActionText
	prompt.ObjectText = options.ObjectText or ""
	prompt.HoldDuration = options.HoldDuration or 0.25
	prompt.Enabled = options.Enabled ~= false
	prompt.Parent = part
	return prompt
end

function Interact.rootOf(player): BasePart?
	local character = player.Character
	return character and character:FindFirstChild("HumanoidRootPart")
end

function Interact.withinReach(player, prompt: ProximityPrompt): boolean
	local root = Interact.rootOf(player)
	local part = prompt.Parent
	if root == nil or part == nil or not part:IsA("BasePart") then
		return false
	end
	return (root.Position - part.Position).Magnitude <= prompt.MaxActivationDistance + Interact.ReachSlack
end

-- Server re-check for every prompt. Returns ok, and a Denied reason when there is one worth showing.
function Interact.check(player, prompt: ProximityPrompt): (boolean, string?)
	if player.Parent == nil or not prompt.Enabled then
		return false, nil
	end
	if player:GetAttribute("LifeState") ~= "Alive" then
		return false, "NotAlive"
	end
	if not Interact.withinReach(player, prompt) then
		return false, nil
	end
	return true, nil
end

-- One transaction per player at a time. If a handler yields (weapon hand-over), a second trigger
-- from the same player is dropped instead of being charged again.
local inTransaction = setmetatable({}, { __mode = "k" })

function Interact.transact(player, prompt: ProximityPrompt, handler: () -> ())
	if inTransaction[player] then
		return
	end
	local ok, reason = Interact.check(player, prompt)
	if not ok then
		if reason then
			Interact.deny(player, reason)
		end
		return
	end
	inTransaction[player] = true
	local success, err = pcall(handler)
	inTransaction[player] = nil
	if not success then
		warn("[MM_Economy] " .. prompt:GetFullName() .. " handler failed: " .. tostring(err))
	end
end

-- Fixtures -------------------------------------------------------------------------------------

-- Calls bind once for every tagged fixture in Workspace, now and later.
function Interact.bindTagged(tag: string, bind: (Instance) -> ())
	local bound = setmetatable({}, { __mode = "k" })
	local function tryBind(fixture: Instance)
		if bound[fixture] or not fixture:IsDescendantOf(workspace) then
			return
		end
		bound[fixture] = true
		local ok, err = pcall(bind, fixture)
		if not ok then
			warn("[MM_Economy] could not bind " .. fixture:GetFullName() .. ": " .. tostring(err))
		end
	end
	CollectionService:GetInstanceAddedSignal(tag):Connect(tryBind)
	for _, fixture in CollectionService:GetTagged(tag) do
		tryBind(fixture)
	end
end

function Interact.promptPart(fixture: Instance): BasePart
	local part = fixture:FindFirstChild("PromptPart") or fixture:WaitForChild("PromptPart", 5)
	assert(part and part:IsA("BasePart"), "fixture has no PromptPart")
	return part
end

-- Remembers how the parts and decals under root look, so they can be hidden and restored.
function Interact.capture(root: Instance)
	local entries = {}
	local function add(instance: Instance)
		if instance:IsA("BasePart") then
			table.insert(entries, {
				instance = instance,
				transparency = instance.Transparency,
				canCollide = instance.CanCollide,
				canQuery = instance.CanQuery,
			})
		elseif instance:IsA("Decal") then
			table.insert(entries, { instance = instance, transparency = instance.Transparency })
		end
	end
	add(root)
	for _, descendant in root:GetDescendants() do
		add(descendant)
	end
	return entries
end

function Interact.setShown(entries, shown: boolean)
	for _, entry in entries do
		local instance = entry.instance
		instance.Transparency = if shown then entry.transparency else 1
		if entry.canCollide ~= nil then
			instance.CanCollide = shown and entry.canCollide
			instance.CanQuery = shown and entry.canQuery
		end
	end
end

-- Where a part resting at rest ends up after swinging by angle around axis through the hinge point
-- pivot. With axis = the fixture's right vector, positive angles lift the front edge.
function Interact.hinge(rest: CFrame, pivot: Vector3, axis: Vector3, angle: number): CFrame
	local rotation = CFrame.fromAxisAngle(axis, angle)
	return CFrame.new(pivot) * rotation * CFrame.new(-pivot) * rest
end

return Interact
