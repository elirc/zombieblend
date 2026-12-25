--!nonstrict
-- Doors, wall weapons, perks, power, barricades and the Lucky Dip against private fixtures.
return function(t)
	local expect = t.expect
	local Kit = require(script.Parent.FixtureKit)("kit")
	local HERE = CFrame.new(0, 0, 0)
	local NEAR = Vector3.new(0, 3, 4)

	local function setup(points: number?)
		local sb = Kit.sandbox()
		sb.state:SetAttribute("PowerOn", false)
		local ann = sb:player("Ann")
		sb:beside(ann, NEAR)
		ann:SetAttribute("Points", points or 500)
		return sb, ann
	end

	local function expectPrompt(prompt, action, object)
		expect.equal(prompt.KeyboardKeyCode, Enum.KeyCode.F)
		expect.equal(prompt.GamepadKeyCode, Enum.KeyCode.ButtonX)
		expect.equal(prompt.RequiresLineOfSight, false)
		expect.equal(prompt.MaxActivationDistance, 9)
		expect.equal(prompt.Exclusivity, Enum.ProximityPromptExclusivity.OnePerButton)
		expect.equal(prompt.Style, Enum.ProximityPromptStyle.Default)
		expect.equal(prompt.ActionText, action)
		expect.equal(prompt.ObjectText, object)
		expect.equal(prompt.Parent.Name, "PromptPart")
	end

	t.test("every fixture gets a prompt with the contract settings", function()
		local sb = setup()
		expectPrompt(sb.Doors.bind(Kit.door(HERE)).prompt, "Open Wheel Yard Gate", "750 points")
		expectPrompt(sb.WallBuys.bind(Kit.wallBuy(HERE, "midway_carbine")).prompt, "Buy Midway Carbine", "600 points")
		expectPrompt(sb.Perks.bind(Kit.perkMachine(HERE, "JitterFizz")).prompt, "Buy Jitter Fizz", "3000 points")
		expectPrompt(sb.LuckyDip.bind(Kit.luckyDip(HERE)).prompt, "Try the Lucky Dip", "950 points")
		expectPrompt(sb.Power.bind(Kit.powerSwitch(HERE)).prompt, "Turn on the power", "Free")
		local repair = sb.Barricades.bind(Kit.barricade(HERE)).prompt
		expectPrompt(repair, "Repair", "Barricade")
		expect.near(repair.HoldDuration, 0.9, 1e-4)
	end)

	t.test("binding the same fixture twice does not duplicate its prompt", function()
		local sb = setup()
		local door = Kit.door(HERE)
		sb.Doors.bind(door)
		sb.Doors.bind(door)
		expect.equal(#door.PromptPart:GetChildren(), 1)
	end)

	-- Server re-checks ---------------------------------------------------------------------------

	t.test("downed or distant players cannot buy", function()
		local sb, ann = setup(5000)
		local entry = sb.Doors.bind(Kit.door(HERE))
		sb:beside(ann, Vector3.new(0, 3, 14)) -- 14 studs: outside 9 + 4
		sb.Doors.onTriggered(entry, ann)
		expect.equal(entry.fixture:GetAttribute("Open"), false)
		sb:beside(ann, NEAR)
		sb:round(1)
		sb:hit(ann, 100)
		sb.Doors.onTriggered(entry, ann)
		expect.equal(entry.fixture:GetAttribute("Open"), false)
		expect.equal(sb:lastDenied(ann), "NotAlive")
		expect.equal(ann:GetAttribute("Points"), 5000)
	end)

	-- Doors --------------------------------------------------------------------------------------

	t.test("a door is bought once, opens, and closes on a new game", function()
		local sb, ann = setup(2000)
		local bob = sb:player("Bob")
		sb:beside(bob, NEAR)
		bob:SetAttribute("Points", 2000)
		local door = Kit.door(HERE)
		local entry = sb.Doors.bind(door)
		sb.Doors.onTriggered(entry, ann)
		sb.Doors.onTriggered(entry, ann)
		sb.Doors.onTriggered(entry, bob)
		expect.equal(ann:GetAttribute("Points"), 1250)
		expect.equal(bob:GetAttribute("Points"), 2000)
		expect.equal(door:GetAttribute("Open"), true)
		expect.equal(sb.state:GetAttribute("Zone_WheelYard"), true)
		expect.equal(entry.prompt.Enabled, false)
		for _, part in door.Blocker:GetChildren() do
			expect.equal(part.Transparency, 1)
			expect.equal(part.CanCollide, false)
			expect.equal(part.CanQuery, false)
		end
		expect.equal(sb:count("DoorOpened"), 1)
		expect.equal(sb:count("Purchased", ann), 1)
		sb.Doors.reset()
		expect.equal(door:GetAttribute("Open"), false)
		expect.equal(sb.state:GetAttribute("Zone_WheelYard"), false)
		expect.equal(entry.prompt.Enabled, true)
		expect.equal(door.Blocker.Gate.Transparency, 0)
		expect.equal(door.Blocker.Gate.CanCollide, true)
		expect.equal(door.Blocker.Window.Transparency, 0.5) -- originals, not just "visible"
		expect.equal(door.Blocker.Window.CanCollide, false)
	end)

	t.test("a door is not opened by someone who cannot pay", function()
		local sb, ann = setup(749)
		local entry = sb.Doors.bind(Kit.door(HERE))
		sb.Doors.onTriggered(entry, ann)
		expect.equal(entry.fixture:GetAttribute("Open"), false)
		expect.equal(ann:GetAttribute("Points"), 749)
		expect.equal(sb:lastDenied(ann), "NotEnoughPoints")
	end)

	-- Wall weapons ---------------------------------------------------------------------------------

	t.test("first the weapon at full price, then ammo at half", function()
		local sb, ann = setup(1000)
		local entry = sb.WallBuys.bind(Kit.wallBuy(HERE, "midway_carbine"))
		sb.WallBuys.onTriggered(entry, ann)
		expect.equal(ann:GetAttribute("Points"), 400)
		expect.equal(sb.service.HasWeapon(ann, "midway_carbine"), true)
		sb.WallBuys.onTriggered(entry, ann)
		expect.equal(ann:GetAttribute("Points"), 100)
		expect.equal(sb.service.refills, 1)
		sb.WallBuys.onTriggered(entry, ann)
		expect.equal(ann:GetAttribute("Points"), 100)
		expect.equal(sb:lastDenied(ann), "NotEnoughPoints")
	end)

	t.test("a hand-over that fails or errors costs nothing", function()
		for _, failure in { "failGive", "errorGive" } do
			local sb, ann = setup(1000)
			sb.service[failure] = true
			sb.WallBuys.onTriggered(sb.WallBuys.bind(Kit.wallBuy(HERE, "midway_carbine")), ann)
			expect.equal(ann:GetAttribute("Points"), 1000)
			expect.equal(sb:count("Purchased"), 0)
		end
	end)

	t.test("full ammo is refunded", function()
		local sb, ann = setup(1000)
		local entry = sb.WallBuys.bind(Kit.wallBuy(HERE, "midway_carbine"))
		sb.WallBuys.onTriggered(entry, ann)
		sb.service.ammoFull = true
		sb.WallBuys.onTriggered(entry, ann)
		expect.equal(ann:GetAttribute("Points"), 400)
	end)

	t.test("mashing the key during a slow hand-over charges once", function()
		local sb, ann = setup(5000)
		sb.service.yieldTime = 0.1
		local entry = sb.WallBuys.bind(Kit.wallBuy(HERE, "midway_carbine"))
		for _ = 1, 5 do
			task.spawn(sb.WallBuys.onTriggered, entry, ann)
		end
		expect.equal(ann:GetAttribute("Points"), 4400) -- not even for a moment
		task.wait(0.4)
		expect.equal(ann:GetAttribute("Points"), 4400)
		expect.equal(sb.service.gives, 1)
	end)

	t.test("a refund does not leak into the next game", function()
		local sb, ann = setup(5000)
		sb.service.yieldTime = 0.1
		sb.service.failGive = true
		local entry = sb.WallBuys.bind(Kit.wallBuy(HERE, "midway_carbine"))
		task.spawn(sb.WallBuys.onTriggered, entry, ann)
		sb:newGame()
		task.wait(0.3)
		expect.equal(ann:GetAttribute("Points"), 500)
	end)

	-- Perks and power -------------------------------------------------------------------------------

	t.test("powered perks need the switch, and nothing is bought twice", function()
		local sb, ann = setup(9000)
		local perk = sb.Perks.bind(Kit.perkMachine(HERE, "StrongmanTonic"))
		sb.Perks.onTriggered(perk, ann)
		expect.equal(sb:lastDenied(ann), "NoPower")
		local switch = Kit.powerSwitch(HERE)
		local power = sb.Power.bind(switch)
		local rest = switch.Visual.Lever.CFrame
		sb.Power.onTriggered(power, ann)
		sb.Power.onTriggered(power, ann)
		expect.equal(sb.state:GetAttribute("PowerOn"), true)
		expect.equal(sb:count("PowerOn"), 1)
		expect.truthy(switch.Visual.Lever.CFrame ~= rest)
		sb.Perks.onTriggered(perk, ann)
		sb.Perks.onTriggered(perk, ann)
		expect.equal(ann:GetAttribute("Points"), 6500)
		expect.equal(ann:GetAttribute("Perk_StrongmanTonic"), true)
		expect.equal(ann.Character.Humanoid.MaxHealth, 250)
		expect.equal(sb:lastDenied(ann), "AlreadyOwned")
		expect.equal(sb:count("PerkGained", ann), 1)
		sb.Power.reset()
		expect.equal(sb.state:GetAttribute("PowerOn"), false)
		expect.equal(power.prompt.Enabled, true)
		expect.equal(switch.Visual.Lever.CFrame, rest)
	end)

	t.test("Second Act: 500 solo, three times a game; 1500 with company", function()
		local sb, ann = setup(9000)
		local perk = sb.Perks.bind(Kit.perkMachine(HERE, "SecondAct"))
		expect.equal(perk.prompt.ObjectText, "500 points")
		for _ = 1, 4 do
			sb.Perks.onTriggered(perk, ann)
			ann:SetAttribute("Perk_SecondAct", false)
		end
		expect.equal(ann:GetAttribute("Points"), 7500)
		expect.equal(sb:lastDenied(ann), "Busy")
		sb:player("Bob")
		sb.Perks.refreshPrices()
		expect.equal(perk.prompt.ObjectText, "1500 points")
		sb.Perks.onTriggered(perk, ann)
		expect.equal(ann:GetAttribute("Points"), 6000)
		sb:newGame()
		expect.equal(sb.life:SoloSecondActBuys(ann), 0)
	end)

	-- Barricades ------------------------------------------------------------------------------------

	local function shownBoards(barricade)
		local shown = {}
		for index = 1, 6 do
			local board = barricade.Boards["Board" .. index]
			local visible = board.Transparency < 1
			expect.equal(board.CanCollide, visible)
			expect.equal(board.CanQuery, visible)
			shown[index] = visible
		end
		return shown
	end

	t.test("boards show exactly up to the count, whoever changed it", function()
		local sb = setup()
		local barricade = Kit.barricade(HERE)
		sb.Barricades.bind(barricade)
		for boards = 0, 6 do
			barricade:SetAttribute("Boards", boards)
			task.wait()
			for index, visible in shownBoards(barricade) do
				expect.equal(visible, index <= boards)
			end
			expect.equal(barricade.PromptPart.RepairPrompt.Enabled, boards < 6)
		end
	end)

	-- Builder 01's zombies only get in when the boards really stop colliding, and only stay out when
	-- repaired ones collide again. Same sweep as their walk check: a body-wide box through the opening.
	t.test("tearing opens the way at zero boards and repairing closes it again", function()
		local sb, ann = setup(500)
		sb:round(1)
		local world = Instance.new("WorldModel") -- casts only work inside the DataModel; no tags, no Workspace
		world.Name = "BoardTestWorld"
		world.Parent = game:GetService("ServerStorage").MM_Economy
		local barricade = Kit.barricade(HERE)
		barricade.Parent = world
		local entry = sb.Barricades.bind(barricade)
		local params = RaycastParams.new()
		params.RespectCanCollide = true
		local function blocked(height: number): boolean
			local from = HERE * CFrame.new(0, height, 4)
			return world:Blockcast(from, Vector3.new(2, 0.4, 0.5), HERE.LookVector * 8, params) ~= nil
		end
		local function check(boards: number)
			task.wait()
			expect.equal(barricade:GetAttribute("Boards"), boards)
			for index, visible in shownBoards(barricade) do
				expect.equal(visible, index <= boards)
				expect.equal(blocked(index), index <= boards) -- the kit puts Board<i> at height i
			end
		end
		local ok, err = pcall(function()
			for _ = 1, 2 do
				check(6)
				for boards = 5, 0, -1 do
					barricade:SetAttribute("Boards", boards) -- a zombie tears one
					check(boards)
				end
				for boards = 1, 6 do
					sb.time += 1
					sb.Barricades.onTriggered(entry, ann)
					check(boards)
				end
			end
		end)
		world:Destroy()
		assert(ok, err)
	end)

	t.test("repairs add one board, pay up to 50 a round, and stop when full", function()
		local sb, ann = setup(500)
		sb:round(3)
		local barricade = Kit.barricade(HERE)
		local entry = sb.Barricades.bind(barricade)
		local function repairFromZero()
			barricade:SetAttribute("Boards", 0)
			task.wait()
			for _ = 1, 8 do
				sb.time += 1
				sb.Barricades.onTriggered(entry, ann)
				task.wait()
			end
			expect.equal(barricade:GetAttribute("Boards"), 6)
		end
		repairFromZero()
		expect.equal(ann:GetAttribute("Points"), 550)
		repairFromZero()
		expect.equal(ann:GetAttribute("Points"), 550)
		sb:round(4)
		repairFromZero()
		expect.equal(ann:GetAttribute("Points"), 600)
	end)

	-- One player at an empty barricade with the button down. hold(s) lets s seconds pass, frame by frame.
	local function repairSetup()
		local sb, ann = setup(500)
		sb:round(1)
		local barricade = Kit.barricade(HERE)
		local entry = sb.Barricades.bind(barricade)
		barricade:SetAttribute("Boards", 0)
		task.wait()
		local function hold(seconds: number)
			for _ = 1, math.floor(seconds * 60 + 0.5) do
				sb.time += 1 / 60
				sb.Barricades.step()
			end
			task.wait()
		end
		local function boards(): number
			return barricade:GetAttribute("Boards")
		end
		return sb, ann, entry, hold, boards
	end

	t.test("holding the button repairs one board per 0.9 s until the barricade is full", function()
		local sb, ann, entry, hold, boards = repairSetup()
		sb.Barricades.onTriggered(entry, ann) -- the prompt's own 0.9 s hold is over
		expect.equal(boards(), 1)
		hold(0.8)
		expect.equal(boards(), 1)
		hold(0.2)
		expect.equal(boards(), 2)
		hold(1.7)
		expect.equal(boards(), 3)
		hold(10)
		expect.equal(boards(), 6)
		expect.equal(ann:GetAttribute("Points"), 550) -- 6 boards, capped at 50 a round
		entry.fixture:SetAttribute("Boards", 5)
		hold(5)
		expect.equal(boards(), 5) -- a full barricade ended the job; tearing one off needs a new press
	end)

	t.test("repairing stops on release", function()
		local sb, ann, entry, hold, boards = repairSetup()
		sb.Barricades.onTriggered(entry, ann)
		hold(1)
		sb.Barricades.onTriggerEnded(entry, ann)
		hold(5)
		expect.equal(boards(), 2)
		expect.equal(ann:GetAttribute("Points"), 520)
	end)

	t.test("releasing one barricade does not stop work on another", function()
		local sb, ann, entry, hold, boards = repairSetup()
		local other = sb.Barricades.bind(Kit.barricade(HERE))
		sb.Barricades.onTriggered(entry, ann)
		sb.Barricades.onTriggerEnded(other, ann)
		hold(1)
		expect.equal(boards(), 2)
	end)

	t.test("repairing stops for good when the player walks off, goes down or leaves", function()
		for _, stop in {
			function(sb, ann)
				sb:beside(ann, Vector3.new(0, 3, 14))
			end,
			function(sb, ann)
				sb:hit(ann, 100)
			end,
			function(sb, ann)
				sb:leave(ann)
			end,
		} do
			local sb, ann, entry, hold, boards = repairSetup()
			sb.Barricades.onTriggered(entry, ann)
			stop(sb, ann)
			hold(2)
			expect.equal(boards(), 1)
			if ann.Character then
				ann:SetAttribute("LifeState", "Alive")
				sb:beside(ann, NEAR)
				hold(2)
				expect.equal(boards(), 1) -- coming back needs a new press
			end
		end
	end)

	t.test("a new game ends every repair", function()
		local sb, ann, entry, hold, boards = repairSetup()
		sb.Barricades.onTriggered(entry, ann)
		sb.Barricades.reset()
		entry.fixture:SetAttribute("Boards", 2)
		task.wait()
		hold(3)
		expect.equal(boards(), 2)
	end)

	t.test("the server's clock sets the pace, whatever the client sends", function()
		local sb, ann, entry, hold, boards = repairSetup()
		for _ = 1, 50 do
			sb.Barricades.onTriggered(entry, ann)
			sb.Barricades.onTriggerEnded(entry, ann)
		end
		expect.equal(boards(), 1)
		expect.equal(ann:GetAttribute("Points"), 510)
		sb.time += 0.8 -- an honest hold that arrives a little early still counts
		sb.Barricades.onTriggered(entry, ann)
		expect.equal(boards(), 2)
		sb.time += 30 -- a frozen server does not owe boards
		sb.Barricades.step()
		sb.Barricades.step()
		expect.equal(boards(), 3)
		hold(0.5)
		sb.Barricades.onTriggered(entry, ann) -- too early: no board now, but the hold still counts
		expect.equal(boards(), 3)
		hold(0.45)
		expect.equal(boards(), 4)
	end)

	t.test("two players repair side by side, each at their own pace and pay", function()
		local sb, ann, entry, hold, boards = repairSetup()
		local bob = sb:player("Bob") -- joins mid-round, so spectating
		sb.Barricades.onTriggered(entry, bob)
		expect.equal(boards(), 0)
		sb:phase("Intermission")
		sb:round(2)
		sb:beside(bob, NEAR)
		expect.equal(bob:GetAttribute("LifeState"), "Alive")
		sb.Barricades.onTriggered(entry, ann)
		sb.Barricades.onTriggered(entry, bob)
		hold(1)
		expect.equal(boards(), 4)
		expect.equal(ann:GetAttribute("Points"), 520)
		expect.equal(bob:GetAttribute("Points"), 520)
	end)

	t.test("a new game restores every board", function()
		local sb = setup()
		local barricade = Kit.barricade(HERE)
		sb.Barricades.bind(barricade)
		barricade:SetAttribute("Boards", 1)
		sb.Barricades.reset()
		expect.equal(barricade:GetAttribute("Boards"), 6)
		for _, visible in shownBoards(barricade) do
			expect.equal(visible, true)
		end
	end)

	-- Lucky Dip -------------------------------------------------------------------------------------

	local function dipSetup(points)
		local sb, ann = setup(points or 2000)
		sb.LuckyDip.Timing = { Spin = 0.2, Pickup = 0.5 }
		local bob = sb:player("Bob")
		sb:beside(bob, NEAR)
		bob:SetAttribute("Points", 2000)
		local crate = Kit.luckyDip(HERE)
		return sb, ann, bob, crate, sb.LuckyDip.bind(crate)
	end

	t.test("spin, result, take: charged once, one weapon, back to idle", function()
		local sb, ann, bob, crate, dip = dipSetup()
		local lid = crate.Visual.Lid.CFrame
		sb.LuckyDip.onTriggered(dip, ann)
		sb.LuckyDip.onTriggered(dip, ann)
		sb.LuckyDip.onTriggered(dip, bob)
		expect.equal(ann:GetAttribute("Points"), 1050)
		expect.equal(bob:GetAttribute("Points"), 2000)
		expect.equal(sb:lastDenied(bob), "Busy")
		expect.truthy(crate.Visual.Lid.CFrame.LookVector.Y > lid.LookVector.Y) -- front edge up
		expect.truthy(crate:FindFirstChild("LuckyDipPreview"))
		task.wait(0.6)
		expect.equal(dip.state, "Ready")
		expect.equal(sb:count("LuckyDipResult", ann), 1)
		expect.equal(crate.PromptPart.TakePrompt:GetAttribute("BuyerId"), ann.UserId)
		local won = dip.weaponId
		expect.equal(Kit.Weapons[won].InLuckyDip, true)
		sb.LuckyDip.onTake(dip, bob)
		expect.equal(sb.service.HasWeapon(bob, won), false)
		sb.LuckyDip.onTake(dip, ann)
		sb.LuckyDip.onTake(dip, ann)
		expect.equal(sb.service.gives, 1)
		expect.equal(sb.service.HasWeapon(ann, won), true)
		expect.equal(dip.state, "Idle")
		expect.equal(crate:FindFirstChild("LuckyDipPreview"), nil)
		expect.equal(crate.PromptPart:FindFirstChild("TakePrompt"), nil)
		expect.equal(dip.prompt.Enabled, true)
		expect.equal(crate.Visual.Lid.CFrame, lid)
	end)

	t.test("an unclaimed prize goes away", function()
		local sb, ann, _, _, dip = dipSetup()
		sb.LuckyDip.onTriggered(dip, ann)
		task.wait(1.4)
		expect.equal(dip.state, "Idle")
		expect.equal(sb.service.gives, 0)
		sb.LuckyDip.onTake(dip, ann)
		expect.equal(sb.service.gives, 0)
	end)

	t.test("a buyer who leaves mid-spin frees the crate", function()
		local sb, ann, bob, crate, dip = dipSetup()
		sb.LuckyDip.onTriggered(dip, ann)
		sb:leave(ann)
		task.wait(0.4)
		expect.equal(dip.state, "Idle")
		expect.equal(crate:FindFirstChild("LuckyDipPreview"), nil)
		sb.LuckyDip.onTriggered(dip, bob)
		expect.equal(bob:GetAttribute("Points"), 1050)
	end)

	t.test("a new game cancels the spin for good", function()
		local sb, ann, _, _, dip = dipSetup()
		sb.LuckyDip.onTriggered(dip, ann)
		sb.LuckyDip.reset()
		task.wait(0.8)
		expect.equal(dip.state, "Idle")
		expect.equal(sb:count("LuckyDipResult"), 0)
	end)

	t.test("a prize bought from the wall meanwhile becomes ammo", function()
		local sb, ann, _, _, dip = dipSetup()
		sb.LuckyDip.onTriggered(dip, ann)
		task.wait(0.6)
		sb.service.GiveWeapon(ann, dip.weaponId)
		sb.LuckyDip.onTake(dip, ann)
		expect.equal(sb.service.gives, 1)
		expect.equal(sb.service.refills, 1)
		expect.equal(dip.state, "Idle")
	end)

	t.test("a slow hand-over keeps the crate closed to others until it is done", function()
		local sb, ann, bob, _, dip = dipSetup()
		sb.LuckyDip.onTriggered(dip, ann)
		task.wait(0.4)
		expect.equal(dip.state, "Ready")
		sb.service.yieldTime = 0.8 -- longer than the pickup time that is left
		task.spawn(sb.LuckyDip.onTake, dip, ann)
		task.wait(0.6)
		sb.LuckyDip.onTriggered(dip, bob)
		expect.equal(bob:GetAttribute("Points"), 2000)
		task.wait(0.5)
		expect.equal(sb.service.gives, 1)
		expect.equal(dip.state, "Idle")
	end)

	t.test("too few points: no spin", function()
		local sb, ann, _, _, dip = dipSetup(949)
		sb.LuckyDip.onTriggered(dip, ann)
		expect.equal(ann:GetAttribute("Points"), 949)
		expect.equal(dip.state, "Idle")
		expect.equal(sb:lastDenied(ann), "NotEnoughPoints")
	end)
end
