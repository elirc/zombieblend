--!strict
-- ZombieAI: moves every live zombie along the route in ARCHITECTURE.md section 7 from one manager loop.
-- spawn -> barricade Outside -> tear boards -> Inside -> chase and hit the nearest "Alive" player.

local CollectionService = game:GetService("CollectionService")
local PathfindingService = game:GetService("PathfindingService")
local PhysicsService = game:GetService("PhysicsService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")
local Workspace = game:GetService("Workspace")

local ZombieConfig = require(ReplicatedStorage.MM_Core.ZombieConfig)
local HitTurns = require(ServerScriptService.MM_Core.HitTurns)
local PlayerStates = require(ServerScriptService.MM_Core.PlayerStates)
local ZombieService = require(ServerScriptService.MM_Core.ZombieService)
local ZombieVisuals = require(ServerScriptService.MM_Core.ZombieVisuals)

local ZombieAI = {}

type Target = PlayerStates.Target

type Brain = {
	model: Model,
	humanoid: Humanoid,
	root: BasePart,
	tracks: ZombieVisuals.Tracks,
	speed: number,
	state: string,
	stateAt: number,

	barricade: Model,
	barricadeId: string,
	barricadeRoot: BasePart,
	boardPlane: number, -- local Z of the boards; above it a zombie is outside them
	entered: boolean, -- past the boards for good, so repairs no longer matter
	outside: Vector3,
	inside: Vector3,
	spawnPosition: Vector3,
	lane: number, -- sideways offset through the opening
	slot: number?, -- tearing slot held at the barricade
	nextTearAt: number,

	goal: Vector3?,
	goalAt: number,
	target: Player?,
	nextThinkAt: number,
	direct: boolean,
	pathPending: boolean,
	pathFailures: number,
	nextPathAt: number,
	pathAt: number,
	pathGoal: Vector3?,
	waypoints: { PathWaypoint }?,
	waypointIndex: number,

	ringAngle: number?, -- world direction from the target to this zombie's own place beside it
	ringPlayer: Player?, -- whose place that is
	ringFrom: Vector3, -- where the target stood when the place was last checked
	ringSpread: number, -- -1..1: how far round from its line of approach that place is
	ringRadius: number,
	nextPlaceAt: number,
	ringStraight: boolean, -- got stuck: go straight in once, instead of to its own side

	sees: boolean, -- nothing between it and its target, as of its last think
	inTurns: boolean, -- waiting for a turn to hit, or swinging: has an entry in HitTurns
	strikeAt: number,
	swingAgainAt: number, -- when to show the swing once more, after its blow was put off
	cooldownUntil: number,
	progressPosition: Vector3,
	progressAt: number,
	unstickAt: number,
}

-- Zombies walk around obstacles; a route with jumps is only used when there is no other way.
ZombieAI.AgentParameters = {
	AgentRadius = 2,
	AgentHeight = 5,
	AgentCanJump = false,
	AgentCanClimb = false,
	WaypointSpacing = 5,
	Costs = { Water = 20 },
}
local JUMP_PARAMETERS = table.clone(ZombieAI.AgentParameters)
JUMP_PARAMETERS.AgentCanJump = true

