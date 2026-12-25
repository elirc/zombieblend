--!strict
-- MM_UIClient.HudController: reads published game state and feeds HudView. Sends nothing to the server.
-- Any other builder's piece may be missing or late; the element that uses it then keeps its default.
local CollectionService = game:GetService("CollectionService")
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local StarterGui = game:GetService("StarterGui")
local UserInputService = game:GetService("UserInputService")

local UI = ReplicatedStorage:WaitForChild("MM_UI")
local Format = require(UI:WaitForChild("Format"))
local HudView = require(UI:WaitForChild("HudView"))
local Theme = require(UI:WaitForChild("Theme"))
local Await = require(script.Parent.Await)

local HudController = {}

local HELP_RANGE = 12 -- studs; a standing teammate this close can reach the revive prompt
local TICK = 0.1

local player = Players.LocalPlayer

-- Other owners' values as last seen. nil = not published yet.
local game_: { phase: any, round: any, endsAt: any, resetAt: number } = { phase = nil, round = nil, endsAt = nil, resetAt = os.clock() }
local perks: { [string]: any } = Theme.Perks
local weapons: { [string]: any } = {}
local life = { BleedOut = 30, SelfReviveTime = 6 }

local function attribute(instance: Instance, name: string): any
	return instance:GetAttribute(name)
end

local function number(instance: Instance, name: string): number
	local value = instance:GetAttribute(name)
	return if type(value) == "number" then value else 0
end

-- Runs fn once per frame at most, however many changes ask for it.
local function coalesce(fn: () -> ()): () -> ()
	local queued = false
	return function()
		if not queued then
			queued = true
			task.defer(function()
				queued = false
				fn()
			end)
		end
	end
end

local function hideCoreGui()
	for _, item in { Enum.CoreGuiType.Health, Enum.CoreGuiType.Backpack, Enum.CoreGuiType.EmotesMenu } do
		task.spawn(function()
			for _ = 1, 20 do
				if pcall(StarterGui.SetCoreGuiEnabled, StarterGui, item, false) then
					return
				end
				task.wait(0.5)
			end
			warn("[MM_UI] could not hide the default " .. item.Name .. " interface")
		end)
	end
end

local function bindLayout(view: HudView.View, gui: ScreenGui)
	local function relayout()
		local camera = workspace.CurrentCamera
		local size = gui.AbsoluteSize
		if size.X < 50 or size.Y < 50 then
			return
		end
		local viewport = if camera then camera.ViewportSize else size
		-- The crosshair must sit on the middle of the 3D view, which device cutouts can shift from ours.
		local shift = Vector2.zero
		if viewport ~= size then
			local inset = GuiService:GetGuiInset()
			shift = viewport / 2 - (gui.AbsolutePosition + inset + size / 2)
			if math.abs(shift.X) > 100 or math.abs(shift.Y) > 100 then
				shift = Vector2.zero
			end
		end
		view:layout(size, UserInputService.PreferredInput == Enum.PreferredInput.Touch, shift, viewport)
	end
	local queue = coalesce(relayout)
	local cameraConnection: RBXScriptConnection? = nil
	local function watchCamera()
		if cameraConnection then
			cameraConnection:Disconnect()
			cameraConnection = nil
		end
		local camera = workspace.CurrentCamera
		if camera then
			cameraConnection = camera:GetPropertyChangedSignal("ViewportSize"):Connect(queue)
		end
		queue()
	end
	gui:GetPropertyChangedSignal("AbsoluteSize"):Connect(queue)
	UserInputService:GetPropertyChangedSignal("PreferredInput"):Connect(queue)
	workspace:GetPropertyChangedSignal("CurrentCamera"):Connect(watchCamera)
	relayout()
	watchCamera()
end

local function bindRound(view: HudView.View, onPhase: () -> ())
	Await.path(ReplicatedStorage, { "MM_Core", "State" }, function(state)
		Await.attribute(state, "GameId", function()
			game_.resetAt = os.clock()
		end)
		Await.attribute(state, "PhaseEndsAt", function(value)
			game_.endsAt = value
		end)
		local first = true
		Await.attribute(state, "Round", function(value)
			local before = game_.round
			game_.round = value
			view:setRound(value)
			if not first and type(value) == "number" and value > 0 and value ~= before then
				view:roundFlourish()
			end
			first = false
		end)
		Await.attribute(state, "Phase", function(value)
			game_.phase = value
			onPhase()
		end)
	end)
	view:setPower(false)
	Await.path(ReplicatedStorage, { "MM_Economy", "State" }, function(state)
		Await.attribute(state, "PowerOn", function(on)
			view:setPower(on == true)
		end)
	end)
