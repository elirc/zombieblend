--!strict
-- MM_WeaponsClient.Combat
-- Runs the local player's weapon once per frame right after the camera: firing, aiming, reloading,
-- switching, melee, recoil, and other players' shot effects. Feedback is immediate; the server decides.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local root = ReplicatedStorage.MM_Weapons
local WeaponConfig = require(root.WeaponConfig)
local WeaponMath = require(root.WeaponMath)
local BulletCast = require(root.BulletCast)
local PlayerRules = require(root.PlayerRules)
local Effects = require(script.Parent.Effects)
local HudState = require(script.Parent.HudState)
local Input = require(script.Parent.Input)
local Loadout = require(script.Parent.Loadout)
local Movement = require(script.Parent.Movement)
local Viewmodel = require(script.Parent.Viewmodel)

type WeaponDef = WeaponConfig.WeaponDef

local AIM_SECONDS = 0.18
local FIRE_BUFFER = 0.15 -- a click this early still counts once the weapon is ready
local SPRINT_OUT = 0.1 -- delay before the first shot out of a sprint
local MELEE_SECONDS = 0.35 -- weapon is busy this long after a swing
local MELEE_ANGLE = 50
local MISS_DISTANCE = 200 -- tracer length for shots that hit nothing
local MAX_REMOTE_TRACERS = 4

local Combat = {}

local player: Player
local remotes: any
local loadout = Loadout.new()
local rng = Random.new()

local nextFireAt = 0
local fireBufferedUntil = 0
local dryFired = false
local lastShotAt = -10
local meleeReadyAt = 0
local meleeUntil = 0
local aimAlpha = 0
local sprinting = false
local moving = false
local shownWeapon = ""
local reloadingWeapon: string? = nil
local reloadSeconds = 1
local baseFov: number? = nil
local recoilTarget, recoilNow = Vector2.zero, Vector2.zero

local function isAlive(): boolean
	return player.Character ~= nil
		and PlayerRules.canAct(player:GetAttribute("LifeState"), root:GetAttribute("LifeStateFallback") == true)
end

local function hasPerk(name: string): boolean
	return player:GetAttribute(name) == true
end

local function isZombiePart(part: Instance): boolean
	local model = part:FindFirstAncestorOfClass("Model")
	while model do
		if model:HasTag("MM_Zombie") then
			return true
		end
		model = model:FindFirstAncestorOfClass("Model")
	end
	return false
end

-- Bullets pass through teammates and our own effects.
local function shotExclusions(camera: Camera): { Instance }
	local exclude: { Instance } = { camera }
	local fx = Workspace:FindFirstChild("MM_Fx")
	if fx then
		table.insert(exclude, fx)
	end
	for _, other in Players:GetPlayers() do
		if other.Character then
			table.insert(exclude, other.Character)
		end
	end
	return exclude
end

local function fireShot(camera: Camera, def: WeaponDef, now: number)
	local origin = camera.CFrame.Position
	local look = camera.CFrame.LookVector
	local spread = WeaponMath.currentSpread(def, aimAlpha, moving)
	local exclude = shotExclusions(camera)
	local muzzle = Viewmodel.MuzzlePosition() or (origin + look * 2)

	local shots = {}
	for index = 1, def.Pellets do
		local dir = WeaponMath.spreadDirection(look, spread, rng:NextNumber(), rng:NextNumber())
		local shot: { dir: Vector3, part: BasePart?, pos: Vector3? } = { dir = dir }
		local finish = origin + dir * math.min(def.Range, MISS_DISTANCE)
		local result = BulletCast.cast(origin, dir * def.Range, exclude)
		if result then
			finish = result.Position
			shot.pos = result.Position
			if isZombiePart(result.Instance) then
				shot.part = result.Instance :: BasePart
				Effects.Flesh(result.Position, -dir)
			else
				Effects.Impact(result.Position, result.Normal)
			end
		end
		shots[index] = shot
		Effects.Tracer(muzzle, finish)
	end

	loadout:PredictFire()
	remotes.Fire:FireServer({ weaponId = def.Id, origin = origin, shots = shots })

	-- Keep the schedule exact while the trigger is held, so the average rate equals the RPM.
	local base = if now - nextFireAt < 0.05 then nextFireAt else now
	nextFireAt = base + WeaponMath.fireInterval(def, hasPerk("Perk_BarkersBrew"))
	lastShotAt = now

	local feel = Viewmodel.feel(def.Id)
	local steadier = 1 - 0.35 * aimAlpha
	recoilTarget += Vector2.new(feel.RecoilPitch * steadier, feel.RecoilYaw * (rng:NextNumber() * 2 - 1) * steadier)
	Viewmodel.Kick()
	Effects.Muzzle(muzzle)
	HudState.Fire("Fire", { weaponId = def.Id })
