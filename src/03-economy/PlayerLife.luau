--!nonstrict
-- MM_Economy.PlayerLife (owner: 03). ARCHITECTURE.md sections 4.1, 4.3 and 5.3.
-- The only writer of LifeState, DownedEndsAt, Perk_*, Downs and Revives, and the only code that
-- loads characters.
--
-- One record per player, one 10 Hz Step that owns every timer (bleed-out, self-revive, revive hold,
-- immunity, regeneration, falls, load retries). Nothing uses task.delay, so there is no stale timer
-- to cancel when a player leaves or a game resets, and tests can drive it with a fake clock.
--
--   nil --connected--> Alive --health 0--> Downed --revive--> Alive
--                        |        \--solo + Second Act--> SelfReviving --6 s--> Alive
--                        |                 Downed --30 s--> Spectating --next intermission--> Alive
--                        \--fell / reset--> Spectating

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local EconomyConfig = require(ReplicatedStorage:WaitForChild("MM_Economy"):WaitForChild("EconomyConfig"))
local Interact = require(script.Parent:WaitForChild("Interact"))
local Points = require(script.Parent:WaitForChild("Points"))

local LIFE = EconomyConfig.Life
local STEP_TIME = 0.1
local LOAD_RETRY = 3
local LOAD_TIMEOUT = 20 -- LoadCharacterAsync can hang on a slow avatar download
local CALM_GRACE = 1 -- seconds before Step itself revives / respawns someone between rounds
local HOLD_TOLERANCE = 0.8 -- a client-timed revive may arrive slightly early on the server clock
local PLAYER_GROUP = "MM_Player"
local SHIELD_NAME = "MM_Immunity"
local FALLBACK_SPAWN = CFrame.new(-305, 12, 58)

local PlayerLife = {}
local Life = {}
Life.__index = Life

-- Pure rules -----------------------------------------------------------------------------------

-- Where a joining player starts. phase nil = stand-alone mode.
function PlayerLife.joinState(phase: string?): string
	if phase == nil or phase == "Waiting" or phase == "Intermission" then
		return "Alive"
	end
	return "Spectating"
end

function PlayerLife.downState(solo: boolean, hasSecondAct: boolean): string
	return if solo and hasSecondAct then "SelfReviving" else "Downed"
end

function PlayerLife.reviveTime(reviverHasSecondAct: boolean): number
	return if reviverHasSecondAct then LIFE.FastReviveTime else LIFE.ReviveTime
end

function PlayerLife.maxHealth(hasTonic: boolean): number
	return if hasTonic then LIFE.TonicMaxHealth else LIFE.MaxHealth
end

function PlayerLife.regenerate(health: number, maxHealth: number, sinceDamage: number, dt: number): number
	if sinceDamage < LIFE.RegenDelay or health >= maxHealth then
		return health
	end
	return math.min(maxHealth, health + maxHealth / LIFE.RegenTime * dt)
end

-- Controller -----------------------------------------------------------------------------------

-- deps: now(), getPhase() (nil = stand-alone), getSpawn(slot), loadCharacter(player) (may yield),
-- spectatorFocus(), fallY
function PlayerLife.new(deps)
	return setmetatable({
		deps = deps,
		records = {},
		lastStep = deps.now(),
		sawHold = false,
	}, Life)
end

function Life:_freeSlot(): number
	local used = {}
	for _, rec in self.records do
		used[rec.slot] = true
	end
	local slot = 1
	while used[slot] do
		slot += 1
	end
	return slot
end

function Life:_setState(rec, state: string?)
	rec.state = state
	rec.stateSince = self.deps.now()
	rec.player:SetAttribute("LifeState", state)
end

function Life:PlayerCount(): number
	local count = 0
	for _, rec in self.records do
		if rec.connected then
			count += 1
		end
	end
	return count
end

function Life:IsSolo(): boolean
	return self:PlayerCount() <= 1
end

-- Joining and leaving --------------------------------------------------------------------------

