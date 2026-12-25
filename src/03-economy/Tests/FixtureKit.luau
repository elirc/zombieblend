--!nonstrict
-- Shared test support for MM_Economy (owner: 03). Not a test case itself.
-- require(FixtureKit)("kit") returns the helpers. When a test runner calls it with its context, it
-- registers a single check that every fixture kind can be built.
--
-- Everything is built outside the DataModel: fixtures here carry no tags and never enter Workspace.

local ServerScriptService = game:GetService("ServerScriptService")

local Kit = {}

-- Fixtures to the ARCHITECTURE.md section 7 contract ---------------------------------------------

local function part(parent: Instance, name: string, size: Vector3, cframe: CFrame): BasePart
	local result = Instance.new("Part")
	result.Name = name
	result.Anchored = true
	result.Size = size
	result.CFrame = cframe
	result.Parent = parent
	return result
end

local function fixture(name: string, at: CFrame, attributes): (Model, Model)
	local model = Instance.new("Model")
	model.Name = name
	for key, value in attributes do
		model:SetAttribute(key, value)
	end
	local root = part(model, "Root", Vector3.one, at)
	local promptPart = part(model, "PromptPart", Vector3.one, at + Vector3.new(0, 3.5, 0))
	for _, hidden in { root, promptPart } do
		hidden.Transparency = 1
		hidden.CanCollide = false
		hidden.CanQuery = false
		hidden.CanTouch = false
	end
	model.PrimaryPart = root
	local visual = Instance.new("Model")
	visual.Name = "Visual"
	visual.Parent = model
	return model, visual
end

function Kit.barricade(at: CFrame): Model
	local model = fixture("Barricade_T1", at, { BarricadeId = "T1", Zone = "Midway", MaxBoards = 6, Boards = 6 })
	local boards = Instance.new("Folder")
	boards.Name = "Boards"
	boards.Parent = model
	for index = 1, 6 do
		part(boards, "Board" .. index, Vector3.new(7.5, 1, 0.3), at + Vector3.new(0, index, 0))
	end
	return model
end

function Kit.door(at: CFrame): Model
	local model = fixture("Door_WheelYard", at, {
		DoorId = "Door_WheelYard", UnlocksZone = "WheelYard", Cost = 750, DisplayName = "Wheel Yard Gate", Open = false,
	})
	local blocker = Instance.new("Model")
	blocker.Name = "Blocker"
	blocker.Parent = model
	part(blocker, "Gate", Vector3.new(12, 9, 1), at + Vector3.new(0, 4.5, 0))
	local glass = part(blocker, "Window", Vector3.new(2, 2, 1), at + Vector3.new(0, 6, 0))
	glass.Transparency = 0.5
	glass.CanCollide = false
	return model
end

function Kit.wallBuy(at: CFrame, weaponId: string): Model
	return (fixture("WallBuy_" .. weaponId, at, { WeaponId = weaponId }))
end

function Kit.perkMachine(at: CFrame, perkId: string): Model
	return (fixture("Perk_" .. perkId, at, { PerkId = perkId }))
end

function Kit.luckyDip(at: CFrame): Model
	local model, visual = fixture("LuckyDip", at, { Cost = 950 })
	part(visual, "Crate", Vector3.new(6, 2.5, 3), at + Vector3.new(0, 1.25, 0))
	part(visual, "Lid", Vector3.new(6, 0.5, 3), at + Vector3.new(0, 2.75, 0))
	local point = Instance.new("Attachment")
	point.Name = "DisplayPoint"
	point.Position = Vector3.new(0, 4.5, 0)
	point.Parent = model.PrimaryPart
	return model
end

function Kit.powerSwitch(at: CFrame): Model
	local model, visual = fixture("PowerSwitch", at, {})
	part(visual, "Lever", Vector3.new(0.4, 1.6, 0.4), at + Vector3.new(0, 3.5, 0))
	return model
end

-- Stand-ins for Player and for builder 02's modules -----------------------------------------------

local nextUserId = 0

