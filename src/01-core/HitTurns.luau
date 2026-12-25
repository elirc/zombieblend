--!strict
-- HitTurns: paces melee hits on each player, whoever deals them. Hits on one player land at least
-- ZombieConfig.HitGrace apart, and whoever has waited longest for that player goes next.
-- Every melee enemy must use this. Rules and an example for new enemies: src/01-core/REPORT.md.
-- Every time passed in must come from os.clock().

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ZombieConfig = require(ReplicatedStorage.MM_Core.ZombieConfig)

local HitTurns = {}

type Entry = {
	owner: any,
	ticket: number, -- lower: has waited longer
	windup: number,
	askedAt: number,
	strikeAt: number?, -- booked landing time; nil while still waiting for a turn
	fixed: boolean, -- an area attack: it lands at strikeAt or not at all
	plannedAt: number, -- used inside Ask only
}
type Queue = { hitAt: number, entries: { Entry } } -- entries are in ticket order

local GRACE = ZombieConfig.HitGrace
local PACE = GRACE + 0.03 -- what the next blow aims for; this sets how fast a pack downs a player
local SPACING = PACE + 0.1 -- between bookings, because a hit lands up to a server step or two after its time
local EARLY = 0.1 -- a wind-up may start this much too soon, so that it does not miss its time by one step
local LAPSE = 0.5 -- an attacker not heard from for this long loses its place; longer than the worst server hitch seen
local EPSILON = 1e-6

local queues: { [Player]: Queue } = {}
local lastTicket = 0

local function getQueue(player: Player): Queue
	local queue = queues[player]
	if not queue then
		queue = { hitAt = -math.huge, entries = {} }
		queues[player] = queue
	end
	return queue
end

local function find(queue: Queue, owner: any): (Entry?, number)
	for index, entry in queue.entries do
		if entry.owner == owner then
			return entry, index
		end
	end
	return nil, 0
end

local function join(queue: Queue, owner: any, windup: number, now: number): Entry
	lastTicket += 1
	local entry: Entry = {
		owner = owner,
		ticket = lastTicket,
		windup = windup,
		askedAt = now,
		strikeAt = nil,
		fixed = false,
		plannedAt = 0,
	}
	table.insert(queue.entries, entry)
	return entry
end

local function dropLapsed(queue: Queue, now: number)
	local entries = queue.entries
	for index = #entries, 1, -1 do
		local entry = entries[index]
		if now > (entry.strikeAt or entry.askedAt) + LAPSE then
			table.remove(entries, index)
		end
	end
end

-- The earliest time from which this attacker can land without coming too close to the last hit, to a booking, or
-- to the time planned for somebody who has waited longer. A booking by somebody who joined later gives way, since
-- that attacker can hold its blow; an area attack cannot, so nobody may get in its way.
local function earliest(queue: Queue, entry: Entry, from: number): number
	local at = math.max(from, queue.hitAt + PACE)
	local entries = queue.entries
	local index = 1
	while index <= #entries do
		local other = entries[index]
		index += 1
		local older = other.ticket < entry.ticket
		local taken = other.strikeAt or (if older then other.plannedAt else nil)
		if taken and other ~= entry then
			local before = if older or other.fixed then SPACING else 0
			if at > taken - before + EPSILON and at < taken + SPACING - EPSILON then
				at = taken + SPACING
				index = 1 -- the new time may be too close to one checked before
			end
		end
	end
	return at
end

-- Call every step while this attacker is ready, in reach and sees the player. nil: keep waiting. A time: start the
-- wind-up now, and land the blow at that time (the wind-up, or slightly more, from now).
-- An attacker that stops asking loses its place after LAPSE seconds, or at once with Finish.
function HitTurns.Ask(player: Player, owner: any, windup: number, now: number): number?
	local queue = getQueue(player)
	dropLapsed(queue, now)
	local mine = find(queue, owner) or join(queue, owner, windup, now)
	if mine.strikeAt then
		return mine.strikeAt
	end
	local latest = now + windup + math.max(EARLY, now - mine.askedAt) -- by the next step it would be too late
	mine.askedAt = now
	mine.windup = windup

	-- Everybody who has waited longer and is at least as quick lands first, one GRACE apart. Most calls end here.
	local ahead = 0
	for _, entry in queue.entries do
		if entry == mine then
			break
		elseif not entry.strikeAt and entry.windup <= windup then
			ahead += 1
			if now + ahead * GRACE > latest then
				return nil
			end
		end
	end
	for _, entry in queue.entries do
		if entry == mine then
			break
		elseif not entry.strikeAt then
			entry.plannedAt = earliest(queue, entry, now + entry.windup)
		end
	end
	local strikeAt = earliest(queue, mine, now + windup)
	if strikeAt > latest then
		return nil
	end
	mine.strikeAt = strikeAt
	return strikeAt
end

-- For an attack that hits everybody in an area at strikeAt: call it for every player it may reach, when the wind-up
-- starts. Other attackers then keep clear of that time.
function HitTurns.Reserve(player: Player, owner: any, strikeAt: number, now: number)
	local queue = getQueue(player)
	local mine = find(queue, owner) or join(queue, owner, strikeAt - now, now)
	mine.strikeAt = strikeAt
	mine.fixed = true
end

-- Call right before dealing damage. nil: the hit counts, deal the damage now. A time: not yet. A single blow holds
-- until then and tries again. An area attack does no damage to this player, and full damage to the others.
function HitTurns.Land(player: Player, owner: any, now: number): number?
	local queue = getQueue(player)
	local mine, index = find(queue, owner)
	local retryAt: number? = if now < queue.hitAt + GRACE then queue.hitAt + GRACE else nil
	if not (mine and mine.fixed) then
		for _, other in queue.entries do
			local strikeAt = other.strikeAt
			if strikeAt and other ~= mine and now <= strikeAt + LAPSE then
				if other.fixed and strikeAt - now < GRACE then
					retryAt = math.max(retryAt or 0, strikeAt + GRACE)
				elseif not other.fixed and strikeAt <= now and not (mine and mine.ticket < other.ticket) then
					retryAt = math.max(retryAt or 0, now) -- its blow is due as well, and it has waited longer
				end
			end
		end
	end
	if retryAt then
		if mine then
			mine.strikeAt = retryAt
		end
		return retryAt
	end
	queue.hitAt = now
	if mine then
		table.remove(queue.entries, index)
	end
	return nil
end

-- Gives up this attacker's place with every player. Call it when a blow misses, when the attacker dies, leaves reach
-- or changes target, and after every area attack.
function HitTurns.Finish(owner: any)
	for _, queue in queues do
		local _, index = find(queue, owner)
		if index > 0 then
			table.remove(queue.entries, index)
		end
	end
end

-- For players who leave.
function HitTurns.Forget(player: Player)
	queues[player] = nil
end

-- Clears what attackers and players left behind. ZombieAI calls it once a second.
function HitTurns.Sweep(now: number)
	for player, queue in queues do
		dropLapsed(queue, now)
		if #queue.entries == 0 and now >= queue.hitAt + GRACE then
			queues[player] = nil
		end
	end
end

return HitTurns
