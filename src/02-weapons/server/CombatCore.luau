--!strict
-- ServerScriptService.MM_Weapons.CombatCore
-- Every server-side weapon decision. Engine access goes through injected deps, so the whole
-- fire/reload/switch/melee path can be exercised with a fake player and a fake clock.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local WeaponConfig = require(ReplicatedStorage.MM_Weapons.WeaponConfig)
local WeaponMath = require(ReplicatedStorage.MM_Weapons.WeaponMath)
local LoadoutState = require(script.Parent.LoadoutState)
local ShotRules = require(script.Parent.ShotRules)

type State = LoadoutState.State

export type Deps = {
	now: () -> number, -- monotonic seconds, for rate checks
	serverTime: () -> number, -- shared server time, for clients
	delay: (seconds: number, callback: () -> ()) -> (),
	isAlive: (player: any) -> boolean,
	hasPerk: (player: any, attribute: string) -> boolean,
	getHeadPosition: (player: any) -> Vector3?,
	getRootCFrame: (player: any) -> CFrame?,
	getZombieFromPart: (part: Instance) -> Model?,
	damage: (zombie: Model, amount: number, player: any, info: any) -> any, -- DamageResult or nil
	isBlocked: (from: Vector3, to: Vector3) -> boolean, -- by static world geometry
	swingReaches: (root: Vector3, zombie: Model) -> boolean, -- melee: nothing solid in between
	sendSync: (player: any, payload: any) -> (),
	sendHitConfirm: (player: any, hits: { any }) -> (),
	broadcastShot: (player: any, weaponId: string, origin: Vector3, ends: { Vector3 }) -> (),
	onLoadoutChanged: (player: any, slots: { string }, active: number) -> (),
}

local REMOTE_RATE = 30 -- calls per second per remote, per player
local RELOAD_GRACE = 0.15 -- a shot this close to the end of a reload completes the reload
local TRACER_RANGE = 200 -- how far a missed shot is drawn for other players
local TRUSTED_ORIGIN = 3 -- beyond this from the head, the origin must also be in line of sight

local CombatCore = {}
CombatCore.__index = CombatCore

export type Core = typeof(setmetatable({} :: { deps: Deps, states: { [any]: State } }, CombatCore))

function CombatCore.new(deps: Deps): Core
	return setmetatable({ deps = deps, states = {} :: { [any]: State } }, CombatCore)
end

local function loadoutIds(state: State): { string }
	return { state.slots[1].id, state.slots[2].id }
end

local function allow(state: State, remote: string, now: number): boolean
	local bucket = state.buckets[remote]
	if not bucket then
		bucket = { tokens = REMOTE_RATE, at = now }
		state.buckets[remote] = bucket
	end
	bucket.tokens = math.min(REMOTE_RATE, bucket.tokens + (now - bucket.at) * REMOTE_RATE)
	bucket.at = now
	if bucket.tokens < 1 then
		return false
	end
	bucket.tokens -= 1
	return true
end

-- Players -------------------------------------------------------------------------------------

function CombatCore.AddPlayer(self: Core, player: any): State
	local state = self.states[player]
	if not state then
		state = LoadoutState.new()
		self.states[player] = state
		self:Publish(player)
	end
	return state
end

function CombatCore.RemovePlayer(self: Core, player: any)
	self.states[player] = nil
end

function CombatCore.Sync(self: Core, player: any)
	local state = self.states[player]
	if state then
		self.deps.sendSync(player, LoadoutState.snapshot(state))
	end
end

-- Call after the held weapons or the active slot changed.
function CombatCore.Publish(self: Core, player: any)
	local state = self.states[player]
	if state then
		self.deps.onLoadoutChanged(player, loadoutIds(state), state.active)
		self:Sync(player)
	end
end

-- Loadout -------------------------------------------------------------------------------------

function CombatCore.Give(self: Core, player: any, weaponId: string): (boolean, string?)
	local ok, reason = LoadoutState.give(self:AddPlayer(player), weaponId)
	if ok then
		self:Publish(player)
	end
	return ok, reason
end

function CombatCore.Has(self: Core, player: any, weaponId: string): boolean
	local state = self.states[player]
	return state ~= nil and LoadoutState.find(state, weaponId) ~= nil
end

function CombatCore.Refill(self: Core, player: any, weaponId: string?): boolean
	local state = self.states[player]
	if state and LoadoutState.refill(state, weaponId) then
		self:Sync(player)
		return true
	end
	return false
