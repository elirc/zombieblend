--!nonstrict
-- MM_Economy.Barricades (owner: 03). ARCHITECTURE.md section 7, brief item 4.
-- Shows Board<i> for i <= Boards whoever changed Boards, and lets players repair for points.
--
-- Repairing goes on while the button stays down. The prompt's own hold earns the first board
-- (Triggered); TriggerEnded, which Roblox fires on release, ends the job. In between, the server's
-- clock adds the boards and re-checks the player every frame.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local EconomyConfig = require(ReplicatedStorage:WaitForChild("MM_Economy"):WaitForChild("EconomyConfig"))
local Interact = require(script.Parent:WaitForChild("Interact"))
local Points = require(script.Parent:WaitForChild("Points"))

local REPAIR_TIME = 0.9 -- seconds per board
local TRIGGER_TOLERANCE = 0.8 -- a client-timed hold may arrive slightly early on the server clock

local Barricades = {}
Barricades.now = os.clock -- tests replace this

local fixtures = {}
local jobs = {} -- [player] = { entry, nextAt }: who is still holding the button, and when their next board is due
local lastBoardAt = setmetatable({}, { __mode = "k" }) -- [player] = time; caps the rate however often a client triggers
local earned = setmetatable({}, { __mode = "k" }) -- [player] = { key = "<game>:<round>", points = n }

-- Points for one more board, given what the player already earned from repairs this round.
function Barricades.repairPayout(earnedThisRound: number): number
	return math.clamp(EconomyConfig.RepairPointsCapPerRound - earnedThisRound, 0, EconomyConfig.Points.Repair)
end

local function maxBoards(fixture: Instance): number
	return fixture:GetAttribute("MaxBoards") or 6
end

function Barricades.refresh(entry)
	local boards = entry.fixture:GetAttribute("Boards") or 0
	for index, board in entry.boards do
		local shown = index <= boards
		if board.shown ~= shown then
			board.shown = shown
			Interact.setShown(board.parts, shown)
			board.part.CanCollide = shown
		end
	end
	entry.prompt.Enabled = boards < maxBoards(entry.fixture)
end

local function addBoard(entry, player, now: number)
	local fixture = entry.fixture
	local boards = fixture:GetAttribute("Boards") or 0
	if boards >= maxBoards(fixture) then
		return
	end
	fixture:SetAttribute("Boards", boards + 1)
	lastBoardAt[player] = now

	local key = Interact.gameId() .. ":" .. tostring(Interact.coreAttribute("Round") or 0)
	local tally = earned[player]
	if tally == nil or tally.key ~= key then
		tally = { key = key, points = 0 }
		earned[player] = tally
	end
	local payout = Barricades.repairPayout(tally.points)
	tally.points += payout
	Points.Add(player, payout, "Repair")
end

function Barricades.bind(fixture: Instance)
	local folder = fixture:FindFirstChild("Boards") or fixture:WaitForChild("Boards", 5)
	assert(folder, "barricade has no Boards folder")
	local entry = { fixture = fixture, boards = {} }
	for index = 1, maxBoards(fixture) do
		local part = folder:FindFirstChild("Board" .. index)
		if part and part:IsA("BasePart") then
			entry.boards[index] = { part = part, parts = Interact.capture(part), shown = nil }
		else
			Interact.warnOnce("board" .. fixture.Name, fixture.Name .. " is missing Board" .. index)
		end
	end
	entry.prompt = Interact.makePrompt(Interact.promptPart(fixture), {
		Name = "RepairPrompt",
		ActionText = "Repair",
		ObjectText = "Barricade",
		HoldDuration = REPAIR_TIME,
	})
	entry.prompt.Triggered:Connect(function(player)
		Barricades.onTriggered(entry, player)
	end)
	entry.prompt.TriggerEnded:Connect(function(player)
		Barricades.onTriggerEnded(entry, player)
	end)
	fixture:GetAttributeChangedSignal("Boards"):Connect(function()
		Barricades.refresh(entry)
	end)
	fixtures[fixture] = entry
	Barricades.refresh(entry)
	return entry
end

function Barricades.onTriggered(entry, player)
	Interact.transact(player, entry.prompt, function()
		local now = Barricades.now()
		local nextAt = (lastBoardAt[player] or -math.huge) + REPAIR_TIME
		if now >= nextAt - REPAIR_TIME * (1 - TRIGGER_TOLERANCE) then
			addBoard(entry, player, now)
			nextAt = now + REPAIR_TIME
		end
		jobs[player] = { entry = entry, nextAt = nextAt }
	end)
end

function Barricades.onTriggerEnded(entry, player)
	local job = jobs[player]
	if job and job.entry == entry then
		jobs[player] = nil
	end
end

-- Every frame: adds the boards that are due and ends the jobs of players who may no longer repair.
-- A full barricade ends them too, because refresh has disabled its prompt.
function Barricades.step()
	local now = Barricades.now()
	for player, job in jobs do
		if not Interact.check(player, job.entry.prompt) then
			jobs[player] = nil
		elseif now >= job.nextAt then
			addBoard(job.entry, player, now)
			job.nextAt = now + REPAIR_TIME
		end
	end
end

function Barricades.reset()
	table.clear(jobs)
	for fixture, entry in fixtures do
		fixture:SetAttribute("Boards", maxBoards(fixture))
		Barricades.refresh(entry)
	end
end

function Barricades.Start()
	Interact.bindTagged("MM_Barricade", Barricades.bind)
	Interact.onNewGame(Barricades.reset)
	RunService.Heartbeat:Connect(Barricades.step)
end

return Barricades
