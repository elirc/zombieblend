-- 91_route_check: real path computations + zombie approach sweep (Edit mode). Opens each gate by CanCollide only and always restores it.
local map = workspace.MM_Map local V=Vector3.new
local PFS = game:GetService("PathfindingService")
local out = {}
local rp = RaycastParams.new() rp.FilterType = Enum.RaycastFilterType.Include rp.FilterDescendantsInstances = { workspace.Terrain }
local function g(x, z) local h = workspace:Raycast(V(x, 40, z), V(0, -60, 0), rp) return V(x, (h and h.Position.Y or 10) + 1, z) end
local npass,nfail=0,0
local function go(name, a, b, want, jump)
	local p = PFS:CreatePath({ AgentRadius = 2, AgentHeight = 5.5, AgentCanJump = jump or false })
	local good, e = pcall(p.ComputeAsync, p, a, b)
	local s = good and p.Status.Name or tostring(e)
	local top, len, last = 0, 0, nil
	for _, w in p:GetWaypoints() do top = math.max(top, w.Position.Y) if last then len += (w.Position - last).Magnitude end last = w.Position end
	local pass = (s == "Success") == want and (not want or top < 16.5)
	if pass then npass+=1 else nfail+=1 end
	if not pass or want then table.insert(out, ("%s %s%s: %s maxY %.1f len %.0f"):format(pass and "PASS" or "FAIL", name, jump and " [jump]" or "", s, top, len)) end
end
local function front(m, d) local r = m.Root.CFrame return r.Position + r.LookVector * (d or 4) + V(0, 1, 0) end
local function inside(id) return map.Barricades["Barricade_" .. id].Root.Inside.WorldPosition + V(0, 1, 0) end
local saved = {}
local function gate(n, open)
	for _, x in map.Doors["Door_" .. n].Blocker:GetDescendants() do if x:IsA("BasePart") then
		if open then saved[x] = x.CanCollide x.CanCollide = false elseif saved[x] ~= nil then x.CanCollide = saved[x] saved[x] = nil end
	end end
	task.wait(1.5)