function Life:AddPlayer(player)
	if self.records[player] then
		return self.records[player]
	end
	local rec = {
		player = player,
		slot = self:_freeSlot(),
		state = nil,
		stateSince = self.deps.now(),
		connected = false,
		removed = false,
		-- character
		character = nil,
		humanoid = nil,
		root = nil,
		connections = {},
		died = false, -- the Humanoid really died in spite of the disabled Dead state
		loading = false,
		loadId = 0,
		loadStartedAt = 0,
		wantsAlive = false,
		nextLoadAt = 0,
		loadCFrame = nil,
		-- health
		lastHealth = 0,
		lastDamageAt = -math.huge,
		shield = nil,
		immuneUntil = 0,
		-- downed
		downedEndsAt = 0,
		selfReviveEndsAt = 0,
		prompt = nil,
		holds = {}, -- [reviver] = time the hold began
		finishedHold = nil, -- { reviver, at }: a full hold whose trigger has not arrived yet
		-- per game
		soloSecondActBuys = 0,
	}
	self.records[player] = rec
	Points.ResetForGame(player)
	player:SetAttribute("DownedEndsAt", 0)
	self:_clearPerks(rec)
	return rec
end

-- The player's device has loaded: they may enter the game now.
function Life:Connected(player)
	local rec = self.records[player]
	if rec == nil or rec.connected then
		return
	end
	rec.connected = true
	if PlayerLife.joinState(self.deps.getPhase()) == "Alive" then
		self:_respawn(rec)
	else
		self:_spectate(rec)
	end
end

function Life:RemovePlayer(player)
	local rec = self.records[player]
	if rec == nil then
		return
	end
	rec.removed = true
	self.records[player] = nil
	self:_endDowned(rec)
	self:_detach(rec)
	rec.state = nil
	player:SetAttribute("LifeState", nil) -- a leaving player must not count as Alive for the wipe check
end

-- Character ------------------------------------------------------------------------------------

function Life:_detach(rec)
	for _, connection in rec.connections do
		connection:Disconnect()
	end
	table.clear(rec.connections)
	rec.character, rec.humanoid, rec.root, rec.shield = nil, nil, nil, nil
	rec.died = false
end

local function assignGroup(part: Instance)
	if part:IsA("BasePart") then
		pcall(function()
			part.CollisionGroup = PLAYER_GROUP
		end)
	end
end

-- Prepares a character so that it can never die. Returns false if it is not complete yet.
function Life:_attach(rec, character: Model?): boolean
	if character == nil then
		return false
	end
	if rec.character == character then
		return true
	end
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	local root = character:FindFirstChild("HumanoidRootPart")
	if humanoid == nil or root == nil then
		return false
	end
	self:_detach(rec)
	rec.character, rec.humanoid, rec.root = character, humanoid, root

	humanoid:SetStateEnabled(Enum.HumanoidStateType.Dead, false)
	humanoid.BreakJointsOnDeath = false
	humanoid.RequiresNeck = false
	humanoid.MaxHealth = PlayerLife.maxHealth(rec.player:GetAttribute("Perk_StrongmanTonic") == true)
	humanoid.Health = humanoid.MaxHealth
	rec.lastHealth = humanoid.Health

	-- The template's SpawnLocation hands out its own ForceField; only ours may protect a player.
	local function isForeignShield(descendant: Instance): boolean
		return descendant:IsA("ForceField") and descendant.Name ~= SHIELD_NAME
	end
	for _, descendant in character:GetDescendants() do
		assignGroup(descendant)
		if isForeignShield(descendant) then
			descendant:Destroy()
		end
	end
	table.insert(rec.connections, character.DescendantAdded:Connect(function(descendant)
		assignGroup(descendant)
		if isForeignShield(descendant) then
			task.defer(descendant.Destroy, descendant) -- it is still being parented right now
		end
	end))
	table.insert(rec.connections, humanoid.HealthChanged:Connect(function()
		self:_syncHealth(rec)
	end))
	table.insert(rec.connections, humanoid.Died:Connect(function()
		self:_onDied(rec)
	end))
	return true
end

-- Runs fn for every record; one player's error must not stop the others from being reset.
function Life:_each(fn)
	for _, rec in table.clone(self.records) do
		if not rec.removed then
			local ok, err = pcall(fn, rec)
			if not ok then
				Interact.warnOnce("life:" .. tostring(err), "PlayerLife: " .. tostring(err))
			end
		end
	end
end

function Life:CharacterAdded(player, character: Model)
	local rec = self.records[player]
	if rec and rec.loading then
		self:_attach(rec, character) -- as early as possible; Step adopts characters we did not ask for
	end
end

-- A character appeared that no pending load explains. Make it match the player's state.
function Life:_adopt(rec, character: Model)
	if not self:_attach(rec, character) or rec.state == "Alive" then
		return
	end
	self:_setHealth(rec, 1)
	self:_setShield(rec, true)
	if rec.state == "Downed" then
		if rec.prompt then
			rec.prompt:Destroy()
		end
		table.clear(rec.holds)
		self:_addRevivePrompt(rec)
	end
