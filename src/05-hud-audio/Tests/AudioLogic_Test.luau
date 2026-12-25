-- Tests for MM_UI.AudioLogic and the shape of MM_UI.AudioManifest. Returns function(t).
return function(t)
	local ui = script.Parent.Parent
	local AudioLogic = require(ui.AudioLogic)
	local AudioManifest = require(ui.AudioManifest)
	local expect = t.expect

	t.test("manifest entries are complete", function()
		for key, entry in AudioManifest do
			expect.equal(entry.creator, "Roblox")
			expect.truthy(entry.id == "" or entry.id:match("^rbxassetid://%d+$") ~= nil)
			expect.equal(type(entry.name), "string")
			-- Project rule, see AudioManifest; the engine itself takes 0 to 10
			expect.truthy(entry.volume > 0 and entry.volume <= 3)
			expect.truthy(not entry.gain or (entry.gain > 0 and entry.gain <= 3))
			expect.equal(entry.looped, key == "ambience")
			expect.truthy(not entry.region or entry.region.Max > entry.region.Min)
			expect.truthy(not entry.near or entry.far > entry.near)
		end
	end)

	-- Every cue the controller or the mappings can name, listed by hand from brief 05.
	t.test("every cue resolves to sounds in the manifest", function()
		local cues = {
			"ambience", "distant", "gun_pistol", "gun_rifle", "gun_smg", "gun_shotgun", "gun_lmg", "dry_fire", "reload",
			"reload_done", "weapon_switch", "melee_swing", "melee_hit", "hit_flesh", "hit_marker", "hit_headshot", "hit_kill",
			"zombie_groan", "zombie_attack", "zombie_death", "board_torn", "board_repaired", "purchase", "denied", "perk",
			"lucky_spin", "lucky_result", "power_on", "door_open", "round_start", "round_end", "player_hurt", "heartbeat",
			"downed", "revived", "game_over",
		}
		for _, cue in cues do
			for _, layer in AudioLogic.cue(cue) do
				for _, key in if type(layer) == "table" then layer else { layer } do
					expect.truthy(AudioManifest[key])
				end
			end
		end
	end)

	t.test("pick covers the ends of the range", function()
		local list = { "a", "b", "c" }
		expect.equal(AudioLogic.pick(list, 0), "a")
		expect.equal(AudioLogic.pick(list, 0.5), "b")
		expect.equal(AudioLogic.pick(list, 0.9999), "c")
		expect.equal(AudioLogic.pick("only", 0.7), "only")
	end)

	t.test("weapon classes and events", function()
		expect.equal(AudioLogic.gun("Pistol"), "gun_pistol")
		expect.equal(AudioLogic.gun("Rifle"), "gun_rifle")
		expect.equal(AudioLogic.gun("SMG"), "gun_smg")
		expect.equal(AudioLogic.gun("Shotgun"), "gun_shotgun")
		expect.equal(AudioLogic.gun("LMG"), "gun_lmg")
		expect.equal(AudioLogic.gun(nil), "gun_pistol")
		expect.deepEqual(AudioLogic.weaponEvent("Melee", { hit = true }), { "melee_swing", "melee_hit" })
		expect.deepEqual(AudioLogic.weaponEvent("Melee", { hit = false }), { "melee_swing" })
		expect.deepEqual(AudioLogic.weaponEvent("Hit", { headshot = false, killed = false }), { "hit_flesh", "hit_marker" })
		expect.deepEqual(AudioLogic.weaponEvent("Hit", { headshot = true, killed = false }), { "hit_flesh", "hit_headshot" })
		expect.deepEqual(AudioLogic.weaponEvent("Hit", { headshot = true, killed = true }), { "hit_flesh", "hit_kill" })
		expect.deepEqual(AudioLogic.weaponEvent("SomethingNew", nil), {})
	end)

	t.test("a cancelled reload is not a finished one", function()
		expect.equal(AudioLogic.reloadFinished(10, 2, 12), true)
		expect.equal(AudioLogic.reloadFinished(10, 2, 11.85), true) -- server may finish 0.15 s early
		expect.equal(AudioLogic.reloadFinished(10, 2, 11), false)
		expect.equal(AudioLogic.reloadFinished(10, nil, 10.1), true)
	end)

	t.test("notify, phase, boards and life", function()
		expect.equal(AudioLogic.notify("Denied", { reason = "Busy" }), "denied")
		expect.equal(AudioLogic.notify("Purchased", { what = "Weapon" }), "purchase")
		expect.equal(AudioLogic.notify("Purchased", { what = "LuckyDip" }), "lucky_spin")
		expect.equal(AudioLogic.notify("Purchased", { what = "Perk" }), nil)
		expect.equal(AudioLogic.notify("PerkGained", {}), "perk")
		expect.equal(AudioLogic.notify("LuckyDipResult", {}), "lucky_result")
		expect.equal(AudioLogic.notify("PowerOn", {}), nil)
		expect.equal(AudioLogic.phase("Intermission", "InRound"), "round_start")
		expect.equal(AudioLogic.phase("InRound", "Intermission"), "round_end")
		expect.equal(AudioLogic.phase("GameOver", "Intermission"), nil)
		expect.equal(AudioLogic.phase("InRound", "GameOver"), "game_over")
		expect.equal(AudioLogic.phase(nil, "InRound"), nil)
		expect.equal(AudioLogic.boards(6, 5), "board_torn")
		expect.equal(AudioLogic.boards(3, 4), "board_repaired")
		expect.equal(AudioLogic.boards(1, 6), nil)
		expect.equal(AudioLogic.boards(nil, 6), nil)
		expect.equal(AudioLogic.life("Alive", "Downed"), "downed")
		expect.equal(AudioLogic.life("Downed", "Alive"), "revived")
		expect.equal(AudioLogic.life(nil, "Alive"), nil)
		expect.equal(AudioLogic.life("Spectating", "Alive"), nil)
	end)

	t.test("heartbeat and groans", function()
		expect.equal(AudioLogic.heartbeat(100, 100, "Alive"), nil)
		expect.near(AudioLogic.heartbeat(20, 100, "Alive"), 0.8, 1e-6)
		expect.equal(AudioLogic.heartbeat(1, 100, "Downed"), 1.5)
		expect.equal(AudioLogic.heartbeat(20, 100, "Spectating"), nil)
		expect.equal(AudioLogic.heartbeat(nil, nil, nil), nil)
		expect.equal(AudioLogic.groanChance(0), 0)
		expect.truthy(AudioLogic.groanChance(18) <= 0.85)
	end)
end
