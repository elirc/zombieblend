-- 04_fixtures: doors, wall-buys, perk machines, Lucky Dip, power switch, player spawns, spectator camera
local B = require(game.ServerStorage.MM_Parked.MM_BuildLib:Clone())
local V, C, RGB = Vector3.new, CFrame.new, Color3.fromRGB
local M, F = Enum.Material, Enum.NormalId
local map = B.map
local function at(x, z, look, y)
	local p = V(x, y or B.ground(x, z), z)
	return CFrame.lookAt(p, p + look)
end
local function visual(m) local v = Instance.new("Model") v.Name = "Visual" v.Parent = m return v end

-- DOORS: Root faces into the zone it unlocks
for _, d in {
	{ "WheelYard", at(-304, 121, V(-1, 0, 0)), 750, "Wheel Yard Gate", "WHEEL YARD" },
	{ "BackLot", at(-397.5, 18, V(0, 0, -1)), 1000, "Back Lot Gate", "BACK LOT" },
} do
	local zone, cf, cost, disp, sign = table.unpack(d)
	local m = B.fresh(map.Doors, "Door_" .. zone)
	B.fixture(m, cf, V(0, 3.5, 0))
	B.attr(m, { DoorId = "Door_" .. zone, UnlocksZone = zone, Cost = cost, DisplayName = disp, Open = false })
	local vis = visual(m)
	for _, s in { -1, 1 } do B.part(vis, "Post", V(1.2, 14, 1.8), cf * C(s * 6.6, 5.5, 0), B.DARK, M.Wood) end
	local lintel = B.part(vis, "Lintel", V(14.4, 2.8, 0.9), cf * C(0, 10.7, 0), RGB(190, 84, 72), M.WoodPlanks)
	B.label(lintel, F.Front, sign, { pps = 30 })
	B.label(lintel, F.Back, sign, { pps = 30 })
	B.part(vis, "Crossbar", V(14.6, 0.5, 1.3), cf * C(0, 12.2, 0), B.DARK, M.Wood)
	local bl = Instance.new("Model") bl.Name = "Blocker" bl.Parent = m
	for _, s in { -1, 1 } do
		B.part(bl, "Leaf", V(5.95, 10.4, 0.5), cf * C(s * 3, 4.1, 0), RGB(112, 100, 90), M.CorrodedMetal)
		for _, y in { 1.2, 7.9 } do B.part(bl, "Rail", V(5.8, 0.5, 0.9), cf * C(s * 3, y, 0), B.RUST, M.Metal) end
		B.part(bl, "Brace", V(8.2, 0.45, 0.8), cf * C(s * 3, 4.5, 0) * CFrame.Angles(0, 0, s * 0.85), B.RUST, M.Metal)
	end
	B.part(bl, "Chain", V(3.2, 0.35, 1.1), cf * C(0, 4.3, 0) * CFrame.Angles(0, 0, 0.12), RGB(110, 108, 104), M.Metal)
	B.part(bl, "Padlock", V(0.9, 1.1, 1.3), cf * C(0.1, 3.6, 0), RGB(140, 118, 60), M.Metal)
	m.Parent = map.Doors
	m:AddTag("MM_Door")
end

