-- Edit-mode build step 1: folders, remotes, input actions, client state, StarterPlayer properties.
-- Run with execute_luau (datamodel Edit). Safe to run again.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")
local ServerStorage = game:GetService("ServerStorage")
local StarterPlayer = game:GetService("StarterPlayer")

local function ensure(parent, className, name)
	local found = parent:FindFirstChild(name)
	if found then
		assert(found.ClassName == className, name .. " exists with class " .. found.ClassName)
		return found
	end
	local created = Instance.new(className)
	created.Name = name
	created.Parent = parent
	return created
end

local shared = ensure(ReplicatedStorage, "Folder", "MM_Weapons")
ensure(ServerScriptService, "Folder", "MM_Weapons")
ensure(ensure(ServerStorage, "Folder", "MM_Weapons"), "Folder", "Tests")
ensure(workspace, "Folder", "MM_Fx")
ensure(shared, "Folder", "Assets")

local state = ensure(shared, "Configuration", "ClientState")
for name, value in {
	WeaponId = "", WeaponName = "", Mag = 0, MagSize = 0, Reserve = 0,
	Reloading = false, Aiming = false, Sprinting = false, SpreadDegrees = 0,
} do
	state:SetAttribute(name, value)
end

local remotes = ensure(shared, "Folder", "Remotes")
for _, name in { "Fire", "Reload", "Switch", "Melee", "Sync", "ShotFx", "HitConfirm" } do
	ensure(remotes, "RemoteEvent", name)
end
ensure(ensure(shared, "Folder", "ClientEvents"), "BindableEvent", "WeaponEvent")

local context = ensure(ensure(shared, "Folder", "Inputs"), "InputContext", "PlayContext")
context.Priority = 2000
context.Sink = true
context.Enabled = true
for name, keys in {
	Fire = { Enum.KeyCode.MouseLeftButton, Enum.KeyCode.ButtonR2 },
	Aim = { Enum.KeyCode.MouseRightButton, Enum.KeyCode.ButtonL2 },
	Reload = { Enum.KeyCode.R, Enum.KeyCode.ButtonB },
	SwitchWeapon = { Enum.KeyCode.Q, Enum.KeyCode.ButtonY },
	Melee = { Enum.KeyCode.V, Enum.KeyCode.ButtonR3 },
	Sprint = { Enum.KeyCode.LeftShift, Enum.KeyCode.ButtonL3 },
} do
	local action = ensure(context, "InputAction", name)
	action.Type = Enum.InputActionType.Bool
	ensure(action, "InputBinding", "KeyboardBinding").KeyCode = keys[1]
	ensure(action, "InputBinding", "GamepadBinding").KeyCode = keys[2]
end

-- Old values: Classic, true, 16, false, 7.2
StarterPlayer.CameraMode = Enum.CameraMode.LockFirstPerson
StarterPlayer.EnableMouseLockOption = false
StarterPlayer.CharacterWalkSpeed = 14
StarterPlayer.CharacterUseJumpPower = false
StarterPlayer.CharacterJumpHeight = 4.5

game:GetService("ChangeHistoryService"):SetWaypoint("MM_Weapons setup")
return "ok"
