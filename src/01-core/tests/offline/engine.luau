-- A small stand-in for the parts of the Roblox engine that ZombieAI uses, so its real source can run without Studio.
-- World: axis-aligned solid boxes. Movement: straight toward WalkToPoint, sliding along boxes, feet on the floor.
-- No physics, animation, streaming or real pathfinding (a path is a straight line, or none).
local V = {}
V.__index = function(v, k)
	if k == "Magnitude" then return math.sqrt(v.X * v.X + v.Y * v.Y + v.Z * v.Z) end
	if k == "Unit" then local m = v.Magnitude return V.new(v.X / m, v.Y / m, v.Z / m) end
	return rawget(V, k)
end
function V.new(x, y, z) return setmetatable({ X = x or 0, Y = y or 0, Z = z or 0 }, V) end
V.__add = function(a, b) return V.new(a.X + b.X, a.Y + b.Y, a.Z + b.Z) end
V.__sub = function(a, b) return V.new(a.X - b.X, a.Y - b.Y, a.Z - b.Z) end
V.__unm = function(a) return V.new(-a.X, -a.Y, -a.Z) end
V.__mul = function(a, b) if type(a) == "number" then a, b = b, a end if type(b) == "number" then return V.new(a.X * b, a.Y * b, a.Z * b) end return V.new(a.X * b.X, a.Y * b.Y, a.Z * b.Z) end
V.__div = function(a, b) return V.new(a.X / b, a.Y / b, a.Z / b) end
V.__eq = function(a, b) return a.X == b.X and a.Y == b.Y and a.Z == b.Z end
function V.Dot(a, b) return a.X * b.X + a.Y * b.Y + a.Z * b.Z end
function V.Cross(a, b) return V.new(a.Y * b.Z - a.Z * b.Y, a.Z * b.X - a.X * b.Z, a.X * b.Y - a.Y * b.X) end

local C = {}
C.__index = function(c, k) if k == "X" or k == "Y" or k == "Z" then return rawget(c, "Position")[k] end return rawget(C, k) end
local function cf(p, r, u, l) return setmetatable({ Position = p, RightVector = r, UpVector = u, LookVector = l }, C) end
function C.lookAlong(p, dir) local l = dir.Unit local r = l:Cross(V.new(0, 1, 0)).Unit return cf(p, r, r:Cross(l), l) end
function C.new(x, y, z) return cf(if type(x) == "table" then x else V.new(x, y, z), V.new(1, 0, 0), V.new(0, 1, 0), V.new(0, 0, -1)) end
function C.PointToWorldSpace(c, v) return c.Position + c.RightVector * v.X + c.UpVector * v.Y - c.LookVector * v.Z end
function C.PointToObjectSpace(c, p) local d = p - c.Position return V.new(d:Dot(c.RightVector), d:Dot(c.UpVector), -d:Dot(c.LookVector)) end
function C.ToObjectSpace(c, o)
	local function axis(v) return V.new(v:Dot(c.RightVector), v:Dot(c.UpVector), -v:Dot(c.LookVector)) end
	return cf(c:PointToObjectSpace(o.Position), axis(o.RightVector), axis(o.UpVector), axis(o.LookVector))
end

local Engine = { hooks = {}, V = V, C = C, now = 0, boxes = {}, live = {}, players = {}, counts = {}, warnings = {}, queue = {} }
local function count(name) Engine.counts[name] = (Engine.counts[name] or 0) + 1 end

-- Instances: plain tables with attributes and children.
local Inst = {}
function Inst.new(class, name) return setmetatable({ ClassName = class, Name = name, kids = {}, attrs = {} }, { __index = function(t, k) if k == "Position" and rawget(t, "CFrame") then return t.CFrame.Position end return Inst[k] or rawget(t, "kids")[k] end }) end
function Inst:GetAttribute(k) return self.attrs[k] end
function Inst:SetAttribute(k, v) self.attrs[k] = v count("SetAttribute") if self.onAttribute then self.onAttribute(k, v) end end
function Inst:FindFirstChild(k) return self.kids[k] end
function Inst:GetChildren() local list = {} for _, c in self.kids do table.insert(list, c) end return list end
function Inst:IsA(class) return self.ClassName == class or (class == "BasePart" and self.ClassName == "Part") end
function Inst:IsDescendantOf() return not self.gone end
function Inst:Add(child) self.kids[child.Name] = child return child end
Engine.Inst = Inst

-- Solid box by centre and size. enabled: optional function, for boards.
function Engine.box(name, centre, size, enabled)
	local b = { Name = name, lo = centre - size / 2, hi = centre + size / 2, enabled = enabled }
	table.insert(Engine.boxes, b)
	return b
