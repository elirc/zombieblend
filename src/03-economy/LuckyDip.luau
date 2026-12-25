--!nonstrict
-- MM_Economy.LuckyDip (owner: 03). ARCHITECTURE.md sections 7 and 8.4, brief item 7.
-- Idle -> Spinning (lid open, preview cycles) -> Ready (buyer may take it) -> Idle.
-- One spin at a time. Every step re-checks dip.spin, so a new game cancels a running spin cleanly.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local EconomyConfig = require(ReplicatedStorage:WaitForChild("MM_Economy"):WaitForChild("EconomyConfig"))
local Interact = require(script.Parent:WaitForChild("Interact"))
local Points = require(script.Parent:WaitForChild("Points"))

local LID_ANGLE = math.rad(70)
local LID_TIME = 0.4
local PREVIEW_NAME = "LuckyDipPreview"

local LuckyDip = {}

LuckyDip.Timing = { Spin = EconomyConfig.LuckyDip.SpinTime, Pickup = EconomyConfig.LuckyDip.PickupTime }
LuckyDip.Random = Random.new()

local fixtures = {}

-- Ids that may come out: in the pool and not already held. Sorted, so a seeded pick repeats.
function LuckyDip.eligible(weapons, held: { string }): { string }
	local ids = {}
	for id, def in weapons do
		if def.InLuckyDip and table.find(held, id) == nil then
			table.insert(ids, id)
		end
	end
	table.sort(ids)
	return ids
end

-- Pauses between preview swaps: fast at first, slowing down, adding up to total seconds.
function LuckyDip.cycleDelays(total: number): { number }
	local delays, weight = {}, 0
	for index = 1, 12 do
		delays[index] = index
		weight += index
	end
	for index, value in delays do
		delays[index] = value / weight * total
	end
	return delays
end

local function heldBy(service, player): { string }
	local ok, loadout = pcall(service.GetLoadout, player)
	return if ok and loadout and loadout.slots then loadout.slots else {}
end

-- Preview -------------------------------------------------------------------------------------

local function clearPreview(dip)
	if dip.preview then
		dip.preview:Destroy()
		dip.preview = nil
	end
end

local function showPreview(dip, weaponId: string)
	clearPreview(dip)
	local folder = ReplicatedStorage:FindFirstChild("MM_Weapons")
	local assets = folder and folder:FindFirstChild("Assets")
	local source = assets and assets:FindFirstChild(weaponId)
	local model
	if source and source:IsA("Model") and source.PrimaryPart then
		model = source:Clone()
	else
		model = Instance.new("Model")
		local brick = Instance.new("Part")
		brick.Name = "Handle"
		brick.Size = Vector3.new(0.4, 0.8, 3)
		brick.Color = Color3.fromRGB(200, 170, 90)
		brick.Parent = model
		model.PrimaryPart = brick
	end
	model.Name = PREVIEW_NAME
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			part.Anchored = true
			part.CanCollide = false
			part.CanQuery = false
			part.CanTouch = false
			part.CastShadow = false
		end
	end
	-- Side-on to the buyer, so the shape reads at a glance.
	model:PivotTo(dip.display * CFrame.Angles(0, math.pi / 2, 0))
	model.Parent = dip.fixture
	dip.preview = model
end

local function setLid(dip, open: boolean)
	local lid = dip.lid
	if lid == nil then
		return
	end
	local goal = if open then dip.lidOpen else dip.lidClosed
	if lid:IsDescendantOf(workspace) then
		TweenService:Create(lid, TweenInfo.new(LID_TIME), { CFrame = goal }):Play()
	else
		lid.CFrame = goal
	end
end

-- Spin ----------------------------------------------------------------------------------------

-- Back to Idle from any state. Also cancels a spin in progress.
function LuckyDip.close(dip)
	dip.spin += 1
	dip.state = "Idle"
	dip.buyer = nil
	dip.weaponId = nil
	clearPreview(dip)
	if dip.takePrompt then
		dip.takePrompt:Destroy()
		dip.takePrompt = nil
	end
	setLid(dip, false)
	dip.prompt.Enabled = true
end

local function present(dip, spin: number, weaponId: string, name: string)
	local buyer = dip.buyer
	dip.state = "Ready"
	dip.weaponId = weaponId
	showPreview(dip, weaponId)
	-- Both prompts use the same key, so only one may be active at a time.
	dip.prompt.Enabled = false
	local take = Interact.makePrompt(dip.prompt.Parent, {
		Name = "TakePrompt",
		ActionText = "Take " .. name,
		ObjectText = "Lucky Dip",
	})
	take:SetAttribute("BuyerId", buyer.UserId) -- MM_EconomyClient hides it from everyone else
	take.Triggered:Connect(function(player)
		LuckyDip.onTake(dip, player)
	end)
	dip.takePrompt = take
	Interact.notify(buyer, "LuckyDipResult", { weaponId = weaponId })

	local waited = 0
	while dip.spin == spin and buyer.Parent ~= nil and (waited < LuckyDip.Timing.Pickup or dip.state == "Taking") do
		waited += task.wait(0.1)
	end
	if dip.spin == spin then
		LuckyDip.close(dip)
	end
end