end

local function bindPerks(view: HudView.View)
	local function show(id: string)
		local def = perks[id] or Theme.Perks[id]
		view:setPerk(id, attribute(player, "Perk_" .. id) == true, def and def.Color)
	end
	for _, id in Theme.PerkOrder do
		Await.attribute(player, "Perk_" .. id, function()
			show(id)
		end)
	end
	Await.module(ReplicatedStorage, { "MM_Economy", "EconomyConfig" }, function(config)
		perks = config.Perks or perks
		local times = config.Life or {}
		life.BleedOut = times.BleedOut or life.BleedOut
		life.SelfReviveTime = times.SelfReviveTime or life.SelfReviveTime
		for _, id in Theme.PerkOrder do
			show(id)
		end
	end)
end

-- Weapon panel, reload hint, crosshair and hit markers. Returns a function that refreshes the crosshair.
local function bindWeapon(view: HudView.View): () -> ()
	local state: Instance? = nil
	local reload: any = nil

	local function glyph(): string
		local binding = reload and reload.PreferredBinding
		if not binding then
			return ""
		end
		local key = binding.KeyCode
		local ok, text = pcall(UserInputService.GetStringForKeyCode, UserInputService, key)
		return Format.glyph(if ok then text else nil, key.Name)
	end
	local refreshAmmo = coalesce(function()
		if not state then
			view:setAmmo({ name = nil, mag = nil, magSize = nil, reserve = nil, reloading = nil }, nil)
			return
		end
		local id = attribute(state, "WeaponId")
		local armed = type(id) == "string" and id ~= ""
		view:setAmmo({
			name = attribute(state, "WeaponName"),
			mag = if armed then attribute(state, "Mag") else nil,
			magSize = attribute(state, "MagSize"),
			reserve = if armed then attribute(state, "Reserve") else nil,
			reloading = attribute(state, "Reloading"),
		}, glyph())
	end)
	local refreshCrosshair = coalesce(function()
		local lifeState = attribute(player, "LifeState")
		local visible = (lifeState == nil or lifeState == "Alive") and game_.phase ~= "GameOver"
		local spread: any = nil
		if state then
			spread = attribute(state, "SpreadDegrees")
			visible = visible and attribute(state, "Aiming") ~= true and attribute(state, "Sprinting") ~= true
		end
		local camera = workspace.CurrentCamera
		local fov = if camera then camera.FieldOfView else 70
		local height = if camera then camera.ViewportSize.Y else 720
		view:setCrosshair(visible, Format.crosshairGap(spread, fov, height))
	end)

	refreshAmmo()
	refreshCrosshair()
	Await.module(ReplicatedStorage, { "MM_Weapons", "WeaponConfig" }, function(config)
		weapons = config.Weapons or weapons
	end)
	Await.path(ReplicatedStorage, { "MM_Weapons", "ClientState" }, function(found)
		state = found
		for _, name in { "WeaponId", "WeaponName", "Mag", "MagSize", "Reserve", "Reloading" } do
			Await.attribute(found, name, refreshAmmo)
		end
		for _, name in { "SpreadDegrees", "Aiming", "Sprinting" } do
			Await.attribute(found, name, refreshCrosshair)
		end
	end)
	Await.path(ReplicatedStorage, { "MM_Weapons", "Inputs", "PlayContext", "Reload" }, function(action)
		reload = action
		action:GetPropertyChangedSignal("PreferredBinding"):Connect(refreshAmmo)
		UserInputService:GetPropertyChangedSignal("PreferredInput"):Connect(refreshAmmo)
		refreshAmmo()
	end)
	local onHit = Await.mergeHits(function(headshot, killed)
		view:hit(headshot, killed)
	end)
	Await.path(ReplicatedStorage, { "MM_Weapons", "ClientEvents", "WeaponEvent" }, function(event)
		event.Event:Connect(function(name: any, data: any)
			local d: any = if type(data) == "table" then data else {}
			if name == "Hit" then
				onHit(d)
			elseif name == "ReloadStart" then
				local def = weapons[d.weaponId]
				view:reloadProgress(d.duration or (def and def.ReloadTime) or 2)
			end
		end)
	end)
	return refreshCrosshair
end

