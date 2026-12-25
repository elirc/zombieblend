-- 07_dressing: signs, posters, ticket booth, wagons, crates, tarps, generator shed, ground fog
local B = require(game.ServerStorage.MM_Parked.MM_BuildLib:Clone())
local V, C, RGB = Vector3.new, CFrame.new, Color3.fromRGB
local M, F = Enum.Material, Enum.NormalId
local map, D = B.map, B.map.Dressing
D:ClearAllChildren()
local rng = Random.new(1911)
local INK, PAPER, BLOOD = RGB(38, 30, 26), RGB(188, 172, 138), RGB(150, 34, 28)
local function rot(x, y, z) return CFrame.Angles(math.rad(x or 0), math.rad(y or 0), math.rad(z or 0)) end
local function model(n) local m = Instance.new("Model") m.Name = n return m end

-- arch banner: covers the template greeting, reads from both sides
do
	local m = model("ArchBanner")
	local p = B.deco(m, "Banner", V(1.1, 7.6, 41.4), C(-450, 34.2, 67.8), RGB(150, 136, 104), M.Fabric)
	for _, f in { F.Right, F.Left } do B.label(p, f, "MIDNIGHT MIDWAY", { pps = 14, font = Enum.Font.Bangers, color = RGB(120, 24, 20), dist = 260, light = 0.6 }) end
	m.Parent = D
end
-- the spawn pad logo gets planked over
B.deco(D, "SpawnBoards", V(12.4, 0.12, 12.4), C(workspace.SpawnLocation.Position) * workspace.SpawnLocation.CFrame.Rotation * C(0, workspace.SpawnLocation.Size.Y / 2 + 0.05, 0), B.WOOD[2], M.WoodPlanks)

-- posters: x, y(above ground), z, look, w, h, text, tint
local posters = model("Posters")
for _, q in {
	{ -338.3, 5.6, 105.18, V(0, 0, -1), 4, 5.4, "MIDNIGHT MIDWAY\nONE NIGHT ONLY", PAPER, BLOOD },
	{ -367.7, 5.2, 105.18, V(0, 0, -1), 3.6, 4.8, "NO REFUNDS", PAPER, INK },
	{ -387.2, 5.8, 105.18, V(0, 0, -1), 4, 5.2, "THE STRONGMAN\nCANCELLED", RGB(150, 120, 92), INK },
	{ -426.4, 5.4, 105.18, V(0, 0, -1), 3.8, 5, "HAVE YOU SEEN\nTHE RINGMASTER?", PAPER, INK },
	{ -318.7, 5.3, 105.18, V(0, 0, -1), 3.6, 4.8, "LAST RIDE 11:59", RGB(140, 60, 50), PAPER },
	{ -445.55, 5.6, 56.9, V(1, 0, 0), 4, 5.2, "LUCKY DIP\nEVERY TICKET WINS", PAPER, BLOOD },
	{ -445.55, 5.4, 84.5, V(1, 0, 0), 3.8, 5, "ALL RIDES CLOSED", PAPER, INK },
	{ -397, 5.6, 106.82, V(0, 0, 1), 4, 5.2, "DO NOT FEED\nTHE PATRONS", PAPER, BLOOD },
	{ -367.7, 5.4, 106.82, V(0, 0, 1), 3.8, 5, "ALL RIDES CLOSED", RGB(150, 120, 92), INK },
	{ -328.5, 5.6, 106.82, V(0, 0, 1), 4, 5.2, "MIND THE GAP\nIN THE FENCE", PAPER, INK },
} do
	local x, y, z, look, w, h, text, tint, ink = q[1], q[2], q[3], q[4], q[5], q[6], q[7], q[8], q[9]
	local p = V(x, B.ground(x, z) + y, z)
	local s = B.deco(posters, "Poster", V(w, h, 0.08), CFrame.lookAt(p, p + look) * rot(0, 0, rng:NextNumber(-5, 5)), tint, M.Fabric, { CastShadow = false })
	B.label(s, F.Front, text, { pps = 36, color = ink, light = 0.85, dist = 90 })
end
posters.Parent = D

-- standing signs
local function sign(name, x, z, look, text, tint)
	local m = model(name)
	local gy = B.ground(x, z)
	local cf = CFrame.lookAt(V(x, gy, z), V(x, gy, z) + look) * rot(0, 0, rng:NextNumber(-3, 3))
	for _, s in { -1, 1 } do B.part(m, "Post", V(0.35, 5.4, 0.35), cf * C(s * 1.9, 1.6, 0.2), B.DARK, M.Wood) end
	local b = B.part(m, "Board", V(5, 1.9, 0.25), cf * C(0, 3.4, 0), tint or RGB(200, 76, 64), M.WoodPlanks)
	B.label(b, F.Front, text, { pps = 40, font = Enum.Font.Bangers, color = B.CREAM, light = 0.6 })
	m.Parent = D
