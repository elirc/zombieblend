-- 00_lib: helpers for the map build scripts. Installed in Edit as ServerStorage.MM_Parked.MM_BuildLib while
-- building (removed when the build is finished). Every build script starts with:
--   local B = require(game.ServerStorage.MM_Parked.MM_BuildLib:Clone())
-- To rebuild (Edit mode): run 01 and 02, put this file's text in a ModuleScript ServerStorage.MM_Parked.MM_BuildLib, run 03..07,
-- run the checks 90, 91 and 92, delete MM_BuildLib, and push ../MapRuntime.luau to ServerScriptService.MM_Map.MapRuntime.
local B = {}
local V, C, RGB = Vector3.new, CFrame.new, Color3.fromRGB
local M = Enum.Material
B.map = workspace:FindFirstChild("MM_Map")
B.WOOD = { RGB(255, 246, 235), RGB(205, 190, 172), RGB(235, 222, 205), RGB(170, 158, 144) }
B.DARK = RGB(112, 97, 80)
B.RUST = RGB(132, 82, 58)
B.CREAM = RGB(196, 184, 156)
B.RED = RGB(128, 38, 34)

function B.folder(parent, name, class)
	local f = parent:FindFirstChild(name)
	if not f then
		f = Instance.new(class or "Folder")
		f.Name = name
		f.Parent = parent
	end
	return f
end
-- Rebuild-safe: only ever used under MM_Map (owned by builder 04).
function B.fresh(parent, name)
	assert(parent:IsDescendantOf(B.map) or parent == B.map, "fresh() outside MM_Map")
	local old = parent:FindFirstChild(name)
	if old then old:Destroy() end
	local m = Instance.new("Model")
	m.Name = name
	return m -- caller parents it when complete
end
function B.part(parent, name, size, cf, color, material, props)
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.Size = size
	p.CFrame = cf
	p.Color = color or B.WOOD[1]
	p.Material = material or M.WoodPlanks
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	if props then for k, v in props do p[k] = v end end
	p.Parent = parent
	return p
end
-- Decorative part: no collision, no query, no touch.
function B.deco(parent, name, size, cf, color, material, props)
	local p = B.part(parent, name, size, cf, color, material, props)
	p.CanCollide, p.CanQuery, p.CanTouch = false, false, false
	return p
end
-- Invisible helper part. group nil = Default.
function B.inv(parent, name, size, cf, collide, group)
	local p = B.part(parent, name, size, cf, RGB(255, 0, 255), M.SmoothPlastic)
	p.Transparency = 1
	p.CanCollide = collide
	p.CanQuery = false
	p.CanTouch = false
	p.CastShadow = false
	if group then p.CollisionGroup = group end
	return p
end
local tr = RaycastParams.new()
tr.FilterType = Enum.RaycastFilterType.Include
tr.FilterDescendantsInstances = { workspace.Terrain }
function B.ground(x, z)
	local h = workspace:Raycast(V(x, 24, z), V(0, -60, 0), tr)
	return h and h.Position.Y or 9.2
end
function B.label(part, face, text, opts)
	opts = opts or {}
	local g = Instance.new("SurfaceGui")
	g.Name = "Label"
	g.Face = face
	g.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	g.PixelsPerStud = opts.pps or 40
	g.LightInfluence = opts.light or 0.5
	g.MaxDistance = opts.dist or 140
	g.ResetOnSpawn = false
	local t = Instance.new("TextLabel")
	t.Name = "Text"
	t.BackgroundTransparency = 1
	t.Size = opts.size or UDim2.fromScale(0.92, 0.88)
	t.Position = opts.pos or UDim2.fromScale(0.5, 0.5)
	t.AnchorPoint = Vector2.new(0.5, 0.5)
	t.Font = opts.font or Enum.Font.SpecialElite
	t.Text = text
	t.TextColor3 = opts.color or B.CREAM
	t.TextScaled = true
	t.TextWrapped = true
	t.Rotation = opts.rot or 0
	t.Parent = g
	g.Parent = part
	return g, t
end
function B.attr(inst, t) for k, v in t do inst:SetAttribute(k, v) end end
-- Root + PromptPart common to every fixture. promptLocal is relative to Root.
function B.fixture(model, rootCF, promptLocal)
	local r = B.inv(model, "Root", V(1, 1, 1), rootCF, false)
	local p = B.inv(model, "PromptPart", V(1, 1, 1), rootCF * C(promptLocal), false)
	model.PrimaryPart = r
	model.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
	return r, p
end
-- Straight run of weathered hoarding from a to b (Vector3, y ignored), standing on the ground, `height` tall.
function B.hoarding(parent, name, a, b, height, opts)
	opts = opts or {}
	local th = opts.thick or 0.8
	local flat = V(b.X - a.X, 0, b.Z - a.Z)
	local len = flat.Magnitude
	if len < 0.3 then return end
	local dir = flat.Unit
	local n = math.max(1, math.floor(len / (opts.panel or 9) + 0.5))
	local seg = len / n
	local seed = math.floor(math.abs(a.X * 7 + a.Z * 13)) % 97
	for i = 1, n do
		local mid = V(a.X, 0, a.Z) + dir * (seg * (i - 0.5))
		local lo, hi = 99, -99
		for k = 0, 4 do
			local q = V(a.X, 0, a.Z) + dir * (seg * (i - 1 + k / 4))
			local g = B.ground(q.X, q.Z)
			lo, hi = math.min(lo, g), math.max(hi, g)
		end
		local base = opts.base or lo
		local top = (opts.top or (base + height)) + (((seed + i * 5) % 4) - 1.5) * (opts.ragged or 0.35)
		local bottom = lo - 1.5
		local cf = CFrame.lookAt(V(mid.X, (top + bottom) / 2, mid.Z), V(mid.X, (top + bottom) / 2, mid.Z) + dir:Cross(V(0, 1, 0)))
		B.part(parent, name .. "_Panel" .. i, V(seg + 0.02, top - bottom, th), cf, B.WOOD[(seed + i) % 4 + 1], M.WoodPlanks)
		local pq = V(a.X, 0, a.Z) + dir * (seg * (i - 1))
		if not (i == 1 and opts.noFirstPost) then
			B.part(parent, name .. "_Post" .. i, V(0.8, top - bottom + 0.5, th + 0.7), cf - V(mid.X - pq.X, -0.25, mid.Z - pq.Z), B.DARK, M.Wood)
		end
	end
	return n
end
-- NOTE: the template overrides WoodPlanks with its own brown MaterialVariant, so WoodPlanks tints are near white.
function B.done(what) game:GetService("ChangeHistoryService"):SetWaypoint("MM_Map " .. what) end
return B
