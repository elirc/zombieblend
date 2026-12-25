-- Tests for the client's ammo prediction and its reconciliation with Sync.
return function(t)
	local client = game:GetService("StarterPlayer").StarterPlayerScripts.MM_WeaponsClient
	local Loadout = require(client.Loadout)
	local expect = t.expect

	local function sync(changes)
		local result = {
			slots = { { id = "ticket_puncher", mag = 8, reserve = 80 }, { id = "coaster_ar", mag = 30, reserve = 210 } },
			active = 1, reloadEndsAt = 0, acked = 0,
		}
		for key, value in changes or {} do
			result[key] = value
		end
		return result
	end

	-- A shot shows up in the ammo count at once.
	t.test("predicts fire", function()
		local loadout = Loadout.new()
		loadout:ApplySync(sync())
		loadout:PredictFire()
		expect.equal(loadout:Active().mag, 7)
	end)

	-- A Sync that has seen two of three shots leaves the third still counted.
	t.test("replays shots still in flight", function()
		local loadout = Loadout.new()
		loadout:ApplySync(sync())
		for _ = 1, 3 do
			loadout:PredictFire()
		end
		loadout:ApplySync(sync({ slots = { { id = "ticket_puncher", mag = 6, reserve = 80 }, { id = "", mag = 0, reserve = 0 } }, acked = 2 }))
		expect.equal(loadout:Active().mag, 5)
	end)

	-- A rejected shot gives the round back once the server has seen it.
	t.test("restores ammo after a rejected shot", function()
		local loadout = Loadout.new()
		loadout:ApplySync(sync())
		loadout:PredictFire()
		loadout:ApplySync(sync({ acked = 1 }))
		expect.equal(loadout:Active().mag, 8)
	end)

	-- A switch still in flight survives an older Sync.
	t.test("keeps an unacknowledged switch", function()
		local loadout = Loadout.new()
		loadout:ApplySync(sync())
		loadout:PredictSwitch(2)
		loadout:ApplySync(sync())
		expect.equal(loadout.active, 2)
		loadout:ApplySync(sync({ active = 2, acked = 1 }))
		expect.equal(loadout.active, 2)
	end)

	-- Reload can start only with space and reserve, and finishing moves the rounds.
	t.test("predicts a reload", function()
		local loadout = Loadout.new()
		loadout:ApplySync(sync())
		expect.equal(loadout:CanReload(), false)
		loadout:PredictFire()
		expect.equal(loadout:CanReload(), true)
		loadout:PredictReload(50)
		expect.equal(loadout.reloadEndsAt, 50)
		loadout:FinishReload()
		expect.equal(loadout:Active().mag, 8)
		expect.equal(loadout:Active().reserve, 79)
	end)

	-- Switching cancels a predicted reload.
	t.test("switching cancels the reload", function()
		local loadout = Loadout.new()
		loadout:ApplySync(sync())
		loadout:PredictFire()
		loadout:PredictReload(50)
		loadout:PredictSwitch(2)
		expect.equal(loadout.reloadEndsAt, 0)
	end)
end