end
sign("Sign_Carousel", -338.5, 114, V(0, 0, -1), "ALL RIDES CLOSED")
sign("Sign_Wheel", -392, 121, V(0.35, 0, -0.94), "WHEEL CLOSED - DO NOT RIDE", RGB(120, 150, 140))
sign("Sign_Stage", -335, 82, V(0.9, 0, 0.2), "TONIGHT'S SHOW IS CANCELLED")

-- slide foot boarded up
do
	local m = model("SlideClosed")
	for i, r in { 14, -11 } do B.deco(m, "Plank", V(7, 0.9, 0.3), C(-401.4, 11.2 + i * 0.2, 16.3 - i * 0.15) * rot(0, 0, r), B.WOOD[i], M.WoodPlanks) end
	m.Parent = D
end

-- ticket booth by the main gate
do
	local gy = B.ground(-426.5, 86)
	local cf = C(-426.5, gy, 86) * rot(0, 150, 0)
	local m = model("TicketBooth")
	B.part(m, "Base", V(6, 4.6, 5), cf * C(0, 1.3, 0), RGB(200, 76, 64), M.WoodPlanks)
	B.part(m, "Counter", V(6.6, 0.3, 1.4), cf * C(0, 3.7, -2.7), B.WOOD[3], M.WoodPlanks)
	for _, s in { -1, 1 } do for _, t in { -1, 1 } do B.part(m, "Post", V(0.4, 4.6, 0.4), cf * C(s * 2.75, 5.8, t * 2.25), RGB(255, 236, 200), M.WoodPlanks) end end
	B.part(m, "Back", V(5.4, 4.4, 0.25), cf * C(0, 5.8, 2.25), B.WOOD[4], M.WoodPlanks)
	B.part(m, "Roof", V(7.4, 0.4, 6.4), cf * C(0, 8.3, 0) * rot(5, 0, 2), RGB(205, 72, 62), M.WoodPlanks)
	local s = B.part(m, "Sign", V(5.6, 1.4, 0.25), cf * C(0, 7.4, -2.6), RGB(40, 44, 42), M.WoodPlanks)
	B.label(s, F.Front, "TICKETS - SOLD OUT", { pps = 40, font = Enum.Font.Bangers, color = RGB(232, 196, 110) })
	m.Parent = D
end

-- show wagons
local function wagon(x, z, yaw, tilt, text, tint)
	local gy = B.ground(x, z)
	local cf = C(x, gy, z) * rot(0, yaw, 0) * rot(0, 0, tilt)
	local m = model("Wagon")
	local body = B.part(m, "Body", V(9, 5, 4.6), cf * C(0, 4.4, 0), tint, M.WoodPlanks)
	B.part(m, "Roof", V(9.8, 0.5, 5.6), cf * C(0, 7.1, 0), B.WOOD[4], M.WoodPlanks)
	B.part(m, "Rail", V(9.2, 0.4, 4.9), cf * C(0, 2.2, 0), RGB(255, 236, 200), M.WoodPlanks)
	for _, s in { -1, 1 } do for _, t in { -1, 1 } do
		if not (tilt > 5 and s == 1 and t == 1) then
			B.part(m, "Wheel", V(0.5, 3.2, 3.2), cf * C(s * 3, 1.5, t * 2.6) * rot(0, 90, 0), B.DARK, M.Wood, { Shape = Enum.PartType.Cylinder })
		end
	end end
	B.label(body, F.Front, text, { pps = 30, font = Enum.Font.Bangers, color = RGB(236, 206, 132) })
	B.label(body, F.Back, text, { pps = 30, font = Enum.Font.Bangers, color = RGB(236, 206, 132) })
	m.Parent = D
end
wagon(-409, 101, 3, 7, "CURIOSITIES", RGB(110, 160, 150))
wagon(-435.6, 157.4, -46, 0, "FEED WAGON", RGB(205, 72, 62))
wagon(-440, 13.6, 0, 4, "THE HUMAN CANNONBALL", RGB(210, 170, 90))

-- generator shed behind the power switch
do
	local m = model("GeneratorShed")
	B.part(m, "Hut", V(4.6, 9.6, 6.6), C(-311.5, B.ground(-311.5, -57.5) + 3.3, -57.5), RGB(120, 118, 108), M.CorrodedMetal)
	B.part(m, "Roof", V(5.8, 0.4, 7.8), C(-311.7, B.ground(-311.5, -57.5) + 8.3, -57.5) * rot(0, 0, 6), RGB(90, 84, 78), M.CorrodedMetal)
	B.part(m, "Generator", V(3, 2.6, 3.4), C(-316.2, B.ground(-316, -52) + 1.1, -51.6) * rot(0, 12, 0), RGB(84, 100, 84), M.Metal)
	B.deco(m, "Pipe", V(0.4, 3.2, 0.4), C(-316.6, B.ground(-316, -52) + 3.4, -52.4), RGB(60, 58, 56), M.Metal)
	B.deco(m, "Cable", V(0.25, 0.25, 6), CFrame.lookAt(V(-315, B.ground(-315, -54) + 0.3, -55), V(-316, B.ground(-316, -52) + 0.6, -52)), RGB(24, 24, 24), M.SmoothPlastic)
	m.Parent = D
