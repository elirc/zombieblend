-- 02_setup: folders, collision groups, disable ball minigame scripts and the template dust emitter
local PS = game:GetService("PhysicsService")
for _, g in { "MM_Player", "MM_Zombie", "MM_PlayerClip" } do
	if not PS:IsCollisionGroupRegistered(g) then PS:RegisterCollisionGroup(g) end
end
for _, g in PS:GetRegisteredCollisionGroups() do
	PS:CollisionGroupSetCollidable("MM_PlayerClip", g.name, g.name == "MM_Player")
end
PS:CollisionGroupSetCollidable("MM_Player", "Default", true)
PS:CollisionGroupSetCollidable("MM_Player", "MM_Zombie", true)
PS:CollisionGroupSetCollidable("MM_Player", "MM_Player", false)
PS:CollisionGroupSetCollidable("MM_Zombie", "Default", true)
PS:CollisionGroupSetCollidable("MM_Zombie", "MM_Zombie", false)
local function folder(parent, name)
	local f = parent:FindFirstChild(name)
	if not f then f = Instance.new("Folder") f.Name = name f.Parent = parent end
	return f
end
local map = folder(workspace, "MM_Map")
for _, n in { "Barricades", "ZombieSpawns", "Doors", "WallBuys", "Perks", "PlayerSpawns", "Partitions", "Blockers", "Lights", "Dressing" } do folder(map, n) end
folder(game.ServerScriptService, "MM_Map")
folder(game.ServerStorage, "MM_Parked")
for _, s in { game.ServerScriptService.ListenForReset, game.ServerScriptService.ProcessTargetHit, game.ReplicatedStorage.ListenForTargetHit } do
	s.Enabled = false
	s:SetAttribute("MM_DisabledBy", "04-map")
end
-- 500/s daytime dust motes over the whole plaza: far over the particle budget
local em = workspace.VFX.VFX_DustMotes.Emitter_DustMotes
if em:GetAttribute("MM_Orig_Enabled") == nil then em:SetAttribute("MM_Orig_Enabled", em.Enabled) end
em.Enabled = false
em:SetAttribute("MM_DisabledBy", "04-map")
game:GetService("ChangeHistoryService"):SetWaypoint("MM_Map setup")
