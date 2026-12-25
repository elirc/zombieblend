--!nonstrict
-- MM_Economy.Doors (owner: 03). ARCHITECTURE.md section 7, brief item 5.

local Interact = require(script.Parent:WaitForChild("Interact"))
local EconomyConfig = require(game:GetService("ReplicatedStorage"):WaitForChild("MM_Economy"):WaitForChild("EconomyConfig"))
local Points = require(script.Parent:WaitForChild("Points"))

local Doors = {}

local fixtures = {}

function Doors.setOpen(entry, open: boolean)
	local fixture = entry.fixture
	fixture:SetAttribute("Open", open)
	Interact.setShown(entry.blocker, not open)
	entry.prompt.Enabled = not open
	local state = Interact.state()
	local zone = fixture:GetAttribute("UnlocksZone")
	if state and zone then
		state:SetAttribute("Zone_" .. zone, open)
	end
end

function Doors.onTriggered(entry, player)
	Interact.transact(player, entry.prompt, function()
		local fixture = entry.fixture
		if fixture:GetAttribute("Open") then
			return
		end
		local cost = fixture:GetAttribute("Cost")
		if not Points.TrySpend(player, cost, "Door") then
			Interact.deny(player, "NotEnoughPoints", cost)
			return
		end
		Doors.setOpen(entry, true)
		local doorId = fixture:GetAttribute("DoorId") or fixture.Name
		Interact.purchased(player, "Door", doorId, cost)
		Interact.notifyAll("DoorOpened", { doorId = doorId, by = player })
	end)
end

function Doors.bind(fixture: Instance)
	local cost = fixture:GetAttribute("Cost")
	assert(type(cost) == "number", "door has no Cost attribute")
	local blocker = fixture:FindFirstChild("Blocker") or fixture:WaitForChild("Blocker", 5)
	assert(blocker, "door has no Blocker model")
	local entry = { fixture = fixture, blocker = Interact.capture(blocker) }
	entry.prompt = Interact.makePrompt(Interact.promptPart(fixture), {
		Name = "OpenPrompt",
		ActionText = "Open " .. (fixture:GetAttribute("DisplayName") or "Gate"),
		ObjectText = EconomyConfig.priceText(cost),
	})
	entry.prompt.Triggered:Connect(function(player)
		Doors.onTriggered(entry, player)
	end)
	fixtures[fixture] = entry
	return entry
end

function Doors.reset()
	for _, entry in fixtures do
		Doors.setOpen(entry, false)
	end
end

function Doors.Start()
	Interact.bindTagged("MM_Door", Doors.bind)
	Interact.onNewGame(Doors.reset)
end

return Doors
