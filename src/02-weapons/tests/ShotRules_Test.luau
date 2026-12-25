-- Tests for ShotRules: everything a client could lie about in a Fire or Melee call.
return function(t)
	local WeaponConfig = require(game:GetService("ReplicatedStorage").MM_Weapons.WeaponConfig)
	local ShotRules = require(game:GetService("ServerScriptService").MM_Weapons.ShotRules)
	local expect = t.expect
	local FORWARD = Vector3.new(0, 0, -1)
	local NAN = 0 / 0

	local function payload(changes)
		local result = { weaponId = "ticket_puncher", origin = Vector3.zero, shots = { { dir = FORWARD } } }
		for key, value in changes or {} do
			result[key] = value
		end
		return result
	end

	local function rejects(value, expected)
		local ok, reason = ShotRules.checkPayload(value)
		expect.equal(ok, false)
		expect.equal(reason, expected)
	end

	-- A plain miss and a hit with part and position are both well formed.
	t.test("accepts well formed payloads", function()
		expect.truthy((ShotRules.checkPayload(payload())))
		local part = Instance.new("Part")
		expect.truthy((ShotRules.checkPayload(payload({ shots = { { dir = FORWARD, part = part, pos = Vector3.one } } }))))
		part:Destroy()
	end)

	-- Wrong types at the top level.
	t.test("rejects wrong top level types", function()
		rejects(nil, "BadPayload")
		rejects("fire", "BadPayload")
		rejects(payload({ weaponId = 5 }), "BadWeaponId")
		rejects(payload({ weaponId = string.rep("x", 1000) }), "BadWeaponId")
		rejects(payload({ origin = "0,0,0" }), "BadOrigin")
		rejects(payload({ shots = 3 }), "BadShots")
	end)

	-- NaN and infinity must never reach the maths.
	t.test("rejects NaN and infinite vectors", function()
		rejects(payload({ origin = Vector3.new(NAN, 0, 0) }), "BadOrigin")
		rejects(payload({ origin = Vector3.new(0, math.huge, 0) }), "BadOrigin")
		rejects(payload({ shots = { { dir = Vector3.new(0, 0, NAN) } } }), "BadDirection")
		rejects(payload({ shots = { { dir = FORWARD, pos = Vector3.new(NAN, NAN, NAN) } } }), "BadPosition")
	end)

	-- Shot lists that are empty, oversized or hold junk.
	t.test("rejects bad shot lists", function()
		rejects(payload({ shots = {} }), "BadShotCount")
		rejects(payload({ shots = table.create(500, { dir = FORWARD }) }), "BadShotCount")
		rejects(payload({ shots = { 7 } }), "BadShot")
		rejects(payload({ shots = { {} } }), "BadDirection")
	end)

	-- A claimed part has to be a BasePart and come with a position.
	t.test("rejects bad parts", function()
		local folder = Instance.new("Folder")
		local part = Instance.new("Part")
		rejects(payload({ shots = { { dir = FORWARD, pos = Vector3.one, part = folder } } }), "BadPart")
		rejects(payload({ shots = { { dir = FORWARD, pos = Vector3.one, part = "Head" } } }), "BadPart")
		rejects(payload({ shots = { { dir = FORWARD, part = part } } }), "MissingPosition")
		folder:Destroy()
		part:Destroy()
	end)

	-- The pellet count must equal the weapon's, neither more nor fewer.
	t.test("requires the exact pellet count", function()
		local shotgun = WeaponConfig.Weapons.ringmaster_12
		local pistol = WeaponConfig.Weapons.ticket_puncher
		local eight = table.create(8, { dir = FORWARD })
		expect.truthy((ShotRules.checkDirections(eight, shotgun)))
		expect.falsy((ShotRules.checkDirections(eight, pistol)))
		expect.falsy((ShotRules.checkDirections({ { dir = FORWARD } }, shotgun)))
	end)

	-- Directions must be unit length and stay in one cone.
	t.test("requires unit directions inside the cone", function()
		local shotgun = WeaponConfig.Weapons.ringmaster_12
		local shots = table.create(8, { dir = FORWARD })
		shots[5] = { dir = FORWARD * 2 }
		expect.equal(select(2, ShotRules.checkDirections(shots, shotgun)), "NotUnit")
		shots[5] = { dir = Vector3.zero }
		expect.equal(select(2, ShotRules.checkDirections(shots, shotgun)), "NotUnit")
		shots[5] = { dir = Vector3.new(1, 0, 0) }
		expect.equal(select(2, ShotRules.checkDirections(shots, shotgun)), "SpreadTooWide")
	end)

	-- One shot may be early by the slack, but a stream of early shots is cut to the weapon's RPM.
	t.test("sustained fire cannot beat the RPM", function()
		local interval = 60 / 720
		local readyAt, accepted = 0, 0
		for tick = 0, 999 do -- ten seconds of attempts, 100 per second
			local now = 100 + tick * 0.01
			if ShotRules.canFireAt(now, readyAt, interval) then
				readyAt = ShotRules.nextReadyAt(now, readyAt, interval)
				accepted += 1
			end
		end
		expect.truthy(accepted <= 10 / interval + 3)
		expect.truthy(accepted >= 10 / interval - 1)
	end)

	-- Slow weapons get the 15 percent the contract allows and no more.
	t.test("allows 15 percent early on slow weapons", function()
		local interval = 60 / 70
		expect.truthy(ShotRules.canFireAt(10 + interval * 0.86, 10 + interval, interval))
		expect.falsy(ShotRules.canFireAt(10 + interval * 0.84, 10 + interval, interval))
	end)

	-- Origin has to stay near the head.
	t.test("limits the origin to 12 studs from the head", function()
		expect.truthy(ShotRules.checkOrigin(Vector3.new(0, 0, 11.9), Vector3.zero))
		expect.falsy(ShotRules.checkOrigin(Vector3.new(0, 0, 12.1), Vector3.zero))
	end)

	-- A hit has to be on the fired ray, in front of the shooter and inside the range.
	t.test("hit must lie on the ray and in range", function()
		expect.truthy(ShotRules.isOnRay(Vector3.zero, FORWARD, Vector3.new(0.2, 0, -50), 70))
		expect.falsy(ShotRules.isOnRay(Vector3.zero, FORWARD, Vector3.new(5, 0, -50), 70))
		expect.falsy(ShotRules.isOnRay(Vector3.zero, FORWARD, Vector3.new(0, 0, 50), 70))
		expect.falsy(ShotRules.isOnRay(Vector3.zero, FORWARD, Vector3.new(0, 0, -72), 70))
	end)

	-- A hit has to be within 10 studs of the claimed part.
	t.test("hit must be near the claimed part", function()
		expect.truthy(ShotRules.isNearPart(Vector3.new(9, 0, 0), Vector3.zero))
		expect.falsy(ShotRules.isNearPart(Vector3.new(11, 0, 0), Vector3.zero))
	end)

	-- Melee needs reach and facing.
	t.test("melee checks reach and facing", function()
		local root = CFrame.identity -- facing -Z
		expect.truthy((ShotRules.checkMelee(root, Vector3.new(0, 0, -5))))
		expect.equal(select(2, ShotRules.checkMelee(root, Vector3.new(0, 0, -8))), "TooFar")
		expect.equal(select(2, ShotRules.checkMelee(root, Vector3.new(0, 0, 5))), "NotFacing")
	end)
end