-- WALL BUYS
for _, d in {
	{ "midway_carbine", "Midway Carbine", 600, at(-284.4, 60, V(-1, 0, 0)) },
	{ "ringmaster_12", "Ringmaster 12", 1200, at(-350, 104.6, V(0, 0, -1)) },
	{ "rattler_smg", "Rattler", 1000, at(-410, 107.4, V(0, 0, 1)) },
	{ "coaster_ar", "Coaster AR", 1500, at(-370, -46, V(0, 0, -1)) },
} do
	local id, name, cost, cf = table.unpack(d)
	local m = B.fresh(map.WallBuys, "WallBuy_" .. id)
	B.fixture(m, cf, V(0, 3.5, -1.2))
	B.attr(m, { WeaponId = id })
	local vis = visual(m)
	for _, s in { -1, 1 } do B.part(vis, "Post", V(0.4, 7.6, 0.4), cf * C(s * 2.55, 2.4, 0.15), B.DARK, M.Wood) end
	B.part(vis, "Back", V(5.4, 3.4, 0.2), cf * C(0, 4.6, 0.05), B.WOOD[3], M.Wood)
	local board = B.part(vis, "Chalkboard", V(5, 3, 0.2), cf * C(0, 4.6, -0.08), RGB(28, 34, 32), M.Slate)
	local g = B.label(board, F.Front, `{name} - {cost}`, { pps = 50, font = Enum.Font.PatrickHand, color = RGB(236, 236, 224), size = UDim2.fromScale(0.9, 0.5), pos = UDim2.fromScale(0.5, 0.36), light = 0.25 })
	local t2 = g.Text:Clone()
	t2.Name = "Ammo"
	t2.Text = `ammo {math.ceil(cost / 2 / 50) * 50}`
	t2.TextColor3 = RGB(200, 170, 110)
	t2.Size, t2.Position = UDim2.fromScale(0.6, 0.22), UDim2.fromScale(0.5, 0.78)
	t2.Parent = g
	m.Parent = map.WallBuys
	m:AddTag("MM_WallBuy")
end

-- PERK MACHINES
for _, d in {
	{ "SecondAct", "SECOND ACT SODA", RGB(40, 190, 180), at(-290, 74.5, V(0, 0, -1)) },
	{ "StrongmanTonic", "STRONGMAN TONIC", RGB(200, 40, 40), at(-340, 179, V(0, 0, -1)) },
	{ "JitterFizz", "JITTER FIZZ", RGB(190, 210, 40), at(-420, -7, V(0, 0, -1)) },
	{ "BarkersBrew", "BARKER'S BREW", RGB(230, 130, 30), at(-355.5, -70, V(0, 0, 1)) },
} do
	local id, name, col, cf = table.unpack(d)
	local m = B.fresh(map.Perks, "Perk_" .. id)
	B.fixture(m, cf, V(0, 3.5, -2.2))
	B.attr(m, { PerkId = id })
	local vis = visual(m)
	local dim = col:Lerp(RGB(30, 30, 30), 0.45)
	B.part(vis, "Plinth", V(4, 2.2, 3), cf * C(0, -0.4, 0), RGB(40, 40, 42), M.Metal)
	B.part(vis, "Body", V(3.8, 5.2, 2.6), cf * C(0, 3.3, 0.1), dim, M.Metal)
	local top = B.part(vis, "Marquee", V(4, 1.6, 2.9), cf * C(0, 6.7, 0), RGB(36, 32, 32), M.Metal)
	B.label(top, F.Front, name, { pps = 50, color = col:Lerp(Color3.new(1, 1, 1), 0.35), light = 0.2, font = Enum.Font.Bangers })
	local glow = B.part(vis, "Glow", V(2.7, 2.6, 0.15), cf * C(0, 4.3, -1.25), col:Lerp(RGB(20, 20, 20), 0.75), M.SmoothPlastic)
	glow:SetAttribute("OnColor", id == "BarkersBrew" and RGB(205, 88, 14) or col) -- neon washes the lighter orange out to yellow
	glow:AddTag("MM_Powered")
	for _, s in { -1, 1 } do B.part(vis, "Trim", V(0.3, 5, 0.3), cf * C(s * 1.75, 3.4, -1.3), B.CREAM, M.Metal) end
	B.part(vis, "Tray", V(2.4, 0.7, 0.5), cf * C(0, 2.1, -1.3), RGB(24, 24, 26), M.Metal)
	B.part(vis, "CoinPlate", V(0.7, 0.9, 0.12), cf * C(1, 2.75, -1.26), RGB(150, 140, 110), M.Metal)
	m.Parent = map.Perks
	m:AddTag("MM_PerkMachine")