-- Teammates with a LifeState, in a fixed order so nobody's row jumps around.
local function teammates(): { Player }
	local list = {}
	for _, other in Players:GetPlayers() do
		if other ~= player and attribute(other, "LifeState") ~= nil then
			table.insert(list, other)
		end
	end
	table.sort(list, function(a, b)
		return a.UserId < b.UserId
	end)
	return list
end

local function bindPoints(view: HudView.View)
	local last: number? = nil
	Await.attribute(player, "Points", function(value)
		local before = last
		last = if type(value) == "number" then value else nil
		view:setLocalPoints(player.DisplayName, last)
		-- A new game's reset to the starting points is not a gain.
		if before and last and last ~= before and os.clock() - game_.resetAt > 1.5 then
			view:gain(last - before)
		end
	end)

	local refresh = coalesce(function()
		local list = teammates()
		for slot = 1, 3 do
			local other = list[slot]
			view:setTeammate(slot, if other
				then {
					name = other.DisplayName,
					points = number(other, "Points"),
					state = attribute(other, "LifeState"),
					color = Theme.PlayerColors[slot + 1],
				}
				else nil)
		end
	end)
	local function added(other: Player)
		if other ~= player then
			Await.attribute(other, "Points", refresh)
			Await.attribute(other, "LifeState", refresh)
		end
	end
	Players.PlayerAdded:Connect(added)
	Players.PlayerRemoving:Connect(function()
		task.defer(refresh)
	end)
	for _, other in Players:GetPlayers() do
		added(other)
	end
	refresh()
end

local function bindToasts(view: HudView.View)
	local look: Format.Lookup = {
		perk = function(id)
			local def = perks[id] or Theme.Perks[id]
			return if def then def.Name else "Perk"
		end,
		weapon = function(id)
			local def = weapons[id]
			return if def then def.Name else "weapon"
		end,
		door = function(id)
			for _, door in CollectionService:GetTagged("MM_Door") do
				if door:GetAttribute("DoorId") == id then
					return tostring(door:GetAttribute("DisplayName") or "The gate")
				end
			end
			return "The gate"
		end,
		player = function(who)
			return if typeof(who) == "Instance" and who:IsA("Player") then who.DisplayName else "A teammate"
		end,
		isLocal = function(who)
			return who == player
		end,
	}
	Await.path(ReplicatedStorage, { "MM_Economy", "Remotes", "Notify" }, function(notify)
		notify.OnClientEvent:Connect(function(kind: any, data: any)
			local toast = Format.toast(kind, data, look)
			if toast then
				view:toast(toast.text, toast.tone)
			end
		end)
	end)
end

local function bindHealth(view: HudView.View): () -> ()
	local health: number?, maxHealth: number? = nil, nil
	local function refresh()
		local state = attribute(player, "LifeState")
		if state == "Downed" or state == "SelfReviving" then
			view:setVignette(0.8, false)
		elseif state == "Spectating" or health == nil then
			view:setVignette(0, false)
		else
			view:setVignette(Format.vignette(health, maxHealth), Format.isLowHealth(health, maxHealth))
		end
	end
	Await.health(player, function(now, max, before)
		health, maxHealth = now, max
		refresh()
		if now and before and now < before - 0.5 and attribute(player, "LifeState") ~= "Spectating" then
			view:flashHurt()
		end
	end)
	return refresh
end

local function rootPart(who: Player): BasePart?
	local character = who.Character
	return character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
end

-- Name of a standing teammate within reach of the local player, if any; and whether anyone is standing at all.
local function helper(): (string?, boolean)
	local mine = rootPart(player)
	local standing = false
	for _, other in teammates() do
		if attribute(other, "LifeState") == "Alive" then
			standing = true
			local root = rootPart(other)
			if mine and root and (root.Position - mine.Position).Magnitude <= HELP_RANGE then
				return other.DisplayName, true
			end
		end
	end
	return nil, standing
end

local function scoreRows(): { HudView.ScoreRow }
	local rows = {}
	local list = teammates()
	table.insert(list, 1, player)
	for _, who in list do
		table.insert(rows, {
			name = who.DisplayName,
			points = number(who, "Points"),
			kills = number(who, "Kills"),
			headshots = number(who, "Headshots"),
			downs = number(who, "Downs"),
			revives = number(who, "Revives"),
		})
	end
	table.sort(rows, function(a, b)
		return a.kills > b.kills
	end)
	return rows
end