end
local S = g(-305, 58)
local WY, BL, PW, LD = g(-385, 165), g(-415, -10), front(map.PowerSwitch), front(map.LuckyDip)
local stage=V(-363, 13.5, 73)
local good, err = pcall(function()
	go("spawn>stage", S, stage, true) go("spawn>SecondAct", S, front(map.Perks.Perk_SecondAct), true) go("spawn>carbine", S, front(map.WallBuys.WallBuy_midway_carbine), true) go("spawn>ringmaster", S, front(map.WallBuys.WallBuy_ringmaster_12), true)
	go("spawn>Door_WheelYard", S, front(map.Doors.Door_WheelYard, -4), true) go("spawn>Door_BackLot", S, front(map.Doors.Door_BackLot, -4), true)
	for i = 1, 4 do go("PlayerSpawn" .. i .. ">stage", map.PlayerSpawns["PlayerSpawn" .. i].Position - V(0, 2, 0), stage, true) end
	for _, id in { "M1", "M2", "M3" } do go(id .. " inside>spawn", inside(id), S, true) go(id.." inside>stage",inside(id),stage,true) end
	for _,j in {false,true} do
	go("spawn>WheelYard", S, WY, false,j) go("spawn>LuckyDip", S, LD, false,j) go("spawn>BackLot", S, BL, false,j) go("spawn>Power", S, PW, false,j) go("WheelYard>BackLot", WY, BL, false,j)
	go("spawn>outside W", S, g(-470, 68), false,j) go("spawn>outside S", S, g(-360, 200), false,j) go("spawn>outside NW", S, g(-443, -31), false,j) go("spawn>village E", S, V(-240, 22, 112), false,j)
	end
	task.wait()
	gate("WheelYard", true) table.insert(out, "== WheelYard open")
	go("spawn>WheelYard", S, WY, true) go("spawn>LuckyDip", S, LD, true) go("spawn>Strongman", S, front(map.Perks.Perk_StrongmanTonic), true) go("spawn>rattler", S, front(map.WallBuys.WallBuy_rattler_smg), true)
	for _, id in { "W1", "W2", "W3" } do go(id .. " inside>spawn", inside(id), S, true) end
	go("W2>carousel south",inside("W2"),g(-339,173),true) go("W2>W1",inside("W2"),inside("W1"),true) go("W3>carousel south",inside("W3"),g(-339,173),true) go("W1>(-440,150)",inside("W1"),g(-440,150),true)
	go("M1 inside>WheelYard", inside("M1"), WY, true)
	go("spawn>BackLot", S, BL, false) go("WheelYard>outside S", WY, g(-360, 200), false)
	gate("WheelYard", false)
	gate("BackLot", true) table.insert(out, "== BackLot open")
	go("spawn>BackLot", S, BL, true) go("spawn>Power", S, PW, true) go("spawn>Jitter", S, front(map.Perks.Perk_JitterFizz), true) go("spawn>Barker", S, front(map.Perks.Perk_BarkersBrew), true) go("spawn>coaster_ar", S, front(map.WallBuys.WallBuy_coaster_ar), true)
	for _, id in { "B1", "B2" } do go(id .. " inside>spawn", inside(id), S, true) end
	go("spawn>WheelYard", S, WY, false) go("BackLot>outside", BL, g(-443, -31), false)
	gate("WheelYard", true) table.insert(out, "== both open")
	go("Power>LuckyDip", PW, LD, true) go("B1 inside>WheelYard", inside("B1"), WY, true)
end)
gate("WheelYard", false) gate("BackLot", false)
go("restored spawn>WheelYard", S, WY, false) go("restored spawn>BackLot", S, BL, false)
local bad = 0 for _, d in map.Doors:GetChildren() do for _, x in d.Blocker:GetDescendants() do if x:IsA("BasePart") and not x.CanCollide then bad += 1 end end end
-- zombie approach: 2.2-wide body from each spawn through its opening, three lanes; boards ignored
local rz=RaycastParams.new() rz.RespectCanCollide=true rz.CollisionGroup="MM_Zombie" rz.IgnoreWater=true
local ex={workspace.MM_Zombies,workspace.MM_Fx} for _,b in map.Barricades:GetChildren() do table.insert(ex,b.Boards) end rz.FilterDescendantsInstances=ex
local runs,hitruns,maxstep=0,{},0
for _,b in map.Barricades:GetChildren() do local id=b:GetAttribute("BarricadeId") local r=b.Root.CFrame for n=1,2 do for _,lane in {-1.5,0,1.5} do runs+=1
 local pts={map.ZombieSpawns["ZSpawn_"..id.."_"..n].Position-V(0,3,0),r*V(lane,0,4),r*V(lane,0,-5)} local prev,hit
 for i=1,2 do local a,c=pts[i],pts[i+1] local L=((c-a)*V(1,0,1)).Magnitude local u=((c-a)*V(1,0,1)).Unit local k=math.ceil(L) for s=0,k-1 do local x=a:Lerp(c,s/k) local h=workspace:Raycast(V(x.X,math.max(prev or x.Y,x.Y)+2.2,x.Z),V(0,-9,0),rz) if h then local y=h.Position.Y if prev then maxstep=math.max(maxstep,math.abs(y-prev)) end prev=y local q=V(x.X,y+3.9,x.Z) if workspace:Blockcast(CFrame.lookAt(q,q+u),V(2.2,2.8,0.6),u*(L/k),rz) then hit=true end end end end
 if hit then table.insert(hitruns,id.."_"..n.." lane "..lane) end end end end
table.insert(out, `{good and "" or tostring(err)} blocker parts left non-collidable: {bad}; pass {npass} fail {nfail}; approaches {runs}, obstructed {#hitruns} {table.concat(hitruns,", ")}, max step {maxstep}`)
return table.concat(out, "\n")