end

function CombatCore.GetLoadout(self: Core, player: any): { slots: { string }, active: number }
	local state = self.states[player]
	if not state then
		return { slots = { "", "" }, active = 1 }
	end
	return { slots = loadoutIds(state), active = state.active }
end

function CombatCore.Reset(self: Core, player: any)
	LoadoutState.reset(self:AddPlayer(player))
	self:Publish(player)
end

function CombatCore.CancelReload(self: Core, player: any)
	local state = self.states[player]
	if state and state.reload then
		state.reload = nil
		self:Sync(player)
	end
end

-- Fire ----------------------------------------------------------------------------------------

-- Applies damage once per zombie per trigger pull, so a shotgun blast is one hit worth one reward.
function CombatCore._applyHits(self: Core, player: any, def: WeaponConfig.WeaponDef, origin: Vector3, shots: { any })
	local deps = self.deps
	local order: { Model } = {}
	local tally: { [Model]: { amount: number, pellets: number, heads: number, part: BasePart, headPart: BasePart?, pos: Vector3 } } = {}

	for _, shot in shots do
		local part: BasePart? = shot.part
		if not part then
			continue
		end
		local zombie = deps.getZombieFromPart(part)
		if
			not zombie
			or not ShotRules.isOnRay(origin, shot.dir, shot.pos, def.Range)
			or not ShotRules.isNearPart(shot.pos, part.Position)
			or deps.isBlocked(origin, shot.pos)
		then
			continue
		end
		local entry = tally[zombie]
		if not entry then
			entry = { amount = 0, pellets = 0, heads = 0, part = part, headPart = nil, pos = shot.pos }
			tally[zombie] = entry
			table.insert(order, zombie)
		end
		local isHead = part.Name == "Head"
		entry.pellets += 1
		entry.amount += def.Damage * (if isHead then def.HeadMultiplier else 1)
		if isHead then
			entry.heads += 1
			entry.headPart = entry.headPart or part
		end
	end

	local confirmed = {}
	for _, zombie in order do
		local entry = tally[zombie]
		local headshot = entry.heads * 2 >= entry.pellets
		local result = deps.damage(zombie, entry.amount, player, {
			weaponId = def.Id,
			headshot = headshot,
			melee = false,
			hitPart = if headshot then entry.headPart else entry.part,
			hitPosition = entry.pos,
		})
		if result and result.applied then
			table.insert(confirmed, { pos = entry.pos, headshot = headshot, killed = result.killed == true })
		end
	end
	if #confirmed > 0 then
		deps.sendHitConfirm(player, confirmed)
	end
end

function CombatCore._tryFire(self: Core, player: any, state: State, payload: any): (boolean, string?)
	local deps = self.deps
	local ok, reason = ShotRules.checkPayload(payload)
	if not ok then
		return false, reason
	end
	if not deps.isAlive(player) then
		return false, "NotAlive"
	end
	local slot = LoadoutState.activeSlot(state)
	if slot.id == "" or slot.id ~= payload.weaponId then
		return false, "NotActiveWeapon"
	end
	local def = WeaponConfig.Weapons[slot.id]
	local now = deps.now()

	local finishedReload = false
	if state.reload then
		if now < state.reload.endsAt - RELOAD_GRACE then
			return false, "Reloading"
		end
		LoadoutState.finishReload(state)
		finishedReload = true
	end

	local interval = WeaponMath.fireInterval(def, deps.hasPerk(player, "Perk_BarkersBrew"))
	if not ShotRules.canFireAt(now, state.fireReadyAt, interval) then
		return false, "TooFast"
	end
	if slot.mag <= 0 then
		return false, "EmptyMag"
	end

	local origin: Vector3, shots: { any } = payload.origin, payload.shots
	ok, reason = ShotRules.checkDirections(shots, def)
	if not ok then
		return false, reason
	end
	local head = deps.getHeadPosition(player)
	if not head or not ShotRules.checkOrigin(origin, head) then
		return false, "OriginTooFar"
	end
	if (origin - head).Magnitude > TRUSTED_ORIGIN and deps.isBlocked(head, origin) then
		return false, "OriginBlocked"
	end

	slot.mag -= 1
	state.fireReadyAt = ShotRules.nextReadyAt(now, state.fireReadyAt, interval)
	if finishedReload then
		self:Sync(player)
	end

	local ends = {}
	for index, shot in shots do
		if shot.pos and ShotRules.isOnRay(origin, shot.dir, shot.pos, def.Range) then
			ends[index] = shot.pos
		else
			ends[index] = origin + shot.dir * math.min(def.Range, TRACER_RANGE)
		end
	end
	deps.broadcastShot(player, def.Id, origin, ends)
	self:_applyHits(player, def, origin, shots)
	return true
