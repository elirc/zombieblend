--!strict
-- MM_WeaponsClient.Input
-- The only place that touches InputActions. Rename or rebind here and nothing else changes.

local UserInputService = game:GetService("UserInputService")

local ACTIONS = { "Fire", "Aim", "Reload", "SwitchWeapon", "Melee", "Sprint" }

local Input = {}

local actions: { [string]: InputAction } = {}
local handlers: { [string]: { () -> () } } = {}

local function isTyping(): boolean
	return UserInputService:GetFocusedTextBox() ~= nil
end

function Input.Start(context: Instance)
	for _, name in ACTIONS do
		local action = context:WaitForChild(name, 10)
		if action and action:IsA("InputAction") then
			actions[name] = action
			action.Pressed:Connect(function()
				if isTyping() then
					return
				end
				for _, handler in handlers[name] or {} do
					handler()
				end
			end)
		else
			warn("[MM_Weapons] Missing input action: " .. name)
		end
	end
end

function Input.OnPressed(name: string, handler: () -> ())
	local list = handlers[name] or {}
	table.insert(list, handler)
	handlers[name] = list
end

function Input.IsDown(name: string): boolean
	local action = actions[name]
	return action ~= nil and action:GetState() == true and not isTyping()
end

-- Optional touch controls: buttons in MM_HUD.Touch named like the actions become bindings.
local function bindTouchButtons(hud: Instance)
	local touch = hud:WaitForChild("Touch", 5)
	if not touch then
		return
	end
	for name, action in actions do
		local button = touch:FindFirstChild(name, true)
		if button and button:IsA("GuiButton") then
			local binding = action:FindFirstChild("TouchBinding") :: InputBinding?
			if not binding then
				local created = Instance.new("InputBinding")
				created.Name = "TouchBinding"
				created.Parent = action
				binding = created
			end
			(binding :: InputBinding).UIButton = button
		end
	end
end

function Input.WatchTouchButtons(playerGui: Instance)
	playerGui.ChildAdded:Connect(function(child)
		if child.Name == "MM_HUD" then
			bindTouchButtons(child)
		end
	end)
	local hud = playerGui:FindFirstChild("MM_HUD")
	if hud then
		task.spawn(bindTouchButtons, hud)
	end
end

return Input