end
local function sweep(from, dir, half)
	local best, hit = 1, nil
	for _, b in Engine.boxes do
		if not b.enabled or b.enabled() then
			local near, far = -math.huge, math.huge
			for _, axis in { "X", "Y", "Z" } do
				local lo, hi, o, d = b.lo[axis] - half[axis], b.hi[axis] + half[axis], from[axis], dir[axis]
				if math.abs(d) < 1e-9 then
					if o <= lo or o >= hi then near, far = 1, 0 break end
				else
					local t0, t1 = (lo - o) / d, (hi - o) / d
					near, far = math.max(near, math.min(t0, t1)), math.min(far, math.max(t0, t1))
				end
			end
			-- near < 0: already touching at the start, which the engine ignores
			if near < far and near >= 0 and near <= best then best, hit = near, b end
		end
	end
	return if hit then { Position = from + dir * best, Instance = hit } else nil
end
local workspaceMock = Inst.new("Workspace", "Workspace")
workspaceMock:Add(Inst.new("Folder", "MM_Zombies"))
function workspaceMock:Raycast(from, dir) count("Raycast") return sweep(from, dir, V.new()) end
function workspaceMock:Blockcast(box, size, dir)
	count("Blockcast") Engine.counts.BlockcastStuds = (Engine.counts.BlockcastStuds or 0) + dir.Magnitude
	local r, l = box.RightVector, box.LookVector
	return sweep(box.Position, dir, V.new(math.abs(r.X) * size.X / 2 + math.abs(l.X) * size.Z / 2, size.Y / 2, math.abs(r.Z) * size.X / 2 + math.abs(l.Z) * size.Z / 2))
end
Engine.workspace = workspaceMock

Engine.pathExists = true
Engine.pathSeconds = 0.15
local services = {
	Workspace = workspaceMock,
	Players = { GetPlayers = function() return Engine.players end, PlayerRemoving = { Connect = function() end } },
	PhysicsService = { IsCollisionGroupRegistered = function() return true end },
	CollectionService = { GetTagged = function() return {} end },
	PathfindingService = { CreatePath = function(_, parameters)
		local path = { Status = "NoPath" }
		function path:ComputeAsync(from, to)
			count("ComputeAsync")
			table.insert(Engine.queue, { thread = coroutine.running(), at = Engine.now + Engine.pathSeconds })
			coroutine.yield()
			path.Status = if Engine.pathExists then "Success" else "NoPath"
			path.points = { { Position = from, Action = "Walk" }, { Position = to, Action = "Walk" } }
		end
		function path:GetWaypoints() return path.points end
		return path
	end },
	ReplicatedStorage = { MM_Core = { ZombieConfig = "ZombieConfig" } },
	ServerScriptService = { MM_Core = { PlayerStates = "PlayerStates", ZombieService = "ZombieService", ZombieVisuals = "ZombieVisuals", HitTurns = "HitTurns", ZombieAI = "ZombieAI" } },
}
local fakes = {
	ZombieService = { _IsAlive = function(m) return m.alive end, _Discard = function(m) m.alive = false m.gone = true end },
	ZombieVisuals = {
		LoadTracks = function() return { motion = "" } end,
		PlayAttack = function() count("Swing") end,
		SetMotion = function(tracks, motion) if tracks.motion ~= motion then tracks.motion = motion count("MotionChange") end end,
	},
}
local function anyIndex(name) return setmetatable({}, { __index = function(_, k) return if name == "leaf" then k else anyIndex("leaf") end }) end

-- Fresh copies of the real modules, as in a new server.
function Engine.load(sources)
	local cache = {}
	local env
	local function req(name)
		if fakes[name] then return fakes[name] end
		if cache[name] == nil then
			local f = assert(loadstring(assert(sources[name], "no source for " .. tostring(name)), name))
			setfenv(f, env)
			cache[name] = f()
		end
		return cache[name]
	end
	env = setmetatable({
		require = req, game = { GetService = function(_, n) return assert(services[n], n) end },
		Vector3 = V, CFrame = C, Enum = anyIndex("Enum"), RaycastParams = { new = function() return {} end },
		os = { clock = function() return Engine.now end },
		task = { spawn = function(f, ...) local th = coroutine.create(f) local ok, e = coroutine.resume(th, ...) assert(ok, e) end, wait = function() coroutine.yield() end, delay = function() end },
		warn = function(m) table.insert(Engine.warnings, tostring(m)) end,
		hooks = Engine.hooks, -- functions a test hands to example code
	}, { __index = getfenv() })
	return req
end

function Engine.reset()
	Engine.now, Engine.boxes, Engine.live, Engine.players, Engine.counts, Engine.warnings, Engine.queue = 0, {}, {}, {}, {}, {}, {}
	Engine.pathExists = true
	Engine.box("Floor", V.new(0, -1, 0), V.new(1000, 2, 1000))
end

local function floorAt(p) local hit = sweep(V.new(p.X, p.Y, p.Z), V.new(0, -40, 0), V.new()) return if hit then hit.Position.Y else p.Y - 3.2 end

