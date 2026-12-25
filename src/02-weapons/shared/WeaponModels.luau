--!strict
-- ReplicatedStorage.MM_Weapons.WeaponModels
-- Clones a weapon model from Assets and guarantees the rules every copy depends on: Handle is the
-- PrimaryPart, every visible part is welded to it, and nothing collides or can be hit by raycasts.
-- A Blender swap only has to replace the parts inside Visual; missing welds are added here.

local WeaponModels = {}

function WeaponModels.clone(weaponId: string): Model?
	local source = script.Parent.Assets:FindFirstChild(weaponId)
	if not source or not source:IsA("Model") then
		return nil
	end
	local model = source:Clone()
	local handle = model.PrimaryPart
	local visual = model:FindFirstChild("Visual")
	if not handle or not visual then
		model:Destroy()
		return nil
	end

	local welded: { [Instance]: boolean } = {}
	for _, item in model:GetDescendants() do
		if item:IsA("WeldConstraint") and item.Part0 == handle and item.Part1 then
			welded[item.Part1] = true
		end
	end
	for _, item in model:GetDescendants() do
		if item:IsA("BasePart") then
			item.CanCollide = false
			item.CanQuery = false
			item.CanTouch = false
			item.Massless = true
			item.CastShadow = false
			if item ~= handle then
				item.Anchored = false
				if not welded[item] then
					local weld = Instance.new("WeldConstraint")
					weld.Part0 = handle
					weld.Part1 = item
					weld.Parent = handle
				end
			end
		end
	end
	return model
end

return WeaponModels
