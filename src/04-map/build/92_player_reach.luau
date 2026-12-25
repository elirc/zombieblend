-- 92_player_reach: read-only (Edit mode, ~20 s). Flood fill of everywhere a jumping, sprinting player could stand, from the spawn,
-- first with the gates shut, then ignoring them. Finds escapes, gate bypasses and perches zombies cannot hit
-- (01-core: flat reach 4.5, rise 4.5). It is optimistic about jumps, so it over-reports rather than under-reports.
local V = Vector3.new
local function run(OPEN)
local map = workspace.MM_Map
local ST, X0, Z0, NX, NZ = 1.5, -475, -90, 145, 200
local rp = RaycastParams.new() rp.RespectCanCollide = true rp.IgnoreWater = true rp.CollisionGroup = "MM_Player"
local ex = { workspace.MM_Zombies, workspace.MM_Fx } if OPEN then for _, d in map.Doors:GetChildren() do table.insert(ex, d.Blocker) end end
rp.FilterDescendantsInstances = ex
local clips = {}
for _, f in { map.Blockers, map.Partitions, map.Barricades, map.Dressing } do for _, p in f:GetDescendants() do
	if p:IsA("BasePart") and p.CanCollide and not p.CanQuery then
		local s, cyl = p.Size, p:IsA("Part") and p.Shape == Enum.PartType.Cylinder
		table.insert(clips, { cf = p.CFrame, s = s, cyl = cyl, x = p.Position.X, z = p.Position.Z, r = (cyl and s.Y / 2 or V(s.X, 0, s.Z).Magnitude / 2) + 2, y0 = p.Position.Y - (cyl and s.X or s.Y) / 2, y1 = p.Position.Y + (cyl and s.X or s.Y) / 2 })
	end
end end
local cols = {}
local function col(i, j)
	local k = i * 1000 + j
	local c = cols[k] if c then return c end
	local x, z = X0 + i * ST, Z0 + j * ST
	c = { x = x, z = z, s = {}, b = {} }
	for _, q in clips do local dx, dz = x - q.x, z - q.z
		if dx * dx + dz * dz <= q.r * q.r then
			local l = q.cf:PointToObjectSpace(V(x, q.cf.Y, z))
			if q.cyl and dx * dx + dz * dz <= (q.s.Y / 2 + 1) ^ 2 or not q.cyl and math.abs(l.X) <= q.s.X / 2 + 1 and math.abs(l.Z) <= q.s.Z / 2 + 1 then table.insert(c.b, q) end
		end
	end
	local y = 44
	for _ = 1, 9 do
		local h = workspace:Raycast(V(x, y, z), V(0, -y - 5, 0), rp) if not h then break end
		if h.Normal.Y > 0.35 and not workspace:Raycast(h.Position + V(0, 0.4, 0), V(0, 4.2, 0), rp) then table.insert(c.s, h.Position.Y) end
		if h.Instance == workspace.Terrain then break end
		y = h.Position.Y - 0.6
	end
	cols[k] = c return c