-- Billboards over downed teammates, kept in PlayerGui and pointed at the current character.
local function newMarkers(playerGui: Instance): (now: number) -> ()
	local template = UI:WaitForChild("DownedMarker", 10) :: BillboardGui?
	local markers: { [Player]: any } = {}
	Players.PlayerRemoving:Connect(function(other)
		if markers[other] then
			markers[other]:Destroy()
			markers[other] = nil
		end
	end)
	return function(now)
		for _, other in Players:GetPlayers() do
			local state = attribute(other, "LifeState")
			local down = other ~= player and state == "Downed" and game_.phase ~= "GameOver"
			local root = if down then rootPart(other) else nil
			local marker = markers[other]
			if root and not marker and template then
				marker = template:Clone()
				marker.PlayerName.Text = other.DisplayName
				marker.Parent = playerGui
				markers[other] = marker
			end
			if marker then
				marker.Adornee = root
				marker.Enabled = root ~= nil
				if root then
					local left = Format.secondsLeft(attribute(other, "DownedEndsAt"), now)
					marker.Bar.Fill.Size = UDim2.fromScale(math.clamp(left / life.BleedOut, 0, 1), 1)
				end
			end
		end
	end
end

-- Roblox's camera scripts lock the mouse in first person but never touch the icon, so this is its only writer.
-- On the game-over screen the panel's Modal button also unlocks the mouse.
local function updatePointer()
	local camera = workspace.CurrentCamera
	local firstPerson = camera ~= nil
		and camera.CameraType == Enum.CameraType.Custom
		and player.CameraMode == Enum.CameraMode.LockFirstPerson
	local show = not Format.hidesPointer(attribute(player, "LifeState"), game_.phase, firstPerson, GuiService.MenuIsOpen)
	if UserInputService.MouseIconEnabled ~= show then
		UserInputService.MouseIconEnabled = show
	end
end

local function run(playerGui: Instance, gui: ScreenGui)
	gui.Enabled = true
	local view = HudView.new(gui)
	bindLayout(view, gui)

	local selfReviveAt = os.clock()
	local refreshVignette = bindHealth(view)
	local refreshCrosshair = bindWeapon(view)
	local updateMarkers = newMarkers(playerGui)

	-- Everything that depends on the phase or the player's life state.
	local function refreshState()
		local state = attribute(player, "LifeState")
		local over = game_.phase == "GameOver"
		local down = state == "Downed" or state == "SelfReviving"
		view:setPlayable((state == nil or state == "Alive") and not over)
		view:setSpectating(state == "Spectating" and not over, "You're back in when this round ends")
		view:setGameOver(over, game_.round, if over then scoreRows() else nil)
		view:setShade(if over then 0.35 elseif down then 0.7 else 1)
		if over or not down then
			view:setDowned(nil)
		end
		refreshCrosshair()
		refreshVignette()
	end

	bindRound(view, refreshState)
	bindPerks(view)
	bindPoints(view)
	bindToasts(view)
	Await.attribute(player, "LifeState", function(state)
		if state == "SelfReviving" then
			selfReviveAt = os.clock()
		end
		if state ~= nil then
			view:showTitle()
		end
		refreshState()
	end)

	while gui.Parent do
		local now = workspace:GetServerTimeNow()
		local left = Format.secondsLeft(game_.endsAt, now)
		view:setStatus(Format.statusLine(game_.phase, game_.round, left))
		local state = attribute(player, "LifeState")
		if game_.phase == "GameOver" then
			view:setGameOver(true, game_.round, scoreRows())
			view:setNextGame("NEXT SHOW IN " .. Format.countdown(left))
		elseif state == "Downed" then
			local name, standing = helper()
			local info = if name
				then name .. " is close enough to help"
				elseif standing then "Hold on. A teammate can get you up."
				else "Nobody is left standing"
			view:setDowned(Format.secondsLeft(attribute(player, "DownedEndsAt"), now) / life.BleedOut, "YOU'RE DOWN", info)
		elseif state == "SelfReviving" then
			view:setDowned((os.clock() - selfReviveAt) / life.SelfReviveTime, "SECOND ACT", "Getting back on your feet")
		end
		updateMarkers(now)
		updatePointer()
		task.wait(TICK)
	end
end

function HudController.Start()
	hideCoreGui()
	-- Players.CharacterAutoLoads is off, so the engine copies MM_HUD into PlayerGui only at the first spawn.
	Await.path(player, { "PlayerGui", "MM_HUD" }, function(gui)
		run(gui.Parent, gui)
	end, true)
end

return HudController
