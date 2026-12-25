-- Who gets to hit whom: the real ZombieAI and HitTurns together with dogs and a boss, which run the example code
-- from REPORT.md. Run with run.py; see engine.luau for what is simulated.
return function(E, SOURCES, SEED: number)
	local V, C = E.V, E.C
	local ran, failed = 0, 0
	local function check(name, ok, detail)
		ran += 1
		if not ok then failed += 1 end
		print((if ok then "PASS " else "FAIL ") .. name .. (if detail then " - " .. detail else ""))
	end
	local function median(list) table.sort(list) return if #list > 0 then list[math.ceil(#list / 2)] else 0 / 0 end
	local OPEN = V.new(0, 3, -60)
	local LAPSE = 0.5
	local WINDUP = { zombie = 0.35, dog = 0.8, boss = 1.5 }

	E.hooks.distance = function(enemy, target) return (enemy.position - target.root.Position).Magnitude end
	E.hooks.canHit = function(enemy, target) return not enemy.away and target.humanoid.Health > 0 and E.hooks.distance(enemy, target) <= enemy.reach end
	E.hooks.play = function() end
	local sources = table.clone(SOURCES)
	sources.HitTurns = sources.HitTurns:gsub("\nreturn HitTurns%s*$", "\nHitTurns.queues = queues\nreturn HitTurns\n")
	sources.Example = "local distance, canHit, play = hooks.distance, hooks.canHit, hooks.play\n" .. SOURCES.Example .. "\nreturn { stepBite = stepBite, stepSlam = stepSlam }"

	-- options: players, zombies, dogs, bosses, order, late, slamWindup, jump (the boss books without queueing)
	local function fight(options)
		E.reset()
		E.onSlice = nil
		E.requeued = 0
		local used = table.clone(sources)
		local changed
		used.Example, changed = sources.Example:gsub("SLAM_RADIUS = 60, 1.5, 3, 12", "SLAM_RADIUS = " .. (options.damage or 60) .. ", " .. (options.windup or 1.5) .. ", 3, 12")
		assert(changed == 1, "the example's slam numbers moved")
		local req = E.load(used)
		local AI, Turns, Example = req("ZombieAI"), req("HitTurns"), req("Example")
		AI.SetRequeueHandler(function() E.requeued += 1 end)
		local gate = E.barricade("T", V.new(0, 0, 0), V.new(0, 0, -1), 0)
		local log = { waits = {}, hits = {}, held = {}, downs = {}, gap = math.huge, inversions = 0, slams = 0, slamHits = 0, slamCaught = 0, longestQueue = 0, worst = -math.huge, lost = 0, blows = 0, late = 0 }
		for _, kind in { "zombie", "dog", "boss" } do log.waits[kind], log.hits[kind], log.held[kind] = 0, 0, 0 end
		local measuring, acting = false, "zombie"

		-- Watch the module from outside: who asked when, and in which order blows land.
		local asked, turn = {}, 0 -- player -> owner -> { at, turn, kind }
		local real = { Ask = Turns.Ask, Land = Turns.Land, Finish = Turns.Finish, Reserve = Turns.Reserve }
		function Turns.Ask(player, owner, windup, now)
			local list = asked[player] or {}
			asked[player] = list
			if not list[owner] or (not list[owner].booked and now - list[owner].seen > LAPSE) then
				turn += 1
				local ahead = 0
				for _, other in list do if other.booked or now - other.seen <= LAPSE then ahead += 1 end end
				list[owner] = { at = now, turn = turn, kind = acting, ahead = ahead, slams = 0, lost = log.lost }
				log.longestQueue = math.max(log.longestQueue, ahead + 1)
			end
			list[owner].seen = now
			local strikeAt = real.Ask(player, owner, windup, now)
			local mine = list[owner]
			if not mine.booked and measuring then
				local wait = now - mine.at
				log.waits[acting] = math.max(log.waits[acting], wait)
				if strikeAt then log.worst = math.max(log.worst, wait - (log.lost - mine.lost) - (0.93 * mine.ahead + 1.9 * (mine.slams + 1))) end
			end
			if strikeAt then mine.booked = strikeAt end
			return strikeAt
		end
		function Turns.Land(player, owner, now)
			local retryAt = real.Land(player, owner, now)
			local list = asked[player] or {}
			local mine = list[owner]
			if not retryAt and mine then
				for other, entry in list do
					-- A quicker attacker may fill a gap before a slower one that asked first. Never the other way round.
					if WINDUP[entry.kind] <= WINDUP[mine.kind] and entry.turn < mine.turn and (entry.booked or now - entry.seen < 0.3) then log.inversions += 1 end
				end
				if measuring then
					log.held[mine.kind] = math.max(log.held[mine.kind], now - mine.booked)
					log.blows += 1
					if now - mine.booked > 0.4 then log.late += 1 end
				end
				list[owner] = nil
			end
			return retryAt
		end
		function Turns.Reserve(player, owner, strikeAt, now)
			for other, entry in asked[player] or {} do if other ~= owner then entry.slams += 1 end end
			real.Reserve(player, owner, strikeAt, now)
		end
		function Turns.Finish(owner)
			for _, list in asked do list[owner] = nil end
			real.Finish(owner)
		end

		local state = {}
		for i = 1, options.players do
			local p = E.addPlayer("P" .. i, OPEN + (if options.players == 1 then V.new() else V.new(if i % 2 == 0 then 4 else -4, 0, if i <= 2 then 4 else -4)))
			p.immortal = true
			state[p] = { last = nil, first = nil }
			function p.humanoid:TakeDamage(n)
				local s = state[p]
				if measuring then
					log.hits[acting] += 1
					if s.last then log.gap = math.min(log.gap, E.now - s.last) end
					s.first = s.first or E.now
				end
				s.last = E.now
				p.humanoid.Health -= n
				if p.humanoid.Health <= 0 then -- counts as going down, and starts over at once
					if s.first then table.insert(log.downs, E.now - s.first) end
					s.first = nil
					p.humanoid.Health = 100
				end
			end
		end
		for _ = 1, options.zombies do
			local a = math.random() * 2 * math.pi
			E.addZombie(AI, gate, V.new(0, 3.2, -6), if math.random() < 0.5 then 7 else 13)
		end
		for _, p in E.players do p.attrs.LifeState = "Spectating" end
		for _ = 1, 20 do E.tick(AI, 0.05) end
		for _, z in E.live do local a = math.random() * 2 * math.pi z.root.CFrame = C.new(OPEN + V.new(math.cos(a) * 14, 0.2, math.sin(a) * 14)) end
		for _, p in E.players do p.attrs.LifeState = "Alive" end

		local dogs, bosses = {}, {}
		for i = 1, options.dogs do
			local p = E.players[(i - 1) % options.players + 1]
			table.insert(dogs, { position = p.root.Position + V.new(3, 0, 0), victim = p, reach = 6, readyAt = E.now + math.random() * 2 })
		end
		for i = 1, options.bosses or 1 do table.insert(bosses, { position = OPEN, reach = 12, readyAt = E.now + math.random() * 2, slams = i }) end
		local PlayerStates = req("PlayerStates")
		local function targetOf(p) for _, t in PlayerStates.GetTargets() do if t.player == p then return t end end return nil end
		local steps = 0
		local acts = {
			zombies = function() acting = "zombie" AI.Step(E.now) end,
			dogs = function()
				acting = "dog"
				if options.order == "dogs on a slower clock" and steps % 3 ~= 0 then return end
				for _, dog in dogs do if not dog.dead then Example.stepBite(dog, targetOf(dog.victim), E.now) end end
			end,
			boss = function()
				acting = "boss"
				for _, boss in bosses do
					local due = boss.strikeAt and E.now >= boss.strikeAt
					local before = log.hits.boss
					if options.jump and not boss.strikeAt and E.now >= boss.readyAt then
						boss.strikeAt = E.now + (options.windup or 1.5)
						for _, t in PlayerStates.GetTargets() do Turns.Reserve(t.player, boss, boss.strikeAt, E.now) end
					end
					Example.stepSlam(boss, targetOf(E.players[boss.slams % #E.players + 1]), E.now)
					if due then
						boss.slams += 1
						if measuring then log.slams += 1 log.slamCaught += #PlayerStates.GetTargets() log.slamHits += log.hits.boss - before end
					end
				end
			end,
		}
		local orders = {
			["zombies, dogs, boss"] = { "zombies", "dogs", "boss" }, ["boss, dogs, zombies"] = { "boss", "dogs", "zombies" },
			["dogs, zombies, boss"] = { "dogs", "zombies", "boss" }, ["dogs on a slower clock"] = { "zombies", "dogs", "boss" },
		}
		local function step(dt)
			E.tick({ Step = function()
				steps += 1
				local order = orders[options.order]
				if not order then
					order = { "zombies", "dogs", "boss" }
					for i = 3, 2, -1 do local j = math.random(i) order[i], order[j] = order[j], order[i] end
					for i = #dogs, 2, -1 do local j = math.random(i) dogs[i], dogs[j] = dogs[j], dogs[i] end
				end
				for _, name in order do acts[name]() end
				if options.each then options.each(log, dogs, bosses, Turns, state) end
			end }, dt)
		end
		local function run(seconds)
			local stop = E.now + seconds
			while E.now < stop do
				local hitch = options.late and math.random() < 0.04
				if hitch then log.lost += 0.341 end
				step(if hitch then 0.341 else 0.05 + math.random() * 0.017)
			end
		end
		run(6)
		for p, s in state do p.humanoid.Health, s.first, s.last = 100, nil, nil end
		measuring = true
		run(options.seconds or 90)
		log.seconds = options.seconds or 90
		log.Turns, log.run, log.dogs, log.bosses, log.asked = Turns, run, dogs, bosses, asked
		return log
	end

	local ORDERS = { "zombies, dogs, boss", "boss, dogs, zombies", "dogs, zombies, boss", "random every step", "dogs on a slower clock" }
	math.randomseed(21 + SEED)
	print("1 to 4 dogs, 1 boss, 5 step orders per row. Wait: from being ready until the swing starts, longest in seconds. Hits: per minute.")
	print("players zombies | longest wait zombie   dog  boss | hits zombie   dog  boss | shortest gap | 100 to 0, median (fastest) | slams that hit | longest queue")
	local all = { gap = math.huge, inversions = 0, hitchInversions = 0, slowInversions = 0, missed = 0, requeued = 0, fastest = math.huge, starved = 0, worst = -math.huge, steady = { blows = 0, late = 0, held = 0 }, hitches = { blows = 0, late = 0, held = 0 } }
	local byOrder = {}
	for players = 1, 4 do
		for _, zombies in { 6, 12, 24 } do
			local row = { waits = { zombie = 0, dog = 0, boss = 0 }, hits = { zombie = 0, dog = 0, boss = 0 }, downs = {}, gap = math.huge, time = 0, slamHits = 0, slamCaught = 0, queue = 0 }
			for dogs = 1, 4 do
				for _, order in ORDERS do
					local log = fight({ players = players, zombies = zombies, dogs = dogs, order = order, late = dogs % 2 == 0 })
					local share = byOrder[order] or { zombie = 0, dog = 0, boss = 0 }
					byOrder[order] = share
					for kind, wait in log.waits do
						row.waits[kind] = math.max(row.waits[kind], wait)
						row.hits[kind] += log.hits[kind]
						share[kind] += log.hits[kind]
						if log.hits[kind] == 0 then all.starved += 1 end
					end
					for _, d in log.downs do table.insert(row.downs, d) end
					row.gap = math.min(row.gap, log.gap)
					row.time += log.seconds / 60
					row.slamHits += log.slamHits
					row.slamCaught += log.slamCaught
					row.queue = math.max(row.queue, log.longestQueue)
					if dogs % 2 == 0 then
						all.hitchInversions += log.inversions
					elseif order == "dogs on a slower clock" then
						all.slowInversions += log.inversions
					else
						all.inversions += log.inversions
					end
					all.worst = math.max(all.worst, log.worst)
					local group = if dogs % 2 == 0 then all.hitches else all.steady
					group.blows += log.blows
					group.late += log.late
					group.held = math.max(group.held, log.held.zombie, log.held.dog)
					all.requeued += E.requeued
					assert(#E.warnings == 0, E.warnings[1])
				end
			end
			local middle = median(row.downs)
			print(string.format("%7d %7d | %19.1f %5.1f %5.1f | %11.0f %5.0f %5.0f | %12.3f | %14.2f (%.2f) | %d of %d | %d", players, zombies, row.waits.zombie, row.waits.dog, row.waits.boss,
				row.hits.zombie / row.time, row.hits.dog / row.time, row.hits.boss / row.time, row.gap, middle, row.downs[1], row.slamHits, row.slamCaught, row.queue))
			all.gap = math.min(all.gap, row.gap)
			all.fastest = math.min(all.fastest, row.downs[1])
			all.missed += row.slamCaught - row.slamHits
		end
	end
	for order, share in byOrder do print(string.format("order %-24s hits: zombie %d, dog %d, boss %d", order, share.zombie, share.dog, share.boss)) end
	check("mixed packs: hits on a player at least 0.75 s apart", all.gap >= 0.75 - 1e-6, string.format("%.4f", all.gap))
	check("mixed packs: never faster than 1.5 s from 100 to 0", all.fastest >= 1.5 - 1e-6, string.format("%.3f", all.fastest))
	check("mixed packs: every kind lands hits in every one of 240 fights", all.starved == 0, all.starved .. " without")
	check("mixed packs, all stepped every server step: nobody is overtaken by an equal or slower attacker that asked later", all.inversions == 0, all.inversions .. " times")
	-- A blow that is handled late can clash with the slam booked behind it, and a slam cannot be put off.
	print(string.format("     dogs stepped only every 0.15 to 0.2 s: %d times; server hitches of 0.34 s: %d times in %d blows", all.slowInversions, all.hitchInversions, all.hitches.blows))
	check("mixed packs: every slam hits every reserved player", all.missed == 0, all.missed .. " missed")
	check("mixed packs: no zombie re-queued while waiting", all.requeued == 0, all.requeued .. " re-queued")
	check("mixed packs: no wait is longer than the queue ahead and the slams in between allow", all.worst <= 0, string.format("%.2f s to spare", -all.worst))
	for _, group in { { "steady server", all.steady }, { "server with hitches of 0.34 s", all.hitches } } do
		print(string.format("%s: %d of %d blows were put off by more than 0.4 s, at most %.2f s", group[1], group[2].late, group[2].blows, group[2].held))
	end

	-- Wind-ups of 1, 1.5 and 2 s: does the pack go on hitting meanwhile?
	for _, windup in { 1, 1.5, 2 } do
		local during, windups = 0, 0
		local last = nil
		local log = fight({ players = 2, zombies = 12, dogs = 4, order = "random every step", late = true, seconds = 240, windup = windup, each = function(log, _, bosses)
			local others = log.hits.zombie + log.hits.dog
			if bosses[1].strikeAt and not last then last = others windups += 1 elseif last and not bosses[1].strikeAt then during += others - last last = nil end
		end })
		check(string.format("wind-up of %.1f s: every slam hits both players", windup), log.slams > 10 and log.slamHits == log.slamCaught, log.slamHits .. " of " .. log.slamCaught)
		check(string.format("wind-up of %.1f s: gap holds", windup), log.gap >= 0.75 - 1e-6, string.format("%.3f", log.gap))
		print(string.format("     zombies and dogs landed %.1f hits on the two players per wind-up; zombie blows put off by up to %.2f s, dog bites %.2f s", during / math.max(1, windups), log.held.zombie, log.held.dog))
	end

	-- What a boss that books without queueing would change.
	for _, jump in { false, true } do
		for _, case in { { 1, 12 }, { 4, 18 } } do
			local log = fight({ players = case[1], zombies = case[2], dogs = 2, order = "random every step", seconds = 300, jump = jump })
			print(string.format("%s, %d player(s), %d zombies, 2 dogs: %.1f slams per minute, longest zombie wait %.1f s, 100 to 0 median %.2f s, fastest %.2f",
				if jump then "boss skips the queue" else "boss queues", case[1], case[2], log.slams / 5, log.waits.zombie, median(log.downs), log.downs[1]))
		end
	end

	-- Damage: the two hardest hits together must stay under 100.
	for _, damage in { 65, 66 } do
		local log = fight({ players = 1, zombies = 6, dogs = 2, order = "random every step", seconds = 600, damage = damage })
		median(log.downs) -- sorts
		check(string.format("slam of %d next to blows of 34: %s", damage, if damage == 65 then "still 1.5 s from 100 to 0" else "too much, as expected"), (log.downs[1] >= 1.5 - 1e-6) == (damage == 65), string.format("fastest %.2f s", log.downs[1]))
	end

	-- Two bosses: their slams can meet, and then the second one does nothing to that player.
	do
		local log = fight({ players = 4, zombies = 12, dogs = 2, bosses = 2, order = "random every step", late = true, seconds = 240 })
		check("two bosses: the gap still holds", log.gap >= 0.75 - 1e-6, string.format("%.3f", log.gap))
		print(string.format("     %d of %d slam hits landed", log.slamHits, log.slamCaught))
	end

	-- Attackers that vanish without a word, at any moment.
	do
		local worst, stayed, vanished = 0, 0, { waiting = 0, booked = 0 }
		for trial = 1, 60 do
			local log = fight({ players = 1, zombies = 5, dogs = 4, order = "random every step", seconds = 5 })
			local owner = if trial % 3 == 0 then log.bosses[1] else log.dogs[1]
			-- let it reach the state this trial wants
			local wantBooked = trial % 2 == 0
			local inState = false
			for _ = 1, 400 do
				log.run(0.05)
				local entry = nil
				for _, e in log.Turns.queues[E.players[1]].entries do if e.owner == owner then entry = e end end
				if entry and (entry.strikeAt ~= nil) == wantBooked then inState = true break end
			end
			if inState then
				vanished[if wantBooked then "booked" else "waiting"] += 1
				owner.dead = true
				if owner == log.bosses[1] then table.clear(log.bosses) end
				local booked = owner.strikeAt or E.now
				log.gap = math.huge
				local before, longest, lastAt, total, seenAt = log.hits.zombie + log.hits.dog, 0, E.now, 0, E.now
				while E.now < booked + 6 do
					log.run(0.05)
					local hits = log.hits.zombie + log.hits.dog
					for _, e in log.Turns.queues[E.players[1]].entries do if e.owner == owner then seenAt = E.now end end
					if hits > before then before = hits longest = math.max(longest, E.now - lastAt) lastAt = E.now total += 1 end
				end
				worst = math.max(worst, longest)
				stayed = math.max(stayed, seenAt - booked)
				if total < 4 then worst = math.huge end
			end
		end
		check("an attacker that vanishes loses its place 0.5 s after its last call or its booked time", vanished.waiting > 15 and vanished.booked > 15 and stayed <= LAPSE + 0.15, string.format("%.2f s (%d vanished while waiting, %d in a wind-up)", stayed, vanished.waiting, vanished.booked))
		-- Worst case: no room for one more hit before the booked time (0.78 + 0.88), then the lapse, then a zombie's wind-up.
		check("and the others go on hitting", worst <= 0.78 + 0.88 + LAPSE + 0.35 + 0.14, string.format("longest time without a hit %.2f s", worst))
	end

	-- Players who go down, are revived or leave, with dogs and a boss still on them.
	do
		local log = fight({ players = 3, zombies = 9, dogs = 3, order = "random every step", seconds = 5 })
		local a, b = E.players[1], E.players[2]
		check("setup: both players have a queue", log.Turns.queues[a] ~= nil and log.Turns.queues[b] ~= nil)
		a.attrs.LifeState = "Downed"
		local hits = log.hits.zombie + log.hits.dog + log.hits.boss
		local health = a.humanoid.Health
		log.run(2)
		check("a downed player leaves nothing behind", log.Turns.queues[a] == nil and a.humanoid.Health == health)
		a.attrs.LifeState, a.humanoid.Health = "Alive", 100
		log.run(8)
		check("a revived player is attacked again, with a fresh queue", a.humanoid.Health < 100 or #log.downs > 0)
		table.remove(E.players, 2)
		log.Turns.Forget(b)
		log.run(2)
		check("a player who left leaves nothing behind", log.Turns.queues[b] == nil)
		for _, p in E.players do p.attrs.LifeState = "Spectating" end
		log.run(3)
		check("with nobody standing, no queue is left", next(log.Turns.queues) == nil)
	end

	-- Cost, on this computer, in the plain interpreter.
	do
		local req = E.load(sources)
		local Turns = req("HitTurns")
		for _, case in { { "24 zombies", function() return 0.35 end }, { "18 zombies, 4 dogs, 2 bosses", function(i) return if i <= 18 then 0.35 elseif i <= 22 then 0.8 else 1.5 end }, { "24 with wind-ups from 0.35 to 2 s", function() return 0.35 + math.random() * 1.65 end } } do
			local player, attackers, now, spent, worst, calls, steps = {}, {}, 0, 0, 0, 0, 0
			for i = 1, 24 do attackers[i] = { windup = case[2](i), readyAt = 0 } end
			for _ = 1, 20000 do
				now += 0.05
				local from = os.clock()
				for _, a in attackers do
					if a.strikeAt then
						if now >= a.strikeAt then
							calls += 1
							local retryAt = Turns.Land(player, a, now)
							if retryAt then a.strikeAt = retryAt else a.strikeAt = nil a.readyAt = now + 1.2 end
						end
					elseif now >= a.readyAt then
						calls += 1
						a.strikeAt = Turns.Ask(player, a, a.windup, now)
					end
				end
				local took = os.clock() - from
				spent += took steps += 1 worst = math.max(worst, took)
			end
			print(string.format("cost, %s on one player: %.4f ms per step for all of them, %.2f microseconds per call", case[1], spent / steps * 1000, spent / calls * 1e6))
			check("cost is small: " .. case[1], spent / steps < 0.0005, string.format("%.4f ms per step", spent / steps * 1000))
		end
	end
	print(string.format("%d checks, %d failed", ran, failed))
end
