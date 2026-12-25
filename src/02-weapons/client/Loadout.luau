--!strict
-- MM_WeaponsClient.Loadout
-- Predicted ammo and weapon state. The server's Sync is the authority: it says how many of our calls
-- it had processed, and calls still in flight are replayed on top, so ammo never flickers under lag.
-- Pure: the caller supplies time.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local WeaponConfig = require(ReplicatedStorage.MM_Weapons.WeaponConfig)
local WeaponMath = require(ReplicatedStorage.MM_Weapons.WeaponMath)

export type Slot = { id: string, mag: number, reserve: number }
type Call = { kind: "Fire" | "Reload" | "Switch", weaponId: string, slot: number, endsAt: number }

local Loadout = {}
Loadout.__index = Loadout

export type Loadout = typeof(setmetatable(
	{} :: { slots: { Slot }, active: number, reloadEndsAt: number, acked: number, pending: { Call } },
	Loadout
))

function Loadout.new(): Loadout
	return setmetatable({
		slots = { { id = "", mag = 0, reserve = 0 }, { id = "", mag = 0, reserve = 0 } },
		active = 1,
		reloadEndsAt = 0, -- server time, 0 = not reloading
		acked = 0,
		pending = {} :: { Call },
	}, Loadout)
end

function Loadout.Active(self: Loadout): Slot
	return self.slots[self.active]
end

local function applyCall(self: Loadout, call: Call)
	if call.kind == "Fire" then
		for _, slot in self.slots do
			if slot.id == call.weaponId then
				slot.mag = math.max(0, slot.mag - 1)
			end
		end
	elseif call.kind == "Reload" then
		if self:Active().id == call.weaponId then
			self.reloadEndsAt = call.endsAt
		end
	elseif self.slots[call.slot].id ~= "" then
		self.active = call.slot
		self.reloadEndsAt = 0
	end
end

-- Record a call that is being sent to the server and show its effect right away.
local function predict(self: Loadout, call: Call)
	table.insert(self.pending, call)
	applyCall(self, call)
end

function Loadout.PredictFire(self: Loadout)
	predict(self, { kind = "Fire", weaponId = self:Active().id, slot = 0, endsAt = 0 })
end

function Loadout.PredictReload(self: Loadout, endsAt: number)
	predict(self, { kind = "Reload", weaponId = self:Active().id, slot = 0, endsAt = endsAt })
end

function Loadout.PredictSwitch(self: Loadout, slot: number)
	predict(self, { kind = "Switch", weaponId = "", slot = slot, endsAt = 0 })
end

function Loadout.CanReload(self: Loadout): boolean
	local slot = self:Active()
	local def = WeaponConfig.Weapons[slot.id]
	return def ~= nil and self.reloadEndsAt == 0 and slot.mag < def.MagSize and slot.reserve > 0
end

function Loadout.FinishReload(self: Loadout)
	self.reloadEndsAt = 0
	local slot = self:Active()
	local def = WeaponConfig.Weapons[slot.id]
	if def then
		slot.mag, slot.reserve = WeaponMath.reloadTransfer(def.MagSize, slot.mag, slot.reserve)
	end
end

function Loadout.ApplySync(self: Loadout, sync: any)
	for _ = 1, math.min(sync.acked - self.acked, #self.pending) do
		table.remove(self.pending, 1)
	end
	self.acked = sync.acked
	for index = 1, 2 do
		local slot = sync.slots[index]
		self.slots[index] = { id = slot.id, mag = slot.mag, reserve = slot.reserve }
	end
	self.active = sync.active
	self.reloadEndsAt = sync.reloadEndsAt
	for _, call in self.pending do
		applyCall(self, call)
	end
end

return Loadout
