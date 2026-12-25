--!nonstrict
-- MM_EconomyClient (owner: 03). Presentation only; the server decides everything.
--  * spectator camera while LifeState is "Spectating" (or before the first spawn)
--  * no prompts while not Alive, which also hides a downed player's own revive prompt
--  * per-player prompt text: ammo price, solo price, owned, needs power
--  * shorter revive ring for owners of Second Act; Lucky Dip prize prompt for its buyer only
--  * the menu's Reset button counts as falling out of the world
--  * other players' downed pose

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local StarterGui = game:GetService("StarterGui")

local REFRESH_TIME = 0.25
local DOWNED_CAMERA_OFFSET = Vector3.new(0, -2, 0)

local player = Players.LocalPlayer
local economy = ReplicatedStorage:WaitForChild("MM_Economy")
local DownedPose = require(economy:WaitForChild("DownedPose"))
local EconomyConfig = require(economy:WaitForChild("EconomyConfig"))
local state = economy:WaitForChild("State")

local weaponConfig = nil
task.spawn(function()
	local folder = ReplicatedStorage:WaitForChild("MM_Weapons", 30)
	local module = folder and folder:WaitForChild("WeaponConfig", 30)
	local ok, result = pcall(require, module)
	if ok then
		weaponConfig = result
	end
end)

local function lifeState(): string?
	return player:GetAttribute("LifeState")
end

local function localHumanoid(): Humanoid?
	local character = player.Character
	return character and character:FindFirstChildOfClass("Humanoid")
end

-- Camera ---------------------------------------------------------------------------------------

local spectating = false

local function updateCamera()
	local camera = workspace.CurrentCamera
	if camera == nil then
		return
	end
	local current = lifeState()
	if current == "Spectating" or (current == nil and player.Character == nil) then
		local view = CollectionService:GetTagged("MM_SpectatorCam")[1]
		if view then
			spectating = true
			camera.CameraType = Enum.CameraType.Scriptable
			camera.CFrame = view.CFrame
		end
	elseif spectating then
		local humanoid = localHumanoid()
		if humanoid then
			spectating = false
			camera.CameraType = Enum.CameraType.Custom
			camera.CameraSubject = humanoid
		end
	end
end

local lowered = false
local function updateDownedView()
	local down = DownedPose.isDown(lifeState())
	local humanoid = localHumanoid()
	if humanoid and down ~= lowered then
		lowered = down
		humanoid.CameraOffset = if down then DOWNED_CAMERA_OFFSET else Vector3.zero
	end
end

RunService.PreSimulation:Connect(function()
	DownedPose.step(Players:GetPlayers(), player, os.clock())
end)

-- Character ------------------------------------------------------------------------------------

-- The client runs its own character's state machine, so it needs the same "never die" switch.
local function onCharacterAdded(character: Model)
	lowered = false
	local humanoid = character:WaitForChild("Humanoid", 10)
	if humanoid then
		humanoid:SetStateEnabled(Enum.HumanoidStateType.Dead, false)
		humanoid.BreakJointsOnDeath = false
	end
	updateCamera()
end

-- With Dead disabled the default reset would only empty the local health bar. Dropping out of the
-- world instead reaches the server through normal character physics: PlayerLife bleeds the player out.
local resetRequested = Instance.new("BindableEvent")
resetRequested.Event:Connect(function()
	local character = player.Character
	if character and lifeState() ~= "Spectating" then
		local position = character:GetPivot().Position
		character:PivotTo(CFrame.new(position.X, workspace.FallenPartsDestroyHeight + 15, position.Z))
	end
end)
task.spawn(function()
	for _ = 1, 20 do
		local ok = pcall(StarterGui.SetCore, StarterGui, "ResetButtonCallback", resetRequested)
		if ok then
			return
		end
		task.wait(1)
	end
	warn("[MM_Economy] could not replace the Reset button")
end)

-- Prompts --------------------------------------------------------------------------------------

local function setText(prompt: ProximityPrompt, action: string, object: string)
	if prompt.ActionText ~= action then
		prompt.ActionText = action
	end
	if prompt.ObjectText ~= object then
		prompt.ObjectText = object
	end
end

local function promptIn(fixture: Instance, name: string): ProximityPrompt?
	local part = fixture:FindFirstChild("PromptPart")
	return part and part:FindFirstChild(name)
end

local function isSolo(): boolean
	local count = 0
	for _, other in Players:GetPlayers() do
		if other:GetAttribute("LifeState") ~= nil then
			count += 1
		end
	end
	return count <= 1
end

local function updateWallBuys()
	if weaponConfig == nil then
		return
	end
	for _, fixture in CollectionService:GetTagged("MM_WallBuy") do
		local id = fixture:GetAttribute("WeaponId")
		local def = weaponConfig.Weapons[id]
		local prompt = promptIn(fixture, "BuyPrompt")
		if prompt and def and def.Cost then
			if player:GetAttribute("Weapon1") == id or player:GetAttribute("Weapon2") == id then
				setText(prompt, "Buy ammo", EconomyConfig.priceText(EconomyConfig.ammoCost(def.Cost)))
			else
				setText(prompt, "Buy " .. def.Name, EconomyConfig.priceText(def.Cost))
			end
		end
	end
end

local function updatePerks()
	local solo = isSolo()
	for _, fixture in CollectionService:GetTagged("MM_PerkMachine") do
		local id = fixture:GetAttribute("PerkId")
		local def = EconomyConfig.Perks[id]
		local prompt = promptIn(fixture, "PerkPrompt")
		if prompt and def then
			local text
			if player:GetAttribute("Perk_" .. id) then
				text = "Owned"
			elseif def.NeedsPower and not state:GetAttribute("PowerOn") then
				text = "Needs power"
			else
				text = EconomyConfig.priceText(EconomyConfig.perkCost(id, solo) :: number)
			end
			setText(prompt, "Buy " .. def.Name, text)
		end
	end
end

local function updateLuckyDip()
	for _, fixture in CollectionService:GetTagged("MM_LuckyDip") do
		local take = promptIn(fixture, "TakePrompt")
		if take and take.Enabled and take:GetAttribute("BuyerId") ~= player.UserId then
			take.Enabled = false
		end
	end
end

local function updateRevivePrompts()
	local duration = if player:GetAttribute("Perk_SecondAct")
		then EconomyConfig.Life.FastReviveTime
		else EconomyConfig.Life.ReviveTime
	for _, other in Players:GetPlayers() do
		local root = other.Character and other.Character:FindFirstChild("HumanoidRootPart")
		local prompt = root and root:FindFirstChild("RevivePrompt")
		if prompt then
			if other == player then
				prompt.Enabled = false
			elseif prompt.HoldDuration ~= duration then
				prompt.HoldDuration = duration
			end
		end
	end
end

local function refresh()
	ProximityPromptService.Enabled = lifeState() == "Alive"
	updateCamera()
	updateDownedView()
	updateWallBuys()
	updatePerks()
	updateLuckyDip()
	updateRevivePrompts()
end

player.CharacterAdded:Connect(onCharacterAdded)
if player.Character then
	task.spawn(onCharacterAdded, player.Character)
end
player:GetAttributeChangedSignal("LifeState"):Connect(refresh)
workspace:GetPropertyChangedSignal("CurrentCamera"):Connect(updateCamera)

while true do
	refresh()
	task.wait(REFRESH_TIME)
end