local TICK = 0.05
local THINK_INTERVAL = 0.2 -- on average; each think is spread out at random so that zombies do not all think in one step
local FAR_DISTANCE = 40 -- beyond this a zombie thinks half as often
local SPAWN_SECONDS = 0.5
local MOVE_REFRESH = 4 -- Humanoid:MoveTo gives up after 8 s, so repeat it sooner
local MAX_PATHS_PER_TICK = 2
local MAX_PATHS_IN_FLIGHT = 3
local PATH_FULL_RATE_DISTANCE = 40 -- farther zombies refresh their path less often, down to a third as often
local MAX_PATH_BACKOFF = 5
local PATH_MAX_AGE = 4
local DIRECT_RANGE = 60
local DIRECT_MAX_RISE = 1.5
local ATTACK_MAX_RISE = 4.5
local RING_ENGAGE = 9 -- this close, a zombie heads for its own place around the target
local RING_RELEASE = 13
local RING_ARC = math.rad(90)
local RING_RADII = { 2.5, 3.5 } -- both inside ZombieConfig.AttackRange
local RING_SPREADS = { 0, 0.5, -0.5, 1, -1, 0.25, -0.25, 0.75, -0.75 }
local RING_ARRIVE = 0.8 -- must stay above the 0.5 tolerance its moves use, or a zombie stops short and waits
local RING_RECHECK = 3 -- check a place again once the target has moved this far
local PLACE_INTERVAL = 0.4 -- least time between two checks by the same zombie
local MAX_PLACE_CHECKS_PER_TICK = 2 -- when the target moves, the whole pack would check in the same step
local RING_SHARES = { 1, -1, 0.5, -0.5 } -- places to try, as shares of a zombie's own spread
local PLACE_FLOOR = 4.7 -- a zombie's root is 3.2 above the floor; a place may be up to 1.5 lower
local OUTSIDE_DEPTH = 8 -- how far outside an opening a place counts as outside the fence
local PROGRESS_DISTANCE = 3
local UNSTICK_SECONDS = 2
local CLAIM_DISTANCE = 8
local ARRIVE_DISTANCE = 1.5
local DEFAULT_BOARD_PLANE = -0.75 -- only for a barricade without board parts
local BODY_CLEARANCE = 0.8 -- a body this far past the middle of the boards no longer touches them
local OPENING_DEPTH = 1.6 -- local Z below which a zombie stands in the opening: half the frame plus its body
local OPENING_HALF_WIDTH = 3.5
local INSIDE_DEPTH = 3.5
local LANE_WIDTH = 1.5
local WAIT_DISTANCE = 4
local WAIT_SPACING = 2.2
local KILL_HEIGHT = -50
local FILTER_REFRESH = 0.5
local SWEEP_SECONDS = 1

local brains: { Brain } = {}
local slots: { [string]: { [number]: Brain } } = {}
local waitCounts: { [string]: number } = {}
local requeueHandler: (() -> ())? = nil
local pathsStarted = 0
local pathsInFlight = 0
local placeChecks = 0
local rayParams: RaycastParams? = nil
local rayParamsAt = -math.huge
local started = false
local added = 0
local nextSweepAt = -math.huge
local barricadePlanes: { [BasePart]: number } = {} -- board plane of every barricade a zombie has used

local function flatDistance(a: Vector3, b: Vector3): number
	local dx, dz = a.X - b.X, a.Z - b.Z
	return math.sqrt(dx * dx + dz * dz)
end

-- Rays that hit what a zombie would bump into: CanCollide parts, minus zombies, players and player-only clips.
local function getRayParams(now: number): RaycastParams
	local params = rayParams
	if params and now - rayParamsAt < FILTER_REFRESH then
		return params
	end
	if not params then
		params = RaycastParams.new()
		params.RespectCanCollide = true
		params.IgnoreWater = true
	end
	local exclude: { Instance } = { Workspace.MM_Zombies }
	local fx = Workspace:FindFirstChild("MM_Fx")
	if fx then
		table.insert(exclude, fx)
	end
	for _, player in Players:GetPlayers() do
		if player.Character then
			table.insert(exclude, player.Character)
		end
	end
	params.ExcludeInstances = exclude
	params.CollisionGroup = if PhysicsService:IsCollisionGroupRegistered("MM_Zombie") then "MM_Zombie" else "Default"
	rayParams = params
	rayParamsAt = now
	return params
end

local function isLineClear(from: Vector3, to: Vector3, now: number): boolean
	return Workspace:Raycast(from, to - from, getRayParams(now)) == nil
end

-- A body-wide box swept at knee height and up, so low walls and rails count as blocked.
-- The thin ray goes first: it is much cheaper over long distances, and the box ignores anything it already
-- touches at the start, such as a wall someone is leaning on.
local function isWalkClear(from: Vector3, to: Vector3, now: number): boolean
	local delta = to - from
	if delta.Magnitude < 0.5 then
		return true
	end
	if not isLineClear(from, to, now) then
		return false
	end
	local box = CFrame.lookAlong(from - Vector3.new(0, 0.6, 0), delta)
	return Workspace:Blockcast(box, Vector3.new(2, 2.4, 0.5), delta, getRayParams(now)) == nil
end

local function setState(brain: Brain, state: string, now: number)
	if brain.state ~= state then
		brain.state = state
		brain.stateAt = now
		brain.model:SetAttribute("State", state)
	end
end

local function markProgress(brain: Brain, now: number)
	brain.progressPosition = brain.root.Position
	brain.progressAt = now
end

-- tolerance: how far the goal may drift before MoveTo is called again (each call replicates).
local function moveTo(brain: Brain, position: Vector3, now: number, tolerance: number?)
	local goal = brain.goal
	if not goal or (goal - position).Magnitude > (tolerance or 0.5) or now - brain.goalAt > MOVE_REFRESH then
		brain.goal = position
		brain.goalAt = now
		brain.humanoid:MoveTo(position)
	end