end

local function startReload()
	if not isAlive() or not loadout:CanReload() then
		return
	end
	local id = loadout:Active().id
	local duration = WeaponMath.reloadTime(WeaponConfig.Weapons[id], hasPerk("Perk_JitterFizz"))
	loadout:PredictReload(Workspace:GetServerTimeNow() + duration)
	remotes.Reload:FireServer(id)
end

local function switchWeapon()
	local other = 3 - loadout.active
	if isAlive() and loadout.slots[other].id ~= "" then
		loadout:PredictSwitch(other)
		remotes.Switch:FireServer(other)
	end
end

-- Nearest live zombie in reach, in front of the camera and not behind something solid. The server repeats
-- these checks with a little more room (ShotRules.checkMelee). Height counts towards reach but not towards
-- the angle. reaches is only asked about zombies that pass the rest.
function Combat.pickMeleeTarget(from: Vector3, look: Vector3, zombies: { Instance }, reaches: (Model) -> boolean): Model?
	local flatLook = look * Vector3.new(1, 0, 1)
	local best: Model?, bestDistance = nil, WeaponConfig.Melee.Range
	for _, zombie in zombies do
		if zombie:IsA("Model") then
			local offset = zombie:GetPivot().Position - from
			local flat = offset * Vector3.new(1, 0, 1)
			local inFront = flat.Magnitude < 0.5
				or flatLook.Magnitude < 0.05
				or WeaponMath.angleBetween(flat, flatLook) <= MELEE_ANGLE
			if offset.Magnitude <= bestDistance and inFront and reaches(zombie) then
				best, bestDistance = zombie, offset.Magnitude
			end
		end
	end
	return best
end

local function melee()
	local now = os.clock()
	local camera = Workspace.CurrentCamera
	if not camera or not isAlive() or now < meleeReadyAt then
		return
	end
	meleeReadyAt = now + WeaponConfig.Melee.Cooldown
	meleeUntil = now + MELEE_SECONDS
	local character = player.Character
	local rootPart = character and character:FindFirstChild("HumanoidRootPart")
	local target: Model? = nil
	if rootPart and rootPart:IsA("BasePart") then
		local from = rootPart.Position
		local exclude = shotExclusions(camera)
		table.insert(exclude, Workspace:FindFirstChild("MM_Zombies")) -- zombies do not shield each other
		target = Combat.pickMeleeTarget(from, camera.CFrame.LookVector, CollectionService:GetTagged("MM_Zombie"), function(zombie)
			return BulletCast.swingReaches(from, zombie, exclude)
		end)
	end
	remotes.Melee:FireServer(target)
	Viewmodel.Melee()
	HudState.Fire("Melee", { hit = target ~= nil })
end

-- Turns loadout changes, predicted or sent by the server, into viewmodel changes and events.
local function announceChanges(alive: boolean, now: number, serverNow: number)
	local id = if alive then loadout:Active().id else ""
	local reloading = alive and loadout.reloadEndsAt > 0

	if reloadingWeapon and (not reloading or reloadingWeapon ~= id) then
		HudState.Fire("ReloadEnd", { weaponId = reloadingWeapon })
		reloadingWeapon = nil
	end
	if id ~= shownWeapon then
		shownWeapon = id
		aimAlpha = 0
		Viewmodel.SetWeapon(id)
		if id ~= "" then
			nextFireAt = math.max(nextFireAt, now + WeaponMath.EquipTime)
			HudState.Fire("Equip", { weaponId = id })
		end
	end
	if reloading and not reloadingWeapon then
		reloadingWeapon = id
		reloadSeconds = math.max(0.1, loadout.reloadEndsAt - serverNow)
		HudState.Fire("ReloadStart", { weaponId = id, duration = reloadSeconds })
	end
end

local function applyRecoil(camera: Camera, dt: number)
	recoilTarget *= math.exp(-7 * dt)
	local before = recoilNow
	recoilNow += (recoilTarget - recoilNow) * math.min(1, dt * 28)
	local delta = recoilNow - before
	-- The default camera builds on last frame's CFrame, so only the change is added.
	if delta.Magnitude > 1e-4 then
		camera.CFrame *= CFrame.Angles(math.rad(delta.X), math.rad(delta.Y), 0)
	end
end