end

-- LUCKY DIP
do
	local cf = at(-378, 140, V(0, 0, 1))
	local m = B.fresh(map, "LuckyDip")
	local root = B.fixture(m, cf, V(0, 3.5, -2))
	B.attr(m, { Cost = 950 })
	local dp = Instance.new("Attachment") dp.Name = "DisplayPoint" dp.Position = V(0, 4.5, 0) dp.Parent = root
	local vis = visual(m)
	local body = B.part(vis, "Body", V(5.8, 3.4, 2.8), cf * C(0, 0.8, 0), RGB(200, 72, 62), M.WoodPlanks)
	for _, x in { -2.75, 2.75 } do B.part(vis, "Strap", V(0.45, 3.5, 3), cf * C(x, 0.8, 0), B.CREAM, M.Metal) end
	B.part(vis, "Lid", V(6, 0.5, 3), cf * C(0, 2.75, 0), RGB(170, 58, 52), M.WoodPlanks)
	B.label(body, F.Front, "LUCKY DIP - 950", { pps = 50, font = Enum.Font.Bangers, color = RGB(236, 200, 110), light = 0.25, size = UDim2.fromScale(0.78, 0.4), pos = UDim2.fromScale(0.5, 0.36) })
	m.Parent = map
	m:AddTag("MM_LuckyDip")
end

-- POWER SWITCH
do
	local cf = at(-314.6, -57.5, V(-1, 0, 0))
	local m = B.fresh(map, "PowerSwitch")
	B.fixture(m, cf, V(0, 3.5, -1.5))
	local vis = visual(m)
	local box = B.part(vis, "Box", V(2.5, 4, 0.8), cf * C(0, 3.9, 0.3), RGB(66, 70, 68), M.CorrodedMetal)
	B.part(vis, "Slot", V(0.6, 2.6, 0.1), cf * C(0, 3.7, -0.13), RGB(16, 16, 16), M.Metal)
	B.part(vis, "Lever", V(0.35, 0.35, 1.7), cf * C(0, 4.4, -0.85) * CFrame.Angles(math.rad(35), 0, 0), RGB(170, 36, 30), M.Metal)
	B.part(vis, "Conduit", V(0.35, 3, 0.35), cf * C(0.9, 0.6, 0.4), RGB(50, 50, 52), M.Metal)
	B.label(box, F.Front, "MAIN POWER", { pps = 50, color = RGB(230, 190, 60), light = 0.2, size = UDim2.fromScale(0.86, 0.16), pos = UDim2.fromScale(0.5, 0.1) })
	m.Parent = map
	m:AddTag("MM_PowerSwitch")
end

-- PLAYER SPAWNS + SPECTATOR CAMERA
for i, s in { { -314, 55 }, { -299, 53 }, { -315, 66 }, { -299, 66 } } do
	local name = "PlayerSpawn" .. i
	local old = map.PlayerSpawns:FindFirstChild(name)
	if old then old:Destroy() end
	local p = V(s[1], B.ground(s[1], s[2]) + 3, s[2])
	local q = B.inv(map.PlayerSpawns, name, V(3, 1, 3), CFrame.lookAt(p, p + V(-1, 0, 0)), false)
	q:SetAttribute("Index", i)
	q:AddTag("MM_PlayerSpawn")
end
local oc = map:FindFirstChild("SpectatorCam")
if oc then oc:Destroy() end
local sc = B.inv(map, "SpectatorCam", V(1, 1, 1), CFrame.lookAt(V(-300, 62, 118), V(-360, 10, 68)), false)
sc:AddTag("MM_SpectatorCam")
B.done("fixtures")
local n = 0
for _, x in map:GetDescendants() do if x:IsA("BasePart") then n += 1 end end
return "BaseParts in MM_Map: " .. n