local FakePlayer = {}
FakePlayer.__index = FakePlayer

function FakePlayer:GetAttribute(name: string)
	return self.attributes[name]
end

function FakePlayer:SetAttribute(name: string, value: any)
	if name == "LifeState" and self.attributes[name] ~= value then
		table.insert(self.history, value or "nil")
	end
	self.attributes[name] = value
end

Kit.Weapons = {
	ticket_puncher = { Id = "ticket_puncher", Name = "Ticket Puncher", InLuckyDip = false },
	midway_carbine = { Id = "midway_carbine", Name = "Midway Carbine", Cost = 600, InLuckyDip = true },
	rattler_smg = { Id = "rattler_smg", Name = "Rattler", Cost = 1000, InLuckyDip = true },
	coaster_ar = { Id = "coaster_ar", Name = "Coaster AR", Cost = 1500, InLuckyDip = true },
	high_striker = { Id = "high_striker", Name = "High Striker", InLuckyDip = true },
}

-- options on the returned table: failGive, errorGive, ammoFull, yieldTime
local function fakeWeaponService()
	local service = { slots = {}, gives = 0, refills = 0 }
	local function slotsOf(player)
		service.slots[player] = service.slots[player] or { "ticket_puncher", "" }
		return service.slots[player]
	end
	function service.GetLoadout(player)
		return { slots = table.clone(slotsOf(player)), active = 1 }
	end
	function service.HasWeapon(player, id)
		return table.find(slotsOf(player), id) ~= nil
	end
	function service.GiveWeapon(player, id)
		if service.yieldTime then
			task.wait(service.yieldTime)
		end
		if service.errorGive then
			error("GiveWeapon broke")
		end
		if service.failGive or service.HasWeapon(player, id) then
			return false, "refused"
		end
		service.gives += 1
		slotsOf(player)[2] = id
		return true
	end
	function service.RefillAmmo(_player, _id)
		if service.ammoFull then
			return false
		end
		service.refills += 1
		return true
	end
	return service
end

-- A private copy of the MM_Economy server modules with everything around them faked ----------------

local Sandbox = {}
Sandbox.__index = Sandbox

-- options.standalone: no MM_Core.State
function Kit.sandbox(options)
	options = options or {}
	local folder = ServerScriptService:WaitForChild("MM_Economy"):Clone()
	local main = folder:FindFirstChild("Main")
	if main then
		main:Destroy()
	end
	local self = setmetatable({
		folder = folder,
		world = Instance.new("Folder"), -- unparented; stands in for Workspace
		state = Instance.new("Configuration"),
		time = 1000,
		log = {},
		loads = 0,
		loadMode = "ok",
		service = fakeWeaponService(),
	}, Sandbox)
	self.Interact = require(folder.Interact)
	self.Interact.Overrides.notifyPlayer = function(player, kind, data)
		table.insert(self.log, { to = player, kind = kind, data = data })
	end
	self.Interact.Overrides.notifyAll = function(kind, data)
		table.insert(self.log, { to = "all", kind = kind, data = data })
	end
	self.Interact.Overrides.state = self.state
	self.Interact.Overrides.weaponService = self.service
	self.Interact.Overrides.weaponConfig = { Weapons = Kit.Weapons }
	if options.standalone then
		self.Interact.Overrides.coreState = false
	else
		self.core = Instance.new("Configuration")
		self.core:SetAttribute("Phase", "Intermission")
		self.core:SetAttribute("Round", 0)
		self.core:SetAttribute("GameId", 1)
		self.Interact.Overrides.coreState = self.core
	end
	for _, name in { "Points", "PlayerLife", "Barricades", "Doors", "WallBuys", "LuckyDip", "Perks", "Power" } do
		self[name] = require(folder[name])
	end
	self.Barricades.now = function()
		return self.time
	end
	self.life = self.PlayerLife.new({
		now = function()
			return self.time
		end,
		getPhase = function()
			return self.core and self.core:GetAttribute("Phase")
		end,
		getSpawn = function(slot)
			return CFrame.new(slot * 4, 5, 0)
		end,
		loadCharacter = function(player)
			self:_load(player)
		end,
		spectatorFocus = function()
			return nil
		end,
		fallY = -470,
	})
	self.PlayerLife.use(self.life)
	return self