end

function Life:_fell(rec): boolean
	local character, root = rec.character, rec.root
	return character == nil
		or character.Parent == nil
		or root == nil
		or not root:IsDescendantOf(character)
		or root.Position.Y < self.deps.fallY
end

-- Can this character simply stand up again, or is a new one needed?
function Life:_usable(rec): boolean
	return not self:_fell(rec)
		and not rec.died
		and rec.player.Character == rec.character
		and rec.humanoid.Parent == rec.character
end

function Life:_removeCharacter(rec)
	local character = rec.player.Character or rec.character
	self:_detach(rec)
	rec.player.Character = nil
	if character then
		character:Destroy()
	end
end

-- Loads a new character, then makes the player Alive at cframe (or their spawn point).
-- LifeState keeps its old value until the character is ready. Failures are retried by Step.
function Life:_respawn(rec, cframe: CFrame?)
	rec.loadCFrame = cframe
	if rec.loading or rec.removed then
		return
	end
	rec.loading = true
	rec.wantsAlive = true
	rec.loadStartedAt = self.deps.now()
	rec.loadId += 1
	local loadId = rec.loadId
	task.spawn(function()
		local ok, err = pcall(self.deps.loadCharacter, rec.player)
		if rec.loadId == loadId then -- else Step gave up on this load already
			self:_finishLoad(rec, if ok then nil else tostring(err))
		end
	end)
end

function Life:_finishLoad(rec, err: string?)
	rec.loading = false
	rec.loadId += 1
	if rec.removed then
		return
	end
	if err ~= nil or not self:_attach(rec, rec.player.Character) or rec.died then
		rec.nextLoadAt = self.deps.now() + LOAD_RETRY
		Interact.warnOnce("load", "a character failed to load, retrying: " .. (err or "incomplete character"))
		return
	end
	rec.wantsAlive = false
	self:_endDowned(rec)
	self:_place(rec, rec.loadCFrame or self.deps.getSpawn(rec.slot))
	self:_becomeAlive(rec, 0)
end

function Life:_place(rec, cframe: CFrame)
	rec.character:PivotTo(cframe)
	rec.root.AssemblyLinearVelocity = Vector3.zero
end

-- Health ---------------------------------------------------------------------------------------

function Life:_setShield(rec, on: boolean)
	if on then
		if rec.shield == nil or rec.shield.Parent == nil then
			local shield = Instance.new("ForceField") -- Humanoid:TakeDamage does nothing while one is present
			shield.Name = SHIELD_NAME
			shield.Visible = false
			shield.Parent = rec.character
			rec.shield = shield
		end
	elseif rec.shield then
		rec.shield:Destroy()
		rec.shield = nil
	end
end

function Life:_setHealth(rec, health: number)
	rec.lastHealth = health -- set first: our own changes are never mistaken for damage
	rec.humanoid.Health = health
end

function Life:_syncHealth(rec)
	local humanoid = rec.humanoid
	if humanoid == nil then
		return
	end
	local health = humanoid.Health
	if health < rec.lastHealth - 1e-3 then
		rec.lastDamageAt = self.deps.now()
	end
	rec.lastHealth = health
	if health <= 0 and rec.state == "Alive" then
		self:_goDown(rec)
	end
end

function Life:_onDied(rec)
	rec.died = true
	if rec.state == "Alive" then
		if self:_fell(rec) then
			self:_bleedOut(rec)
		else
			self:_goDown(rec) -- still revivable; _revive sees died and loads a new character
		end
	end
end

-- Perks ----------------------------------------------------------------------------------------

function Life:_clearPerks(rec): boolean
	local had = false
	for perkId in EconomyConfig.Perks do
		local name = "Perk_" .. perkId
		had = had or rec.player:GetAttribute(name) == true
		rec.player:SetAttribute(name, false)
	end
	return had
end

function Life:_losePerks(rec)
	if self:_clearPerks(rec) then
		Interact.notify(rec.player, "PerksLost", {})
	end
	if rec.humanoid then
		rec.humanoid.MaxHealth = PlayerLife.maxHealth(false)
	end
end

function Life:GrantPerk(player, perkId: string): boolean
	local rec = self.records[player]
	if rec == nil or rec.state ~= "Alive" or EconomyConfig.Perks[perkId] == nil then
		return false
	end
	if perkId == "SecondAct" and self:IsSolo() then
		rec.soloSecondActBuys += 1
	end
	player:SetAttribute("Perk_" .. perkId, true)
	if perkId == "StrongmanTonic" and rec.humanoid then
		local extra = PlayerLife.maxHealth(true) - rec.humanoid.MaxHealth
		rec.humanoid.MaxHealth += extra
		self:_setHealth(rec, rec.humanoid.Health + extra)
	end
	return true