end

local function stop(brain: Brain)
	if brain.goal then
		brain.goal = nil
		brain.humanoid:MoveTo(brain.root.Position)
	end
end

local function releaseSlot(brain: Brain)
	local slot = brain.slot
	if slot then
		slots[brain.barricadeId][slot] = nil
		brain.slot = nil
	end
end

local function claimSlot(brain: Brain): boolean
	if brain.slot then
		return true
	end
	local held = slots[brain.barricadeId]
	if not held then
		held = {}
		slots[brain.barricadeId] = held
	end
	for slot = 1, ZombieConfig.MaxTearersPerBarricade do
		if not held[slot] then
			held[slot] = brain
			brain.slot = slot
			return true
		end
	end
	return false
end

local function getBoards(brain: Brain): number
	local boards = brain.barricade:GetAttribute("Boards")
	return if type(boards) == "number" then boards else 0
end

-- Local Z of the middle of the boards, read from the fixture. Positive Z is outside the fence.
function ZombieAI._GetBoardPlane(barricade: Instance): number
	local root = barricade:FindFirstChild("Root")
	local boards = barricade:FindFirstChild("Boards")
	local nearest, farthest = math.huge, -math.huge
	if root and root:IsA("BasePart") and boards then
		for _, board in boards:GetChildren() do
			if board:IsA("BasePart") then
				local offset = root.CFrame:ToObjectSpace(board.CFrame)
				local half = board.Size / 2
				local reach = math.abs(offset.RightVector.Z) * half.X
					+ math.abs(offset.UpVector.Z) * half.Y
					+ math.abs(offset.LookVector.Z) * half.Z
				nearest = math.min(nearest, offset.Z - reach)
				farthest = math.max(farthest, offset.Z + reach)
			end
		end
	end
	return if farthest >= nearest then (nearest + farthest) / 2 else DEFAULT_BOARD_PLANE
end

-- Position in the barricade's frame: Z is positive outside the fence and negative inside.
local function barricadeOffset(brain: Brain): Vector3
	return brain.barricadeRoot.CFrame:PointToObjectSpace(brain.root.Position)
end

local function laneOffset(brain: Brain): Vector3
	local lane = brain.lane
	if brain.slot then
		lane = if brain.slot % 2 == 1 then -LANE_WIDTH else LANE_WIDTH
	end
	return brain.barricadeRoot.CFrame.RightVector * lane
end

local function isNear(brain: Brain, target: Target): boolean
	local from, to = brain.root.Position, target.root.Position
	return flatDistance(from, to) <= ZombieConfig.AttackRange and math.abs(from.Y - to.Y) <= ATTACK_MAX_RISE
end

local function inReach(brain: Brain, target: Target, now: number): boolean
	return isNear(brain, target) and isLineClear(brain.root.Position, target.root.Position, now)
end

local function canHitAnyone(brain: Brain, targets: { Target }, now: number): boolean
	for _, target in targets do
		if inReach(brain, target, now) then
			return true
		end
	end
	return false
end

-- Outside the fence, on the way to the opening.
local function stepToBarricade(brain: Brain, now: number)
	local offset = barricadeOffset(brain)
	local inOpening = math.abs(offset.X) < OPENING_HALF_WIDTH and offset.Z < OPENING_DEPTH
	if inOpening and offset.Z <= brain.boardPlane then
		setState(brain, "Breaching", now) -- pushed in past the boards by a repair
		return
	end

	local distance = flatDistance(brain.root.Position, brain.outside)
	local open = getBoards(brain) <= 0
	if open or (distance < CLAIM_DISTANCE and claimSlot(brain)) then
		local spot = brain.outside + laneOffset(brain)
		if inOpening or flatDistance(brain.root.Position, spot) < ARRIVE_DISTANCE then
			brain.nextTearAt = math.huge
			setState(brain, "Breaching", now)
		else
			moveTo(brain, spot, now)
		end
		return
	end

	-- Both tearing slots are taken: queue on the line back to this zombie's own spawn, which is known walkable.
	local index = waitCounts[brain.barricadeId] or 0
	waitCounts[brain.barricadeId] = index + 1
	local back = brain.spawnPosition - brain.outside
	back = Vector3.new(back.X, 0, back.Z)
	local waitSpot = brain.outside
	if back.Magnitude > 1 then
		waitSpot += back.Unit * math.min(back.Magnitude - 1, WAIT_DISTANCE + WAIT_SPACING * index)
	end
	if flatDistance(brain.root.Position, waitSpot) > ARRIVE_DISTANCE then
		moveTo(brain, waitSpot, now)
	else
		stop(brain)
		markProgress(brain, now)
	end
