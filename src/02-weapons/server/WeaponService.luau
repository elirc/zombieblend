--!strict
-- ServerScriptService.MM_Weapons.WeaponService
-- Public weapon API (ARCHITECTURE.md 5.2) and the wiring between CombatCore and the engine:
-- remotes, players, perks, the zombie API and the third-person models.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")
local Workspace = game:GetService("Workspace")

local BulletCast = require(ReplicatedStorage.MM_Weapons.BulletCast)
local PlayerRules = require(ReplicatedStorage.MM_Weapons.PlayerRules)
local CombatCore = require(script.Parent.CombatCore)
local MovementLock = require(script.Parent.MovementLock)
local ThirdPersonWeapon = require(script.Parent.ThirdPersonWeapon)

local LIFE_STATE_GRACE = 20 -- seconds to wait for the economy system before assuming it is absent

local WeaponService = {}

local core: CombatCore.Core? = nil
local started = false
local zombieService: any = nil
local zombieLookupDone = false
local warnedNoZombies = false
local sawLifeState = false
local lifeStateFallback = false

-- Engine access for CombatCore ----------------------------------------------------------------

local function getHumanoid(player: Player): Humanoid?
	local character = player.Character
	return if character then character:FindFirstChildOfClass("Humanoid") else nil
end

local function isAlive(player: Player): boolean
	local humanoid = getHumanoid(player)
	local fallback = lifeStateFallback and humanoid ~= nil and humanoid.Health > 0
	return PlayerRules.canAct(player:GetAttribute("LifeState"), fallback)
end

local function findCharacterPart(player: Player, name: string): BasePart?
	local character = player.Character
	local part = if character then character:FindFirstChild(name) else nil
	return if part and part:IsA("BasePart") then part else nil
end

local function warnNoZombies()
	if zombieLookupDone and not warnedNoZombies then
		warnedNoZombies = true
		warn("[MM_Weapons] ZombieService is missing: shots are validated but deal no damage.")
	end
end

local function shotObstacleFilter(): { Instance }
	local exclude: { Instance } = {}
	for _, name in { "MM_Zombies", "MM_Fx" } do
		local folder = Workspace:FindFirstChild(name)
		if folder then
			table.insert(exclude, folder)
		end
	end
	for _, player in Players:GetPlayers() do
		if player.Character then
			table.insert(exclude, player.Character)
		end
	end
	return exclude
end

local function showHeldWeapon(player: Player)
	local character = player.Character
	if core and character and character.Parent then
		local loadout = core:GetLoadout(player)
		ThirdPersonWeapon.attach(character, loadout.slots[loadout.active])
	end
end

local function buildDeps(): CombatCore.Deps
	local remotes = ReplicatedStorage.MM_Weapons.Remotes
	return {
		now = os.clock,
		serverTime = function()
			return Workspace:GetServerTimeNow()
		end,
		delay = function(seconds, callback)
			task.delay(seconds, callback)
		end,
		isAlive = isAlive,
		hasPerk = function(player, attribute)
			return player:GetAttribute(attribute) == true
		end,
		getHeadPosition = function(player)
			local head = findCharacterPart(player, "Head")
			return if head then head.Position else nil
		end,
		getRootCFrame = function(player)
			local root = findCharacterPart(player, "HumanoidRootPart")
			return if root then root.CFrame else nil
		end,
		getZombieFromPart = function(part)
			if not zombieService then
				warnNoZombies()
				return nil
			end
			return zombieService.GetZombieFromPart(part)
		end,
		damage = function(zombie, amount, player, info)
			return if zombieService then zombieService.Damage(zombie, amount, player, info) else nil
		end,
		isBlocked = function(from, to)
			return BulletCast.isBlocked(from, to, shotObstacleFilter())
		end,
		swingReaches = function(root, zombie)
			return BulletCast.swingReaches(root, zombie, shotObstacleFilter())
		end,
		sendSync = function(player, payload)
			remotes.Sync:FireClient(player, payload)
		end,
		sendHitConfirm = function(player, hits)
			remotes.HitConfirm:FireClient(player, hits)
		end,
		broadcastShot = function(shooter, weaponId, origin, ends)
			for _, other in Players:GetPlayers() do
				if other ~= shooter then
					remotes.ShotFx:FireClient(other, shooter, weaponId, origin, ends)
				end
			end
		end,
		onLoadoutChanged = function(player, slots, active)
			player:SetAttribute("Weapon1", slots[1])
			player:SetAttribute("Weapon2", slots[2])
			player:SetAttribute("ActiveSlot", active)
			showHeldWeapon(player)
		end,
	}
end

local function getCore(): CombatCore.Core
	local current = core
	if not current then
		current = CombatCore.new(buildDeps())
		core = current
	end
	return current :: CombatCore.Core
end

-- Public API ----------------------------------------------------------------------------------