end

function Life:SoloSecondActBuys(player): number
	local rec = self.records[player]
	return if rec then rec.soloSecondActBuys else 0
end

-- Transitions ----------------------------------------------------------------------------------

function Life:_becomeAlive(rec, immunity: number)
	local maxHealth = PlayerLife.maxHealth(rec.player:GetAttribute("Perk_StrongmanTonic") == true)
	rec.humanoid.MaxHealth = maxHealth
	self:_setHealth(rec, maxHealth)
	rec.lastDamageAt = -math.huge
	rec.immuneUntil = self.deps.now() + immunity
	self:_setShield(rec, immunity > 0)
	rec.player.ReplicationFocus = nil
	self:_setState(rec, "Alive")
end

function Life:_goDown(rec)
	if rec.state ~= "Alive" then
		return
	end
	local now = self.deps.now()
	local state = PlayerLife.downState(self:IsSolo(), rec.player:GetAttribute("Perk_SecondAct") == true)
	rec.state = state -- before touching Health, which re-enters _syncHealth
	self:_losePerks(rec)
	self:_setHealth(rec, 1)
	self:_setShield(rec, true)
	Points.bump(rec.player, "Downs")
	if state == "SelfReviving" then
		rec.selfReviveEndsAt = now + LIFE.SelfReviveTime
	else
		rec.downedEndsAt = now + LIFE.BleedOut
		rec.player:SetAttribute("DownedEndsAt", rec.downedEndsAt)
		self:_addRevivePrompt(rec)
	end
	self:_setState(rec, state)
	Interact.notifyAll("PlayerDowned", { player = rec.player })
end

function Life:_endDowned(rec)
	if rec.prompt then
		rec.prompt:Destroy()
		rec.prompt = nil
	end
	table.clear(rec.holds)
	rec.finishedHold = nil
	rec.downedEndsAt = 0
	rec.selfReviveEndsAt = 0
	if rec.player:GetAttribute("DownedEndsAt") ~= 0 then
		rec.player:SetAttribute("DownedEndsAt", 0)
	end
end

-- by = the teammate who did it, nil for a self-revive or the free revive between rounds.
function Life:_revive(rec, by): boolean
	if rec.removed or rec.wantsAlive or (rec.state ~= "Downed" and rec.state ~= "SelfReviving") then
		return false
	end
	self:_endDowned(rec)
	if self:_usable(rec) then
		self:_becomeAlive(rec, LIFE.ReviveImmunity)
	else
		self:_respawn(rec, if self:_fell(rec) then nil else rec.root.CFrame)
	end
	if by then
		Points.bump(by, "Revives")
	end
	Interact.notifyAll("PlayerRevived", { player = rec.player, by = by })
	return true
end

function Life:_spectate(rec)
	self:_endDowned(rec)
	rec.player.ReplicationFocus = self.deps.spectatorFocus()
	self:_setState(rec, "Spectating")
	self:_removeCharacter(rec)
end

function Life:_bleedOut(rec)
	if rec.state == nil or rec.state == "Spectating" then
		return
	end
	self:_losePerks(rec) -- already gone when Downed; needed when an Alive player falls
	self:_spectate(rec)
	Interact.notifyAll("PlayerBledOut", { player = rec.player })
end

-- Revive prompt --------------------------------------------------------------------------------
-- One prompt cannot have two hold times, so the server times the hold itself: 3 s, or 1.5 s when
-- the reviver owns Second Act (the client shortens its own ring to match).

function Life:_addRevivePrompt(rec)
	if rec.root == nil then
		return
	end
	local prompt = Interact.makePrompt(rec.root, {
		Name = "RevivePrompt",
		ActionText = "Revive",
		ObjectText = rec.player.DisplayName or rec.player.Name,
		HoldDuration = LIFE.ReviveTime,
	})
	rec.prompt = prompt
	prompt.PromptButtonHoldBegan:Connect(function(reviver)
		self:HoldBegan(rec, reviver)
	end)
	prompt.PromptButtonHoldEnded:Connect(function(reviver)
		self:HoldEnded(rec, reviver)
	end)
	prompt.Triggered:Connect(function(reviver)
		self:ReviveTriggered(rec, reviver)
	end)
