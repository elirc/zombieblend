-- Behaviour checks for a zombie's place around its target and for hit timing. Run with run.py; see engine.luau
-- for what is simulated. World: a fence along z = 0 with one 7-stud opening at x = 0; the arena is at z < 0.
return function(E, SOURCES, SEED: number)
	local V, C = E.V, E.C
	local ran, failed = 0, 0
	local function check(name, ok, detail)
		ran += 1
		if not ok then failed += 1 end
		print((if ok then "PASS " else "FAIL ") .. name .. (if detail then " - " .. detail else ""))
	end
	local function flat(a, b) return math.sqrt((a.X - b.X) ^ 2 + (a.Z - b.Z) ^ 2) end

	local AI, Config, gate
	local function world()
		E.reset()
		E.onSlice = nil
		local req = E.load(SOURCES)
		AI, Config = req("ZombieAI"), req("ZombieConfig")
		E.requeued = 0
		AI.SetRequeueHandler(function() E.requeued += 1 end)
		E.box("FenceLeft", V.new(-53.5, 5, 0), V.new(100, 10, 1.2))
		E.box("FenceRight", V.new(53.5, 5, 0), V.new(100, 10, 1.2))
		gate = E.barricade("T", V.new(0, 0, 0), V.new(0, 0, -1), 0)
		E.box("Boards", V.new(0, 3.5, -0.745), V.new(7.6, 7, 0.35), function() return gate.attrs.Boards > 0 end)
	end
	-- n zombies that have already climbed in, standing where at(i) says and not yet hunting.
	local function pack(n, at, speed)
		local waiting = {}
		for _, p in E.players do waiting[p] = p.attrs.LifeState p.attrs.LifeState = "Spectating" end
		local zombies = {}
		for i = 1, n do zombies[i] = E.addZombie(AI, gate, V.new(0, 3.2, -6), if speed then speed(i) else 7) end
		for _ = 1, 20 do E.tick(AI, 0.05) end
		for i, z in zombies do
			assert(z.attrs.State == "Chasing", "setup: zombie is " .. tostring(z.attrs.State))
			z.root.CFrame = C.new(at(i))
		end
		for p, state in waiting do p.attrs.LifeState = state end
		return zombies
	end
	local function run(seconds, each, dt)
		local stop = E.now + seconds
		while E.now < stop do
			E.tick(AI, if dt then dt() else 0.05)
			if each and each() then return true end
		end
		return false
	end
	local function unsteady() return if math.random() < 0.04 then 0.341 else 0.05 + math.random() * 0.03 end
	local function around(centre, distance) local a = math.random() * 2 * math.pi return V.new(centre.X + math.cos(a) * distance, 3.2, centre.Z + math.sin(a) * distance) end
	local OPEN = V.new(0, 3, -60)

	-- HITS ------------------------------------------------------------------------------------------------------
	math.randomseed(7 + SEED)
	do
		world()
		local hitsToDown = math.ceil(100 / Config.AttackDamage)
		print(string.format("damage %d, %d hits from 100 health, grace %.2f s", Config.AttackDamage, hitsToDown, Config.HitGrace))
		print("zombies | from 100 to 0, seconds after the first hit: median (min to max) | standing in the pack for 60 s: hits per second")
		local medians = {}
		for _, n in { 1, 2, 4, 8, 12 } do
			for _, late in { false, true } do
				local times = {}
				for _ = 1, 60 do
					world()
					local p = E.addPlayer("P", OPEN)
					pack(n, function() return around(OPEN, 14 + math.random() * 10) end, function() return if math.random() < 0.5 then 7 else 13 end)
					run(40, function() return p.attrs.LifeState == "Downed" end, if late then unsteady else function() return 0.05 + math.random() * 0.015 end)
					if p.attrs.LifeState == "Downed" then table.insert(times, p.humanoid.hits[#p.humanoid.hits] - p.humanoid.hits[1]) end
				end
				table.sort(times)
				world()
				local p = E.addPlayer("P", OPEN)
				p.immortal = true
				pack(n, function() return around(OPEN, 14 + math.random() * 10) end)
				run(5)
				table.clear(p.humanoid.hits)
				-- keep health up so that the rate is not cut short
				run(60, function() p.humanoid.Health = 100 return false end, if late then unsteady else nil)
				local hits = p.humanoid.hits
				local gap = math.huge
				for i = 2, #hits do gap = math.min(gap, hits[i] - hits[i - 1]) end
				if not late then
					medians[n] = times[math.ceil(#times / 2)]
					print(string.format("%7d | %.2f (%.2f to %.2f) | %.2f", n, medians[n], times[1], times[#times], #hits / 60))
				end
				local label = string.format("%d zombies%s", n, if late then ", server running late" else "")
				check(label .. ": every trial ended in a down", #times == 60, #times .. " of 60")
				check(label .. ": at least 1.5 s from the first hit to the last", times[1] >= 1.5 - 1e-6, string.format("%.3f", times[1]))
				check(label .. ": hits never closer than the grace", gap >= Config.HitGrace - 1e-6, string.format("%.3f", gap))
				check(label .. ": nobody re-queued while waiting to swing", E.requeued == 0, E.requeued .. " re-queued")
			end
		end
		check("a pack of 4 downs a player much faster than one zombie", medians[1] / medians[4] >= 1.75, string.format("%.2f against %.2f s", medians[1], medians[4]))
	end
	do
		world()
		local p = E.addPlayer("P", OPEN)
		p.immortal = true
		local zombies, swung, total, before = pack(8, function() return around(OPEN, 6) end), {}, 0, {}
		run(30, function()
			p.humanoid.Health = 100
			for _, z in zombies do
				if z.attrs.State == "Attacking" and before[z] ~= "Attacking" and not swung[z] then swung[z] = true total += 1 end
				before[z] = z.attrs.State
			end
			return false
		end)
		check("everyone in a pack of 8 gets to swing", total == 8, total .. " of 8 in 30 s")
	end
	do -- two players side by side do not share one gate
		world()
		local a, b = E.addPlayer("A", OPEN), E.addPlayer("B", OPEN + V.new(30, 0, 0))
		a.immortal, b.immortal = true, true
		pack(8, function(i) return around(if i % 2 == 0 then OPEN else OPEN + V.new(30, 0, 0), 6) end)
		run(30, function() a.humanoid.Health, b.humanoid.Health = 100, 100 return false end)
		check("two players are paced separately", #a.humanoid.hits >= 28 and #b.humanoid.hits >= 28, #a.humanoid.hits .. " and " .. #b.humanoid.hits .. " hits in 30 s")
	end
	do -- the zombie whose turn it is dies in mid-swing
		world()
		local p = E.addPlayer("P", OPEN)
		p.immortal = true
		local zombies = pack(6, function() return around(OPEN, 6) end)
		local function heal() p.humanoid.Health = 100 return false end
		run(6, heal)
		local killed = 0
		while killed < 4 do
			local swinging = nil
			run(5, function() heal() for _, z in zombies do if z.alive and z.attrs.State == "Attacking" then swinging = z end end return swinging ~= nil end)
			if not swinging then break end
			swinging.alive = false
			killed += 1
			table.clear(p.humanoid.hits)
			local from = E.now
			run(3, function() heal() return #p.humanoid.hits > 0 end)
			local wait = if #p.humanoid.hits > 0 then p.humanoid.hits[1] - from else math.huge
			check("attacker " .. killed .. " killed in mid-swing: another takes over", wait < 2, string.format("%.2f s", wait))
		end
		check("found attackers to kill", killed == 4, tostring(killed))
	end
	do -- target goes down in mid-swing
		world()
		local a, b = E.addPlayer("A", OPEN), E.addPlayer("B", OPEN + V.new(25, 0, 0))
		local zombies = pack(6, function() return around(OPEN, 6) end)
		run(20, function() return a.attrs.LifeState == "Downed" end)
		check("target went down", a.attrs.LifeState == "Downed")
		local hits = #a.humanoid.hits
		run(12, function() return b.attrs.LifeState == "Downed" end)
		check("no hits on a player who is down", #a.humanoid.hits == hits)
		check("the pack moves on to the next player", #b.humanoid.hits > 0, #b.humanoid.hits .. " hits")
		a.attrs.LifeState, a.humanoid.Health = "Alive", 100
		b.attrs.LifeState = "Downed"
		run(12)
		check("a revived player can be hit again", #a.humanoid.hits > hits)
		b.attrs.LifeState, a.attrs.LifeState = "Downed", "Downed"
		run(10)
		local states = {}
		for _, z in zombies do table.insert(states, tostring(z.alive) .. " " .. tostring(z.attrs.State)) end
		check("with nobody standing, zombies wait and are not re-queued", E.requeued == 0, E.requeued .. " re-queued; " .. table.concat(states, ", "))
	end

	-- PLACES ----------------------------------------------------------------------------------------------------
	math.randomseed(11 + SEED)
	local function spacing(zombies)
		local close, worst = 0, math.huge
		for i = 1, #zombies do for j = i + 1, #zombies do
			local d = flat(zombies[i].root.Position, zombies[j].root.Position)
			worst = math.min(worst, d)
			if d < 0.3 then close += 1 end
		end end
		return worst, close
	end
	do
		world()
		local p = E.addPlayer("P", OPEN)
		p.immortal = true
		local zombies = pack(11, function(i) return V.new(-2 + (i % 3) * 2, 3.2, -30 - i) end)
		run(15, function() p.humanoid.Health = 100 return false end)
		local worst, close = spacing(zombies)
		local far = 0
		for _, z in zombies do far = math.max(far, flat(z.root.Position, OPEN)) end
		check("11 zombies from one side do not share a spot", close == 0, string.format("closest pair %.2f studs", worst))
		check("all 11 stand within reach", far <= Config.AttackRange, string.format("farthest %.2f", far))
	end
	do -- target leaning on a wall, at every angle of approach
		local inside, stuck, hits = 0, 0, 0
		for i = 1, 24 do
			world()
			E.box("Wall", V.new(0, 5, -60), V.new(60, 10, 2)) -- faces at z = -59 and -61
			local at = V.new(0, 3, -58.45) -- 0.55 from the face
			local p = E.addPlayer("P", at)
			p.immortal = true
			local a = math.rad(5 + (i - 1) * 7.4)
			local zombies = pack(9, function(k) return V.new(math.cos(a) * (8 + k), 3.2, at.Z + math.sin(a) * (8 + k)) end)
			run(12, function()
				p.humanoid.Health = 100
				for _, z in zombies do local g = z.humanoid.goal if g and flat(g, at) < 5 and g.Z < -59 then inside += 1 end end
				return false
			end)
			stuck += E.requeued
			hits += #p.humanoid.hits
		end
		check("no place inside or behind a wall the target leans on", inside == 0, inside .. " goals in the wall")
		check("the pack still attacks along the wall", hits > 0 and stuck == 0, hits .. " hits, " .. stuck .. " re-queued")
	end
	do -- on a stage, near its edge
		world()
		E.box("Stage", V.new(0, 1.5, -60), V.new(24, 3, 24)) -- top at y = 3, edge at z = -48
		local at = V.new(10.5, 6, -49.5) -- a corner: 1.5 from two edges
		local p = E.addPlayer("P", at)
		p.immortal = true
		local zombies = pack(9, function(k) return V.new(-9 + k * 2, 6.2, -58) end)
		local fell = 0
		run(15, function() p.humanoid.Health = 100 for _, z in zombies do if z.root.Position.Y < 5 then fell += 1 end end return false end)
		check("nobody is sent over the edge of a stage", fell == 0, fell .. " zombie steps off the stage")
		check("the target at the edge is attacked", #p.humanoid.hits > 5, #p.humanoid.hits .. " hits")
	end
	do -- the target runs past the pack and hugs an open barricade; then someone repairs it
		local out, requeued, late = 0, 0, 0
		for trial = 1, 20 do
			world()
			local p = E.addPlayer("P", V.new(trial % 5 - 2, 3, -12))
			p.immortal = true
			local zombies = pack(9, function(k) return V.new(-4 + k, 3.2, -5) end, function(k) return if k % 2 == 0 then 13 else 7 end)
			run(4, function() p.humanoid.Health = 100 return false end)
			local z = -12
			E.onSlice = function(dt) z = math.min(-1.05, z + 14 * dt) E.movePlayer(p, V.new(trial % 5 - 2, 3, z)) end
			run(6, function() p.humanoid.Health = 100 for _, m in zombies do if m.root.Position.Z > -0.9 then out += 1 end end return false end)
			gate:SetAttribute("Boards", 6)
			z = -30
			E.onSlice = nil
			E.movePlayer(p, V.new(0, 3, -40))
			table.clear(p.humanoid.hits)
			run(20, function() p.humanoid.Health = 100 return false end)
			requeued += E.requeued
			for _, m in zombies do if m.alive and m.root.Position.Z > -1 then late += 1 end end
		end
		check("zombies that are in stay in when the target hugs an opening", out == 0, out .. " zombie steps outside")
		check("none is shut out or re-queued by a repair afterwards", requeued == 0 and late == 0, requeued .. " re-queued, " .. late .. " outside")
	end
	do -- a target in the opening, zombies still outside it
		world()
		local p = E.addPlayer("P", V.new(0, 3, -1.05))
		p.immortal = true
		for i = 1, 3 do E.addZombie(AI, gate, V.new(-3 + i * 1.5, 3.2, 6), 7) end
		local closest, back = {}, 0
		run(15, function()
			p.humanoid.Health = 100
			for _, m in E.live do
				local z = m.root.Position.Z
				if m.attrs.State == "Chasing" or m.attrs.State == "Attacking" then
					closest[m] = math.min(closest[m] or z, z)
					back = math.max(back, z - closest[m])
				end
			end
			return false
		end)
		check("a target plugging the opening is hit from outside", #p.humanoid.hits > 5, #p.humanoid.hits .. " hits")
		check("zombies in the opening do not back out of it", back < 0.3, string.format("%.2f studs", back))
		gate:SetAttribute("Boards", 3)
		E.movePlayer(p, V.new(0, 3, -30))
		run(25, function() p.humanoid.Health = 100 return false end)
		local inside = 0
		for _, m in E.live do if m.alive and m.root.Position.Z < -3 then inside += 1 end end
		check("after a repair they tear the boards and get in", gate.attrs.Boards == 0 and inside == 3 and E.requeued == 0, inside .. " of 3 in, " .. E.requeued .. " re-queued")
	end
	do -- walking at the pack must not push it back
		world()
		local p = E.addPlayer("P", OPEN)
		p.immortal = true
		local zombies = pack(5, function(k) return V.new(-3 + k, 3.2, -40) end)
		run(8)
		local x, z = 0, -60
		local start = {}
		for _, m in zombies do start[m] = m.root.Position end
		local lead = zombies[1]
		for _, m in zombies do if m.root.Position.Z > lead.root.Position.Z then lead = m end end
		local retreat = 0
		local goalZ = lead.root.Position.Z - 1.6
		E.onSlice = function(dt) z = math.min(goalZ, z + 5 * dt) E.movePlayer(p, V.new(lead.root.Position.X, 3, z)) end
		run(3, function() retreat = math.max(retreat, lead.root.Position.Z - start[lead].Z) return false end)
		check("a zombie does not back away from a target walking at it", retreat < 0.5, string.format("%.2f studs", retreat))
	end
	do -- a running target
		for _, case in { { "circles", function(t) return V.new(math.cos(t * 14 / 18) * 18, 3, -60 + math.sin(t * 14 / 18) * 18) end }, { "back and forth", function(t) local k = (t * 14) % 80 return V.new(if k < 40 then k - 20 else 60 - k, 3, -60) end } } do
			world()
			local p = E.addPlayer("P", case[2](0))
			p.immortal = true
			local zombies = pack(9, function(k) return V.new(-10 + k * 2, 3.2, -90) end, function() return 17 end)
			local t, close, steps = 0, 0, 0
			E.onSlice = function(dt) t += dt E.movePlayer(p, case[2](t)) end
			run(5)
			run(25, function() p.humanoid.Health = 100 local _, c = spacing(zombies) close += c steps += 1 return false end)
			check("sprinters catch a target running in " .. case[1], #p.humanoid.hits >= 8, #p.humanoid.hits .. " hits in 30 s")
			print(string.format("     while chasing it, %.1f of 36 pairs are within 0.3 studs of each other", close / steps))
		end
	end
	do -- one stuck moment does not cost a zombie its own side for good
		world()
		local p = E.addPlayer("P", OPEN)
		p.immortal = true
		local zombies = pack(9, function(k) return V.new(0, 3.2, -40 - k * 0.1) end)
		local cage = true
		E.box("Cage", V.new(0, 5, -44), V.new(40, 10, 1), function() return cage end)
		E.pathExists = false
		run(5)
		cage = false
		run(10)
		E.movePlayer(p, V.new(0, 3, -90))
		run(15, function() p.humanoid.Health = 100 return false end)
		local worst, close = spacing(zombies)
		check("zombies that were stuck once still spread out", close == 0, string.format("closest pair %.2f", worst))
	end

	-- COST ------------------------------------------------------------------------------------------------------
	math.randomseed(3 + SEED)
	do
		world()
		for i = 0, 5 do for j = 0, 5 do E.box("Crate", V.new(-50 + i * 20, 3, -20 - j * 20), V.new(8, 6, 8)) end end
		local p = E.addPlayer("P", V.new(-40, 3, -70))
		p.immortal = true
		pack(12, function(i) return V.new(-60 + i * 9, 3.2, if i % 2 == 0 then -10 else -110) end, function(i) return if i % 3 == 0 then 13 else 7 end)
		local t = 0
		E.onSlice = function(dt) t += dt local k = (t * 12) % 160 E.movePlayer(p, V.new(if k < 80 then k - 40 else 120 - k, 3, -70)) end
		run(2)
		E.counts = {}
		local worst, last, busy, steps = 0, 0, {}, 0
		run(60, function()
			p.humanoid.Health = 100
			local casts = (E.counts.Raycast or 0) + (E.counts.Blockcast or 0)
			worst = math.max(worst, casts - last)
			table.insert(busy, casts - last)
			last = casts
			steps += 1
			return false
		end)
		table.sort(busy)
		local c = E.counts
		print(string.format("cost, 12 zombies in a crate yard, target moving, per second: raycasts %.0f, blockcasts %.0f (%.0f studs swept), paths %.1f, MoveTo %.0f, animation changes %.1f; casts in one step: p99 %d, worst %d",
			c.Raycast / 60, (c.Blockcast or 0) / 60, (c.BlockcastStuds or 0) / 60, (c.ComputeAsync or 0) / 60, c.MoveTo / 60, (c.MotionChange or 0) / 60, busy[math.ceil(#busy * 0.99)], worst))
		world()
		p = E.addPlayer("P", V.new(-40, 23, -70))
		pack(12, function(i) return V.new(-60 + i * 9, 3.2, if i % 2 == 0 then -10 else -110) end)
		E.pathExists = false
		E.onSlice = function(dt) t += dt local k = (t * 12) % 160 E.movePlayer(p, V.new(if k < 80 then k - 40 else 120 - k, 23, -70)) end
		E.counts = {}
		run(30)
		local left = 0
		for _, m in E.live do if m.alive then left += 1 end end
		print(string.format("cost, target moving where no route leads: paths %.1f per second, %d of 12 zombies left after 30 s", (E.counts.ComputeAsync or 0) / 30, left))
	end
	check("no AI errors in the last world", #E.warnings == 0, E.warnings[1])
	print(string.format("%d checks, %d failed", ran, failed))
end
