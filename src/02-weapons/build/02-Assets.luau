-- Edit-mode build step 2: the seven placeholder weapon models (ARCHITECTURE.md 10.2).
-- Coordinates are relative to the grip point: -Z is the muzzle direction, +Y is up, studs.
-- Rebuilds each model from scratch, so run it only while the placeholders are still in use.
local assets = game:GetService("ReplicatedStorage").MM_Weapons.Assets

local COLORS = {
	metal = { Color3.fromRGB(48, 49, 54), Enum.Material.Metal },
	steel = { Color3.fromRGB(92, 94, 100), Enum.Material.Metal },
	wood = { Color3.fromRGB(98, 62, 38), Enum.Material.Wood },
	brass = { Color3.fromRGB(178, 138, 62), Enum.Material.Metal },
	red = { Color3.fromRGB(146, 36, 34), Enum.Material.SmoothPlastic },
}

-- Part rows: name, colour, size, position, optional { tilt = degrees about X, cylinder = "X" or "Z" }
local V = Vector3.new
local WEAPONS = {
	ticket_puncher = {
		Muzzle = V(0, 0.42, -1.05), Sight = V(0, 0.66, 0.28), LeftGrip = V(-0.16, -0.2, 0), Eject = V(0.12, 0.5, -0.1),
		{ "Slide", "steel", V(0.22, 0.24, 1.4), V(0, 0.42, -0.35) },
		{ "Frame", "metal", V(0.2, 0.16, 1), V(0, 0.24, -0.3) },
		{ "Grip", "wood", V(0.2, 0.6, 0.3), V(0, -0.1, 0.1), { tilt = -10 } },
		{ "TriggerGuard", "metal", V(0.08, 0.06, 0.34), V(0, 0.04, -0.28) },
		{ "FrontSight", "brass", V(0.04, 0.12, 0.06), V(0, 0.6, -1) },
		{ "RearSight", "metal", V(0.14, 0.07, 0.06), V(0, 0.575, 0.28) },
		{ "TicketRoll", "red", V(0.12, 0.34, 0.34), V(0.14, 0.36, -0.55), { cylinder = "X" } },
	},
	midway_carbine = {
		Muzzle = V(0, 0.32, -2.85), Sight = V(0, 0.57, -0.2), LeftGrip = V(0, 0.02, -1.6), Eject = V(0.14, 0.4, -0.5),
		{ "Stock", "wood", V(0.26, 0.42, 1.3), V(0, 0.05, 0.5) },
		{ "Receiver", "metal", V(0.24, 0.34, 1.1), V(0, 0.3, -0.55) },
		{ "Handguard", "wood", V(0.26, 0.26, 1.1), V(0, 0.24, -1.6) },
		{ "Barrel", "metal", V(0.12, 0.12, 1), V(0, 0.32, -2.35) },
		{ "Magazine", "metal", V(0.16, 0.42, 0.3), V(0, 0, -0.75) },
		{ "Grip", "wood", V(0.2, 0.5, 0.26), V(0, -0.12, 0.05), { tilt = -12 } },
		{ "Band", "brass", V(0.28, 0.28, 0.1), V(0, 0.24, -1.95) },
		{ "FrontSight", "metal", V(0.05, 0.2, 0.06), V(0, 0.47, -2.7) },
		{ "RearSight", "metal", V(0.16, 0.06, 0.06), V(0, 0.5, -0.2) },
	},
	rattler_smg = {
		Muzzle = V(0, 0.32, -1.7), Sight = V(0, 0.57, 0.1), LeftGrip = V(0, 0, -1.15), Eject = V(0.15, 0.4, -0.3),
		{ "Receiver", "metal", V(0.26, 0.36, 1.3), V(0, 0.3, -0.4) },
		{ "Shroud", "steel", V(0.7, 0.2, 0.2), V(0, 0.32, -1.35), { cylinder = "Z" } },
		{ "StockRod", "steel", V(0.1, 0.1, 0.7), V(0, 0.3, 0.5) },
		{ "StockButt", "metal", V(0.2, 0.5, 0.1), V(0, 0.12, 0.85) },
		{ "Grip", "wood", V(0.2, 0.55, 0.26), V(0, -0.12, 0.05), { tilt = -12 } },
		{ "RattleDrum", "red", V(0.3, 0.62, 0.62), V(0, -0.1, -0.6), { cylinder = "X" } },
		{ "DrumCap", "brass", V(0.34, 0.24, 0.24), V(0, -0.1, -0.6), { cylinder = "X" } },
		{ "Foregrip", "wood", V(0.2, 0.18, 0.4), V(0, 0.15, -1.15) },
		{ "FrontSight", "metal", V(0.05, 0.18, 0.06), V(0, 0.48, -1.5) },
		{ "RearSight", "metal", V(0.16, 0.06, 0.06), V(0, 0.5, 0.1) },
	},
	ringmaster_12 = {
		Muzzle = V(0, 0.38, -2.7), Sight = V(0, 0.57, -0.3), LeftGrip = V(0, -0.02, -1.5), Eject = V(0.16, 0.35, -0.5),
		{ "Stock", "wood", V(0.26, 0.42, 1.2), V(0, 0.05, 0.5) },
		{ "Receiver", "metal", V(0.28, 0.4, 1), V(0, 0.28, -0.5) },
		{ "Barrel", "steel", V(1.75, 0.18, 0.18), V(0, 0.38, -1.825), { cylinder = "Z" } },
		{ "MagazineTube", "metal", V(1.4, 0.16, 0.16), V(0, 0.18, -1.65), { cylinder = "Z" } },
		{ "Pump", "red", V(0.3, 0.26, 0.7), V(0, 0.15, -1.5) },
		{ "Grip", "wood", V(0.2, 0.5, 0.26), V(0, -0.12, 0.05), { tilt = -12 } },
		{ "Trim", "brass", V(0.3, 0.42, 0.08), V(0, 0.28, -0.08) },
		{ "Bead", "brass", V(0.06, 0.12, 0.06), V(0, 0.51, -2.6) },
		{ "Rib", "metal", V(0.08, 0.04, 0.3), V(0, 0.5, -0.4) },
	},
	coaster_ar = {
		Muzzle = V(0, 0.32, -2.5), Sight = V(0, 0.75, -0.1), LeftGrip = V(0, 0.08, -1.5), Eject = V(0.15, 0.4, -0.4),
		{ "Receiver", "metal", V(0.26, 0.42, 1.3), V(0, 0.28, -0.45) },
		{ "Stock", "metal", V(0.2, 0.4, 0.95), V(0, 0.15, 0.625) },
		{ "Handguard", "red", V(0.26, 0.28, 0.9), V(0, 0.3, -1.5) },
		{ "Barrel", "steel", V(0.12, 0.12, 0.65), V(0, 0.32, -2.175) },
		{ "Magazine", "steel", V(0.16, 0.7, 0.34), V(0, -0.2, -0.75), { tilt = 12 } },
		{ "Grip", "metal", V(0.2, 0.5, 0.26), V(0, -0.12, 0.05), { tilt = -12 } },
		{ "TopRail", "steel", V(0.1, 0.12, 0.9), V(0, 0.55, -0.45) },
		{ "RearSight", "metal", V(0.16, 0.08, 0.06), V(0, 0.65, -0.1) },
		{ "FrontSight", "metal", V(0.05, 0.34, 0.06), V(0, 0.58, -1.9) },
	},
	high_striker = {
		Muzzle = V(0, 0.42, -1.45), Sight = V(0, 0.68, 0.1), LeftGrip = V(-0.16, -0.2, 0), Eject = V(0.15, 0.4, -0.2),
		{ "Frame", "steel", V(0.24, 0.42, 0.7), V(0, 0.36, -0.1) },
		{ "Cylinder", "metal", V(0.44, 0.46, 0.46), V(0, 0.36, -0.2), { cylinder = "Z" } },
		{ "Barrel", "steel", V(0.2, 0.26, 1), V(0, 0.42, -0.95) },
		{ "Underlug", "brass", V(0.14, 0.14, 0.8), V(0, 0.22, -0.85) },
		{ "Hammer", "metal", V(0.08, 0.14, 0.14), V(0, 0.5, 0.28) },
		{ "Grip", "wood", V(0.22, 0.64, 0.3), V(0, -0.12, 0.08), { tilt = -10 } },
		{ "TriggerGuard", "metal", V(0.08, 0.06, 0.34), V(0, 0.04, -0.28) },
		{ "BellSight", "red", V(0.06, 0.14, 0.12), V(0, 0.61, -1.36) },
		{ "RearSight", "metal", V(0.16, 0.06, 0.06), V(0, 0.6, 0.1) },
	},
	calliope_lmg = {
		Muzzle = V(0, 0.34, -3.2), Sight = V(0, 0.7, -0.1), LeftGrip = V(0, -0.08, -1.7), Eject = V(0.2, 0.35, -0.5),
		{ "Receiver", "metal", V(0.36, 0.5, 1.6), V(0, 0.3, -0.6) },
		{ "Stock", "wood", V(0.24, 0.46, 1.05), V(0, 0.12, 0.675) },
		{ "Barrel", "steel", V(1.85, 0.16, 0.16), V(0, 0.34, -2.275), { cylinder = "Z" } },
		{ "PipeLeft", "brass", V(1.3, 0.13, 0.13), V(-0.15, 0.42, -2.0), { cylinder = "Z" } },
		{ "PipeRight", "brass", V(1.1, 0.13, 0.13), V(0.15, 0.42, -1.9), { cylinder = "Z" } },
		{ "BeltBox", "red", V(0.42, 0.5, 0.6), V(0, -0.2, -0.8) },
		{ "Grip", "wood", V(0.2, 0.5, 0.26), V(0, -0.2, 0.05), { tilt = -12 } },
		{ "Foregrip", "wood", V(0.3, 0.24, 0.6), V(0, 0.12, -1.7) },
		{ "FrontSight", "metal", V(0.05, 0.3, 0.06), V(0, 0.55, -3) },
		{ "RearSight", "metal", V(0.2, 0.08, 0.06), V(0, 0.59, -0.1) },
	},
}