function Engine.addPlayer(name, position)
	local character, root, humanoid = Inst.new("Model", name), Inst.new("Part", "HumanoidRootPart"), Inst.new("Humanoid", "Humanoid")
	root.CFrame = C.new(position)
	character:Add(root) character:Add(humanoid)
	function character:FindFirstChildOfClass(class) return if class == "Humanoid" then humanoid else nil end
	humanoid.Health, humanoid.hits = 100, {}
	local player = Inst.new("Player", name)
	player.Character = character
	player.attrs.LifeState = "Alive"
	player.root, player.humanoid = root, humanoid
	function humanoid:TakeDamage(n)
		humanoid.Health -= n
		table.insert(humanoid.hits, Engine.now)
		if humanoid.Health <= 0 and not player.immortal then player.attrs.LifeState = "Downed" end
	end
	table.insert(Engine.players, player)
	return player
end
function Engine.movePlayer(player, position) player.root.CFrame = C.new(position) end

-- Barricade at a fence along X. LookVector points into the arena (toward -Z in its own frame).
function Engine.barricade(id, position, look, boards)
	local model, root = Inst.new("Model", "Barricade_" .. id), Inst.new("Part", "Root")
	root.CFrame = C.lookAlong(position, look)
	model:Add(root)
	for name, z in { Inside = -5, Outside = 4 } do local a = Inst.new("Attachment", name) a.WorldPosition = root.CFrame:PointToWorldSpace(V.new(0, 0, z)) root:Add(a) end
	local folder = model:Add(Inst.new("Folder", "Boards"))
	for i = 1, 6 do local b = Inst.new("Part", "Board" .. i) b.Size = V.new(7.5, 1, 0.3) b.CFrame = C.lookAlong(root.CFrame:PointToWorldSpace(V.new(0, i, -0.745)), look) folder:Add(b) end
	model.attrs = { BarricadeId = id, Boards = boards or 0 }
	return model, root
end

function Engine.addZombie(AI, barricade, position, speed)
	local model, root, humanoid = Inst.new("Model", "Zombie"), Inst.new("Part", "HumanoidRootPart"), Inst.new("Humanoid", "Humanoid")
	root.CFrame = C.new(position)
	root.AssemblyLinearVelocity = V.new()
	function humanoid:MoveTo(p) count("MoveTo") humanoid.goal = p end
	model:Add(root) model:Add(humanoid)
	model.alive, model.root, model.humanoid = true, root, humanoid
	table.insert(Engine.live, model)
	AI.Add(model, humanoid, root, speed, barricade, position, Engine.now)
	return model
end

local BODY = 0.9
function Engine.moveZombies(dt)
	for _, z in Engine.live do
		if z.alive then
			local root, goal = z.root, z.humanoid.goal
			local from = root.Position
			local moved = V.new()
			if goal and z.attrs.State ~= "Spawning" then
				local d = V.new(goal.X - from.X, 0, goal.Z - from.Z)
				if d.Magnitude > 0.05 then
					local step = d.Unit * math.min(d.Magnitude, z.humanoid.WalkSpeed * dt)
					local at = from
					for _, part in { V.new(step.X, 0, 0), V.new(0, 0, step.Z) } do
						local blocked = part.Magnitude > 0 and sweep(at - V.new(0, 0.6, 0), part + part.Unit * 1e-3, V.new(BODY, 1.2, BODY))
						for _, p in Engine.players do
							local r = p.root.Position
							local after = at + part
							if (V.new(after.X - r.X, 0, after.Z - r.Z)).Magnitude < 1.5 and (V.new(after.X - r.X, 0, after.Z - r.Z)).Magnitude < (V.new(at.X - r.X, 0, at.Z - r.Z)).Magnitude then blocked = true end
						end
						if not blocked then at += part end
					end
					moved = at - from
					local face = if moved.Magnitude > 1e-4 then d.Unit else root.CFrame.LookVector
					root.CFrame = C.lookAlong(V.new(at.X, floorAt(at) + 3.2, at.Z), V.new(face.X, 0, face.Z))
				end
			end
			root.AssemblyLinearVelocity = moved / dt
		end
	end
end

-- One AI step after dt seconds of movement (in small slices), plus any path that has finished.
function Engine.tick(AI, dt)
	local left = dt
	while left > 1e-6 do
		local slice = math.min(left, 0.05)
		if Engine.onSlice then Engine.onSlice(slice) end
		Engine.now += slice
		left -= slice
		Engine.moveZombies(slice)
	end
	for i = #Engine.queue, 1, -1 do
		local q = Engine.queue[i]
		if q.at <= Engine.now then table.remove(Engine.queue, i) local ok, e = coroutine.resume(q.thread) assert(ok, e) end
	end
	AI.Step(Engine.now)
end
return Engine