function WeaponService.GiveWeapon(player: Player, weaponId: string): (boolean, string?)
	if not player.Character then
		return false, "NoCharacter"
	end
	return getCore():Give(player, weaponId)
end

function WeaponService.HasWeapon(player: Player, weaponId: string): boolean
	return getCore():Has(player, weaponId)
end

function WeaponService.RefillAmmo(player: Player, weaponId: string?): boolean
	return getCore():Refill(player, weaponId)
end

function WeaponService.GetLoadout(player: Player): { slots: { string }, active: number }
	return getCore():GetLoadout(player)
end

function WeaponService.ResetLoadout(player: Player): ()
	getCore():Reset(player)
end

-- Start-up ------------------------------------------------------------------------------------

-- Speeds follow LifeState on the server as well. Without any LifeState the client alone sets them.
local function enforceMovement(player: Player)
	local life = player:GetAttribute("LifeState")
	local humanoid = getHumanoid(player)
	if life ~= nil and humanoid then
		MovementLock.setSpeeds(humanoid, PlayerRules.canAct(life, false))
	end
end

local function onCharacter(player: Player, character: Model)
	-- The hand can arrive after CharacterAdded, and appearance loading can replace it.
	character:WaitForChild("RightHand", 10)
	if player.Character == character then
		enforceMovement(player)
		showHeldWeapon(player)
		getCore():Sync(player)
	end
end

local function onPlayer(player: Player)
	getCore():AddPlayer(player)

	local lastLife = player:GetAttribute("LifeState")
	sawLifeState = sawLifeState or lastLife ~= nil
	player:GetAttributeChangedSignal("LifeState"):Connect(function()
		local life = player:GetAttribute("LifeState")
		sawLifeState = sawLifeState or life ~= nil
		enforceMovement(player)
		if PlayerRules.isDown(life) and player.Character then
			MovementLock.hold(player, player.Character)
		else
			MovementLock.release(player)
		end
		if life == "Alive" and lastLife == "Spectating" then
			getCore():Reset(player)
		elseif life ~= "Alive" then
			getCore():CancelReload(player)
		end
		lastLife = life
	end)

	player.CharacterAdded:Connect(function(character)
		onCharacter(player, character)
	end)
	player.CharacterAppearanceLoaded:Connect(function(character)
		if player.Character == character then
			showHeldWeapon(player)
		end
	end)
	if player.Character then
		task.spawn(onCharacter, player, player.Character)
	end
end

local function connectZombies()
	local folder = ServerScriptService:WaitForChild("MM_Core", 10)
	local module = folder and folder:WaitForChild("ZombieService", 10)
	if module and module:IsA("ModuleScript") then
		local ok, result = pcall(require, module)
		if ok then
			zombieService = result
		else
			warn("[MM_Weapons] ZombieService failed to load: " .. tostring(result))
		end
	end
	zombieLookupDone = true
end

local function resetOnNewGame()
	local folder = ReplicatedStorage:WaitForChild("MM_Core", 10)
	local state = folder and folder:WaitForChild("State", 10)
	if not state then
		warn("[MM_Weapons] MM_Core.State is missing: loadouts will not reset between games.")
		return
	end
	state:GetAttributeChangedSignal("GameId"):Connect(function()
		for _, player in Players:GetPlayers() do
			getCore():Reset(player)
		end
	end)
end

-- If the economy system never sets a LifeState, weapons would stay locked forever.
local function watchLifeState()
	task.wait(LIFE_STATE_GRACE)
	while not sawLifeState do
		for _, player in Players:GetPlayers() do
			if player.Character then
				lifeStateFallback = true
				ReplicatedStorage.MM_Weapons:SetAttribute("LifeStateFallback", true) -- read by our client
				warn("[MM_Weapons] No player has a LifeState: treating every player with a character as alive.")
				return
			end
		end
		task.wait(1)
	end
end

function WeaponService.Start(): ()
	if started then
		return
	end
	started = true
	local combat = getCore()
	local remotes = ReplicatedStorage.MM_Weapons.Remotes

	Players.PlayerAdded:Connect(onPlayer)
	for _, player in Players:GetPlayers() do
		task.spawn(onPlayer, player)
	end
	Players.PlayerRemoving:Connect(function(player)
		MovementLock.release(player)
		combat:RemovePlayer(player)
	end)

	remotes.Fire.OnServerEvent:Connect(function(player, payload)
		combat:HandleFire(player, payload)
	end)
	remotes.Reload.OnServerEvent:Connect(function(player, weaponId)
		combat:HandleReload(player, weaponId)
	end)
	remotes.Switch.OnServerEvent:Connect(function(player, slot)
		combat:HandleSwitch(player, slot)
	end)
	remotes.Melee.OnServerEvent:Connect(function(player, target)
		combat:HandleMelee(player, target)
	end)

	task.spawn(connectZombies)
	task.spawn(resetOnNewGame)
	task.spawn(watchLifeState)
end

return WeaponService