local function style(part)
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.Massless = true
	part.CastShadow = false
	part.TopSurface = Enum.SurfaceType.Smooth
	part.BottomSurface = Enum.SurfaceType.Smooth
end

local built = {}
for id, spec in WEAPONS do
	local model = Instance.new("Model")
	model.Name = id
	local handle = Instance.new("Part")
	handle.Name = "Handle"
	handle.Size = V(0.4, 0.4, 0.4)
	handle.Transparency = 1
	handle.Anchored = true -- clones stay where they are put; the held copy unanchors itself
	style(handle)
	handle.CFrame = CFrame.identity
	handle.Parent = model
	model.PrimaryPart = handle
	for _, name in { "Muzzle", "Sight", "LeftGrip", "Eject" } do
		local attachment = Instance.new("Attachment")
		attachment.Name = name
		attachment.Position = spec[name]
		attachment.Parent = handle
	end
	local visual = Instance.new("Model")
	visual.Name = "Visual"
	visual.Parent = model
	for _, row in spec do
		if type(row) ~= "table" then
			continue
		end
		local options = row[5] or {}
		local part = Instance.new("Part")
		part.Name = row[1]
		part.Color, part.Material = COLORS[row[2]][1], COLORS[row[2]][2]
		part.Size = row[3]
		style(part)
		local pose = CFrame.new(row[4])
		if options.cylinder then
			part.Shape = Enum.PartType.Cylinder -- long axis is the part's X
			if options.cylinder == "Z" then
				pose *= CFrame.Angles(0, math.rad(90), 0)
			end
		end
		part.CFrame = pose * CFrame.Angles(math.rad(options.tilt or 0), 0, 0)
		part.Parent = visual
		local weld = Instance.new("WeldConstraint")
		weld.Part0 = handle
		weld.Part1 = part
		weld.Parent = part
	end
	local old = assets:FindFirstChild(id)
	if old then
		old:Destroy()
	end
	model.Parent = assets
	table.insert(built, id)
end
game:GetService("ChangeHistoryService"):SetWaypoint("MM_Weapons placeholder models")
return table.concat(built, ",")