-- One frame, after the default camera has moved.
function Combat.Step(camera: Camera, dt: number)
	local now = os.clock()
	local serverNow = Workspace:GetServerTimeNow()
	local alive = isAlive()
	local character = player.Character
	if not alive then
		-- Leftover recoil must not kick the view on the revive.
		recoilTarget, recoilNow = Vector2.zero, Vector2.zero
	end
	-- Spectating switches the camera away from Custom; leave that camera alone.
	local firstPerson = alive and camera.CameraType == Enum.CameraType.Custom

	if loadout.reloadEndsAt > 0 and serverNow >= loadout.reloadEndsAt then
		loadout:FinishReload()
	end
	announceChanges(alive, now, serverNow)

	local slot = loadout:Active()
	local def: WeaponDef? = WeaponConfig.Weapons[slot.id]
	local reloading = loadout.reloadEndsAt > 0
	local swinging = now < meleeUntil
	local triggerHeld = alive and Input.IsDown("Fire")
	if not triggerHeld then
		dryFired = false
	end
	local wantsFire = triggerHeld or now < fireBufferedUntil

	local aiming = firstPerson and def ~= nil and not reloading and not swinging and Input.IsDown("Aim")
	aimAlpha = math.clamp(aimAlpha + (if aiming then dt else -dt) / AIM_SECONDS, 0, 1)

	local wasSprinting = sprinting
	local blocked = reloading or swinging or wantsFire or now - lastShotAt < 0.25
	local humanoid = if character then character:FindFirstChildOfClass("Humanoid") else nil
	sprinting, moving = Movement.Update(humanoid, alive, aiming, blocked, camera.CFrame.LookVector)
	if wasSprinting and wantsFire then
		nextFireAt = math.max(nextFireAt, now + SPRINT_OUT)
	end

	if firstPerson and def and not reloading and not swinging and now >= nextFireAt then
		if now < fireBufferedUntil or (def.Auto and triggerHeld) then
			if slot.mag > 0 then
				fireBufferedUntil = 0
				fireShot(camera, def, now)
			elseif not dryFired then
				fireBufferedUntil = 0
				dryFired = true
				HudState.Fire("DryFire", { weaponId = def.Id })
				startReload()
			end
		end
	end

	local spread = 0
	if def then
		spread = WeaponMath.currentSpread(def, aimAlpha, moving)
	end

	if firstPerson then
		applyRecoil(camera, dt)
	end
	local fov = baseFov or camera.FieldOfView
	baseFov = fov
	if def then
		fov += (Viewmodel.feel(def.Id).AimFov - fov) * aimAlpha
	end
	if math.abs(camera.FieldOfView - fov) > 0.01 then
		camera.FieldOfView = fov
	end

	local rootPart = character and character:FindFirstChild("HumanoidRootPart")
	local velocity = if rootPart and rootPart:IsA("BasePart") then rootPart.AssemblyLinearVelocity else Vector3.zero
	Viewmodel.Update(camera, dt, {
		visible = firstPerson and def ~= nil,
		aimAlpha = aimAlpha,
		sprinting = sprinting,
		speed = (velocity * Vector3.new(1, 0, 1)).Magnitude,
		reloadProgress = if reloading then 1 - (loadout.reloadEndsAt - serverNow) / reloadSeconds else nil,
		equipTime = WeaponMath.EquipTime,
	})
	Effects.Update(dt)
	HudState.Update(loadout:Active(), loadout.reloadEndsAt > 0, aiming, sprinting, spread, now)
end

local function onShotFx(shooter: Player, weaponId: string, origin: Vector3, ends: { Vector3 })
	local from = origin
	local held = shooter.Character and shooter.Character:FindFirstChild("MM_HeldWeapon")
	local muzzle = held and held:FindFirstChild("Muzzle", true)
	if muzzle and muzzle:IsA("Attachment") then
		from = muzzle.WorldPosition
	end
	for index = 1, math.min(#ends, MAX_REMOTE_TRACERS) do
		Effects.Tracer(from, ends[index])
	end
	Effects.Muzzle(from)
	HudState.Fire("RemoteFire", { weaponId = weaponId, player = shooter, position = from })
end

-- The caller runs Combat.Step every frame. Taking the player and remotes lets tests pass fakes.
function Combat.Start(localPlayer: Player, weaponRemotes: any)
	player = localPlayer
	remotes = weaponRemotes

	Effects.Start(Workspace:WaitForChild("MM_Fx", 10) or Workspace)
	Movement.Start()
	Input.OnPressed("Fire", function()
		fireBufferedUntil = os.clock() + FIRE_BUFFER
	end)
	Input.OnPressed("Reload", startReload)
	Input.OnPressed("SwitchWeapon", switchWeapon)
	Input.OnPressed("Melee", melee)

	remotes.Sync.OnClientEvent:Connect(function(sync)
		loadout:ApplySync(sync)
	end)
	remotes.ShotFx.OnClientEvent:Connect(onShotFx)
	remotes.HitConfirm.OnClientEvent:Connect(function(hits)
		for _, hit in hits do
			HudState.Fire("Hit", { headshot = hit.headshot, killed = hit.killed, position = hit.pos })
		end
	end)
end

return Combat