end
local function blocked(c, y) for _, q in c.b do if y + 5 > q.y0 and y < q.y1 then return true end end return false end
local seen, queue, n = {}, {}, 0
local function key(i, j, y) return (i * 1000 + j) * 200 + math.floor(y * 2 + 0.5) end
local function push(i, j, y, from) local k = key(i, j, y) if seen[k] then return end n += 1 seen[k] = true queue[n] = { i, j, y, from } end
local si, sj = math.floor((-305 - X0) / ST), math.floor((66 - Z0) / ST)
local sy = col(si, sj).s[#col(si, sj).s]
push(si, sj, sy, 0)
local head, clock = 1, os.clock()
while head <= n do
	local a = queue[head]
	if os.clock() - clock > 0.25 then task.wait() clock = os.clock() end
	local ca = col(a[1], a[2])
	local R, edge = 1, false
	for di = -1, 1 do for dj = -1, 1 do local same = false for _, y in col(a[1] + di, a[2] + dj).s do if math.abs(y - a[3]) < 1.6 then same = true end end if not same then edge = true end end end
	if edge and a[3] > 13 then R = 6 end
	for di = -R, R do for dj = -R, R do
		if di == 0 and dj == 0 then continue end
		local d = math.sqrt(di * di + dj * dj) * ST
		if d > 9.3 then continue end
		local t = d / 20
		local up = d <= 3.6 and 4.6 or 35.5 * t - 70 * t * t + 0.2
		local i, j = a[1] + di, a[2] + dj
		if i < 0 or j < 0 or i > NX or j > NZ then continue end
		local cb = col(i, j)
		for _, y in cb.s do
			if y - a[3] > up or seen[key(i, j, y)] then continue end
			local hi = math.max(y, a[3])
			if blocked(cb, hi) or blocked(ca, hi) then continue end
			local bad = false
			if R > 1 then local m = math.ceil(d) for s = 1, m - 1 do if blocked(col(a[1] + math.round(di * s / m), a[2] + math.round(dj * s / m)), hi) then bad = true break end end end
			local p, q = V(ca.x, hi + 1.6, ca.z), V(cb.x, hi + 1.6, cb.z)
			if bad or workspace:Raycast(p, q - p, rp) or workspace:Raycast(q, p - q, rp) then continue end
			push(i, j, y, head)
		end
	end end
	head += 1
end
local floor, fq = {}, { { si, sj, sy } }
floor[si * 1000 + sj] = { sy }
head = 1
while fq[head] do
	local a = fq[head] head += 1
	if os.clock() - clock > 0.25 then task.wait() clock = os.clock() end
	for _, dd in { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } } do
		local i, j = a[1] + dd[1], a[2] + dd[2]
		if i < 0 or j < 0 or i > NX or j > NZ then continue end
		local cb = col(i, j)
		for _, y in cb.s do if math.abs(y - a[3]) <= 1.8 and not blocked(cb, y) then
			local k = i * 1000 + j local f = floor[k] if not f then f = {} floor[k] = f end
			if not table.find(f, y) and not workspace:Raycast(V(X0 + a[1] * ST, math.max(y, a[3]) + 2, Z0 + a[2] * ST), V(dd[1] * ST, 0, dd[2] * ST), rp) then table.insert(f, y) table.insert(fq, { i, j, y }) end
		end end
	end
end
local perch, zone, minx, maxx, minz, maxz, maxy = {}, { M = 0, W = 0, B = 0 }, 1e9, -1e9, 1e9, -1e9, 0
for _, a in queue do
	local x, z = X0 + a[1] * ST, Z0 + a[2] * ST
	minx, maxx, minz, maxz, maxy = math.min(minx, x), math.max(maxx, x), math.min(minz, z), math.max(maxz, z), math.max(maxy, a[3])
	if z > 107.5 and x < -305.5 then zone.W += 1 elseif z < 10 and x < -390 or z < -45 then zone.B += 1 else zone.M += 1 end
	local safe = false
	for di = -2, 2 do for dj = -2, 2 do local f = floor[(a[1] + di) * 1000 + a[2] + dj] if f then for _, y in f do if math.abs(y - a[3]) <= 4.3 then safe = true end end end end end
	if not safe then table.insert(perch, a) end
end
local groups = {}
for _, a in perch do
	local x, z = X0 + a[1] * ST, Z0 + a[2] * ST
	local g for _, q in groups do if math.abs(q.x - x) < 7 and math.abs(q.z - z) < 7 and math.abs(q.y - a[3]) < 4 then g = q break end end
	if not g then
		local h = workspace:Raycast(V(x, a[3] + 0.3, z), V(0, -1, 0), rp)
		local f = queue[a[4]] g = { x = x, z = z, y = a[3], n = 0, what = h and h.Instance.Parent.Name .. "/" .. h.Instance.Name or "?", from = f and ("%.0f,%.1f,%.0f"):format(X0 + f[1] * ST, f[3], Z0 + f[2] * ST) or "" } table.insert(groups, g)
	end
	g.n += 1
end
local o = { `OPEN {OPEN}: nodes {n} zones M {zone.M} W {zone.W} B {zone.B} bounds x {minx}..{maxx} z {minz}..{maxz} maxY {maxy} unsafe {#perch} in {#groups} groups; zombie floor {#fq}` }
for i, g in groups do if i<=40 then table.insert(o, ("%.0f, %.1f, %.0f n%d from %s %s"):format(g.x, g.y, g.z, g.n, g.from, g.what)) end end
return table.concat(o, "\n")
end
return run(false).."\n\n"..run(true)