local function runSpin(dip, spin: number)
	local config, service = Interact.weaponConfig(), Interact.weaponService()
	local buyer = dip.buyer
	setLid(dip, true)
	local pool = LuckyDip.eligible(config.Weapons, heldBy(service, buyer))
	for index, delay in LuckyDip.cycleDelays(LuckyDip.Timing.Spin) do
		showPreview(dip, pool[(index - 1) % #pool + 1])
		task.wait(delay)
		if dip.spin ~= spin then
			return
		elseif buyer.Parent == nil then
			LuckyDip.close(dip)
			return
		end
	end
	-- Decide now, not at the start: the buyer may have bought a wall weapon while it was spinning.
	local final = LuckyDip.eligible(config.Weapons, heldBy(service, buyer))
	if #final > 0 then
		pool = final
	end
	local weaponId = pool[LuckyDip.Random:NextInteger(1, #pool)]
	present(dip, spin, weaponId, config.Weapons[weaponId].Name)
end

function LuckyDip.onTriggered(dip, player)
	Interact.transact(player, dip.prompt, function()
		local config, service = Interact.weaponConfig(), Interact.weaponService()
		if dip.state ~= "Idle" or config == nil or service == nil then
			Interact.deny(player, "Busy")
			return
		end
		if #LuckyDip.eligible(config.Weapons, heldBy(service, player)) == 0 then
			Interact.deny(player, "Busy")
			return
		end
		if dip.state ~= "Idle" then
			Interact.deny(player, "Busy") -- someone else started while WeaponService was answering
			return
		end
		if not Points.TrySpend(player, dip.cost, "LuckyDip") then
			Interact.deny(player, "NotEnoughPoints", dip.cost)
			return
		end
		dip.state = "Spinning"
		dip.buyer = player
		dip.spin += 1
		local spin = dip.spin
		Interact.purchased(player, "LuckyDip", "LuckyDip", dip.cost)
		task.spawn(function()
			local ok, err = pcall(runSpin, dip, spin)
			if not ok then
				warn("[MM_Economy] Lucky Dip spin failed: " .. tostring(err))
				if dip.spin == spin then
					LuckyDip.close(dip)
				end
			end
		end)
	end)
end

function LuckyDip.onTake(dip, player)
	local take = dip.takePrompt
	if take == nil then
		return
	end
	if player ~= dip.buyer then
		Interact.deny(player, "Busy")
		return
	end
	Interact.transact(player, take, function()
		if dip.state ~= "Ready" then
			return
		end
		local spin, weaponId = dip.spin, dip.weaponId
		dip.state = "Taking" -- the pickup time cannot run out during the hand-over
		local service = Interact.weaponService()
		local ran, given = pcall(function()
			if service.HasWeapon(player, weaponId) then
				service.RefillAmmo(player, weaponId) -- bought it from a wall meanwhile
				return true
			end
			return service.GiveWeapon(player, weaponId)
		end)
		if dip.spin ~= spin then
			return
		end
		if ran and given then
			LuckyDip.close(dip)
		else
			dip.state = "Ready" -- may try again until the time is up
			Interact.deny(player, "Busy")
		end
	end)
end

-- Binding -------------------------------------------------------------------------------------

function LuckyDip.bind(fixture: Instance)
	local root = fixture:FindFirstChild("Root") or fixture:WaitForChild("Root", 5)
	assert(root, "Lucky Dip has no Root")
	local point = root:FindFirstChild("DisplayPoint")
	local cost = fixture:GetAttribute("Cost")
	local dip = {
		fixture = fixture,
		cost = if type(cost) == "number" then cost else EconomyConfig.LuckyDip.Cost,
		display = if point then point.WorldCFrame else root.CFrame * CFrame.new(0, 4.5, 0),
		state = "Idle",
		spin = 0,
		buyer = nil,
		weaponId = nil,
		preview = nil,
		takePrompt = nil,
		lid = nil,
	}
	local visual = fixture:FindFirstChild("Visual")
	local lid = visual and visual:FindFirstChild("Lid", true)
	if lid and lid:IsA("BasePart") then
		-- Hinge on the lid's back edge. The depth is measured along the fixture's front axis,
		-- because the lid's own axes may point anywhere.
		local back = -root.CFrame.LookVector
		local localBack = lid.CFrame:VectorToObjectSpace(back)
		local depth = math.abs(localBack.X) * lid.Size.X + math.abs(localBack.Y) * lid.Size.Y + math.abs(localBack.Z) * lid.Size.Z
		dip.lid = lid
		dip.lidClosed = lid.CFrame
		dip.lidOpen = Interact.hinge(lid.CFrame, lid.Position + back * depth / 2, root.CFrame.RightVector, LID_ANGLE)
	else
		Interact.warnOnce("lid", "the Lucky Dip has no Lid part")
	end
	dip.prompt = Interact.makePrompt(Interact.promptPart(fixture), {
		Name = "SpinPrompt",
		ActionText = "Try the Lucky Dip",
		ObjectText = EconomyConfig.priceText(dip.cost),
	})
	dip.prompt.Triggered:Connect(function(player)
		LuckyDip.onTriggered(dip, player)
	end)
	fixtures[fixture] = dip
	return dip
end

function LuckyDip.reset()
	for _, dip in fixtures do
		LuckyDip.close(dip)
	end
end

function LuckyDip.Start()
	Interact.weaponConfig()
	Interact.weaponService()
	Interact.bindTagged("MM_LuckyDip", LuckyDip.bind)
	Interact.onNewGame(LuckyDip.reset)
end

return LuckyDip
