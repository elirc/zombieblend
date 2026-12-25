-- 06_lights: always-on lamps + MM_Powered lights, string lights, template bulbs that come on with the power
local B = require(game.ServerStorage.MM_Parked.MM_BuildLib:Clone())
local V, C, RGB = Vector3.new, CFrame.new, Color3.fromRGB
local M = Enum.Material
local map, L = B.map, B.map.Lights
L:ClearAllChildren()
for _, p in map.Barricades:GetDescendants() do if p.Name == "SideBrace" then p.Material = M.WoodPlanks end end
local AMBER, GOLD = RGB(255, 178, 92), RGB(255, 206, 128)
local function light(parent, class, color, range, bright, shadows, powered, angle)
	local l = Instance.new(class)
	l.Color, l.Range, l.Brightness, l.Shadows = color, range, bright, shadows == true
	if class == "SpotLight" then l.Angle = angle or 100 l.Face = Enum.NormalId.Front end
	if powered then l.Enabled = false l:AddTag("MM_Powered") end
	l.Parent = parent
	return l
end
-- lamp with a small visible bulb. powered = off look until MapRuntime switches it.
local function lamp(name, pos, color, range, bright, o)
	o = o or {}
	local m = Instance.new("Model") m.Name = name
	local bulb = B.deco(m, "Bulb", V(0.7, 0.7, 0.7) * (o.size or 1), C(pos), o.powered and RGB(60, 56, 50) or (o.bulb or color:Lerp(RGB(60, 20, 0), 0.35)), o.powered and M.Glass or M.Neon, { Shape = Enum.PartType.Ball, CastShadow = false })
	if o.powered then bulb:SetAttribute("OnColor", color) bulb:AddTag("MM_Powered") end
	if o.hidden then bulb.Transparency = 1 bulb:RemoveTag("MM_Powered") end
	light(bulb, "PointLight", color, range, bright, o.shadows, o.powered)
	if o.pole then
		local gy = B.ground(o.pole.X, o.pole.Z)
		local h = pos.Y + 1.6 - gy + 1
		B.part(m, "Pole", V(0.6, h, 0.6), C(o.pole.X, gy - 1 + h / 2, o.pole.Z), B.DARK, M.Wood)
		local a, b = V(o.pole.X, pos.Y + 1.1, o.pole.Z), V(pos.X, pos.Y + 1.1, pos.Z)
		if (a - b).Magnitude > 0.3 then B.deco(m, "Arm", V(0.35, 0.35, (a - b).Magnitude + 0.6), CFrame.lookAt((a + b) / 2, b), B.DARK, M.Wood) end
		B.deco(m, "Hood", V(1.5, 0.25, 1.5), C(pos.X, pos.Y + 0.55, pos.Z), RGB(70, 72, 70), M.CorrodedMetal)
	end
	m.Parent = L
	return m
end
-- 1) barricade lamps (just inside, above the lintel: front-light the boards and whatever comes at them)
for _, b in map.Barricades:GetChildren() do
	local id = b:GetAttribute("BarricadeId")
	local h = (id == "M1" or id == "M2") and 10.7 or 9.2
	local cf = b.Root.CFrame
	local p = cf * V(0, h, -2.2)
	local m = lamp("Lamp_" .. id, p, AMBER, 27, 1.6)
	B.deco(m, "Bracket", V(0.25, 0.25, 2.4), cf * C(0, h + 0.4, -1.1), B.DARK, M.Metal)
end
-- 2) always-on ambience
lamp("SpawnLantern", V(-308.77, 23.16, 51.62), AMBER, 38, 1.7, { shadows = true, hidden = true }) -- inside the template lantern
lamp("WestLantern", V(-434.44, 23.16, 97.56), AMBER, 32, 1.3, { hidden = true })
lamp("StageLamp", V(-363.4, 23, 73.1), RGB(196, 214, 198), 34, 1.1, { shadows = true, hidden = true })
lamp("MidwaySouthLamp", V(-372, 20, 100.4), AMBER, 30, 1.2, { pole = V(-372, 0, 104.4) })
lamp("WheelGateLamp", V(-301.6, 22.4, 121), AMBER, 20, 1.2)
lamp("BackGateLamp", V(-397.5, 22, 20.2), AMBER, 20, 1.2)
lamp("SecondActLamp", V(-290, 18, 71.6), RGB(90, 220, 205), 15, 1.6, { hidden = true })
lamp("DipLamp", V(-378, 19, 143.4), RGB(232, 190, 110), 26, 1.3, { pole = V(-382.2, 0, 141.2) })
lamp("WheelYardLamp", V(-425, 20, 121), RGB(170, 200, 190), 30, 1, { pole = V(-428, 0, 119) })
lamp("BackLotLamp", V(-411, 19.5, -17), RGB(170, 200, 190), 32, 1.1, { pole = V(-411, 0, -20) })
lamp("AlleyLamp", V(-371, 19, -62), AMBER, 26, 1.1, { pole = V(-371, 0, -66.2) })
lamp("PowerLamp", V(-315.6, 16.8, -57.5), RGB(255, 70, 50), 17, 1.8)
-- 3) powered
lamp("CarouselIn", V(-338.75, 24.6, 132.5), GOLD, 38, 2.2, { powered = true, hidden = true, shadows = true })
lamp("CarouselIn2", V(-338.75, 24.6, 152), GOLD, 38, 2, { powered = true, hidden = true })
lamp("WheelHub", V(-411.9, 69.3, 133.4), RGB(255, 90, 70), 40, 4, { powered = true, size = 3 })
lamp("WheelLow", V(-409, 27, 141), RGB(120, 220, 210), 40, 1.8, { powered = true, hidden = true })
lamp("WheelEast", V(-385, 44, 146), GOLD, 40, 2.2, { powered = true, hidden = true })
lamp("TentGlow", V(-341, 18, 34), RGB(255, 150, 90), 36, 1.6, { powered = true, hidden = true })
lamp("LighthouseGlow", V(-404, 26, 40), RGB(255, 120, 90), 34, 1.6, { powered = true, hidden = true })
lamp("AlleyGlow", V(-346, 17, -61), GOLD, 30, 1.5, { powered = true, hidden = true })
for _, d in { { "StrongmanTonic", RGB(200, 40, 40) }, { "JitterFizz", RGB(190, 210, 40) }, { "BarkersBrew", RGB(230, 130, 30) } } do
	local cf = map.Perks["Perk_" .. d[1]].Root.CFrame
	lamp("Perk_" .. d[1], cf * V(0, 5.5, -3), d[2], 16, 1.7, { powered = true, hidden = true })
