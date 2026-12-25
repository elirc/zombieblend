-- 05_blockers: Big Top fill, carousel ring, perimeter clip, partitions, visible closures, slide clip.
-- The Big Top mesh (OB_Bigtop_fabric_a) includes its guy ropes, so its collision hulls stick out up to 10 studs past
-- the canvas and form the ramps that let paths climb the roof. Its collision is switched off (recorded) and replaced
-- by three solid invisible cylinders that match the three canvas drums.
local B = require(game.ServerStorage.MM_Parked.MM_BuildLib:Clone())
local V, C, RGB = Vector3.new, CFrame.new, Color3.fromRGB
local M = Enum.Material
local map = B.map
local blk, parts = map.Blockers, map.Partitions
local UP = CFrame.Angles(0, 0, math.rad(90))
local function cyl(parent, name, x, z, r, y0, y1, solidVisible)
	local size, cf = V(y1 - y0, r * 2, r * 2), C(x, (y0 + y1) / 2, z) * UP
	local p
	if solidVisible then p = B.part(parent, name, size, cf, RGB(12, 12, 12), M.SmoothPlastic, { CastShadow = false })
	else p = B.inv(parent, name, size, cf, true) end
	p.Shape = Enum.PartType.Cylinder
	return p
end

local fab = workspace.Architectural.Carnival.OB_BigTop_a.OB_Bigtop_fabric_a
if fab:GetAttribute("MM_Orig_CanCollide") == nil then fab:SetAttribute("MM_Orig_CanCollide", fab.CanCollide) end
fab.CanCollide = false
fab:SetAttribute("MM_ChangedBy", "04-map: collision replaced by MM_Map.Blockers.BigTop")

-- BIG TOP
local bt = B.fresh(blk, "BigTop")
bt.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
for i, d in { { -359, -6.9, 22.2 }, { -331.5, -20.3, 21.5 }, { -319.5, 9.3, 21.8 } } do
	cyl(bt, "Fill" .. i, d[1], d[2], d[3], 7, 52)
	cyl(bt, "SightBlock" .. i, d[1], d[2], d[3] - 2.4, 7, 16, true) -- hidden inside the closed tent: stops bullets and sight lines
end
bt.Parent = blk

-- CAROUSEL: low striped barrier ring + invisible fill (base is a 2.8 stud step zombies cannot climb)
local cr = B.fresh(blk, "Carousel")
cr.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
cyl(cr, "Fill", -338.75, 142.1, 25.8, 7, 40)
local N, R = 20, 26.2
local seg = 2 * R * math.tan(math.pi / N)
for i = 0, N - 1 do
	local a = 2 * math.pi * (i + 0.75) / N -- 0.75, not 0.5: with 0.5 the navmesh has a break at the W2 side although the gap is 9 studs wide
	local dir = V(math.cos(a), 0, math.sin(a))
	local p = V(-338.75, 0, 142.1) + dir * R
	local gy = B.ground(p.X, p.Z)
	B.part(cr, "Barrier" .. (i + 1), V(seg, 5.6, 0.4), CFrame.lookAt(V(p.X, gy + 1.7, p.Z), V(p.X, gy + 1.7, p.Z) + dir), i % 2 == 0 and RGB(205, 72, 62) or RGB(255, 240, 208), M.WoodPlanks)
end
cr.Parent = blk

-- PERIMETER clip ring (fence centre lines, clockwise from the arch)
local ring = { { -446, 87.1 }, { -446, 47 }, { -446.1, 16.5 }, { -444.5, 1.2 }, { -443.8, -5.8 }, { -432.9, -16.8 }, { -418.9, -22.2 }, { -408.3, -33 }, { -402.9, -47 }, { -392, -57.4 }, { -381.4, -68 }, { -367.5, -73.5 }, { -337.5, -73.5 }, { -323.6, -67.5 }, { -309.8, -61.8 }, { -304.3, -47.6 }, { -298.6, -33.8 }, { -287.7, -23.2 }, { -282.3, -9.3 }, { -282.4, 5.7 }, { -288.4, 19.6 }, { -288.1, 34.6 }, { -282.2, 48.4 }, { -282.4, 63.4 }, { -276.4, 77.7 }, { -271.6, 85.9 }, { -267.9, 100.7 }, { -267.9, 123.9 }, { -279.7, 133.3 }, { -288.1, 137.2 }, { -303.7, 137.2 }, { -303.6, 151.7 }, { -309, 165.7 }, { -319.6, 176.5 }, { -333.5, 182.3 }, { -347.3, 188.1 }, { -362.3, 188.4 }, { -376.2, 182.4 }, { -391.2, 182.4 }, { -405, 176.9 }, { -419, 171.1 }, { -432.9, 165.6 }, { -443.7, 155 }, { -449.5, 141.2 }, { -449.6, 126.2 }, { -457.8, 113.8 }, { -447.4, 102.8 } }
local per = B.fresh(blk, "Perimeter")
per.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
local function clip(parent, name, ax, az, bx, bz, y0, y1, th)
	local a, b = V(ax, 0, az), V(bx, 0, bz)
	local mid, d = (a + b) / 2, b - a
	local p = V(mid.X, (y0 + y1) / 2, mid.Z)
	return B.inv(parent, name, V(d.Magnitude + 0.8, y1 - y0, th or 1.4), CFrame.lookAt(p, p + d.Unit:Cross(V(0, 1, 0))), true, "MM_PlayerClip")
