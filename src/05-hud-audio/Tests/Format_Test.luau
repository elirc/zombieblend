-- Tests for MM_UI.Format and MM_UI.HudLayout (pure functions). Returns function(t), like the other test modules.
return function(t)
	local ui = script.Parent.Parent
	local Format = require(ui.Format)
	local HudLayout = require(ui.HudLayout)
	local expect = t.expect

	t.test("numbers are grouped and signed", function()
		expect.equal(Format.commas(0), "0")
		expect.equal(Format.commas(999), "999")
		expect.equal(Format.commas(1000), "1,000")
		expect.equal(Format.commas(1234567), "1,234,567")
		expect.equal(Format.commas(-950), "-950")
		expect.equal(Format.commas(nil), "0")
		expect.equal(Format.signed(10), "+10")
		expect.equal(Format.signed(-1500), "-1,500")
	end)

	t.test("countdown rounds up and never goes negative", function()
		expect.equal(Format.countdown(0), "0:00")
		expect.equal(Format.countdown(0.2), "0:01")
		expect.equal(Format.countdown(75), "1:15")
		expect.equal(Format.countdown(-3), "0:00")
		expect.equal(Format.secondsLeft(100, 130), 0)
		expect.equal(Format.secondsLeft(nil, 5), 0)
	end)

	t.test("status line follows the phase", function()
		expect.equal(Format.statusLine("Intermission", 0, 12), "GATES OPEN IN 0:12")
		expect.equal(Format.statusLine("Intermission", 4, 9.1), "INTERMISSION 0:10")
		expect.equal(Format.statusLine("InRound", 4, 0), "")
		expect.equal(Format.statusLine("GameOver", 4, 3), "")
		expect.equal(Format.statusLine(nil, nil, 0), "WAITING FOR PLAYERS")
		expect.equal(Format.roundText(0), "-")
		expect.equal(Format.roundText(nil), "-")
		expect.equal(Format.roundText(12), "12")
	end)

	t.test("game over names the round reached", function()
		expect.equal(Format.roundReached(1), "You reached round 1")
		expect.equal(Format.roundReached(3), "You reached round 3")
		expect.equal(Format.roundReached(0), "")
		expect.equal(Format.roundReached(nil), "")
	end)

	t.test("ammo states and hints", function()
		expect.equal(Format.ammoState(nil, 8, 80, false), "none")
		expect.equal(Format.ammoState(8, 8, 80, false), "ok")
		expect.equal(Format.ammoState(2, 8, 80, false), "low")
		expect.equal(Format.ammoState(3, 8, 80, false), "ok")
		expect.equal(Format.ammoState(0, 8, 80, false), "reload")
		expect.equal(Format.ammoState(0, 8, 0, false), "empty")
		expect.equal(Format.ammoState(0, 8, 80, true), "reloading")
		expect.equal(Format.ammoHint("reload", 80, "R"), "PRESS R TO RELOAD")
		expect.equal(Format.ammoHint("reload", 80, ""), "RELOAD")
		expect.equal(Format.ammoHint("low", 0, "R"), "LAST ROUNDS")
		expect.equal(Format.ammoHint("empty", 0, "R"), "OUT OF AMMO")
		expect.equal(Format.ammoHint("ok", 80, "R"), "")
		expect.equal(Format.ammoHint("none", nil, nil), "")
	end)

	t.test("glyphs", function()
		expect.equal(Format.glyph("R", "R"), "R")
		expect.equal(Format.glyph("ButtonB", "ButtonB"), "B")
		expect.equal(Format.glyph("", "ButtonX"), "X")
		expect.equal(Format.glyph("", "None"), "")
		expect.equal(Format.glyph("", "Unknown"), "")
		expect.equal(Format.glyph(nil, nil), "")
	end)

	t.test("vignette rises as health falls", function()
		expect.equal(Format.vignette(100, 100), 0)
		expect.equal(Format.vignette(75, 100), 0)
		expect.near(Format.vignette(37.5, 100), 0.5, 1e-6)
		expect.equal(Format.vignette(0, 100), 1)
		expect.equal(Format.vignette(50, 0), 0)
		expect.truthy(Format.isLowHealth(35, 100))
		expect.falsy(Format.isLowHealth(36, 100))
		expect.falsy(Format.isLowHealth(0, 100))
		expect.truthy(Format.isLowHealth(50, 250))
	end)

	t.test("pointer is hidden only in the character's eyes", function()
		for _, life in { "Alive", "Downed", "SelfReviving" } do
			expect.equal(Format.hidesPointer(life, "InRound", true, false), true)
			expect.equal(Format.hidesPointer(life, "InRound", true, true), false) -- Roblox menu open
			expect.equal(Format.hidesPointer(life, "GameOver", true, false), false)
			expect.equal(Format.hidesPointer(life, "InRound", false, false), false)
		end
		expect.equal(Format.hidesPointer("Alive", nil, true, false), true)
		expect.equal(Format.hidesPointer("Spectating", "InRound", true, false), false)
		expect.equal(Format.hidesPointer(nil, "Waiting", true, false), false)
	end)

	t.test("crosshair gap matches the shot cone", function()
		-- 90 degree view, 1000 px tall: tan(45 deg) = 500 px, so a 5 degree cone is tan(5 deg) * 500 = 43.74 px
		expect.near(Format.crosshairGap(5, 90, 1000), 43.744, 0.01)
		expect.equal(Format.crosshairGap(0, 70, 1000), 4)
		expect.truthy(Format.crosshairGap(5, 70, 1000) > Format.crosshairGap(2, 70, 1000))
	end)

	t.test("toasts for every Notify kind", function()
		local me, pal = { n = "Me" }, { n = "Pal" }
		local look = {
			perk = function(id) return "perk:" .. id end,
			weapon = function(id) return "gun:" .. id end,
			door = function(id) return "door:" .. id end,
			player = function(who) return who.n end,
			isLocal = function(who) return who == me end,
		}
		local function text(kind, data)
			local toast = Format.toast(kind, data, look)
			return toast and toast.text
		end
		expect.equal(text("Denied", { reason = "NotEnoughPoints", cost = 1500 }), "Not enough points. Need 1,500")
		for _, reason in { "NoPower", "AlreadyOwned", "Busy", "NotAlive" } do
			expect.truthy(text("Denied", { reason = reason }) ~= "Not available")
		end
		expect.equal(text("Denied", { reason = "SomethingNew" }), "Not available")
		expect.equal(text("Purchased", { what = "Weapon", id = "a", cost = 600 }), "gun:a  -600")
		expect.equal(text("Purchased", { what = "Ammo", id = "a", cost = 300 }), "gun:a ammo  -300")
		expect.equal(text("Purchased", { what = "LuckyDip", cost = 950 }), "Lucky Dip  -950")
		expect.equal(text("Purchased", { what = "Door", id = "d", cost = 750 }), nil)
		expect.equal(text("LuckyDipResult", { weaponId = "a" }), "You drew the gun:a")
		expect.equal(text("PerkGained", { perkId = "p" }), "perk:p")
		expect.equal(text("PerksLost", {}), "Your perks wore off")
		expect.equal(text("PowerOn", { by = pal }), "The power is on")
		expect.equal(text("DoorOpened", { doorId = "d", by = pal }), "door:d is open")
		expect.equal(text("PlayerDowned", { player = pal }), "Pal is down")
		expect.equal(text("PlayerDowned", { player = me }), nil)
		expect.equal(text("PlayerBledOut", { player = pal }), "Pal bled out")
		expect.equal(text("PlayerRevived", { player = me, by = pal }), "Pal got you up")
		expect.equal(text("PlayerRevived", { player = me }), "Back on your feet")
		expect.equal(text("PlayerRevived", { player = pal, by = me }), "Pal is back up")
		expect.equal(text("Unheard", nil), nil)
		expect.equal(text("PlayerDowned", nil), nil)
	end)

	t.test("layout scale and mode", function()
		expect.equal(HudLayout.scaleFor(Vector2.new(1600, 1000)), 1)
		expect.equal(HudLayout.scaleFor(Vector2.new(667, 375)), 0.5)
		expect.equal(HudLayout.scaleFor(Vector2.new(9000, 9000)), 2)
		expect.near(HudLayout.scaleFor(Vector2.new(1280, 720)), 0.72, 1e-6)
		expect.equal(HudLayout.compute(Vector2.new(1920, 1080), false).mode, "wide")
		expect.equal(HudLayout.compute(Vector2.new(480, 600), false).mode, "narrow")
		expect.equal(HudLayout.compute(Vector2.new(874, 402), true).mode, "touch")
		-- 3840x1080 is wider than 2.4:1, so the HUD keeps to the middle 2592 px
		local super = HudLayout.compute(Vector2.new(3840, 1080), false)
		expect.near(super.canvas.X * super.scale, 2592, 0.01)
	end)
end
