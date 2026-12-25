-- Tests for WeaponConfig and WeaponMath. Expected values are typed in from ARCHITECTURE.md 8.3.
return function(t)
	local shared = game:GetService("ReplicatedStorage").MM_Weapons
	local WeaponConfig = require(shared.WeaponConfig)
	local WeaponMath = require(shared.WeaponMath)
	local expect = t.expect

	-- Name, Class, Damage, HeadMultiplier, Pellets, RPM, Auto, MagSize, ReserveMax, ReloadTime,
	-- HipSpread, AimSpread, Range, Cost (0 = none), InLuckyDip, Length
	local TABLE = {
		ticket_puncher = { "Ticket Puncher", "Pistol", 25, 2.0, 1, 300, false, 8, 80, 1.5, 1.2, 0.3, 300, 0, false, 1.4 },
		midway_carbine = { "Midway Carbine", "Rifle", 60, 2.5, 1, 240, false, 10, 100, 2.2, 1.5, 0.15, 400, 600, true, 4.0 },
		rattler_smg = { "Rattler", "SMG", 28, 1.8, 1, 720, true, 32, 192, 2.0, 2.5, 0.8, 220, 1000, true, 2.6 },
		ringmaster_12 = { "Ringmaster 12", "Shotgun", 30, 1.2, 8, 70, false, 6, 48, 3.0, 5.0, 3.5, 70, 1200, true, 3.8 },
		coaster_ar = { "Coaster AR", "Rifle", 40, 2.0, 1, 600, true, 30, 210, 2.4, 2.0, 0.4, 350, 1500, true, 3.6 },
		high_striker = { "High Striker", "Pistol", 200, 2.0, 1, 110, false, 6, 60, 2.8, 1.5, 0.2, 300, 0, true, 1.8 },
		calliope_lmg = { "Calliope", "LMG", 45, 2.0, 1, 520, true, 80, 320, 5.0, 3.0, 1.2, 350, 0, true, 4.4 },
	}
	local FIELDS = {
		"Name", "Class", "Damage", "HeadMultiplier", "Pellets", "RPM", "Auto", "MagSize", "ReserveMax", "ReloadTime",
		"HipSpread", "AimSpread", "Range", "Cost", "InLuckyDip", "Length",
	}

	-- Exactly the seven weapons of the design exist.
	t.test("has exactly the seven weapons", function()
		local count = 0
		for id in WeaponConfig.Weapons do
			count += 1
			expect.truthy(TABLE[id])
		end
		expect.equal(count, 7)
	end)

	-- Every field of every weapon matches the design table.
	for id, row in TABLE do
		t.test(id .. " matches the design table", function()
			local def = WeaponConfig.Weapons[id]
			expect.equal(def.Id, id)
			for index, field in FIELDS do
				local actual = def[field]
				if field == "Cost" then
					actual = actual or 0
				end
				expect.equal(actual, row[index])
			end
		end)
	end

	-- The starter weapon and melee block match the design.
	t.test("starter and melee match the design", function()
		expect.equal(WeaponConfig.Starter, "ticket_puncher")
		expect.deepEqual(WeaponConfig.Melee, { Damage = 120, Cooldown = 0.7, Range = 6.5 })
	end)

	-- Ammo costs half the wall price, rounded up to 50; unsold weapons have no ammo price.
	t.test("ammo cost is half the price rounded up to 50", function()
		expect.equal(WeaponMath.ammoCost(WeaponConfig.Weapons.midway_carbine), 300)
		expect.equal(WeaponMath.ammoCost(WeaponConfig.Weapons.rattler_smg), 500)
		expect.equal(WeaponMath.ammoCost(WeaponConfig.Weapons.ringmaster_12), 600)
		expect.equal(WeaponMath.ammoCost(WeaponConfig.Weapons.coaster_ar), 750)
		expect.equal(WeaponMath.ammoCost(WeaponConfig.Weapons.high_striker), nil)
		expect.equal(WeaponMath.ammoCost({ Cost = 650 }), 350)
	end)

	-- Perks scale fire interval by 0.75 and reload time by 0.5.
	t.test("perks scale interval and reload", function()
		local smg = WeaponConfig.Weapons.rattler_smg
		expect.near(WeaponMath.fireInterval(smg, false), 60 / 720)
		expect.near(WeaponMath.fireInterval(smg, true), 60 / 720 * 0.75)
		expect.near(WeaponMath.reloadTime(smg, false), 2)
		expect.near(WeaponMath.reloadTime(smg, true), 1)
	end)

	-- A reload never creates or loses rounds.
	t.test("reload moves only what the reserve holds", function()
		local mag, reserve = WeaponMath.reloadTransfer(30, 10, 210)
		expect.equal(mag, 30)
		expect.equal(reserve, 190)
		mag, reserve = WeaponMath.reloadTransfer(30, 10, 5)
		expect.equal(mag, 15)
		expect.equal(reserve, 0)
	end)

	-- Spread directions stay unit length and inside the cone, including straight up and down.
	t.test("spread stays inside the cone", function()
		for _, look in { Vector3.new(0, 0, -1), Vector3.new(1, 0.3, 2).Unit, Vector3.yAxis, -Vector3.yAxis } do
			for roll = 0, 0.99, 0.09 do
				local dir = WeaponMath.spreadDirection(look, 5, roll, 1 - roll)
				expect.near(dir.Magnitude, 1, 1e-4)
				expect.truthy(WeaponMath.angleBetween(look, dir) <= 5.05)
			end
		end
	end)

	-- Aiming narrows the cone to AimSpread, moving widens it only at the hip.
	t.test("current spread blends from hip to aim", function()
		local ar = WeaponConfig.Weapons.coaster_ar
		expect.near(WeaponMath.currentSpread(ar, 0, false), 2)
		expect.near(WeaponMath.currentSpread(ar, 0, true), 2.6)
		expect.near(WeaponMath.currentSpread(ar, 1, true), 0.4)
	end)
end