end

function Life:_canRevive(rec, reviver): boolean
	local reviverRec = self.records[reviver]
	return rec.state == "Downed"
		and rec.prompt ~= nil
		and reviver ~= rec.player
		and reviverRec ~= nil
		and reviverRec.state == "Alive"
		and Interact.withinReach(reviver, rec.prompt)
end

function Life:_holdNeeded(reviver): number
	return PlayerLife.reviveTime(reviver:GetAttribute("Perk_SecondAct") == true)
end

function Life:HoldBegan(rec, reviver)
	self.sawHold = true
	if self:_canRevive(rec, reviver) then
		rec.holds[reviver] = self.deps.now()
	end
end

function Life:HoldEnded(rec, reviver)
	local start = rec.holds[reviver]
	if start == nil then
		return
	end
	-- "Ended" and "Triggered" can arrive in either order at the end of a full hold.
	if self.deps.now() - start >= self:_holdNeeded(reviver) * HOLD_TOLERANCE and self:_canRevive(rec, reviver) then
		rec.finishedHold = { reviver = reviver, at = self.deps.now() }
	end
	rec.holds[reviver] = nil
end

function Life:ReviveTriggered(rec, reviver)
	if not self:_canRevive(rec, reviver) then
		return
	end
	local now = self.deps.now()
	local start = rec.holds[reviver]
	local finished = rec.finishedHold
	local held = start ~= nil and now - start >= self:_holdNeeded(reviver) * HOLD_TOLERANCE
	local justFinished = finished ~= nil and finished.reviver == reviver and now - finished.at <= 1
	-- A trigger with no hold behind it is a forged one, unless this server never gets hold events.
	if held or justFinished or not self.sawHold then
		self:_revive(rec, reviver)
	end
end

-- The teammate whose hold is complete, if any. Drops holds that became invalid.
function Life:_completedHold(rec, now: number)
	for reviver, start in rec.holds do
		if not self:_canRevive(rec, reviver) then
			rec.holds[reviver] = nil
		elseif now - start >= self:_holdNeeded(reviver) then
			return reviver
		end
	end
	return nil
end

-- Game flow ------------------------------------------------------------------------------------

function Life:OnPhase(phase: string?)
	if phase ~= "Intermission" then
		return
	end
	self:_each(function(rec)
		if rec.state == "Downed" then
			self:_revive(rec, nil)
		elseif rec.state == "Spectating" then
			self:_respawn(rec)
		end
	end)
end

function Life:OnNewGame()
	self:_each(function(rec)
		Points.ResetForGame(rec.player)
		rec.soloSecondActBuys = 0
		self:_losePerks(rec)
		self:_endDowned(rec)
		if not rec.connected then
			return
		end
		if rec.wantsAlive then
			rec.loadCFrame = nil -- a character is on its way; send it to the spawn point
		elseif rec.state ~= "Spectating" and self:_usable(rec) then
			self:_place(rec, self.deps.getSpawn(rec.slot))
			self:_becomeAlive(rec, 0)
		else
			if rec.state ~= "Spectating" then
				self:_spectate(rec)
			end
			self:_respawn(rec)
		end
	end)
end

function Life:_stepRecord(rec, now: number, dt: number, phase: string?)
	if rec.loading then
		if now - rec.loadStartedAt >= LOAD_TIMEOUT then
			self:_finishLoad(rec, nil) -- use the character if it is there, else try again
		end
		return
	end
	if rec.wantsAlive then
		if now >= rec.nextLoadAt then
			self:_respawn(rec, rec.loadCFrame)
		end
		return
	end
	if rec.state == nil then
		return
	end

	local betweenRounds = phase == "Intermission" or phase == "Waiting"
	local settled = now - rec.stateSince >= CALM_GRACE
	if rec.state == "Spectating" then
		if rec.player.Character ~= nil then
			self:_removeCharacter(rec) -- a load that finished after we gave up on it
		end
		-- Normally OnPhase has done this already; this also catches a fall during the intermission.
		if settled and (betweenRounds or phase == nil) then
			self:_respawn(rec)
		end
		return
	end

	local current = rec.player.Character
	if current ~= nil and current ~= rec.character then
		if current.Parent == nil then
			return -- still being built
		end
		self:_adopt(rec, current)
	end
	if self:_fell(rec) then
		self:_bleedOut(rec)
		return
	end

	if rec.state == "Alive" then
		self:_syncHealth(rec)
		if rec.state ~= "Alive" then
			return
		end
		if rec.shield and now >= rec.immuneUntil then
			self:_setShield(rec, false)
		end
		local humanoid = rec.humanoid
		local health = PlayerLife.regenerate(humanoid.Health, humanoid.MaxHealth, now - rec.lastDamageAt, dt)
		if health ~= humanoid.Health then
			self:_setHealth(rec, health)
		end
		return
	end

	if rec.humanoid.Health < 1 then
		self:_setHealth(rec, 1)
	end
	if rec.state == "SelfReviving" then
		if now >= rec.selfReviveEndsAt then
			self:_revive(rec, nil)
		end
		return
	end
	local reviver = self:_completedHold(rec, now)
	if reviver then
		self:_revive(rec, reviver)
	elseif betweenRounds and settled then
		self:_revive(rec, nil) -- downed by the last hit of the round, after OnPhase ran
	elseif now >= rec.downedEndsAt then
		self:_bleedOut(rec)
	end