end

local function tearBoards(brain: Brain, now: number)
	if brain.nextTearAt == math.huge then
		local inward = brain.barricadeRoot.CFrame.LookVector
		brain.root.CFrame = CFrame.lookAlong(brain.root.Position, Vector3.new(inward.X, 0, inward.Z))
		brain.nextTearAt = now + ZombieConfig.BoardTearTime
	elseif now >= brain.nextTearAt then
		brain.barricade:SetAttribute("Boards", math.max(0, getBoards(brain) - 1))
		brain.nextTearAt = now + ZombieConfig.BoardTearTime
		ZombieVisuals.PlayAttack(brain.tracks)
	end
	markProgress(brain, now)
end

-- At the opening: tear boards while there are any in the way, then climb through.
-- Players can repair at any moment, so where the zombie is relative to the boards is checked every step.
local function stepBreaching(brain: Brain, targets: { Target }, now: number)
	local outward = barricadeOffset(brain).Z
	if getBoards(brain) > 0 and outward > brain.boardPlane - BODY_CLEARANCE then
		local inFront = outward > brain.boardPlane
		if claimSlot(brain) then
			tearBoards(brain, now)
		elseif inFront then
			setState(brain, "ToBarricade", now) -- others are tearing: wait in the queue
			return
		end
		if inFront then
			stop(brain)
			return
		end
		-- Otherwise the boards went up around it: it also keeps pushing in.
	else
		brain.nextTearAt = math.huge
	end

	moveTo(brain, brain.inside + laneOffset(brain), now)
	-- A player standing in the way would otherwise plug the opening without ever being hit.
	if outward < -INSIDE_DEPTH or (outward <= OPENING_DEPTH and canHitAnyone(brain, targets, now)) then
		releaseSlot(brain)
		brain.nextThinkAt = now
		setState(brain, "Chasing", now)
	end
end

-- True while a chasing zombie, which stopped in the opening to hit a player, still has to finish climbing in.
local function mustFinishBreach(brain: Brain, targets: { Target }, now: number): boolean
	if brain.entered then
		return false
	end
	local offset = barricadeOffset(brain)
	if offset.Z < -INSIDE_DEPTH or (offset.Z < 0 and math.abs(offset.X) > OPENING_HALF_WIDTH) then
		brain.entered = true
		return false
	end
	return (offset.Z > brain.boardPlane and getBoards(brain) > 0) or not canHitAnyone(brain, targets, now)
end

local function pickTarget(brain: Brain, targets: { Target }): Target?
	local position = brain.root.Position
	local best: Target? = nil
	local bestScore = math.huge
	for _, target in targets do
		local other = target.root.Position
		local score = flatDistance(position, other) + 2 * math.abs(position.Y - other.Y)
		if target.player == brain.target then
			score *= 0.8 -- stick to the current target unless someone is clearly closer
		end
		if score < bestScore then
			best, bestScore = target, score
		end
	end
	return best
end

-- The player may be mid-jump; paths need a point on the ground.
local function groundBelow(position: Vector3, now: number): Vector3
	local hit = Workspace:Raycast(position, Vector3.new(0, -20, 0), getRayParams(now))
	return if hit then hit.Position else position
end

-- Yields. nil when there is no route.
local function computeWaypoints(parameters: { [string]: any }, from: Vector3, to: Vector3): { PathWaypoint }?
	local ok, waypoints = pcall(function()
		local path = PathfindingService:CreatePath(parameters)
		path:ComputeAsync(from, to)
		return if path.Status == Enum.PathStatus.Success then path:GetWaypoints() else nil
	end)
	return if ok then waypoints else nil
end