end
for i, a in ring do
	local b = ring[i % #ring + 1]
	clip(per, "Clip" .. i, a[1], a[2], b[1], b[2], 0, 40)
end
-- visible closures
local function hoard(p, name, ax, az, bx, bz, h, o) return B.hoarding(p, name, V(ax, 0, az), V(bx, 0, bz), h, o) end
hoard(per, "ArchN", -446, 47, -446, 60, 10, { thick = 0.6, panel = 6.5 })
hoard(per, "ArchS", -446, 76, -446, 87.2, 10, { thick = 0.6, panel = 6 })
hoard(per, "M3N", -446.1, 15.8, -446.1, 22, 8, { thick = 0.6 })
hoard(per, "M3S", -446.1, 38, -446.1, 47, 8, { thick = 0.6, panel = 5 })
hoard(per, "W1E", -351, 188.1, -346.4, 188.1, 7.6, { thick = 0.6 })
hoard(per, "W3N", -449.6, 125.4, -449.6, 129.5, 8, { thick = 0.6 })
hoard(per, "M2N", -268, 100.4, -268, 104, 10, { thick = 0.6 })
hoard(per, "M2S", -268, 120, -268, 124.2, 10, { thick = 0.6 })
hoard(per, "Nook", -276.8, 77.2, -271.4, 86.4, 8.5, { thick = 0.6, panel = 5.5 })
hoard(per, "SEGap", -279.2, 133, -288.6, 137.4, 8.5, { thick = 0.6, panel = 5.5 })
per.Parent = blk
task.wait()

-- PARTITIONS (12 tall hoarding, clip above so nobody jumps over)
local ps = B.fresh(parts, "Partition_South")
ps.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
hoard(ps, "Main", -450.9, 106, -304, 106, 12, { thick = 1.5, panel = 9.5, ragged = 0.5 })
hoard(ps, "LegN", -304, 106, -304, 113.8, 12, { thick = 1.5 })
hoard(ps, "LegS", -304, 128.2, -304, 137.4, 12, { thick = 1.5 })
clip(ps, "TopClip1", -451, 106, -304, 106, 20.5, 40)
clip(ps, "TopClip2", -304, 106, -304, 137.4, 22.4, 40)
ps.Parent = parts
local pb = B.fresh(parts, "Partition_BackLot")
pb.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
hoard(pb, "West", -446, 17.4, -434.4, 18, 11, { thick = 1.5, panel = 6 })
hoard(pb, "DoorW", -406.4, 18, -404.6, 18, 12, { thick = 1.2 })
hoard(pb, "DoorE", -390.4, 18, -368, 12.5, 12, { thick = 1.5, panel = 6.5 })
hoard(pb, "EastStrip", -298.6, 11, -284.2, 10.4, 10, { thick = 1, panel = 5 })
hoard(pb, "AlleyEnd", -319.6, -38, -311.6, -54.6, 11, { thick = 1, panel = 6 })
clip(pb, "TopClip1", -446, 17.4, -434, 18, 19, 40)
clip(pb, "TopClip2", -407, 18, -367, 12, 21, 40)
clip(pb, "TopClip3", -299, 11, -284, 10.4, 19, 40)
clip(pb, "TopClip4", -320, -37.5, -309.5, -61.5, 18, 40)
pb.Parent = parts

-- LIGHTHOUSE SLIDE: its foot is in the Back Lot; keep players off it (perch / possible way over the partition)
local sl = B.fresh(blk, "Slide")
sl.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
local pts = { { -404.8, 17 }, { -398, 16.9 }, { -398, 10.5 }, { -401, 5 }, { -407.5, 0 }, { -416, -2 }, { -426, 0 }, { -434, 5 }, { -435.5, 11.5 } }
for i = 1, #pts - 1 do clip(sl, "Clip" .. i, pts[i][1], pts[i][2], pts[i + 1][1], pts[i + 1][2], 7, 32, 0.8) end
sl.Parent = blk
-- STAGE STAIR: side rails, so paths use the steps and never cut across the thin side posts
local ss = B.fresh(blk, "StageStair")
ss.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
local st = workspace.OB_BallPlatform_a:FindFirstChild("stair", true)
local stcf = C(st.Position.X, 12, st.Position.Z) * st.CFrame.Rotation
for i, s in { -1, 1 } do B.inv(ss, "Rail" .. i, V(0.4, 7, 6.6), stcf * C(s * 3.35, 0, -0.2), true) end
ss.Parent = blk

-- LIGHTHOUSE STEPS: dead-end steps with side posts that paths cut across. Filled, with boards nailed over them.
local ls = B.fresh(blk, "LighthouseSteps")
ls.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
local en = workspace.Architectural.Carnival.OB_Lighthouse_a.OB_Lightouse_Entryway_a
local ec = C(en.Position.X, 9.2, en.Position.Z) * en.CFrame.Rotation
B.inv(ls, "Fill", V(8.6, 24, 7), ec * C(0, 11, -6), true)
for i, d in { { 1.5, 3 }, { 3.1, -4 }, { 4.6, 2 } } do B.part(ls, "FrontPlank" .. i, V(9.6, 0.9, 0.3), ec * C(0, d[1], -9.75) * CFrame.Angles(0, 0, math.rad(d[2])), B.WOOD[i], M.WoodPlanks) end
for _, s in { -1, 1 } do for i, h in { 2.4, 3.9 } do B.part(ls, "SidePlank", V(0.3, 0.9, 6), ec * C(s * 4.6, h, -6.6) * CFrame.Angles(math.rad(s * 4 * (i - 1.5)), 0, 0), B.WOOD[i + 2], M.WoodPlanks) end end
local kp = B.part(ls, "Sign", V(4.4, 1.6, 0.2), ec * C(0.2, 3.3, -10.05) * CFrame.Angles(0, 0, math.rad(-3)), RGB(200, 76, 64), M.WoodPlanks)
B.label(kp, Enum.NormalId.Front, "KEEP OUT", { pps = 40, font = Enum.Font.Bangers, color = B.CREAM, light = 0.6 })
ls.Parent = blk
-- BOOTHS: players cannot climb in behind the counter (zombies could not follow) or onto the roofs
local bo = B.fresh(blk, "Booths")
bo.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
for _, b in workspace.Architectural.Carnival.Booths:GetChildren() do
	if b.Name == "OB_Booth_a" then
		local cf, size = b:GetBoundingBox()
		B.inv(bo, "BoothClip", V(size.X - 0.8, 14, size.Z - 0.8), C(cf.X, 15.5, cf.Z) * cf.Rotation, true, "MM_PlayerClip")
	end
end
bo.Parent = blk

-- FERRIS WHEEL DECK: two stairs lead up to a deck the navmesh cannot reach, so it was a safe spot. Closed to players, stairs boarded up.
local wd = B.fresh(blk, "WheelDeck")
wd.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
local wc = C(-410.4, 0, 137.45) * CFrame.Angles(0, math.rad(-19.757), 0)
B.inv(wd, "DeckClip", V(21.4, 16, 28.4), wc * C(0, 16, 0), true, "MM_PlayerClip")
for i, s in { -1, 1 } do
	B.inv(wd, "SkirtClip" .. i, V(16, 16, 3), wc * C(0, 16, s * 15.6), true, "MM_PlayerClip")
	B.inv(wd, "StairClip" .. i, V(9, 16, 6), wc * C(0, 16, s * 19.8), true, "MM_PlayerClip")
	for k, d in { { 1.4, 5 }, { 2.9, -4 }, { 4.3, 3 } } do
		local w = wc * C(0, 0, s * 23)
		B.part(wd, "Plank", V(8.4, 0.9, 0.3), C(w.X, B.ground(w.X, w.Z) + d[1], w.Z) * wc.Rotation * CFrame.Angles(0, 0, math.rad(d[2])), B.WOOD[k], M.WoodPlanks)
	end
end
wd.Parent = blk

-- nobody stands on the Second Act machine (the mound beside it is a step up)
local sa = B.fresh(blk, "PerkTop")
sa.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
B.inv(sa, "TopClip", V(4.4, 8, 3.4), C(-290, 18, 74.5), true, "MM_PlayerClip")
sa.Parent = blk

-- CEILING: without it a chain booth roof -> Ferris wheel -> gondolas leads over the 40-high perimeter wall (found by 92_player_reach)
local ce = B.fresh(blk, "Ceiling")
ce.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
for i, r in { { -460, -365, -90, 60 }, { -365, -255, -90, 60 }, { -460, -365, 60, 200 }, { -365, -255, 60, 200 } } do
	B.inv(ce, "CeilingClip" .. i, V(r[2] - r[1], 18, r[4] - r[3]), C((r[1] + r[2]) / 2, 31, (r[3] + r[4]) / 2), true, "MM_PlayerClip")
end
ce.Parent = blk
B.done("blockers")
local n = 0
for _, x in map:GetDescendants() do if x:IsA("BasePart") then n += 1 end end
return "BaseParts in MM_Map: " .. n