end
task.wait()
-- 4) string lights
local function strand(name, a, b, sag, n, lit)
	local m = Instance.new("Model") m.Name = name
	local function at(t) return a:Lerp(b, t) - V(0, sag * 4 * t * (1 - t), 0) end
	for i = 0, n do
		local p, q = at(i / (n + 1)), at((i + 1) / (n + 1))
		B.deco(m, "Cable", V(0.08, 0.08, (q - p).Magnitude + 0.05), CFrame.lookAt((p + q) / 2, q), RGB(20, 20, 20), M.SmoothPlastic, { CastShadow = false })
		if i > 0 then
			local col = i % 3 == 0 and RGB(255, 96, 72) or i % 3 == 1 and GOLD or RGB(120, 226, 214)
			local bulb = B.deco(m, "Bulb", V(0.5, 0.5, 0.5), C(p - V(0, 0.3, 0)), RGB(70, 66, 60), M.Glass, { Shape = Enum.PartType.Ball, CastShadow = false })
			bulb:SetAttribute("OnColor", col)
			bulb:AddTag("MM_Powered")
		end
	end
	if lit then
		local p = at(0.5)
		local h = B.deco(m, "Glow", V(0.4, 0.4, 0.4), C(p - V(0, 1, 0)), GOLD, M.SmoothPlastic, { Transparency = 1, CastShadow = false })
		light(h, "PointLight", GOLD, 38, 1.7, false, true)
	end
	m.Parent = L
end
strand("Strand_A", V(-309.9, 26.6, 48.8), V(-352, 21, 105.6), 3, 11, true)
strand("Strand_B", V(-352, 21, 105.6), V(-437.1, 26.6, 99), 4, 14, true)
strand("Strand_C", V(-439.1, 27.6, 39.2), V(-406, 27, 37), 2, 6, false)
strand("Strand_D", V(-304, 22.4, 121), V(-316, 27.6, 134), 1.2, 4, false)
strand("Strand_E", V(-397.5, 21.6, 18), V(-411, 21.4, -20), 2.5, 8, true)
task.wait()
-- 5) template bulbs: neon in the template; dark until the power is on
local car = workspace.Architectural.Carnival
local bulbs = { car.Carousel.OB_MerryGoRound_a.MerrGoGround_a_bulbs, car.OB_Lighthouse_a.OB_Lighthouse_bulbs_a }
for _, s in car["Ferris Wheel"].OB_Ferris_Wheel_a.Model:GetChildren() do local k = s:FindFirstChild("FerrisWheel_bulbs") if k then table.insert(bulbs, k) end end
for _, b in bulbs do
	if b:GetAttribute("MM_Orig_Material") == nil then b:SetAttribute("MM_Orig_Material", b.Material.Name) b:SetAttribute("MM_Orig_Color", b.Color) end
	b.Material = M.SmoothPlastic
	b.Color = RGB(66, 62, 56)
	b:SetAttribute("OnColor", b:GetAttribute("MM_Orig_Color"))
	b:SetAttribute("MM_ChangedBy", "04-map: bulbs dark until PowerOn")
	b:AddTag("MM_Powered")
end
-- template spotlights: two on the lighthouse wait for power; the arch one stays on, dimmer
for _, s in workspace.Architectural.Lighting_Assets.Spotlights:GetChildren() do
	local sl = s:FindFirstChildWhichIsA("SpotLight", true)
	if sl and s:GetPivot().X > -460 then
		if sl:GetAttribute("MM_Orig_Enabled") == nil then sl:SetAttribute("MM_Orig_Enabled", sl.Enabled) sl:SetAttribute("MM_Orig_Brightness", sl.Brightness) end
		if s:GetPivot().Z > 80 then sl.Brightness = 1.6 else sl.Enabled = false sl:AddTag("MM_Powered") end
	end
end
B.done("lights")
local nl, ns, np = 0, 0, 0
for _, x in map:GetDescendants() do if x:IsA("Light") then nl += 1 if x.Shadows then ns += 1 end elseif x:IsA("BasePart") then np += 1 end end
return `lights {nl} shadows {ns} parts {np}`