local function requestPath(brain: Brain, destination: Vector3, now: number)
	if brain.pathPending or now < brain.nextPathAt or pathsStarted >= MAX_PATHS_PER_TICK or pathsInFlight >= MAX_PATHS_IN_FLIGHT then
		return
	end
	local distance = flatDistance(brain.root.Position, destination)
	local age = now - brain.pathAt
	local pathGoal = brain.pathGoal
	if brain.waypoints and pathGoal and age < PATH_MAX_AGE then
		local drift = flatDistance(pathGoal, destination)
		if drift < math.max(3, 0.25 * distance) then
			return
		end
	end

	pathsStarted += 1
	pathsInFlight += 1
	brain.pathPending = true
	brain.nextPathAt = now + ZombieConfig.RepathInterval * math.clamp(distance / PATH_FULL_RATE_DISTANCE, 1, 3)
	task.spawn(function()
		local from, to = brain.root.Position, groundBelow(destination, now)
		local waypoints = computeWaypoints(ZombieAI.AgentParameters, from, to)
		if not waypoints then
			waypoints = computeWaypoints(JUMP_PARAMETERS, from, to)
			-- Two computations, and a search that finds nothing is the slowest kind, so wait longer each time.
			brain.nextPathAt += ZombieConfig.RepathInterval * math.min(brain.pathFailures + 1, MAX_PATH_BACKOFF)
		end
		pathsInFlight -= 1
		brain.pathPending = false
		brain.pathAt = now
		brain.pathGoal = destination
		brain.waypoints = waypoints
		brain.waypointIndex = 2 -- the first waypoint is where the zombie stood
		brain.pathFailures = if waypoints then 0 else brain.pathFailures + 1
	end)
end

-- Walks the current path. False when there is no path left to walk.
local function followPath(brain: Brain, now: number): boolean
	local waypoints = brain.waypoints
	if not waypoints then
		return false
	end
	local position = brain.root.Position
	local reach = math.max(ARRIVE_DISTANCE, brain.speed * 0.12)
	while true do
		local waypoint = waypoints[brain.waypointIndex]
		if not waypoint then
			brain.waypoints = nil
			return false
		end
		if flatDistance(position, waypoint.Position) >= reach then
			moveTo(brain, waypoint.Position, now)
			return true
		end
		brain.waypointIndex += 1
		local nextWaypoint = waypoints[brain.waypointIndex]
		if nextWaypoint and nextWaypoint.Action == Enum.PathWaypointAction.Jump then
			brain.humanoid.Jump = true
		end
	end
end

-- Angle of a zombie's place around its target: to its own side of its line of approach (front), else the other
-- side, else half as far round, else straight in front.
function ZombieAI._PickPlace(front: number, spread: number, isFree: (angle: number) -> boolean): number
	if spread ~= 0 then
		for _, share in RING_SHARES do
			local angle = front + share * spread * RING_ARC
			if isFree(angle) then
				return angle
			end
		end
	end
	return front
end

-- True when a zombie already closer than its radius would have to back away from the target to reach spot.
function ZombieAI._WouldRetreat(from: Vector3, to: Vector3, spot: Vector3, radius: number): boolean
	local distance, step = flatDistance(from, to), flatDistance(from, spot)
	local toward = (spot.X - from.X) * (to.X - from.X) + (spot.Z - from.Z) * (to.Z - from.Z)
	return distance < radius and toward < -0.5 * distance * step
end

local function placeAt(to: Vector3, angle: number, radius: number, height: number): Vector3
	return Vector3.new(to.X + math.cos(angle) * radius, height, to.Z + math.sin(angle) * radius)
end

-- In an opening or outside the fence, where a repair would shut a zombie out. No raycasts.
local function isOutsideFence(spot: Vector3): boolean
	for root, plane in barricadePlanes do
		local offset = root.CFrame:PointToObjectSpace(spot)
		if math.abs(offset.X) < OPENING_HALF_WIDTH + 1 and offset.Z < OUTSIDE_DEPTH and offset.Z > math.min(plane, 0) - BODY_CLEARANCE then
			return true
		end
	end
	return false
end

-- Whether a zombie can stand there and reach the target: inside the fence, nothing in between, floor underneath.
local function isPlaceFree(to: Vector3, spot: Vector3, now: number): boolean
	return not isOutsideFence(spot)
		and isWalkClear(Vector3.new(to.X, spot.Y, to.Z), spot, now)
		and Workspace:Raycast(spot, Vector3.new(0, -PLACE_FLOOR, 0), getRayParams(now)) ~= nil
end

