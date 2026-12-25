--!nonstrict
-- MM_Economy.Power (owner: 03). ARCHITECTURE.md section 7, brief item 9.

local TweenService = game:GetService("TweenService")

local Interact = require(script.Parent:WaitForChild("Interact"))

local LEVER_ANGLE = math.rad(-100) -- top of the lever comes down toward the user
local LEVER_TIME = 0.35

local Power = {}

local fixtures = {}

function Power.setOn(on: boolean)
	local state = Interact.state()
	if state then
		state:SetAttribute("PowerOn", on)
	end
	for _, entry in fixtures do
		entry.prompt.Enabled = not on
		if entry.lever then
			local goal = if on then entry.leverOn else entry.leverOff
			if entry.lever:IsDescendantOf(workspace) then
				TweenService:Create(entry.lever, TweenInfo.new(LEVER_TIME), { CFrame = goal }):Play()
			else
				entry.lever.CFrame = goal
			end
		end
	end
end

function Power.onTriggered(entry, player)
	Interact.transact(player, entry.prompt, function()
		local state = Interact.state()
		if state and state:GetAttribute("PowerOn") then
			return
		end
		Power.setOn(true)
		Interact.notifyAll("PowerOn", { by = player })
	end)
end

function Power.bind(fixture: Instance)
	local entry = { fixture = fixture }
	local visual = fixture:FindFirstChild("Visual")
	local lever = visual and visual:FindFirstChild("Lever", true)
	if lever and lever:IsA("BasePart") then
		local front = fixture:FindFirstChild("Root")
		local axis = if front then front.CFrame.RightVector else lever.CFrame.RightVector
		local hinge = lever.Position - Vector3.yAxis * lever.Size.Y / 2
		entry.lever = lever
		entry.leverOff = lever.CFrame
		entry.leverOn = Interact.hinge(lever.CFrame, hinge, axis, LEVER_ANGLE)
	else
		Interact.warnOnce("lever", "the power switch has no Lever part")
	end
	entry.prompt = Interact.makePrompt(Interact.promptPart(fixture), {
		Name = "PowerPrompt",
		ActionText = "Turn on the power",
		ObjectText = "Free",
	})
	entry.prompt.Triggered:Connect(function(player)
		Power.onTriggered(entry, player)
	end)
	fixtures[fixture] = entry
	return entry
end

function Power.reset()
	Power.setOn(false)
end

function Power.Start()
	Interact.bindTagged("MM_PowerSwitch", Power.bind)
	Interact.onNewGame(Power.reset)
end

return Power
