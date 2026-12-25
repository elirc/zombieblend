--!strict
-- MapRuntime (builder 04): collision groups + MM_Powered lights/parts follow MM_Economy.State.PowerOn. Nothing else.
local CollectionService = game:GetService("CollectionService")
local PhysicsService = game:GetService("PhysicsService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

-- (a) collision groups, before anything else; idempotent
for _, name in { "MM_Player", "MM_Zombie", "MM_PlayerClip" } do
	if not PhysicsService:IsCollisionGroupRegistered(name) then
		PhysicsService:RegisterCollisionGroup(name)
	end
end
for _, group in PhysicsService:GetRegisteredCollisionGroups() do
	PhysicsService:CollisionGroupSetCollidable("MM_PlayerClip", group.name, group.name == "MM_Player")
end
PhysicsService:CollisionGroupSetCollidable("MM_Player", "Default", true)
PhysicsService:CollisionGroupSetCollidable("MM_Player", "MM_Zombie", true)
PhysicsService:CollisionGroupSetCollidable("MM_Player", "MM_Player", false)
PhysicsService:CollisionGroupSetCollidable("MM_Zombie", "Default", true)
PhysicsService:CollisionGroupSetCollidable("MM_Zombie", "MM_Zombie", false)

-- (b) powered things. The Edit-mode look of a tagged part is its "off" look.
local TAG = "MM_Powered"
local powered = false
local offLook: { [BasePart]: { material: Enum.Material, color: Color3 } } = {}

local function apply(inst: Instance)
	if inst:IsA("Light") then
		inst.Enabled = powered
	elseif inst:IsA("BasePart") then
		local off = offLook[inst]
		if not off then
			off = { material = inst.Material, color = inst.Color }
			offLook[inst] = off
		end
		if powered then
			local onColor = inst:GetAttribute("OnColor")
			inst.Material = Enum.Material.Neon
			inst.Color = if typeof(onColor) == "Color3" then onColor else off.color
		else
			inst.Material = off.material
			inst.Color = off.color
		end
	end
end

local function setPower(on: boolean)
	powered = on
	for _, inst in CollectionService:GetTagged(TAG) do
		apply(inst)
	end
end

CollectionService:GetInstanceAddedSignal(TAG):Connect(apply)
CollectionService:GetInstanceRemovedSignal(TAG):Connect(function(inst)
	offLook[inst :: any] = nil
end)
setPower(false)

local economy = ReplicatedStorage:WaitForChild("MM_Economy", 10)
local state = economy and economy:WaitForChild("State", 10)
if not state then
	warn("[MM_Map] MM_Economy.State not found; powered lights stay off")
	return
end
state:GetAttributeChangedSignal("PowerOn"):Connect(function()
	setPower(state:GetAttribute("PowerOn") == true)
end)
setPower(state:GetAttribute("PowerOn") == true)