-- This zombie's angle around the target, or nil when it should head straight for the target: still too far away,
-- or no place to be had. The place keeps its world direction while the target stands still.
local function updatePlace(brain: Brain, target: Target, distance: number, now: number): number?
	local from, to = brain.root.Position, target.root.Position
	if brain.ringPlayer ~= target.player or distance > RING_RELEASE then
		brain.ringPlayer = target.player
		brain.ringAngle = nil
	end
	local function spotAt(angle: number): Vector3
		return placeAt(to, angle, brain.ringRadius, from.Y)
	end
	-- The place moves with the target, so it can slide through an opening at any moment.
	local angle = brain.ringAngle
	if angle and isOutsideFence(spotAt(angle)) then
		angle = nil
		brain.ringAngle = nil
	end
	if angle and flatDistance(to, brain.ringFrom) < RING_RECHECK then
		return angle
	elseif not angle and distance >= RING_ENGAGE then
		return nil
	elseif now < brain.nextPlaceAt or placeChecks >= MAX_PLACE_CHECKS_PER_TICK then
		return angle
	end

	placeChecks += 1
	brain.nextPlaceAt = now + PLACE_INTERVAL
	brain.ringFrom = to
	local function isFree(candidate: number): boolean
		return isPlaceFree(to, spotAt(candidate), now)
	end
	local front = math.atan2(from.Z - to.Z, from.X - to.X)
	-- A place that is now on the far side of the target would mean walking through the target.
	if angle and math.cos(angle - front) > -0.1 and isFree(angle) then
		return angle
	end
	local picked: number? = ZombieAI._PickPlace(front, if brain.ringStraight then 0 else brain.ringSpread, isFree)
	if isOutsideFence(spotAt(picked :: number)) then
		picked = nil
	end
	brain.ringStraight = false
	brain.ringAngle = picked
	return picked
end

local function approach(brain: Brain, target: Target, now: number)
	local from, to = brain.root.Position, target.root.Position
	local distance = flatDistance(from, to)
	if not brain.direct then
		brain.ringAngle = nil
		if not followPath(brain, now) and brain.pathFailures >= 2 then
			moveTo(brain, to, now, 2) -- no route: press toward the player; the stuck check re-queues it if that fails
		end
		return
	end

	local spot, tolerance = to, math.max(0.5, distance * 0.08)
	local arrived = distance <= RING_RADII[1]
	-- Zombies do not collide with each other, so without a place of its own each one would stop on the same spot.
	-- One still in an opening goes straight in, because a place beside the target could be outside the fence.
	local angle = if brain.entered then updatePlace(brain, target, distance, now) else nil
	if angle then
		spot, tolerance = placeAt(to, angle, brain.ringRadius, from.Y), 0.5
		arrived = flatDistance(from, spot) <= RING_ARRIVE or ZombieAI._WouldRetreat(from, to, spot, brain.ringRadius)
	end
	if not arrived then
		moveTo(brain, spot, now, tolerance)
		return
	end
	stop(brain)
	local offset = Vector3.new(to.X - from.X, 0, to.Z - from.Z)
	if distance > 0.5 and brain.root.CFrame.LookVector:Dot(offset.Unit) < 0.9 then
		brain.root.CFrame = CFrame.lookAlong(from, offset)
	end
end

local function findTarget(targets: { Target }, player: Player?): Target?
	for _, candidate in targets do
		if candidate.player == player then
			return candidate
		end
	end
	return nil
end

-- Ends its swing or its wait for one, whatever came of it, so that the next attacker can go.
local function endTurn(brain: Brain)
	if brain.inTurns then
		brain.inTurns = false
		HitTurns.Finish(brain)
	end
end

-- Chooses whom to chase, and whether to walk straight there or follow a path.
local function think(brain: Brain, targets: { Target }, now: number)
	brain.nextThinkAt = now + THINK_INTERVAL * (0.75 + 0.5 * math.random())
	local target = pickTarget(brain, targets)
	local player = if target then target.player else nil
	if brain.target ~= player then
		endTurn(brain)
		brain.target = player
	end
	if not target then
		return
	end
	local from, to = brain.root.Position, target.root.Position
	local distance = flatDistance(from, to)
	if distance > FAR_DISTANCE then
		brain.nextThinkAt += THINK_INTERVAL
	end
	brain.direct = math.abs(from.Y - to.Y) < DIRECT_MAX_RISE and distance < DIRECT_RANGE and isWalkClear(from, to, now)
	if brain.direct then
		brain.waypoints = nil
		brain.pathFailures = 0
	else
		requestPath(brain, to, now)
	end
	local near = isNear(brain, target)
	brain.sees = brain.direct or (near and isLineClear(from, to, now))
	if near and (brain.sees or now < brain.cooldownUntil) then
		markProgress(brain, now) -- standing next to the target until its next swing is not stuck
	end
end

