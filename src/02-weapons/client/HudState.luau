--!strict
-- MM_WeaponsClient.HudState
-- Publishes local weapon state for the HUD and audio: attributes on ClientState (these do not
-- replicate) and the WeaponEvent bindable.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local WeaponConfig = require(ReplicatedStorage.MM_Weapons.WeaponConfig)

local SPREAD_INTERVAL = 0.1 -- seconds between SpreadDegrees writes

local HudState = {}

local clientState = ReplicatedStorage.MM_Weapons.ClientState
local weaponEvent = ReplicatedStorage.MM_Weapons.ClientEvents.WeaponEvent
local written: { [string]: any } = {}
local nextSpreadAt = 0

local function set(name: string, value: any)
	if written[name] ~= value then
		written[name] = value
		clientState:SetAttribute(name, value)
	end
end

function HudState.Fire(name: string, data: { [string]: any })
	weaponEvent:Fire(name, data)
end

function HudState.Update(
	slot: { id: string, mag: number, reserve: number },
	reloading: boolean,
	aiming: boolean,
	sprinting: boolean,
	spread: number,
	now: number
)
	local def = WeaponConfig.Weapons[slot.id]
	set("WeaponId", slot.id)
	set("WeaponName", if def then def.Name else "")
	set("MagSize", if def then def.MagSize else 0)
	set("Mag", slot.mag)
	set("Reserve", slot.reserve)
	set("Reloading", reloading)
	set("Aiming", aiming)
	set("Sprinting", sprinting)
	if now >= nextSpreadAt then
		nextSpreadAt = now + SPREAD_INTERVAL
		set("SpreadDegrees", math.round(spread * 10) / 10)
	end
end

return HudState
