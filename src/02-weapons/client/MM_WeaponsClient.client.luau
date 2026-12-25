--!strict
-- StarterPlayerScripts.MM_WeaponsClient
-- Waits for the shared weapon tree to replicate, then starts input and combat.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local root = ReplicatedStorage:WaitForChild("MM_Weapons")
for _, name in {
	"WeaponConfig", "WeaponMath", "WeaponModels", "BulletCast", "PlayerRules",
	"ClientState", "Inputs", "Remotes", "ClientEvents", "Assets",
} do
	root:WaitForChild(name)
end
root.ClientEvents:WaitForChild("WeaponEvent")
local context = root.Inputs:WaitForChild("PlayContext")
for _, name in { "Fire", "Reload", "Switch", "Melee", "Sync", "ShotFx", "HitConfirm" } do
	root.Remotes:WaitForChild(name)
end
for _, name in { "Input", "Loadout", "HudState", "Movement", "Effects", "Viewmodel", "HoldPose", "Combat" } do
	script:WaitForChild(name)
end

local player = Players.LocalPlayer
local Input = require(script.Input)
Input.Start(context)
Input.WatchTouchButtons(player:WaitForChild("PlayerGui"))
require(script.HoldPose).Start(player)

local Combat = require(script.Combat)
Combat.Start(player, root.Remotes)
-- Right after the default camera, so the viewmodel and recoil use this frame's view.
RunService:BindToRenderStep("MM_WeaponsClient", Enum.RenderPriority.Camera.Value + 1, function(dt)
	local camera = Workspace.CurrentCamera
	if camera then
		Combat.Step(camera, dt)
	end
end)
