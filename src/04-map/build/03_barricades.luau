-- 03_barricades: park replaced fences, build 8 barricades and 16 zombie spawns
local B = require(game.ServerStorage.MM_Parked.MM_BuildLib:Clone())
local V, C = Vector3.new, CFrame.new
local map, parked = B.map, game.ServerStorage.MM_Parked
local M = Enum.Material
-- park fences (centre x,z -> why)
local want = { { -446.1, 39.1, "M3" }, { -446.1, 24.1, "M3" }, { -354.8, 188.1, "W1" }, { -303.7, 144.2, "W2" }, { -449.6, 133.7, "W3" }, { -345.0, -73.4, "B1" }, { -425.9, -19.3, "B2" } }
local log = {}
local function scan(folder)
	for _, f in folder:GetChildren() do
		if f:IsA("Folder") then scan(f)
		elseif f:IsA("Model") and f.Name == "OB_Fence_15_a" then
			local p = f:GetBoundingBox().Position
			for _, w in want do
				if math.abs(p.X - w[1]) < 0.3 and math.abs(p.Z - w[2]) < 0.3 and p.Y > 8 and p.Y < 14 then
					f:SetAttribute("MM_OrigParent", f.Parent:GetFullName())
					f:SetAttribute("MM_ParkedWhy", "replaced by Barricade_" .. w[3])
					f.Parent = parked
					table.insert(log, `parked fence ({w[1]}, {w[2]}) for {w[3]}`)
				end
			end
		end
	end
end
scan(workspace.Architectural.Fence)

-- id, zone, x, groundY(nil = terrain), z, look, left/right extent, height, spawns {x,y(nil=terrain),z}
local defs = {
	{ "M1", "Midway", -446, 9.8, 68, V(1, 0, 0), 8, 8, 10, { { -470, 6.8, 62 }, { -472, 6.3, 74 } } },
	{ "M2", "Midway", -268, 10.4, 112, V(-1, 0, 0), 8, 8, 10, { { -244, 19.4, 110 }, { -238, 21.5, 114 } } },
	{ "M3", "Midway", -446.1, nil, 30, V(1, 0, 0), 8, 8, 8.5, { { -466, nil, 26 }, { -466, nil, 35 } } },
	{ "W1", "WheelYard", -359, nil, 188.1, V(0, 0, -1), 4.6, 8, 8.5, { { -360, nil, 200 }, { -372, nil, 199 } } },
	{ "W2", "WheelYard", -303.7, nil, 144.2, V(-1, 0, 0), 8, 8, 8.5, { { -286, nil, 149 }, { -282, nil, 142 } } },
	{ "W3", "WheelYard", -449.6, nil, 137.5, V(1, 0, 0), 8, 4.6, 8.5, { { -468, nil, 133 }, { -468, nil, 141 } } },
	{ "B1", "BackLot", -345, nil, -73.4, V(0, 0, 1), 8, 8, 8.5, { { -350, nil, -84 }, { -361, nil, -82 } } },
	{ "B2", "BackLot", -425.9, nil, -19.3, V(0.3907, 0, 0.9205), 8, 8, 8.5, { { -443, nil, -31 }, { -450, nil, -21 } } },
}
-- Board1 (bottom, torn last) .. Board6 (eye level, torn first, opens the view)
local boardY = { 0.7, 1.75, 2.8, 6.35, 3.85, 5.05 }
local boardRot = { 1, -2, 2, -3, 4, -5 }
for _, d in defs do
	local id, zone, x, gy, z, look, L, R, H, sp = d[1], d[2], d[3], d[4], d[5], d[6], d[7], d[8], d[9], d[10]
	gy = gy or B.ground(x, z)
	local pos = V(x, gy, z)
	local cf = CFrame.lookAt(pos, pos + look)
	local m = B.fresh(map.Barricades, "Barricade_" .. id)
	local root = B.fixture(m, cf, V(0, 3.5, -2.5))
	for n, off in { Inside = V(0, 0, -5), Outside = V(0, 0, 4) } do
		local a = Instance.new("Attachment")
		a.Name = n
		a.Position = off
		a.Parent = root
	end
	B.attr(m, { BarricadeId = id, Zone = zone, MaxBoards = 6, Boards = 6 })
	local vis = Instance.new("Model") vis.Name = "Visual" vis.Parent = m
	for _, s in { -1, 1 } do
		B.part(vis, "Post", V(1, H + 2, 1.1), cf * C(s * 4.05, H / 2 - 0.5, 0), B.DARK, M.Wood)
		local ext = s < 0 and L or R
		if ext > 5 then
			local w = ext - 4.55
			local mid = cf * C(s * (4.55 + w / 2), 0, 0)
			local lo = math.min(B.ground(mid.X, mid.Z), gy, B.ground((cf * C(s * ext, 0, 0)).X, (cf * C(s * ext, 0, 0)).Z))
			local bot, top = lo - 1.5, gy + H - 0.7
			B.part(vis, "SidePanel", V(w, top - bot, 0.6), CFrame.new(V(mid.X, (top + bot) / 2, mid.Z)) * cf.Rotation, B.WOOD[s < 0 and 1 or 3], M.WoodPlanks)
			B.part(vis, "SideBrace", V(w + 0.6, 0.7, 0.3), CFrame.new(V(mid.X, gy + 4, mid.Z)) * cf.Rotation * CFrame.Angles(0, 0, s * 0.5) * C(0, 0, -0.45), B.WOOD[2], M.Wood)
		end
	end
	B.part(vis, "Lintel", V(9.6, 1.1, 1.2), cf * C(0, 7.55, 0), B.DARK, M.Wood)
	if H > 9 then B.part(vis, "Header", V(8.2, H - 8.1, 0.6), cf * C(0, 8.1 + (H - 8.1) / 2, 0), B.WOOD[4], M.WoodPlanks) end
	local boards = Instance.new("Folder") boards.Name = "Boards" boards.Parent = m
	for i = 1, 6 do
		B.part(boards, "Board" .. i, V(7.5, 1, 0.3), cf * C(0, boardY[i], -0.72 - (i % 2) * 0.05) * CFrame.Angles(0, 0, math.rad(boardRot[i])), B.WOOD[(i % 4) + 1], M.WoodPlanks)
	end
	B.inv(m, "PlayerClip", V(7.1, 8, 1), cf * C(0, 3.5, 0), true, "MM_PlayerClip")
	m.Parent = map.Barricades
	m:AddTag("MM_Barricade")
	local out = (cf * C(0, 0, 4)).Position
	for n, s in sp do
		local name = `ZSpawn_{id}_{n}`
		local old = map.ZombieSpawns:FindFirstChild(name)
		if old then old:Destroy() end
		local p = V(s[1], (s[2] or B.ground(s[1], s[3])) + 3, s[3])
		local z1 = B.inv(map.ZombieSpawns, name, V(2, 1, 2), CFrame.lookAt(p, V(out.X, p.Y, out.Z)), false)
		B.attr(z1, { BarricadeId = id, Zone = zone })
		z1:AddTag("MM_ZombieSpawn")
	end
	table.insert(log, `{id}: root {root.Position}`)
	task.wait()
end
B.done("barricades")
return table.concat(log, "\n")
