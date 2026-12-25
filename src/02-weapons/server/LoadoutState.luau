--!strict
-- ServerScriptService.MM_Weapons.LoadoutState
-- One player's weapons and ammo as plain data. Pure: the caller supplies every time value.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local WeaponConfig = require(ReplicatedStorage.MM_Weapons.WeaponConfig)
local WeaponMath = require(ReplicatedStorage.MM_Weapons.WeaponMath)

export type Slot = { id: string, mag: number, reserve: number }
export type State = {
	slots: { Slot },
	active: number,
	reload: { endsAt: number, serverEndsAt: number }?,
	fireReadyAt: number,
	meleeReadyAt: number,
	acked: number, -- Fire, Reload and Switch calls received; lets the client replay what is in flight
	buckets: { [string]: { tokens: number, at: number } },
}

local LoadoutState = {}

local function fullSlot(weaponId: string): Slot
	local def = WeaponConfig.Weapons[weaponId]
	return { id = weaponId, mag = def.MagSize, reserve = def.ReserveMax }
end

local function emptySlot(): Slot
	return { id = "", mag = 0, reserve = 0 }
end

function LoadoutState.new(): State
	return {
		slots = { fullSlot(WeaponConfig.Starter), emptySlot() },
		active = 1,
		reload = nil,
		fireReadyAt = 0,
		meleeReadyAt = 0,
		acked = 0,
		buckets = {},
	}
end

function LoadoutState.reset(state: State)
	state.slots = { fullSlot(WeaponConfig.Starter), emptySlot() }
	state.active = 1
	state.reload = nil
end

function LoadoutState.activeSlot(state: State): Slot
	return state.slots[state.active]
end

function LoadoutState.find(state: State, weaponId: string): number?
	if weaponId == "" then
		return nil
	end
	for index, slot in state.slots do
		if slot.id == weaponId then
			return index
		end
	end
	return nil
end

-- Empty slot first, else the active slot; the new weapon becomes active with full ammo.
function LoadoutState.give(state: State, weaponId: string): (boolean, string?)
	if type(weaponId) ~= "string" or not WeaponConfig.Weapons[weaponId] then
		return false, "UnknownWeapon"
	end
	if LoadoutState.find(state, weaponId) then
		return false, "AlreadyOwned"
	end
	local target = state.active
	for index, slot in state.slots do
		if slot.id == "" then
			target = index
			break
		end
	end
	state.slots[target] = fullSlot(weaponId)
	state.active = target
	state.reload = nil
	return true
end

-- weaponId nil refills everything held. false if nothing was below full.
function LoadoutState.refill(state: State, weaponId: string?): boolean
	local refilled = false
	for index, slot in state.slots do
		if slot.id ~= "" and (weaponId == nil or slot.id == weaponId) then
			local def = WeaponConfig.Weapons[slot.id]
			if slot.mag < def.MagSize or slot.reserve < def.ReserveMax then
				slot.mag, slot.reserve = def.MagSize, def.ReserveMax
				refilled = true
				if index == state.active then
					state.reload = nil
				end
			end
		end
	end
	return refilled
end

function LoadoutState.startReload(state: State, weaponId: any, now: number, serverNow: number, duration: number): (boolean, string?)
	local slot = LoadoutState.activeSlot(state)
	if type(weaponId) ~= "string" or weaponId == "" or slot.id ~= weaponId then
		return false, "NotActiveWeapon"
	end
	if state.reload then
		return false, "AlreadyReloading"
	end
	if slot.mag >= WeaponConfig.Weapons[slot.id].MagSize then
		return false, "MagFull"
	end
	if slot.reserve <= 0 then
		return false, "NoReserve"
	end
	state.reload = { endsAt = now + duration, serverEndsAt = serverNow + duration }
	return true
end

function LoadoutState.finishReload(state: State)
	if not state.reload then
		return
	end
	state.reload = nil
	local slot = LoadoutState.activeSlot(state)
	slot.mag, slot.reserve = WeaponMath.reloadTransfer(WeaponConfig.Weapons[slot.id].MagSize, slot.mag, slot.reserve)
end

function LoadoutState.switch(state: State, slotIndex: any): (boolean, string?)
	if slotIndex ~= 1 and slotIndex ~= 2 then
		return false, "BadSlot"
	end
	if state.slots[slotIndex].id == "" then
		return false, "EmptySlot"
	end
	if state.active == slotIndex then
		return false, "AlreadyActive"
	end
	state.active = slotIndex
	state.reload = nil
	return true
end

-- Payload of the Sync remote.
function LoadoutState.snapshot(state: State)
	local slots = {}
	for index, slot in state.slots do
		slots[index] = { id = slot.id, mag = slot.mag, reserve = slot.reserve }
	end
	return {
		slots = slots,
		active = state.active,
		reloadEndsAt = if state.reload then state.reload.serverEndsAt else 0,
		acked = state.acked,
	}
end

return LoadoutState
