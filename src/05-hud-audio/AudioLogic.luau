--!strict
-- MM_UI.AudioLogic: pure mapping from game events to sound cues. A cue is a list of layers played together;
-- each layer is a manifest key or a list of variants to pick one from. No instances, no side effects.
local AudioLogic = {}

export type Layer = string | { string }
export type Cue = { Layer }

AudioLogic.Cues = {
	melee_swing = { { "melee_swing_1", "melee_swing_2" } },
	zombie_groan = { { "zombie_groan_1", "zombie_groan_2", "zombie_groan_3", "zombie_groan_4" } },
	zombie_attack = { { "zombie_attack_1", "zombie_attack_2" } },
	zombie_death = { { "zombie_death_1", "zombie_death_2" } },
	board_torn = { { "board_torn_1", "board_torn_2" } },
	door_open = { "door_open", "door_latch" },
	power_on = { "power_switch", "power_startup", "power_hum" },
	round_start = { "round_start", "round_start_bell" },
	round_end = { "round_end", "round_end_chord" },
	game_over = { "game_over", "game_over_bell" },
	distant = { { "distant_organ", "distant_tune", "distant_bell", "distant_creak", "distant_thunder" } },
} :: { [string]: Cue }

-- Any manifest key that is not a named cue is a one-layer cue of itself.
function AudioLogic.cue(name: string): Cue
	return AudioLogic.Cues[name] or { name }
end

-- roll in [0, 1)
function AudioLogic.pick(layer: Layer, roll: number): string
	if type(layer) == "string" then
		return layer
	end
	return layer[math.clamp(math.floor(roll * #layer) + 1, 1, #layer)]
end

local GUNS: { [string]: string } = {
	Pistol = "gun_pistol", Rifle = "gun_rifle", SMG = "gun_smg", Shotgun = "gun_shotgun", LMG = "gun_lmg",
}
function AudioLogic.gun(class: any): string
	return GUNS[class] or "gun_pistol"
end

function AudioLogic.weaponEvent(name: any, data: any): { string }
	if name == "DryFire" then
		return { "dry_fire" }
	elseif name == "ReloadStart" then
		return { "reload" }
	elseif name == "ReloadEnd" then
		return { "reload_done" }
	elseif name == "Equip" then
		return { "weapon_switch" }
	elseif name == "Melee" then
		local hit = type(data) == "table" and data.hit == true
		return if hit then { "melee_swing", "melee_hit" } else { "melee_swing" }
	elseif name == "Hit" then
		local d: any = if type(data) == "table" then data else {}
		return { "hit_flesh", if d.killed then "hit_kill" elseif d.headshot then "hit_headshot" else "hit_marker" }
	end
	return {}
end

-- ReloadEnd also fires when a reload is cancelled. The server may finish one up to 0.15 s early.
function AudioLogic.reloadFinished(startedAt: number, duration: any, now: number): boolean
	return type(duration) ~= "number" or now - startedAt >= duration - 0.2
end

-- Doors and power are heard from their own state, so their Notify kinds return nil here.
function AudioLogic.notify(kind: any, data: any): string?
	local d: any = if type(data) == "table" then data else {}
	if kind == "Denied" then
		return "denied"
	elseif kind == "Purchased" then
		if d.what == "Perk" then
			return nil -- PerkGained plays the perk sound
		end
		return if d.what == "LuckyDip" then "lucky_spin" else "purchase"
	elseif kind == "LuckyDipResult" then
		return "lucky_result"
	elseif kind == "PerkGained" then
		return "perk"
	end
	return nil
end

function AudioLogic.phase(old: any, new: any): string?
	if old == nil or old == new then
		return nil
	elseif new == "InRound" then
		return "round_start"
	elseif new == "Intermission" and old == "InRound" then
		return "round_end"
	elseif new == "GameOver" then
		return "game_over"
	end
	return nil
end

-- One board at a time is play; a jump of several boards is a reset.
function AudioLogic.boards(old: any, new: any): string?
	if type(old) ~= "number" or type(new) ~= "number" then
		return nil
	elseif new < old then
		return "board_torn"
	elseif new - old == 1 then
		return "board_repaired"
	end
	return nil
end

function AudioLogic.life(old: any, new: any): string?
	if new == "Downed" or new == "SelfReviving" then
		return if old == "Alive" then "downed" else nil
	elseif new == "Alive" and (old == "Downed" or old == "SelfReviving") then
		return "revived"
	end
	return nil
end

-- Seconds between heartbeats, or nil for none.
function AudioLogic.heartbeat(health: any, maxHealth: any, life: any): number?
	if life == "Downed" then
		return 1.5
	elseif life ~= nil and life ~= "Alive" then
		return nil
	elseif type(health) ~= "number" or type(maxHealth) ~= "number" or maxHealth <= 0 or health <= 0 then
		return nil
	end
	local fraction = health / maxHealth
	if fraction > 0.35 then
		return nil
	end
	return 0.6 + fraction
end

-- Chance per half-second tick that some zombie groans.
function AudioLogic.groanChance(nearby: number): number
	return if nearby <= 0 then 0 else math.min(0.85, 0.2 + 0.08 * nearby)
end

return AudioLogic