end

function Sandbox:_load(player)
	self.loads += 1
	if self.loadMode == "error" then
		error("avatar service is down")
	elseif self.loadMode == "hang" then
		coroutine.yield()
	end
	if player.Character then
		player.Character:Destroy()
	end
	local character = Instance.new("Model")
	character.Name = player.Name
	if self.loadMode ~= "incomplete" then
		local root = part(character, "HumanoidRootPart", Vector3.new(2, 2, 1), CFrame.new(0, 5, 0))
		character.PrimaryPart = root
	end
	part(character, "Head", Vector3.one, CFrame.new(0, 7, 0))
	local spawnShield = Instance.new("ForceField") -- what the template's SpawnLocation does
	spawnShield.Parent = character
	Instance.new("Humanoid").Parent = character
	character.Parent = self.world
	player.Character = character
end

-- Adds a player; connected unless told otherwise.
function Sandbox:player(name: string, connected: boolean?)
	nextUserId += 1
	local player = setmetatable({
		Name = name,
		DisplayName = name,
		UserId = nextUserId,
		Parent = self.world,
		Character = nil,
		attributes = {},
		history = {},
	}, FakePlayer)
	self.life:AddPlayer(player)
	if connected ~= false then
		self.life:Connected(player)
	end
	return player
end

function Sandbox:leave(player)
	self.life:RemovePlayer(player)
	player.Parent = nil
	if player.Character then
		player.Character:Destroy()
		player.Character = nil
	end
end

function Sandbox:advance(seconds: number)
	local steps = math.floor(seconds / 0.1 + 0.5)
	for _ = 1, steps do
		self.time += 0.1
		self.life:Step()
	end
end

function Sandbox:phase(phase: string)
	self.core:SetAttribute("Phase", phase)
	self.life:OnPhase(phase)
end

-- The order builder 01 uses: GameId first, then Phase.
function Sandbox:newGame()
	self.core:SetAttribute("GameId", self.core:GetAttribute("GameId") + 1)
	self.life:OnNewGame()
	self:phase("Intermission")
end

function Sandbox:round(number: number)
	self.core:SetAttribute("Round", number)
	self:phase("InRound")
end

function Sandbox:hit(player, damage: number)
	player.Character.Humanoid:TakeDamage(damage)
	self.life:Step()
end

function Sandbox:health(player): number
	return player.Character.Humanoid.Health
end

function Sandbox:record(player)
	return self.life.records[player]
end

function Sandbox:prompt(player): ProximityPrompt?
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	return root and root:FindFirstChild("RevivePrompt")
end

function Sandbox:beside(player, target: Vector3)
	player.Character:PivotTo(CFrame.new(target))
end

-- How many messages of this kind were sent (optionally to one player).
function Sandbox:count(kind: string, to: any?): number
	local count = 0
	for _, entry in self.log do
		if entry.kind == kind and (to == nil or entry.to == to) then
			count += 1
		end
	end
	return count
end

function Sandbox:lastDenied(player): string?
	for index = #self.log, 1, -1 do
		local entry = self.log[index]
		if entry.kind == "Denied" and entry.to == player then
			return entry.data.reason
		end
	end
	return nil
end

return function(arg)
	if arg == "kit" then
		return Kit
	end
	arg.test("every fixture kind can be built", function()
		local at = CFrame.new(0, 0, 0)
		for _, model in {
			Kit.barricade(at), Kit.door(at), Kit.wallBuy(at, "midway_carbine"),
			Kit.perkMachine(at, "SecondAct"), Kit.luckyDip(at), Kit.powerSwitch(at),
		} do
			arg.expect.truthy(model.PrimaryPart and model:FindFirstChild("PromptPart"))
		end
	end)
	return nil
end
