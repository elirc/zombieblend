-- Tests for the client while the player is down. Runs the real Combat and Movement on a clone, with
-- spies in place of input, effects, viewmodel, HUD events and remotes. Waits about 2 s in total.
return function(t)
	local source = game:GetService("StarterPlayer").StarterPlayerScripts.MM_WeaponsClient
	local expect = t.expect
	local BUTTONS = { "Fire", "Aim", "Reload", "SwitchWeapon", "Melee", "Sprint" }

	local function fixture()
		local client = source:Clone()
		local Combat = require(client.Combat)
		local Input = require(client.Input)
		local f = { counts = {}, handlers = {}, held = {}, life = "Alive", visible = false }

		local function spy(name)
			return function()
				f.counts[name] = (f.counts[name] or 0) + 1
			end
		end
		for moduleName, names in {
			Effects = { "Start", "Update", "Tracer", "Muzzle", "Impact", "Flesh" },
			Viewmodel = { "SetWeapon", "MuzzlePosition", "Kick", "Melee" },
			HudState = { "Update" },
		} do
			local module = require(client[moduleName])
			for _, name in names do
				module[name] = if name == "Start" or name == "Update" then function() end else spy(name)
			end
		end
		require(client.Viewmodel).Update = function(_, _, frame)
			f.visible = frame.visible
		end
		require(client.HudState).Fire = function(name)
			spy("event " .. name)()
		end
		Input.OnPressed = function(name, handler)
			f.handlers[name] = handler
		end
		Input.IsDown = function(name)
			return f.held[name] == true
		end

		local remotes = {}
		for _, name in { "Fire", "Reload", "Switch", "Melee" } do
			remotes[name] = { FireServer = spy("remote " .. name) }
		end
		for _, name in { "Sync", "ShotFx", "HitConfirm" } do
			remotes[name] = { OnClientEvent = { Connect = function(_, callback) f[name] = callback end } }
		end

		local character = Instance.new("Model")
		f.humanoid = Instance.new("Humanoid")
		f.humanoid.Parent = character
		f.humanoid.HipHeight = 0.6 -- as if other scripts had set these
		f.humanoid.CameraOffset = Vector3.new(0, -2, 0)
		local rootPart = Instance.new("Part")
		rootPart.Name = "HumanoidRootPart"
		rootPart.Parent = character
		local player = {
			Character = character,
			GetAttribute = function(_, name)
				return if name == "LifeState" then f.life else nil
			end,
		}
		f.camera = Instance.new("Camera")
		f.camera.CameraType = Enum.CameraType.Custom
		f.camera.CFrame = CFrame.new(0, 9000, 0)

		Combat.Start(player :: any, remotes)
		f.Sync({
			slots = { { id = "ticket_puncher", mag = 5, reserve = 80 }, { id = "coaster_ar", mag = 30, reserve = 210 } },
			active = 1, reloadEndsAt = 0, acked = 0,
		})
		function f.step()
			Combat.Step(f.camera, 1 / 60)
		end
		function f.press(name)
			f.handlers[name]()
		end
		function f.total()
			local sum = 0
			for _, count in f.counts do
				sum += count
			end
			return sum
		end
		f.step()
		task.wait(0.35) -- the weapon is drawn
		table.clear(f.counts)
		return f
	end

	-- The control case: without it the downed test could pass because nothing works at all.
	t.test("every button works while alive", function()
		local f = fixture()
		f.press("Fire")
		f.step()
		expect.equal(f.counts["remote Fire"], 1)
		expect.equal(f.counts.Tracer, 1)
		expect.equal(f.counts.Muzzle, 1)
		expect.equal(f.counts["event Fire"], 1)
		expect.equal(f.humanoid.WalkSpeed, 14)
		expect.equal(f.visible, true)
		f.press("Melee")
		expect.equal(f.counts["remote Melee"], 1)
		expect.equal(f.counts["event Melee"], 1)
		f.press("Reload")
		expect.equal(f.counts["remote Reload"], 1)
		f.press("SwitchWeapon")
		expect.equal(f.counts["remote Switch"], 1)
	end)

	for _, life in { "Downed", "SelfReviving" } do
		-- Holding and pressing everything while down sends nothing, shows nothing and moves nothing.
		t.test("nothing works while " .. life, function()
			local f = fixture()
			f.life = life
			f.step() -- hides the weapon
			table.clear(f.counts)
			local view = f.camera.CFrame
			for _, name in BUTTONS do
				f.held[name] = true
			end
			for _ = 1, 5 do
				for _, name in { "Fire", "Reload", "SwitchWeapon", "Melee" } do
					f.press(name)
				end
				f.step()
			end
			expect.equal(f.total(), 0)
			expect.equal(f.visible, false)
			expect.equal(f.humanoid.WalkSpeed, 0)
			expect.equal(f.humanoid.JumpHeight, 0)
			expect.equal(f.humanoid:GetStateEnabled(Enum.HumanoidStateType.Jumping), false)
			-- Body height and camera stay as their owner left them.
			expect.near(f.humanoid.HipHeight, 0.6, 1e-3)
			expect.equal(f.humanoid.CameraOffset, Vector3.new(0, -2, 0))
			expect.equal(f.camera.CFrame, view)
		end)
	end

	-- Getting up restores speed and jump at once, and a click made while down does not go off late.
	t.test("getting up restores control", function()
		local f = fixture()
		f.life = "Downed"
		f.step()
		f.press("Fire")
		f.step()
		f.life = "Alive"
		f.step()
		expect.equal(f.humanoid.WalkSpeed, 14)
		expect.near(f.humanoid.JumpHeight, 4.5, 1e-3)
		expect.equal(f.humanoid:GetStateEnabled(Enum.HumanoidStateType.Jumping), true)
		task.wait(0.35)
		table.clear(f.counts)
		f.step()
		expect.equal(f.counts["remote Fire"], nil)
		f.press("Fire")
		f.step()
		expect.equal(f.counts["remote Fire"], 1)
		expect.equal(f.visible, true)
	end)

	-- Sprinting stops when the player goes down with the key still held.
	t.test("sprint stops when going down", function()
		local client = source:Clone()
		local Movement = require(client.Movement)
		require(client.Input).IsDown = function()
			return true
		end
		local jumping = true
		local humanoid: any = {
			MoveDirection = Vector3.new(0, 0, -1), WalkSpeed = 14, JumpHeight = 4.5,
			GetStateEnabled = function() return jumping end,
			SetStateEnabled = function(_, _, on) jumping = on end,
		}
		local look = Vector3.new(0, 0, -1)
		expect.equal((Movement.Update(humanoid, true, false, false, look)), true)
		expect.equal(humanoid.WalkSpeed, 20)
		expect.equal((Movement.Update(humanoid, false, false, false, look)), false)
		expect.equal(humanoid.WalkSpeed, 0)
		expect.equal(humanoid.JumpHeight, 0)
		expect.equal(jumping, false)
	end)

	-- The raised-arm pose gives way to the downed pose and comes back.
	t.test("hold pose stops while down", function()
		local HoldPose = require(source:Clone().HoldPose)
		local track: any = { IsPlaying = false }
		function track:Play() self.IsPlaying = true end
		function track:Stop() self.IsPlaying = false end
		for _, case in { { "Alive", true }, { "Downed", false }, { "Alive", true }, { "SelfReviving", false } } do
			HoldPose.refresh(track, case[1])
			expect.equal(track.IsPlaying, case[2])
		end
	end)

	-- Melee picks the nearest zombie in front, within 6.5 studs, that nothing solid shields.
	t.test("melee target choice", function()
		local Combat = require(source:Clone().Combat)
		local function zombieAt(position)
			local model = Instance.new("Model")
			local part = Instance.new("Part")
			part.Name = "HumanoidRootPart"
			part.Position = position
			part.Parent = model
			model.PrimaryPart = part
			return model
		end
		local look = Vector3.new(0, -0.6, -0.8) -- looking down at an angle still counts as forwards
		local near, far = zombieAt(Vector3.new(0, 0, -4)), zombieAt(Vector3.new(1, 0, -6))
		local behind, distant = zombieAt(Vector3.new(0, 0, 2)), zombieAt(Vector3.new(0, 0, -7))
		local function open()
			return true
		end
		expect.equal(Combat.pickMeleeTarget(Vector3.zero, look, { far, near, behind, distant }, open), near)
		expect.equal(Combat.pickMeleeTarget(Vector3.zero, look, { behind, distant }, open), nil)
		expect.equal(Combat.pickMeleeTarget(Vector3.zero, look, {}, open), nil)
		-- With the nearest one behind a wall, the swing goes to the one that can be reached.
		for _, order in { { far, near }, { near, far } } do
			expect.equal(Combat.pickMeleeTarget(Vector3.zero, look, order, function(zombie)
				return zombie ~= near
			end), far)
		end
	end)
end
