-- Edit-mode regression check for repairs while a zombie is in a barricade opening. Not a script in Studio:
-- load this file's text with loadstring in execute_luau (datamodel Edit) and call the function it returns.
-- It runs the current ZombieAI and ZombieService sources in a private WorldModel with copies of the 8 real
-- barricades and simplified movement (no physics), touches nothing else and deletes the world at the end.
-- mirrored: put the boards on the opposite face of the fence, so that neither layout is assumed.
return function(mirrored: boolean?)
	local core, sss, sst = game.ReplicatedStorage.MM_Core, game.ServerScriptService.MM_Core, game.ServerStorage.MM_Core
	local CS = game:GetService("CollectionService")
	local world = Instance.new("WorldModel")
	world.Name = "BreachCheckWorld"
	local live = Instance.new("Folder")
	live.Name = "MM_Zombies"
	live.Parent = world
	world.Parent = sst
	local state = Instance.new("Configuration")
	local now, players, discards, tags = 0, {}, 0, {}
	local proxies = {
		Workspace = world,
		ReplicatedStorage = { MM_Core = { State = state, RoundConfig = core.RoundConfig, ZombieConfig = core.ZombieConfig } },
		ServerStorage = { MM_Core = { Assets = sst.Assets, Signals = { ZombieHit = { Fire = function() end } } } },
		Players = { GetPlayers = function() return players end },
		CollectionService = { GetTagged = function() return {} end, AddTag = function(_, i) tags[i] = true end, RemoveTag = function(_, i) tags[i] = nil end },
	}
	local cache = {}
	local function load(m)
		if not cache[m] then
			local f = assert(loadstring(m.Source, m.Name))
			setfenv(f, setmetatable({ require = load, script = m, warn = function() end, task = { spawn = task.spawn, delay = function() end, wait = task.wait },
				game = { GetService = function(_, n) return proxies[n] or game:GetService(n) end } }, { __index = getfenv() }))
			cache[m] = f()
		end
		return cache[m]
	end
	local AI, ZS = load(sss.ZombieAI), load(sss.ZombieService)
	AI.SetRequeueHandler(function() discards += 1 end)

	-- Private copies: no tags, no player clip (a WorldModel ignores collision groups).
	local barricades = {}
	for _, real in CS:GetTagged("MM_Barricade") do
		if real:IsDescendantOf(workspace) then
			local copy = Instance.new("Model")
			copy.Name = real.Name
			for name, value in real:GetAttributes() do copy:SetAttribute(name, value) end
			real.Root:Clone().Parent = copy
			real.Boards:Clone().Parent = copy
			for _, d in copy:GetDescendants() do for _, tag in d:GetTags() do d:RemoveTag(tag) end end
			if mirrored then
				for _, board in copy.Boards:GetChildren() do
					local offset = copy.Root.CFrame:ToObjectSpace(board.CFrame)
					board.CFrame = copy.Root.CFrame * (offset.Rotation + offset.Position * Vector3.new(1, 1, -1))
				end
			end
			copy.Parent = world
			table.insert(barricades, copy)
		end
	end
	table.sort(barricades, function(a, b) return a.Name < b.Name end)

	local HALF = 0.5 -- half the depth of a zombie or player body
	-- Faces of the boards in the barricade's frame, measured from their corners and not through ZombieAI.
	local faces = {}
	for _, b in barricades do
		local outer, inner = -math.huge, math.huge
		for _, board in b.Boards:GetChildren() do
			for _, corner in { Vector3.new(1, 1, 1), Vector3.new(1, 1, -1), Vector3.new(1, -1, 1), Vector3.new(-1, 1, 1), Vector3.new(-1, -1, 1), Vector3.new(-1, 1, -1), Vector3.new(1, -1, -1), Vector3.new(-1, -1, -1) } do
				local z = b.Root.CFrame:PointToObjectSpace(board.CFrame * (corner * board.Size / 2)).Z
				outer, inner = math.max(outer, z), math.min(inner, z)
			end
		end
		faces[b] = { outer = outer, inner = inner, middle = (outer + inner) / 2 }
	end
	local function offset(b, z) -- NaN once the zombie has been discarded, which fails every comparison
		local root = z:FindFirstChild("HumanoidRootPart")
		return if root then b.Root.CFrame:PointToObjectSpace(root.Position) else Vector3.one * (0 / 0)
	end
	local function depth(b, z) return offset(b, z).Z end
	local function place(b, z, d, x)
		local root = b.Root.CFrame
		z.HumanoidRootPart.CFrame = CFrame.lookAlong((root * CFrame.new(x or 0, 3.19, d)).Position, root.LookVector)
	end
	local function setBoards(b, n)
		b:SetAttribute("Boards", n)
		for i = 1, 6 do b.Boards["Board" .. i].CanCollide = i <= n end
	end
	local function spawnZombie(b)
		local z = sst.Assets.ZombieTemplate:Clone()
		z:SetAttribute("BarricadeId", b:GetAttribute("BarricadeId"))
		place(b, z, 4)
		ZS._Register(z, z.Humanoid, z.HumanoidRootPart, 100)
		z.Parent = live
		AI.Add(z, z.Humanoid, z.HumanoidRootPart, 7, b, (b.Root.CFrame * CFrame.new(0, 3.19, 14)).Position, now)
		return z
	end
	-- Moves a zombie like a body that cannot enter standing boards. If boards appear around it, contact is:
	-- "nearest" pushed out on the nearer side, "in"/"out" pushed that way, "jam" held fast.
	local function move(b, z, contact, dt)
		local root, goal = z.HumanoidRootPart, z.Humanoid.WalkToPoint
		local up = b:GetAttribute("Boards") > 0 and math.abs(b.Root.CFrame:PointToObjectSpace(root.Position).X) < 4
		local near, far = faces[b].outer + HALF, faces[b].inner - HALF -- where a body touches the boards
		local d = depth(b, z)
		if up and d < near - 1e-3 and d > far + 1e-3 then
			local push = if contact == "jam" then 0 elseif contact == "in" then -1 elseif contact == "out" then 1 elseif d > faces[b].middle then 1 else -1
			root.CFrame += b.Root.CFrame.LookVector * -push * 5 * dt
			return
		end
		local delta = Vector3.new(goal.X - root.Position.X, 0, goal.Z - root.Position.Z)
		if goal == Vector3.zero or delta.Magnitude < 0.1 or z:GetAttribute("State") == "Spawning" then return end -- zero: MoveTo never called
		local before = root.CFrame
		root.CFrame += delta.Unit * math.min(delta.Magnitude, z.Humanoid.WalkSpeed * dt)
		local after = depth(b, z)
		local crossing = up and ((d >= near - 1e-3 and after < near) or (d <= far + 1e-3 and after > far))
		for _, p in players do
			if (p.Character.HumanoidRootPart.Position - root.Position).Magnitude < 2 * HALF then crossing = true end
		end
		if crossing then root.CFrame = before end
	end
	local function tick(b, zombies, contact)
		now += 0.05
		for i = 1, 6 do b.Boards["Board" .. i].CanCollide = i <= b:GetAttribute("Boards") end
		AI.Step(now)
		for _, z in zombies do if z.Parent then move(b, z, contact, 0.05) end end
	end
	local function reset()
		ZS.KillAll()
		now += 0.05
		AI.Step(now)
		live:ClearAllChildren()
		table.clear(players)
		discards = 0
	end
	local function until_(limit, b, zombies, contact, done)
		local start = now
		while now - start < limit do
			tick(b, zombies, contact)
			if done() then return now - start end
		end
		return nil
	end

	local results, failures = { run = 0, failed = 0, slowest = 0 }, {}
	local function record(name, ok, detail)
		results.run += 1
		if not ok then
			results.failed += 1
			table.insert(failures, name .. ": " .. detail)
		end
	end

	-- 1. Repair to 3 boards with the zombie this far outside (+) or inside (-) the middle of the boards, touching them
	-- at +-0.675. It must end up inside without being re-queued.
	local DEPTHS = { 3, 2, 1.2, 0.85, 0.675, 0.6, 0.3, 0.05, -0.05, -0.3, -0.6, -0.675, -0.75, -0.85, -1.2, -1.8 }
	for index, b in barricades do
		for _, contact in { "nearest", "jam", "out", "in" } do
			for _, slotsTaken in { false, true } do
				if index <= 2 or not slotsTaken then
					for _, d in DEPTHS do
						local zombies, ready = {}, true
						if slotsTaken then
							setBoards(b, 6)
							for i = 1, 2 do zombies[i] = spawnZombie(b) end
							ready = nil ~= until_(3, b, zombies, contact, function() return zombies[1]:GetAttribute("State") == "Breaching" and zombies[2]:GetAttribute("State") == "Breaching" end)
						end
						setBoards(b, 0)
						local z = spawnZombie(b)
						table.insert(zombies, z)
						ready = until_(3, b, { z }, contact, function() return z:GetAttribute("State") == "Breaching" end) ~= nil and ready
						for i = 1, #zombies - 1 do place(b, zombies[i], 3, i * 3 - 4.5) end
						place(b, z, faces[b].middle + d)
						setBoards(b, 3)
						local took = until_(20, b, zombies, contact, function() return discards > 0 or z:GetAttribute("State") == "Chasing" end)
						local inside = z.Parent ~= nil and depth(b, z) < -3
						record(string.format("%s offset %.3f %s%s", b.Name, d, contact, if slotsTaken then " slots taken" else ""), ready and took ~= nil and discards == 0 and inside,
							string.format("ready %s, discards %d, state %s, boards %d", tostring(ready), discards, tostring(z:GetAttribute("State")), b:GetAttribute("Boards")))
						if took then results.slowest = math.max(results.slowest, took) end
						reset()
					end
				end
			end
		end
		task.wait()
	end
	local repairs = results.run

	local function addPlayer(b, d)
		local character = sst.Assets.ZombieTemplate:Clone()
		place(b, character, d)
		character.Humanoid.MaxHealth = 1000
		character.Humanoid.Health = 1000
		character.Parent = live
		table.insert(players, { Character = character, GetAttribute = function() return "Alive" end })
		return character
	end
	local function hurt(character, below) return function() return discards > 0 or character.Humanoid.Health < below end end
	local function describe(b, z) return string.format("discards %d, state %s, depth %.2f, boards %d", discards, tostring(z:GetAttribute("State")), depth(b, z), b:GetAttribute("Boards")) end

	-- 2. A player stands in the opening, gets hit, then repairs. The zombie must tear the boards and hit again.
	for _, b in barricades do
		for _, playerDepth in { -1.05, -1.6, -2.5, -4 } do
			setBoards(b, 0)
			local character = addPlayer(b, playerDepth)
			local z = spawnZombie(b)
			local first = until_(8, b, { z }, "nearest", hurt(character, 1000))
			setBoards(b, 3)
			local again = until_(20, b, { z }, "nearest", hurt(character, character.Humanoid.Health))
			record(string.format("%s player at %.2f", b.Name, playerDepth), first ~= nil and again ~= nil and discards == 0, string.format("first %s, second %s, ", tostring(first), tostring(again)) .. describe(b, z))
			reset()
		end
		-- 3. The same player steps away after the first hit, with and without repairing. The zombie must still get in.
		for _, repaired in { 0, 3 } do
			setBoards(b, 0)
			local character = addPlayer(b, -1.05)
			local z = spawnZombie(b)
			local first = until_(8, b, { z }, "nearest", hurt(character, 1000))
			local inOpening = math.abs(depth(b, z)) < 1.6
			place(b, character, -20)
			setBoards(b, repaired)
			local health = character.Humanoid.Health
			local again = until_(20, b, { z }, "nearest", hurt(character, health))
			record(string.format("%s player leaves, boards %d", b.Name, repaired), first ~= nil and inOpening and again ~= nil and discards == 0, string.format("first %s, in opening %s, second %s, ", tostring(first), tostring(inOpening), tostring(again)) .. describe(b, z))
			reset()
		end
		-- 4. A zombie led along the inside of the fence is not sent back to the opening by a repair there.
		do
			setBoards(b, 0)
			local character = addPlayer(b, -1.6)
			local z = spawnZombie(b)
			local first = until_(8, b, { z }, "nearest", hurt(character, 1000))
			local wentBack = false
			for step = 1, 200 do
				place(b, character, -1.6, step * 0.2)
				if step == 80 then setBoards(b, 6) end
				tick(b, { z }, "nearest")
				if step > 80 and z:GetAttribute("State") == "Breaching" then wentBack = true end
			end
			local x = offset(b, z).X
			record(b.Name .. " led along the fence", first ~= nil and not wentBack and x > 20 and discards == 0, string.format("first %s, went back %s, x %.1f, ", tostring(first), tostring(wentBack), x) .. describe(b, z))
			reset()
		end
		-- 5. Repaired this many steps after the last board fell.
		for _, steps in { 0, 1, 5, 10, 20 } do
			setBoards(b, 1)
			local z = spawnZombie(b)
			local torn = until_(5, b, { z }, "nearest", function() return b:GetAttribute("Boards") == 0 end)
			for _ = 1, steps do tick(b, { z }, "nearest") end
			setBoards(b, 1)
			local took = until_(12, b, { z }, "nearest", function() return discards > 0 or z:GetAttribute("State") == "Chasing" end)
			record(string.format("%s repaired %d steps after the last board", b.Name, steps), torn ~= nil and took ~= nil and discards == 0 and depth(b, z) < -3, string.format("torn %s, ", tostring(torn)) .. describe(b, z))
			reset()
		end
		-- 6. One board a second is added for 15 s: held off, never stuck, and it gets in once the repairs stop.
		do
			setBoards(b, 1)
			local z = spawnZombie(b)
			for _ = 1, 15 do
				for _ = 1, 20 do tick(b, { z }, "nearest") end
				setBoards(b, math.min(6, b:GetAttribute("Boards") + 1))
			end
			local held = z:GetAttribute("State") == "Breaching" and depth(b, z) > faces[b].middle
			local took = until_(15, b, { z }, "nearest", function() return discards > 0 or z:GetAttribute("State") == "Chasing" end)
			record(b.Name .. " repaired every second", held and took ~= nil and discards == 0 and depth(b, z) < -3, string.format("held %s, ", tostring(held)) .. describe(b, z))
			reset()
		end
		task.wait()
	end

	world:Destroy()
	state:Destroy()
	return string.format("boards at z %.2f to %.2f: %d repair-depth cases + %d other cases, %d failed, slowest repair case %.1f s\n%s%s", faces[barricades[1]].inner, faces[barricades[1]].outer, repairs, results.run - repairs, results.failed, results.slowest,
		table.concat(failures, "\n", 1, math.min(#failures, 14)), if #failures > 14 then "\n..." else "")
end