local function stepChasing(brain: Brain, targets: { Target }, now: number)
	if mustFinishBreach(brain, targets, now) then
		endTurn(brain)
		setState(brain, "Breaching", now)
		return
	end
	if now >= brain.nextThinkAt then
		think(brain, targets, now)
	end
	local target = findTarget(targets, brain.target)
	if not target then
		endTurn(brain)
		brain.target = nil
		brain.waypoints = nil
		stop(brain)
		markProgress(brain, now) -- nobody to chase
		return
	end

	if now >= brain.cooldownUntil and brain.sees and isNear(brain, target) then
		brain.inTurns = true
		local strikeAt = HitTurns.Ask(target.player, brain, ZombieConfig.AttackWindup, now)
		if strikeAt then
			brain.strikeAt = strikeAt
			brain.swingAgainAt = math.huge
			brain.direct = true
			ZombieVisuals.PlayAttack(brain.tracks)
			setState(brain, "Attacking", now)
			return
		end
	else
		endTurn(brain)
	end
	approach(brain, target, now)
end

local function stepAttacking(brain: Brain, targets: { Target }, now: number)
	local target = findTarget(targets, brain.target)
	if target then
		approach(brain, target, now)
	end
	if now < brain.strikeAt then
		if now >= brain.swingAgainAt then
			brain.swingAgainAt = math.huge
			ZombieVisuals.PlayAttack(brain.tracks)
		end
		return
	end
	-- Health can hit 0 earlier in this same tick, before LifeState changes.
	if target and target.humanoid.Health > 0 and PlayerStates.Get(target.player) == "Alive" and inReach(brain, target, now) then
		local retryAt = HitTurns.Land(target.player, brain, now)
		if retryAt then
			local swingAt = retryAt - ZombieConfig.AttackWindup
			brain.strikeAt = retryAt
			brain.swingAgainAt = if swingAt > now then swingAt else math.huge
			return
		end
		target.humanoid:TakeDamage(ZombieConfig.AttackDamage)
	end
	endTurn(brain)
	brain.cooldownUntil = now + ZombieConfig.AttackCooldown
	markProgress(brain, now)
	setState(brain, "Chasing", now)
end

local function updateMotion(brain: Brain)
	local velocity = brain.root.AssemblyLinearVelocity
	local speed = math.sqrt(velocity.X * velocity.X + velocity.Z * velocity.Z)
	-- Two thresholds, because every change of animation is sent to all clients.
	if speed < (if brain.tracks.motion == "Idle" then 1.5 else 0.6) then
		ZombieVisuals.SetMotion(brain.tracks, "Idle", 0)
	else
		ZombieVisuals.SetMotion(brain.tracks, if brain.speed > ZombieConfig.Speeds.Walk then "Run" else "Walk", speed)
	end
end

local function requeue(brain: Brain)
	ZombieService._Discard(brain.model)
	if requeueHandler then
		requeueHandler()
	end
end

-- Returns false when the zombie must be removed and re-queued.
local function stepBrain(brain: Brain, targets: { Target }, now: number): boolean
	local position = brain.root.Position
	if not brain.model:IsDescendantOf(Workspace) or position.Y < KILL_HEIGHT then
		return false
	end

	if brain.state == "Spawning" then
		if now - brain.stateAt >= SPAWN_SECONDS then
			setState(brain, "ToBarricade", now)
		end
	elseif brain.state == "ToBarricade" then
		stepToBarricade(brain, now)
	elseif brain.state == "Breaching" then
		stepBreaching(brain, targets, now)
	elseif brain.state == "Chasing" then
		stepChasing(brain, targets, now)
	elseif brain.state == "Attacking" then
		stepAttacking(brain, targets, now)
	end
	updateMotion(brain)

	if flatDistance(position, brain.progressPosition) > PROGRESS_DISTANCE then
		markProgress(brain, now)
	end
	local idle = now - brain.progressAt
	if idle >= ZombieConfig.StuckSeconds then
		return false
	elseif idle >= UNSTICK_SECONDS and brain.state == "Chasing" and now >= brain.unstickAt then
		brain.unstickAt = now + UNSTICK_SECONDS
		brain.waypoints = nil
		brain.ringAngle = nil -- its place beside the target may be out of reach: go straight in this once
		brain.ringStraight = true
		brain.humanoid.Jump = true
	end
	return true
end

