-- 90_contract_check: read-only. Asserts ARCHITECTURE.md sections 7, 9 and 11 over Workspace.MM_Map.
local CS, PS = game:GetService("CollectionService"), game:GetService("PhysicsService")
local map = workspace.MM_Map
local fails, checks = {}, 0
local function ok(c, inst, msg) checks += 1 if not c then table.insert(fails, `{inst:GetFullName()}: {msg}`) end return c end
local function invisible(p, m) ok(p.Transparency == 1 and p.Anchored and not p.CanCollide and not p.CanQuery and not p.CanTouch, p, `{m} not invisible/inert`) end
local function near(a, b) return (a - b).Magnitude < 0.02 end
local function attr(i, n, t, v) local x = i:GetAttribute(n) ok(typeof(x) == t, i, `attribute {n} is {typeof(x)}`) if v ~= nil then ok(x == v, i, `attribute {n} = {tostring(x)}`) end return x end
local function base(m, tag)
	ok(m:IsA("Model"), m, "not a Model") ok(CS:HasTag(m, tag), m, "missing tag " .. tag)
	ok(m.ModelStreamingMode == Enum.ModelStreamingMode.Persistent, m, "not Persistent")
	local r, p = m:FindFirstChild("Root"), m:FindFirstChild("PromptPart")
	if ok(r and r:IsA("Part"), m, "no Root") then ok(m.PrimaryPart == r, m, "PrimaryPart") ok(r.Size == Vector3.one, r, "size") invisible(r, "Root") end
	if ok(p and p:IsA("Part"), m, "no PromptPart") then
		ok(p.Size == Vector3.one, p, "size") invisible(p, "PromptPart")
		local h = p.Position.Y - r.Position.Y ok(h > 3 and h < 4.2, p, `height {h}`)
	end
	local v = m:FindFirstChild("Visual")
	if ok(v and v:IsA("Model"), m, "no Visual") then for _, d in v:GetDescendants() do if d:IsA("BasePart") then ok(d.Anchored, d, "not anchored") end end end
	return r, p, v