end
task.wait()

-- crates and tarps (kept off the approach lanes and fixture fronts)
local clutter = model("Clutter")
for _, k in {
	-- Sizes are deliberate: about 2 = zombies step over it; 3.9 = blocks their line of sight and their paths, yet a player on top is still in reach.
	-- (Two crates at (-316,160) and (-318,162) were removed: they plugged W2's short route round the carousel.)
	{ -324.5, 52, 3.9, 20, 0 }, { -327.8, 54.4, 2, 50, 0 }, { -324.8, 52.2, 2, 5, 0, 3.75 },
	{ -276, 100, 3.9, 12, 0 }, { -278.6, 97, 2, 40, 90 }, { -311, 102.8, 3.9, 30, 0 }, { -314.6, 103.6, 2, 75, 8 },
	{ -386, 101.6, 3.9, 15, 0 }, { -382.8, 103, 2, 60, 0 }, { -425, 55, 2, 33, 14 },
	{ -380, 179.4, 3.9, 8, 0 }, { -383.4, 180, 2, 48, 0 }, { -400, 173, 2, 30, 12 }, { -441, 130, 2, 10, 0 },
	{ -388, -52, 3.9, 22, 0 }, { -385, -54, 2, 60, 0 }, { -334, -60.5, 2, 12, 0 }, { -330, -45.6, 3.9, 35, 0 }, { -402, -36, 2, 70, 14 },
} do
	local x, z, s, yaw, tilt, lift = k[1], k[2], k[3], k[4], k[5], k[6] or 0
	B.part(clutter, "Crate", V(s, s, s), C(x, B.ground(x, z) + s / 2 - 0.15 + lift, z) * rot(tilt, yaw, 0), B.WOOD[rng:NextInteger(1, 4)], M.WoodPlanks)
end
for _, t in { { -311.8, 102.6, 6, 4.6, 30, 3.95, RGB(86, 98, 82) }, { -380.6, 179.3, 6.4, 4.4, 14, 3.95, RGB(120, 60, 50) }, { -387.4, -52.4, 6, 5, 38, 3.95, RGB(86, 98, 82) } } do
	B.deco(clutter, "Tarp", V(t[3], 0.15, t[4]), C(t[1], B.ground(t[1], t[2]) + t[6], t[2]) * rot(9, t[5], 7), t[7], M.Fabric)
end
B.inv(clutter, "CrateClip", V(3, 12, 3), C(-324.8, B.ground(-324.8, 52.2) + 9.8, 52.2), true, "MM_PlayerClip") -- nobody stands on the stacked crate
-- loose planks and ticket stubs
for _ = 1, 12 do
	local x, z = rng:NextNumber(-425, -312), rng:NextNumber(92, 103)
	B.deco(clutter, "Scrap", V(rng:NextNumber(0.5, 1), 0.04, rng:NextNumber(0.4, 0.7)), C(x, B.ground(x, z) + 0.06, z) * rot(0, rng:NextNumber(0, 180), 0), PAPER, M.SmoothPlastic, { CastShadow = false })
end
clutter.Parent = D

-- low ground fog: big, faint, slow; 7 emitters at 2/s
for i, f in { { -345, 58, 70, 50 }, { -415, 66, 50, 50 }, { -400, -28, 40, 40 }, { -345, -62, 60, 14 }, { -410, 148, 60, 50 }, { -320, 172, 40, 20 }, { -290, 108, 24, 40 } } do
	local p = B.inv(D, "GroundFog" .. i, V(f[3], 1, f[4]), C(f[1], B.ground(f[1], f[2]) + 1.2, f[2]), false)
	local e = Instance.new("ParticleEmitter")
	e.Name = "Fog"
	e.Texture = "rbxasset://textures/particles/smoke_main.dds"
	e.Rate = 2
	e.Lifetime = NumberRange.new(10, 14)
	e.Speed = NumberRange.new(0.2, 0.7)
	e.SpreadAngle = Vector2.new(180, 180)
	e.Rotation = NumberRange.new(0, 360)
	e.RotSpeed = NumberRange.new(-4, 4)
	e.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 9), NumberSequenceKeypoint.new(1, 17) })
	e.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.3, 0.91), NumberSequenceKeypoint.new(0.7, 0.93), NumberSequenceKeypoint.new(1, 1) })
	e.Color = ColorSequence.new(RGB(150, 168, 170))
	e.LightInfluence = 1
	e.LightEmission = 0
	e.Parent = p
end
B.done("dressing")
local n, g = 0, 0
for _, x in map:GetDescendants() do if x:IsA("BasePart") then n += 1 elseif x:IsA("SurfaceGui") then g += 1 end end
return `parts {n} surfaceguis {g}`