-- Starts driving a spawned, registered zombie. barricade must have Root with Inside and Outside attachments,
-- and its boards as parts in a Boards folder.
function ZombieAI.Add(model: Model, humanoid: Humanoid, root: BasePart, speed: number, barricade: Model, spawnPosition: Vector3, now: number)
	local barricadeRoot = barricade:FindFirstChild("Root") :: BasePart
	local boardPlane = ZombieAI._GetBoardPlane(barricade)
	barricadePlanes[barricadeRoot] = boardPlane
	humanoid.WalkSpeed = speed
	added += 1
	table.insert(brains, {
		model = model,
		humanoid = humanoid,
		root = root,
		tracks = ZombieVisuals.LoadTracks(model, humanoid),
		speed = speed,
		state = "Spawning",
		stateAt = now,
		barricade = barricade,
		barricadeId = tostring(barricade:GetAttribute("BarricadeId")),
		barricadeRoot = barricadeRoot,
		boardPlane = boardPlane,
		entered = false,
		outside = (barricadeRoot:FindFirstChild("Outside") :: Attachment).WorldPosition,
		inside = (barricadeRoot:FindFirstChild("Inside") :: Attachment).WorldPosition,
		spawnPosition = spawnPosition,
		lane = (math.random() * 2 - 1) * LANE_WIDTH,
		slot = nil,
		nextTearAt = math.huge,
		goal = nil,
		goalAt = 0,
		target = nil,
		nextThinkAt = 0,
		direct = false,
		pathPending = false,
		pathFailures = 0,
		nextPathAt = 0,
		pathAt = 0,
		pathGoal = nil,
		waypoints = nil,
		waypointIndex = 1,
		ringAngle = nil,
		ringPlayer = nil,
		ringFrom = root.Position,
		ringSpread = RING_SPREADS[added % #RING_SPREADS + 1],
		ringRadius = RING_RADII[added % #RING_RADII + 1],
		nextPlaceAt = 0,
		ringStraight = false,
		sees = false,
		inTurns = false,
		strikeAt = 0,
		swingAgainAt = math.huge,
		cooldownUntil = 0,
		progressPosition = root.Position,
		progressAt = now,
		unstickAt = 0,
	})
	model:SetAttribute("State", "Spawning")
end

-- Zombies still outside the fence at this barricade.
function ZombieAI.CountAtBarricade(barricadeId: string): number
	local count = 0
	for _, brain in brains do
		if brain.barricadeId == barricadeId and brain.state ~= "Chasing" and brain.state ~= "Attacking" then
			count += 1
		end
	end
	return count
end

-- Called once for every zombie the AI had to remove, so the round still spawns its full count.
function ZombieAI.SetRequeueHandler(handler: () -> ())
	requeueHandler = handler
end

-- One pass over every zombie. now is any steadily increasing clock in seconds.
function ZombieAI.Step(now: number)
	pathsStarted = 0
	placeChecks = 0
	table.clear(waitCounts)
	if now >= nextSweepAt then
		nextSweepAt = now + SWEEP_SECONDS
		HitTurns.Sweep(now)
	end
	local targets = PlayerStates.GetTargets()
	local index = 1
	while index <= #brains do
		local brain = brains[index]
		local keep = false
		if ZombieService._IsAlive(brain.model) then
			local ok, result = pcall(stepBrain, brain, targets, now)
			if not ok then
				warn("[MM_Core] Zombie AI error, re-queueing it: " .. tostring(result))
			end
			keep = ok and result
			if not keep then
				requeue(brain)
			end
		end
		if keep then
			index += 1
		else
			endTurn(brain)
			releaseSlot(brain)
			table.remove(brains, index)
		end
	end
end

-- The first path request builds the navigation mesh, which took over 4 s in Edit mode.
-- Ask for one now so that the first zombie does not stand still waiting for it.
local function warmUpPathfinding()
	local from = CollectionService:GetTagged("MM_ZombieSpawn")[1]
	local to = CollectionService:GetTagged("MM_PlayerSpawn")[1]
	if from and to and from:IsA("BasePart") and to:IsA("BasePart") then
		pcall(function()
			PathfindingService:CreatePath(ZombieAI.AgentParameters):ComputeAsync(from.Position, to.Position)
		end)
	end
end

function ZombieAI.Start()
	if started then
		return
	end
	started = true
	Players.PlayerRemoving:Connect(HitTurns.Forget)
	task.spawn(warmUpPathfinding)
	task.spawn(function()
		while true do
			ZombieAI.Step(os.clock())
			task.wait(TICK)
		end
	end)
end

return ZombieAI
