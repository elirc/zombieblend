--!strict
-- MM_UI.AudioManifest: sound key -> asset. Every id is published by the official Roblox account (creator id 1),
-- checked with MarketplaceService:GetProductInfo. A key with id = "" is a silent slot and is skipped.
-- volume/speed/region are playback settings; region is seconds inside the asset. near/far are 3D falloff studs.
-- Project rule: volume and gain stay at 3 or less (the engine takes 0 to 10). A quiet asset that needs more uses
-- gain: its own fader, multiplied with volume. Raising the shared Bus would push the guns into the limiter.
export type Entry = {
	id: string,
	name: string,
	creator: string,
	volume: number, -- 0 to 3
	gain: number?, -- 0 to 3
	looped: boolean,
	speed: number?,
	jitter: number?, -- random speed variation, 0.05 = +-5%
	region: NumberRange?,
	voices: number?, -- how many copies may overlap
	near: number?,
	far: number?,
}

local function sound(id: number, name: string, volume: number, extra: { [string]: any }?): Entry
	local entry: any = { id = "rbxassetid://" .. id, name = name, creator = "Roblox", volume = volume, looped = false }
	for key, value in extra or {} do
		entry[key] = value
	end
	return entry
end

local AudioManifest: { [string]: Entry } = {
	-- Ambience. Slowed rain through a moving low-pass filter reads as wind.
	ambience = sound(1516791621, "Rain Effect", 3, { gain = 2, looped = true, speed = 0.45 }),
	distant_organ = sound(15930255433, "Roblox_RetroFluteMusic_01", 0.8, { speed = 0.5, region = NumberRange.new(2, 6.5), near = 30, far = 260 }),
	distant_tune = sound(16480577096, "Audio/Roblox_Pinball_8Bit_Tone_Loop_03", 0.5, { speed = 0.38, region = NumberRange.new(0, 4), near = 30, far = 260 }),
	distant_bell = sound(16480570385, "Audio/Roblox_Pinball_Bumper_Low_Bells_05", 0.8, { speed = 0.3, jitter = 0.06, near = 30, far = 260 }),
	distant_creak = sound(365551881, "SlidingDoor", 3, { gain = 1.7, speed = 0.42, jitter = 0.1, near = 30, far = 260 }),
	distant_thunder = sound(12222030, "HalloweenThunder.wav", 0.9, { speed = 0.6, jitter = 0.08, near = 60, far = 400 }),

	-- Weapons
	gun_pistol = sound(13510352, "PiratePistolUse", 0.5, { speed = 1.15, jitter = 0.04, voices = 3, near = 14, far = 220 }),
	gun_rifle = sound(3149249837, "Cannon_Explode", 0.55, { speed = 2.1, jitter = 0.04, region = NumberRange.new(0, 1.5), voices = 4, near = 16, far = 260 }),
	gun_smg = sound(13510352, "PiratePistolUse", 0.4, { speed = 1.6, jitter = 0.05, voices = 4, near = 14, far = 220 }),
	gun_shotgun = sound(12222132, "Shoulder fired rocket.wav", 0.5, { speed = 1.35, jitter = 0.03, region = NumberRange.new(0, 1.05), voices = 3, near = 18, far = 260 }),
	gun_lmg = sound(13510352, "PiratePistolUse", 0.6, { speed = 0.85, jitter = 0.04, voices = 4, near = 16, far = 260 }),
	dry_fire = sound(12222170, "switch.wav", 1, { speed = 1.3 }),
	reload = sound(13510737, "PiratePistolEquip", 0.5),
	reload_done = sound(16480565620, "Audio/Roblox_Pinball_Flipper_Full_03", 0.4, { speed = 1.2 }),
	weapon_switch = sound(17208323435, "Roblox GUI - Equip", 0.5, { speed = 0.9 }),
	melee_swing_1 = sound(28144268, "grimswipe1", 0.5, { speed = 0.85, jitter = 0.06 }),
	melee_swing_2 = sound(28144277, "grimswipe2", 0.45, { speed = 0.85, jitter = 0.06 }),
	melee_hit = sound(10730819, "MaceNoise", 0.4, { jitter = 0.06 }),
	hit_flesh = sound(12222152, "splat.wav", 0.28, { speed = 1.1, jitter = 0.12, voices = 3 }),
	hit_marker = sound(16480549841, "Audio/Roblox_Pinball_Tiny_Button_Press_07", 0.9, { speed = 1.4, voices = 3 }),
	hit_headshot = sound(15675059323, "Roblox_UI_Bright_Click", 0.6, { speed = 1.6, voices = 2 }),
	hit_kill = sound(16480570779, "Audio/Roblox_Pinball_Bumper_Low_Bells_03", 0.2, { speed = 1.9, region = NumberRange.new(0, 0.8), voices = 3 }),

	-- Zombies: short voice clips slowed well below their original pitch
	zombie_groan_1 = sound(12222242, "uuhhh.wav", 0.8, { speed = 0.42, jitter = 0.12, voices = 2, near = 10, far = 110 }),
	zombie_groan_2 = sound(12222058, "Kid saying Ouch.wav", 0.6, { speed = 0.34, jitter = 0.12, voices = 2, near = 10, far = 110 }),
	zombie_groan_3 = sound(79348298352567, "Official OOF Sound Effect", 0.8, { speed = 0.32, jitter = 0.12, voices = 2, near = 10, far = 110 }),
	zombie_groan_4 = sound(9120031442, "Thunder With Lion Roar Searing Blast Growl 3 (SFX)", 2.4, { speed = 0.8, jitter = 0.1, region = NumberRange.new(0.3, 2.2), voices = 2, near = 10, far = 110 }),
	zombie_attack_1 = sound(9120031442, "Thunder With Lion Roar Searing Blast Growl 3 (SFX)", 3, { speed = 1.35, jitter = 0.08, region = NumberRange.new(0.6, 2), voices = 2, near = 10, far = 100 }),
	zombie_attack_2 = sound(96100733, "Craw5", 3, { speed = 0.55, jitter = 0.08, voices = 2, near = 10, far = 100 }),
	zombie_death_1 = sound(12222242, "uuhhh.wav", 0.8, { speed = 0.3, jitter = 0.1, voices = 2, near = 10, far = 110 }),
	zombie_death_2 = sound(12222058, "Kid saying Ouch.wav", 0.6, { speed = 0.25, jitter = 0.1, voices = 2, near = 10, far = 110 }),

	-- World
	board_torn_1 = sound(10548112, "2x4 Sound 2", 0.6, { speed = 0.75, jitter = 0.1, voices = 2, near = 14, far = 160 }),
	board_torn_2 = sound(17283613561, "Catapult Launch", 1.1, { speed = 0.9, jitter = 0.1, region = NumberRange.new(0, 0.9), voices = 2, near = 14, far = 160 }),
	board_repaired = sound(16211030, "CrossbowBoltThunk", 0.5, { speed = 0.85, jitter = 0.06, voices = 2, near = 12, far = 120 }),
	door_open = sound(365551881, "SlidingDoor", 3, { gain = 2, speed = 0.6, near = 20, far = 260 }),
	door_latch = sound(17283609606, "Catapult Load", 1, { speed = 0.75, near = 20, far = 260 }),
	power_switch = sound(16480560696, "Audio/Roblox_Pinball_Giant_Button_Press_02", 1, { speed = 0.6 }),
	power_startup = sound(16480551414, "Audio/Roblox_Pinball_Startup_Mechanical_01", 0.7, { speed = 0.7 }),
	power_hum = sound(162670150, "UFO Idle", 1.6, { speed = 0.5 }),

	-- Buying
	purchase = sound(16480549189, "Audio/Roblox_Pinball_Token_Insert_03", 0.5),
	denied = sound(17208353912, "Roblox GUI - Negative", 0.8),
	perk = sound(17208327798, "Roblox GUI - Aura", 1, { speed = 0.85 }),
	lucky_spin = sound(16480554151, "Audio/Roblox_Pinball_Scoreboard_Tally_Loop_01", 0.3),
	lucky_result = sound(12222253, "victory.wav", 0.45),

	-- Rounds and the player
	round_start = sound(12222030, "HalloweenThunder.wav", 0.8, { speed = 0.75 }),
	round_start_bell = sound(16480570385, "Audio/Roblox_Pinball_Bumper_Low_Bells_05", 0.6, { speed = 0.32 }),
	round_end = sound(16480570609, "Audio/Roblox_Pinball_Bumper_Low_Bells_04", 0.4, { speed = 0.5 }),
	round_end_chord = sound(15675016548, "Roblox_UI_Piano_Hello", 0.9, { speed = 0.6 }),
	game_over = sound(15675016548, "Roblox_UI_Piano_Hello", 1.2, { speed = 0.42 }),
	game_over_bell = sound(16480570385, "Audio/Roblox_Pinball_Bumper_Low_Bells_05", 0.6, { speed = 0.25 }),
	player_hurt = sound(12222046, "hit.wav", 0.4, { speed = 0.9, jitter = 0.08, voices = 2 }),
	heartbeat = sound(3149249837, "Cannon_Explode", 0.5, { speed = 0.45, region = NumberRange.new(0, 0.2), voices = 2 }),
	downed = sound(12221831, "bass.wav", 0.55, { speed = 0.45 }),
	revived = sound(17208361335, "Roblox GUI - Notification High", 0.6),
}

return AudioManifest