end

function Life:Step()
	local now = self.deps.now()
	local dt = math.clamp(now - self.lastStep, 0, 1)
	self.lastStep = now
	local phase = self.deps.getPhase()
	self:_each(function(rec)
		self:_stepRecord(rec, now, dt, phase)
	end)
end

-- Module API (section 5.3) on top of one live controller ----------------------------------------

local live = nil

-- Tests point the module at their own controller.
function PlayerLife.use(controller)
	live = controller
end

function PlayerLife.GetState(player: Player): string?
	return player:GetAttribute("LifeState")
end

function PlayerLife.IsSolo(): boolean
	return live == nil or live:IsSolo()
end

function PlayerLife.GrantPerk(player: Player, perkId: string): boolean
	return live ~= nil and live:GrantPerk(player, perkId)
end

function PlayerLife.SoloSecondActBuys(player: Player): number
	return if live then live:SoloSecondActBuys(player) else 0
end

local function spawnFor(slot: number): CFrame
	local spawns = {}
	for _, part in CollectionService:GetTagged("MM_PlayerSpawn") do
		if part:IsA("BasePart") and part:IsDescendantOf(workspace) then
			table.insert(spawns, part)
		end
	end
	if #spawns == 0 then
		Interact.warnOnce("spawns", "no MM_PlayerSpawn parts; spawning at the template spawn")
		return FALLBACK_SPAWN + Vector3.new((slot - 1) * 4, 0, 0)
	end
	table.sort(spawns, function(a, b)
		return (a:GetAttribute("Index") or 0) < (b:GetAttribute("Index") or 0)
	end)
	return spawns[(slot - 1) % #spawns + 1].CFrame
end

function PlayerLife.Start()
	if live then
		return
	end
	Players.CharacterAutoLoads = false

	local core = Interact.coreState()
	local controller = PlayerLife.new({
		now = function()
			return workspace:GetServerTimeNow()
		end,
		getPhase = function()
			return core and (core:GetAttribute("Phase") or "Waiting")
		end,
		getSpawn = spawnFor,
		loadCharacter = function(player)
			player:LoadCharacterAsync()
		end,
		spectatorFocus = function()
			return CollectionService:GetTagged("MM_SpectatorCam")[1]
		end,
		fallY = workspace.FallenPartsDestroyHeight + 30,
	})
	live = controller

	local function onPlayerAdded(player: Player)
		if controller.records[player] then
			return
		end
		controller:AddPlayer(player)
		player.CharacterAdded:Connect(function(character)
			controller:CharacterAdded(player, character)
		end)
		if player.Presence == Enum.PlayerPresence.Connected then
			controller:Connected(player)
			return
		end
		local connection
		connection = player:GetPropertyChangedSignal("Presence"):Connect(function()
			if player.Presence == Enum.PlayerPresence.Connected then
				connection:Disconnect()
				controller:Connected(player)
			end
		end)
	end
	Players.PlayerAdded:Connect(onPlayerAdded)
	Players.PlayerRemoving:Connect(function(player)
		controller:RemovePlayer(player)
	end)
	for _, player in Players:GetPlayers() do
		task.spawn(onPlayerAdded, player)
	end

	if core then
		core:GetAttributeChangedSignal("GameId"):Connect(function()
			controller:OnNewGame()
		end)
		core:GetAttributeChangedSignal("Phase"):Connect(function()
			controller:OnPhase(core:GetAttribute("Phase"))
		end)
	end

	task.spawn(function()
		while true do
			task.wait(STEP_TIME)
			controller:Step()
		end
	end)
end

return PlayerLife