end
for _, n in { "Barricades", "ZombieSpawns", "Doors", "WallBuys", "Perks", "PlayerSpawns", "Partitions", "Blockers", "Lights", "Dressing" } do local f = map:FindFirstChild(n) ok(f and f:IsA("Folder"), map, "folder " .. n) end
local zoneOf = { M1 = "Midway", M2 = "Midway", M3 = "Midway", W1 = "WheelYard", W2 = "WheelYard", W3 = "WheelYard", B1 = "BackLot", B2 = "BackLot" }
ok(#map.Barricades:GetChildren() == 8, map.Barricades, "count")
for id, z in zoneOf do
	local m = map.Barricades:FindFirstChild("Barricade_" .. id)
	if not ok(m, map.Barricades, "missing " .. id) then continue end
	local r, p = base(m, "MM_Barricade")
	attr(m, "BarricadeId", "string", id) attr(m, "Zone", "string", z) attr(m, "MaxBoards", "number", 6) attr(m, "Boards", "number", 6)
	local i, o = r:FindFirstChild("Inside"), r:FindFirstChild("Outside")
	ok(i and i:IsA("Attachment") and near(i.Position, Vector3.new(0, 0, -5)), r, "Inside") ok(o and o:IsA("Attachment") and near(o.Position, Vector3.new(0, 0, 4)), r, "Outside")
	local bf = m:FindFirstChild("Boards") ok(bf and bf:IsA("Folder") and #bf:GetChildren() == 6, m, "Boards folder")
	for k = 1, 6 do local b = bf:FindFirstChild("Board" .. k) ok(b and b:IsA("BasePart") and b.Anchored and b.CanCollide and b.Transparency == 0 and b.CollisionGroup == "Default", m, "Board" .. k) ok(math.abs(r.CFrame:PointToObjectSpace(b.Position).Z+0.745)<0.03,b,"plane") end
	local c = m:FindFirstChild("PlayerClip") ok(c and c.CollisionGroup == "MM_PlayerClip" and c.CanCollide and not c.CanQuery and c.Transparency == 1 and c.Size.X >= 7 and c.Size.Y >= 7, m, "PlayerClip")
	ok(near(r.CFrame:PointToObjectSpace(p.Position) * Vector3.new(1, 0, 1), Vector3.new(0, 0, -2.5)), p, "offset")
	for n = 1, 2 do
		local s = map.ZombieSpawns:FindFirstChild(`ZSpawn_{id}_{n}`)
		if ok(s and s:IsA("BasePart"), map.ZombieSpawns, `missing {id}_{n}`) then
			ok(CS:HasTag(s, "MM_ZombieSpawn"), s, "tag") attr(s, "BarricadeId", "string", id) attr(s, "Zone", "string", z) invisible(s, "spawn")
			local q = RaycastParams.new() q.FilterDescendantsInstances = { map.ZombieSpawns, workspace.Foliage }
			local h = workspace:Raycast(s.Position, Vector3.new(0, -12, 0), q)
			ok(h and math.abs(h.Distance - 3) < 0.35, s, `centre {h and h.Distance} above ground`)
		end
	end
end
ok(#map.ZombieSpawns:GetChildren() == 16, map.ZombieSpawns, "count")
for _, d in { { "WheelYard", 750, "Wheel Yard Gate" }, { "BackLot", 1000, "Back Lot Gate" } } do
	local m = map.Doors:FindFirstChild("Door_" .. d[1]) base(m, "MM_Door")
	attr(m, "DoorId", "string") attr(m, "UnlocksZone", "string", d[1]) attr(m, "Cost", "number", d[2]) attr(m, "DisplayName", "string", d[3]) attr(m, "Open", "boolean", false)
	local b = m:FindFirstChild("Blocker") ok(b and b:IsA("Model"), m, "Blocker")
	local solid = 0 for _, x in b:GetDescendants() do if x:IsA("BasePart") then ok(x.Transparency == 0, x, "blocker hidden") if x.CanCollide then solid += 1 end end end ok(solid == 10, b, "solid parts "..solid)
end
for id, t in { midway_carbine = "Midway Carbine - 600", ringmaster_12 = "Ringmaster 12 - 1200", rattler_smg = "Rattler - 1000", coaster_ar = "Coaster AR - 1500" } do
	local m = map.WallBuys:FindFirstChild("WallBuy_" .. id) local _, _, v = base(m, "MM_WallBuy") attr(m, "WeaponId", "string", id)
	local found = false for _, x in v:GetDescendants() do if x:IsA("TextLabel") and x.Text:find(t, 1, true) then found = true end end ok(found, m, "sign text")
end
for _, id in { "SecondAct", "StrongmanTonic", "JitterFizz", "BarkersBrew" } do
	local m = map.Perks:FindFirstChild("Perk_" .. id) local _, _, v = base(m, "MM_PerkMachine") attr(m, "PerkId", "string", id)
	local g = v:FindFirstChild("Glow", true) ok(g and g:IsA("BasePart") and CS:HasTag(g, "MM_Powered"), m, "Glow")
end
do
	local r, _, v = base(map.LuckyDip, "MM_LuckyDip") attr(map.LuckyDip, "Cost", "number", 950) ok(v:FindFirstChild("Lid", true), map.LuckyDip, "Lid")
	local a = r:FindFirstChild("DisplayPoint") ok(a and a:IsA("Attachment") and near(a.Position, Vector3.new(0, 4.5, 0)), r, "DisplayPoint")
	local _, _, v2 = base(map.PowerSwitch, "MM_PowerSwitch") ok(v2:FindFirstChild("Lever", true), map.PowerSwitch, "Lever")
	for i = 1, 4 do local s = map.PlayerSpawns["PlayerSpawn" .. i] ok(CS:HasTag(s, "MM_PlayerSpawn"), s, "tag") attr(s, "Index", "number", i) invisible(s, "spawn") end
	local s = map.SpectatorCam ok(s:IsA("BasePart") and CS:HasTag(s, "MM_SpectatorCam"), s, "tag") invisible(s, "cam")
end
local parts, lights, shadow, em, guis, desc, clips, pow = 0, 0, 0, 0, 0, 0, 0, 0
for _, x in map:GetDescendants() do
	desc += 1 if CS:HasTag(x,"MM_Powered") then pow+=1 end
	if x:IsA("BasePart") then parts += 1 ok(x.Anchored, x, "not anchored")
		if x.Transparency == 1 then ok(not x.CanQuery, x, "invisible but CanQuery") end
		if x.CollisionGroup=="MM_PlayerClip" then clips+=1 ok(x.Transparency==1 and x.CanCollide and not x.CanQuery and not x.CanTouch,x,"clip props") end
		if x.Name:find("Clip") then ok(x.CollisionGroup == "MM_PlayerClip" and x.Transparency == 1, x, "clip group") end
	elseif x:IsA("Light") then lights += 1 if x.Shadows then shadow += 1 end ok(x.Range <= 40, x, "range") if CS:HasTag(x, "MM_Powered") then ok(not x.Enabled, x, "powered light on in Edit") end
	elseif x:IsA("ParticleEmitter") then em += 1 ok(x.Rate <= 20, x, "rate")
	elseif x:IsA("SurfaceGui") then guis += 1
	elseif x:IsA("SurfaceAppearance") or x:IsA("LuaSourceContainer") or x:IsA("ProximityPrompt") then ok(false, x, "not expected here") end
end
for _,f in {map.Blockers,map.Partitions} do for _,m in f:GetChildren() do ok(m:IsA("Model") and m.ModelStreamingMode==Enum.ModelStreamingMode.Persistent,m,"streaming") end end
ok(parts <= 900, map, "parts") ok(lights <= 40, map, "lights") ok(shadow <= 6, map, "shadows") ok(em <= 12, map, "emitters")
for _, e in { { "MM_Player", "Default", true }, { "MM_Player", "MM_Zombie", true }, { "MM_Player", "MM_PlayerClip", true }, { "MM_Player", "MM_Player", false }, { "MM_Zombie", "Default", true }, { "MM_Zombie", "MM_Zombie", false }, { "MM_Zombie", "MM_PlayerClip", false }, { "MM_PlayerClip", "Default", false }, { "MM_PlayerClip", "MM_PlayerClip", false } } do ok(PS:CollisionGroupsAreCollidable(e[1], e[2]) == e[3], map, `group {e[1]} x {e[2]}`) end
local src = game.ServerScriptService.MM_Map.MapRuntime
local fn, err = loadstring(src.Source, "MapRuntime") ok(fn, src, tostring(err)) ok(src.Enabled and src.ClassName == "Script", src, "class/enabled")
local parked={} for _,x in game.ServerStorage.MM_Parked:GetChildren() do local p=x:IsA("Model") and x:GetBoundingBox().Position or Vector3.zero table.insert(parked,("%s (%.0f,%.0f) from %s: %s"):format(x.Name,p.X,p.Z,tostring(x:GetAttribute("MM_OrigParent")),tostring(x:GetAttribute("MM_ParkedWhy")))) end
return `{checks} checks, {#fails} failures\n{table.concat(fails, "\n")}\nparts {parts} (clips {clips}) lights {lights} shadows {shadow} emitters {em} surfaceguis {guis} descendants {desc} powered {pow}; runtime source length {#src.Source}\nPARKED\n{table.concat(parked,"\n")}`