end

function CombatCore.HandleFire(self: Core, player: any, payload: any): (boolean, string?)
	local state = self.states[player]
	if not state then
		return false, "NoState"
	end
	state.acked += 1
	if not allow(state, "Fire", self.deps.now()) then
		return false, "RateLimited"
	end
	local ok, reason = self:_tryFire(player, state, payload)
	if not ok then
		self:Sync(player)
	end
	return ok, reason
end

-- Reload, switch, melee -----------------------------------------------------------------------

function CombatCore.HandleReload(self: Core, player: any, weaponId: any): (boolean, string?)
	local state = self.states[player]
	if not state then
		return false, "NoState"
	end
	state.acked += 1
	local deps = self.deps
	local now = deps.now()
	if not allow(state, "Reload", now) then
		return false, "RateLimited"
	end
	if not deps.isAlive(player) then
		self:Sync(player)
		return false, "NotAlive"
	end

	local def = WeaponConfig.Weapons[LoadoutState.activeSlot(state).id]
	local duration = if def then WeaponMath.reloadTime(def, deps.hasPerk(player, "Perk_JitterFizz")) else 0
	local ok, reason = LoadoutState.startReload(state, weaponId, now, deps.serverTime(), duration)
	if ok then
		local reload = state.reload
		deps.delay(duration, function()
			-- Skipped if this reload was cancelled, replaced, already completed, or the player left.
			if self.states[player] == state and state.reload == reload then
				LoadoutState.finishReload(state)
				self:Sync(player)
			end
		end)
	end
	self:Sync(player)
	return ok, reason
end

function CombatCore.HandleSwitch(self: Core, player: any, slotIndex: any): (boolean, string?)
	local state = self.states[player]
	if not state then
		return false, "NoState"
	end
	state.acked += 1
	local now = self.deps.now()
	if not allow(state, "Switch", now) then
		return false, "RateLimited"
	end
	if not self.deps.isAlive(player) then
		self:Sync(player)
		return false, "NotAlive"
	end
	local ok, reason = LoadoutState.switch(state, slotIndex)
	if ok then
		-- The previous weapon's cooldown carries over, so swapping cannot beat a slow gun's fire rate.
		state.fireReadyAt = math.max(state.fireReadyAt, now + WeaponMath.EquipTime)
		self:Publish(player)
	else
		self:Sync(player)
	end
	return ok, reason
end

function CombatCore.HandleMelee(self: Core, player: any, target: any): (boolean, string?)
	local state = self.states[player]
	if not state then
		return false, "NoState"
	end
	local deps = self.deps
	local now = deps.now()
	if not allow(state, "Melee", now) then
		return false, "RateLimited"
	end
	if not deps.isAlive(player) then
		return false, "NotAlive"
	end
	local cooldown = WeaponConfig.Melee.Cooldown
	if not ShotRules.canFireAt(now, state.meleeReadyAt, cooldown) then
		return false, "TooFast"
	end
	state.meleeReadyAt = ShotRules.nextReadyAt(now, state.meleeReadyAt, cooldown)

	if target == nil then
		return true -- a swing that hit nothing
	end
	if typeof(target) ~= "Instance" or not target:IsA("Model") then
		return false, "BadTarget"
	end
	local part = target.PrimaryPart or target:FindFirstChildWhichIsA("BasePart")
	if not part or deps.getZombieFromPart(part) ~= target then
		return false, "NotAZombie"
	end
	local root = deps.getRootCFrame(player)
	if not root then
		return false, "NoCharacter"
	end
	local ok, reason = ShotRules.checkMelee(root, part.Position)
	if not ok then
		return false, reason
	end
	if not deps.swingReaches(root.Position, target) then
		return false, "Blocked"
	end
	local result = deps.damage(target, WeaponConfig.Melee.Damage, player, {
		weaponId = "melee",
		headshot = false,
		melee = true,
		hitPart = part,
		hitPosition = part.Position,
	})
	if result and result.applied then
		deps.sendHitConfirm(player, { { pos = part.Position, headshot = false, killed = result.killed == true } })
	end
	return true
end

return CombatCore
