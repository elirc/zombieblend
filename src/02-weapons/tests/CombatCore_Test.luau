-- Tests for CombatCore: the whole server path with a fake player, a fake clock and a fake zombie
-- system, so nothing here depends on the other builders' code.
return function(t)
	local server = game:GetService("ServerScriptService").MM_Weapons
	local CombatCore = require(server.CombatCore)
	local WeaponMath = require(game:GetService("ReplicatedStorage").MM_Weapons.WeaponMath)
	local WeaponConfig = require(game:GetService("ReplicatedStorage").MM_Weapons.WeaponConfig)
	local expect = t.expect
	local FORWARD = Vector3.new(0, 0, -1)

	local function fixture()
		local f = {
			clock = 100, alive = true, perks = {}, blocked = false, swingClear = true, head = Vector3.zero,
			damage = {}, syncs = {}, confirms = {}, shots = {}, loadouts = {}, timers = {},
			player = { Name = "Tester" },
		}
		local zombie = Instance.new("Model")
		for name, position in { HumanoidRootPart = Vector3.new(0, 0, -5), Head = Vector3.new(0, 2, -5) } do
			local part = Instance.new("Part")
			part.Name = name
			part.Position = position
			part.Parent = zombie
			f[name] = part
		end
		zombie.PrimaryPart = f.HumanoidRootPart
		f.zombie = zombie
		f.live = { [zombie] = true }
		f.core = CombatCore.new({
			now = function() return f.clock end,
			serverTime = function() return f.clock + 5000 end,
			delay = function(seconds, callback) table.insert(f.timers, { at = f.clock + seconds, callback = callback }) end,
			isAlive = function() return f.alive end,
			hasPerk = function(_, name) return f.perks[name] == true end,
			getHeadPosition = function() return f.head end,
			getRootCFrame = function() return CFrame.identity end,
			getZombieFromPart = function(part)
				local model = part:FindFirstAncestorOfClass("Model")
				return if model and f.live[model] then model else nil
			end,
			damage = function(target, amount, attacker, info)
				table.insert(f.damage, { zombie = target, amount = amount, player = attacker, info = info })
				return { applied = true, killed = amount >= 100, healthLeft = 0 }
			end,
			isBlocked = function() return f.blocked end,
			swingReaches = function(root, target)
				f.swing = { root = root, target = target }
				return f.swingClear
			end,
			sendSync = function(_, sync) table.insert(f.syncs, sync) end,
			sendHitConfirm = function(_, hits) table.insert(f.confirms, hits) end,
			broadcastShot = function(_, id, origin, ends) table.insert(f.shots, { id = id, origin = origin, ends = ends }) end,
			onLoadoutChanged = function(_, slots, active) table.insert(f.loadouts, { slots = slots, active = active }) end,
		})
		f.core:AddPlayer(f.player)

		function f.wait(seconds)
			f.clock += seconds
			local due = f.timers
			f.timers = {}
			for _, timer in due do
				if timer.at <= f.clock then
					timer.callback()
				else
					table.insert(f.timers, timer)
				end
			end
		end
		function f.fire(weaponId, part, count)
			local shot = { dir = FORWARD }
			if part then
				shot = { dir = (part.Position - f.head).Unit, part = part, pos = part.Position }
			end
			return f.core:HandleFire(f.player, {
				weaponId = weaponId or "ticket_puncher",
				origin = f.head,
				shots = table.create(count or 1, shot),
			})
		end
		function f.sync()
			return f.syncs[#f.syncs]
		end
		function f.slot(index)
			f.core:Sync(f.player)
			return f.sync().slots[index]
		end
		return f
	end

	-- A new player holds only the starter weapon with full ammo.
	t.test("starts with the starter loadout", function()
		local f = fixture()
		expect.deepEqual(f.core:GetLoadout(f.player), { slots = { "ticket_puncher", "" }, active = 1 })
		expect.deepEqual(f.sync().slots, { { id = "ticket_puncher", mag = 8, reserve = 80 }, { id = "", mag = 0, reserve = 0 } })
	end)

	-- A body hit deals base damage, costs one round and is confirmed to the shooter.
	t.test("body shot deals base damage", function()
		local f = fixture()
		expect.truthy((f.fire(nil, f.HumanoidRootPart)))
		expect.equal(#f.damage, 1)
		expect.equal(f.damage[1].amount, 25)
		expect.equal(f.damage[1].info.weaponId, "ticket_puncher")
		expect.equal(f.damage[1].info.headshot, false)
		expect.equal(f.slot(1).mag, 7)
		expect.equal(#f.confirms, 1)
		expect.equal(#f.shots, 1)
	end)

	-- A head hit applies the multiplier and is flagged.
	t.test("headshot applies the multiplier", function()
		local f = fixture()
		f.fire(nil, f.Head)
		expect.equal(f.damage[1].amount, 50)
		expect.equal(f.damage[1].info.headshot, true)
	end)

	-- Eight pellets into one zombie are one damage call with the summed damage.
	t.test("shotgun pellets add up to one hit", function()
		local f = fixture()
		f.core:Give(f.player, "ringmaster_12")
		f.wait(1)
		expect.truthy((f.fire("ringmaster_12", f.HumanoidRootPart, 8)))
		expect.equal(#f.damage, 1)
		expect.equal(f.damage[1].amount, 240)
		expect.equal(f.slot(2).mag, 5)
	end)

	-- Too few or too many pellets are rejected without spending ammo.
	t.test("wrong pellet count is rejected", function()
		local f = fixture()
		expect.equal(select(2, f.fire(nil, f.Head, 8)), "WrongPelletCount")
		expect.equal(#f.damage, 0)
		expect.equal(f.slot(1).mag, 8)
	end)

	-- Garbage payloads never error and never cost ammo.
	t.test("malformed payloads are rejected safely", function()
		local f = fixture()
		for _, bad in { 1, "x", true, {}, { weaponId = "ticket_puncher" } } do
			expect.equal((f.core:HandleFire(f.player, bad)), false)
		end
		expect.equal((f.core:HandleFire(f.player, nil)), false)
		expect.equal(f.slot(1).mag, 8)
		expect.equal(#f.damage, 0)
	end)

	-- While not alive every remote is refused, with no damage, no ammo change, no shot shown to others and
	-- no hit confirm. A fresh Sync tells the client where it stands. Getting up makes it all work again.
	t.test("a downed player cannot act", function()
		local f = fixture()
		f.core:Give(f.player, "coaster_ar")
		f.wait(1)
		expect.truthy((f.fire("coaster_ar")))
		f.wait(1)
		f.alive = false
		local syncs, shots = #f.syncs, #f.shots
		expect.equal(select(2, f.fire("coaster_ar", f.Head)), "NotAlive")
		expect.equal(select(2, f.core:HandleReload(f.player, "coaster_ar")), "NotAlive")
		expect.equal(select(2, f.core:HandleSwitch(f.player, 1)), "NotAlive")
		expect.equal(#f.syncs, syncs + 3)
		expect.equal(select(2, f.core:HandleMelee(f.player, f.zombie)), "NotAlive")
		expect.equal(#f.damage, 0)
		expect.equal(#f.confirms, 0)
		expect.equal(#f.shots, shots)
		expect.deepEqual(f.slot(2), { id = "coaster_ar", mag = 29, reserve = 210 })
		expect.equal(f.sync().reloadEndsAt, 0)
		expect.equal(f.core:GetLoadout(f.player).active, 2)

		f.alive = true
		expect.truthy((f.fire("coaster_ar", f.Head)))
		expect.truthy((f.core:HandleMelee(f.player, f.zombie)))
		expect.equal(#f.damage, 2)
	end)

	-- Going down in the middle of a reload loses the reload: no rounds arrive later.
	t.test("going down cancels a reload", function()
		local f = fixture()
		f.fire()
		f.wait(1)
		expect.truthy((f.core:HandleReload(f.player, "ticket_puncher")))
		f.alive = false
		f.core:CancelReload(f.player) -- WeaponService calls this when LifeState leaves Alive
		expect.equal(f.sync().reloadEndsAt, 0)
		f.wait(5)
		expect.equal(f.slot(1).mag, 7)
	end)

	-- Claiming a weapon that is not in hand is rejected.
	t.test("only the active weapon fires", function()
		local f = fixture()
		expect.equal(select(2, f.fire("high_striker", f.Head)), "NotActiveWeapon")
		f.core:Give(f.player, "coaster_ar")
		f.wait(1)
		expect.equal(select(2, f.fire("ticket_puncher", f.Head)), "NotActiveWeapon")
	end)

	-- Spamming the remote gives no more shots than the RPM allows.
	t.test("fire rate is limited", function()
		local f = fixture()
		f.core:Give(f.player, "coaster_ar") -- 10 rounds per second
		f.wait(1)
		local accepted = 0
		for _ = 1, 50 do -- two seconds at 25 calls per second
			if f.fire("coaster_ar") then
				accepted += 1
			end
			f.wait(0.04)
		end
		expect.truthy(accepted >= 19 and accepted <= 22)
	end)

	-- More than 30 calls in one instant are dropped, not processed.
	t.test("remote spam is rate limited", function()
		local f = fixture()
		local limited = 0
		for _ = 1, 100 do
			if select(2, f.fire(nil, f.Head)) == "RateLimited" then
				limited += 1
			end
		end
		expect.equal(limited, 70)
	end)

	-- An empty magazine cannot fire even if the client keeps asking.
	t.test("ammo runs out on the server", function()
		local f = fixture()
		for _ = 1, 8 do
			expect.truthy((f.fire()))
			f.wait(0.25)
		end
		expect.equal(select(2, f.fire(nil, f.Head)), "EmptyMag")
		expect.equal(#f.damage, 0)
	end)

	-- A far origin is rejected; a near one behind a wall is rejected too.
	t.test("origin is checked against the head", function()
		local f = fixture()
		local function from(origin)
			return select(2, f.core:HandleFire(f.player, { weaponId = "ticket_puncher", origin = origin, shots = { { dir = FORWARD } } }))
		end
		expect.equal(from(Vector3.new(0, 0, 20)), "OriginTooFar")
		f.blocked = true
		expect.equal(from(Vector3.new(0, 0, 6)), "OriginBlocked")
		expect.equal(f.slot(1).mag, 8)
	end)

	-- Shots that fail a hit check still cost a round but deal no damage.
	t.test("invalid hits deal no damage", function()
		local f = fixture()
		f.blocked = true
		expect.truthy((f.fire(nil, f.Head)))
		f.blocked = false
		f.wait(1)
		f.live = {} -- the zombie died a moment ago
		expect.truthy((f.fire(nil, f.Head)))
		f.live = { [f.zombie] = true }
		f.wait(1)
		f.core:HandleFire(f.player, { -- aims forward but claims a hit off to the side
			weaponId = "ticket_puncher", origin = Vector3.zero,
			shots = { { dir = FORWARD, part = f.Head, pos = Vector3.new(4, 2, -5) } },
		})
		expect.equal(#f.damage, 0)
		expect.equal(f.slot(1).mag, 5)
	end)

	-- The pistol cannot claim a kill beyond its range.
	t.test("range is enforced", function()
		local f = fixture()
		f.core:Give(f.player, "ringmaster_12") -- 70 studs
		f.wait(1)
		f.HumanoidRootPart.Position = Vector3.new(0, 0, -90)
		f.fire("ringmaster_12", f.HumanoidRootPart, 8)
		expect.equal(#f.damage, 0)
	end)

	-- Reload takes the full time, then moves rounds from the reserve.
	t.test("reload is timed by the server", function()
		local f = fixture()
		f.fire()
		f.wait(0.5)
		expect.truthy((f.core:HandleReload(f.player, "ticket_puncher")))
		expect.near(f.sync().reloadEndsAt, f.clock + 5000 + 1.5, 1e-6)
		f.wait(0.5)
		expect.equal(select(2, f.fire()), "Reloading")
		f.wait(1.01)
		expect.deepEqual(f.sync().slots[1], { id = "ticket_puncher", mag = 8, reserve = 79 })
		expect.equal(f.sync().reloadEndsAt, 0)
	end)

	-- Jitter Fizz halves the reload.
	t.test("jitter fizz halves reload time", function()
		local f = fixture()
		f.perks.Perk_JitterFizz = true
		f.fire()
		f.core:HandleReload(f.player, "ticket_puncher")
		f.wait(0.76)
		expect.equal(f.sync().slots[1].mag, 8)
	end)

	-- Pointless reloads are refused.
	t.test("reload needs space, reserve and the right weapon", function()
		local f = fixture()
		expect.equal(select(2, f.core:HandleReload(f.player, "ticket_puncher")), "MagFull")
		f.fire()
		expect.equal(select(2, f.core:HandleReload(f.player, "coaster_ar")), "NotActiveWeapon")
		expect.equal(select(2, f.core:HandleReload(f.player, {})), "NotActiveWeapon")
		f.core:HandleReload(f.player, "ticket_puncher")
		expect.equal(select(2, f.core:HandleReload(f.player, "ticket_puncher")), "AlreadyReloading")
	end)

	-- Switching away cancels the reload: the old timer must not refill anything later.
	t.test("switching cancels a reload", function()
		local f = fixture()
		f.core:Give(f.player, "coaster_ar")
		f.wait(1)
		f.fire("coaster_ar")
		f.core:HandleReload(f.player, "coaster_ar")
		expect.truthy((f.core:HandleSwitch(f.player, 1)))
		f.wait(5)
		expect.equal(f.slot(2).mag, 29)
	end)

	-- Bad slot values are refused.
	t.test("switch validates the slot", function()
		local f = fixture()
		for _, bad in { 0, 3, 1.5, "1", {} } do
			expect.equal(select(2, f.core:HandleSwitch(f.player, bad)), "BadSlot")
		end
		expect.equal(select(2, f.core:HandleSwitch(f.player, 2)), "EmptySlot")
		expect.equal(select(2, f.core:HandleSwitch(f.player, nil)), "BadSlot")
	end)

	-- Swapping weapons does not skip a slow weapon's cooldown.
	t.test("switching cannot skip the cooldown", function()
		local f = fixture()
		f.core:Give(f.player, "high_striker")
		f.wait(1)
		expect.truthy((f.fire("high_striker")))
		f.core:HandleSwitch(f.player, 1)
		f.wait(0.05)
		expect.equal(select(2, f.fire("ticket_puncher")), "TooFast")
		f.wait(0.5)
		expect.truthy((f.fire("ticket_puncher")))
	end)

	-- Melee hits only a live zombie in reach, once per cooldown.
	t.test("melee damages a zombie in reach", function()
		local f = fixture()
		expect.truthy((f.core:HandleMelee(f.player, f.zombie)))
		expect.equal(f.damage[1].amount, 120)
		expect.equal(f.damage[1].info.weaponId, "melee")
		expect.equal(f.damage[1].info.melee, true)
		expect.equal(select(2, f.core:HandleMelee(f.player, f.zombie)), "TooFast")
		f.wait(0.8)
		f.HumanoidRootPart.Position = Vector3.new(0, 0, -20)
		expect.equal(select(2, f.core:HandleMelee(f.player, f.zombie)), "TooFar")
		f.wait(0.8)
		expect.equal(select(2, f.core:HandleMelee(f.player, "zombie")), "BadTarget")
		f.wait(0.8)
		local other = Instance.new("Model")
		expect.equal(select(2, f.core:HandleMelee(f.player, other)), "NotAZombie")
		expect.equal(#f.damage, 1)
	end)

	-- A swing at a zombie behind something solid does nothing, and works once the way is clear.
	t.test("melee is stopped by the world", function()
		local f = fixture()
		f.swingClear = false
		expect.equal(select(2, f.core:HandleMelee(f.player, f.zombie)), "Blocked")
		expect.equal(#f.damage, 0)
		expect.equal(#f.confirms, 0)
		expect.equal(f.swing.root, Vector3.zero)
		expect.equal(f.swing.target, f.zombie)
		f.wait(0.8)
		f.swingClear = true
		expect.truthy((f.core:HandleMelee(f.player, f.zombie)))
		expect.equal(#f.damage, 1)
	end)

	-- Give fills the empty slot, then replaces the active one; duplicates and unknown ids fail.
	t.test("give weapon follows the slot rules", function()
		local f = fixture()
		expect.truthy((f.core:Give(f.player, "coaster_ar")))
		expect.deepEqual(f.core:GetLoadout(f.player), { slots = { "ticket_puncher", "coaster_ar" }, active = 2 })
		expect.equal(select(2, f.core:Give(f.player, "coaster_ar")), "AlreadyOwned")
		expect.equal(select(2, f.core:Give(f.player, "no_such_gun")), "UnknownWeapon")
		f.core:HandleSwitch(f.player, 1)
		expect.truthy((f.core:Give(f.player, "calliope_lmg")))
		expect.deepEqual(f.core:GetLoadout(f.player), { slots = { "calliope_lmg", "coaster_ar" }, active = 1 })
		expect.equal(f.core:Has(f.player, "ticket_puncher"), false)
	end)

	-- Refill reports false when there was nothing to refill.
	t.test("refill reports whether it did anything", function()
		local f = fixture()
		expect.equal(f.core:Refill(f.player, "ticket_puncher"), false)
		f.fire()
		expect.equal(f.core:Refill(f.player, "coaster_ar"), false)
		expect.equal(f.core:Refill(f.player), true)
		expect.equal(f.slot(1).mag, 8)
	end)

	-- Reset returns to the starter weapon with full ammo.
	t.test("reset restores the starter loadout", function()
		local f = fixture()
		f.core:Give(f.player, "coaster_ar")
		f.core:Reset(f.player)
		expect.deepEqual(f.core:GetLoadout(f.player), { slots = { "ticket_puncher", "" }, active = 1 })
	end)

	-- Real spread at full hip cone never trips the server's direction check.
	t.test("legitimate shotgun spread always passes", function()
		local f = fixture()
		f.core:Give(f.player, "ringmaster_12")
		local rng = Random.new(7)
		local def = WeaponConfig.Weapons.ringmaster_12
		local spread = WeaponMath.currentSpread(def, 0, true)
		for _ = 1, 40 do
			f.core:Refill(f.player)
			f.wait(1)
			local shots = {}
			for index = 1, 8 do
				shots[index] = { dir = WeaponMath.spreadDirection(FORWARD, spread, rng:NextNumber(), rng:NextNumber()) }
			end
			expect.truthy((f.core:HandleFire(f.player, { weaponId = def.Id, origin = Vector3.zero, shots = shots })))
		end
	end)
end
