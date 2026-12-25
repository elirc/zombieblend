-- Builds StarterGui.MM_HUD and ReplicatedStorage.MM_UI.DownedMarker. Run in Edit mode (execute_luau).
-- Rebuilds only MM_HUD's own children, so it is safe to run again. Sizes are design units (HudLayout scales them).
local StarterGui = game:GetService("StarterGui")
local RS = game:GetService("ReplicatedStorage")

local NIGHT, PAPER, INK = Color3.fromRGB(14, 13, 20), Color3.fromRGB(226, 209, 172), Color3.fromRGB(46, 30, 24)
local BULB, BLOOD, DEEP = Color3.fromRGB(255, 196, 96), Color3.fromRGB(206, 40, 36), Color3.fromRGB(120, 10, 12)
local WHITE, DIM = Color3.fromRGB(242, 236, 224), Color3.fromRGB(176, 168, 156)
local TICKET, NUMBER, TITLE = Enum.Font.SpecialElite, Enum.Font.Oswald, Enum.Font.Creepster
local V, U, O, S = Vector2.new, UDim2.new, UDim2.fromOffset, UDim2.fromScale
local X, Y = Enum.TextXAlignment, Enum.TextYAlignment

local count = 0
local function mk(class, name, parent, props)
	local inst = Instance.new(class)
	inst.Name = name
	if inst:IsA("GuiObject") then
		inst.BorderSizePixel = 0
		inst.Active = false
		if inst:IsA("TextLabel") then
			inst.BackgroundTransparency = 1
			inst.TextColor3 = WHITE
			inst.Font = NUMBER
			inst.Text = ""
		end
	end
	for key, value in props or {} do
		inst[key] = value
	end
	inst.Parent = parent
	count += 1
	return inst
end
local function corner(parent, radius)
	return mk("UICorner", "Corner", parent, { CornerRadius = radius })
end
local function stroke(parent, color, thickness, transparency)
	return mk("UIStroke", "Stroke", parent, { Color = color, Thickness = thickness, Transparency = transparency or 0 })
end
local function label(name, parent, pos, size, text, textSize, font, color, xAlign, extra)
	local props = { Position = pos, Size = size, Text = text, TextSize = textSize, Font = font, TextColor3 = color, TextXAlignment = xAlign or X.Center, TextYAlignment = Y.Center }
	for k, v in extra or {} do props[k] = v end
	return mk("TextLabel", name, parent, props)
end
local function list(parent, direction, padding, h, v)
	return mk("UIListLayout", "List", parent, { FillDirection = direction, Padding = UDim.new(0, padding), HorizontalAlignment = h, VerticalAlignment = v, SortOrder = Enum.SortOrder.LayoutOrder })
end
local VERT, HORIZ = Enum.FillDirection.Vertical, Enum.FillDirection.Horizontal
local HA, VA = Enum.HorizontalAlignment, Enum.VerticalAlignment

local hud = StarterGui:FindFirstChild("MM_HUD")
if not hud then
	hud = Instance.new("ScreenGui")
	hud.Name = "MM_HUD"
	hud.Parent = StarterGui
end
hud.ResetOnSpawn = false
hud.IgnoreGuiInset = true
hud.ClipToDeviceSafeArea = false -- lets the full-screen tints reach under notches
hud.SafeAreaCompatibility = Enum.SafeAreaCompatibility.None -- HudLayout sizes those tints; nothing else may grow
hud.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
hud.DisplayOrder = 5
hud.Enabled = false -- MM_UIClient enables it; keeps the shared Edit viewport clear
hud:ClearAllChildren()

-- Full-screen layers ---------------------------------------------------------------------------
mk("Frame", "Shade", hud, { Size = S(1, 1), BackgroundColor3 = NIGHT, BackgroundTransparency = 1, ZIndex = 1 })
local vignette = mk("Frame", "Vignette", hud, { Size = S(1, 1), BackgroundTransparency = 1, ZIndex = 2 })
for _, e in {
	{ "Top", U(0, 0, 0, 0), U(1, 0, 0.3, 0), 90 }, { "Bottom", U(0, 0, 0.7, 0), U(1, 0, 0.3, 0), 270 },
	{ "Left", U(0, 0, 0, 0), U(0.24, 0, 1, 0), 0 }, { "Right", U(0.76, 0, 0, 0), U(0.24, 0, 1, 0), 180 },
} do
	local edge = mk("Frame", e[1], vignette, { Position = e[2], Size = e[3], BackgroundColor3 = DEEP, BackgroundTransparency = 1 })
	mk("UIGradient", "Fade", edge, { Rotation = e[4], Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(0.45, 0.55), NumberSequenceKeypoint.new(1, 1) }) })
end

local canvas = mk("Frame", "Canvas", hud, { AnchorPoint = V(0.5, 0.5), Position = S(0.5, 0.5), Size = O(1600, 1000), BackgroundTransparency = 1, ZIndex = 3 })
mk("UIScale", "UIScale", canvas, { Scale = 1 })

-- Round sign -----------------------------------------------------------------------------------
local marquee = mk("Frame", "Marquee", canvas, { AnchorPoint = V(0.5, 0), Position = U(0.5, 0, 0, 14), Size = O(300, 116), BackgroundColor3 = NIGHT, BackgroundTransparency = 0.18 })
corner(marquee, UDim.new(0, 12))
stroke(marquee, BULB, 2, 0.45)
for _, row in { { "BulbsTop", 8 }, { "BulbsBottom", 100 } } do
	local bulbs = mk("Frame", row[1], marquee, { Position = O(12, row[2]), Size = O(276, 8), BackgroundTransparency = 1 })
	list(bulbs, HORIZ, 19, HA.Center, VA.Center)
	for i = 1, 11 do
		local bulb = mk("Frame", "Bulb" .. i, bulbs, { Size = O(8, 8), BackgroundColor3 = BULB, LayoutOrder = i })
		corner(bulb, UDim.new(1, 0))
	end
end
label("Caption", marquee, O(0, 20), U(1, 0, 0, 22), "ROUND", 24, TICKET, DIM)
label("Number", marquee, O(0, 36), U(1, 0, 0, 66), "-", 74, NUMBER, BULB)
local status = label("Status", marquee, U(0.5, 0, 1, 6), O(560, 34), "", 28, TICKET, WHITE, nil, { AnchorPoint = V(0.5, 0) })
stroke(status, NIGHT, 2, 0.2)

-- Points: one ticket for the local player, plain rows for teammates --------------------------------
local points = mk("Frame", "Points", canvas, { AnchorPoint = V(0, 1), Position = U(0, 28, 1, -28), Size = O(330, 256), BackgroundTransparency = 1 })
list(points, VERT, 6, HA.Left, VA.Bottom)
for i = 1, 3 do
	local row = mk("Frame", "Team" .. i, points, { Size = O(300, 44), BackgroundColor3 = NIGHT, BackgroundTransparency = 0.35, LayoutOrder = i, Visible = false })
	corner(row, UDim.new(0, 6))
	mk("Frame", "Stripe", row, { Size = U(0, 6, 1, 0), BackgroundColor3 = DIM })
	label("PlayerName", row, O(18, 0), O(160, 44), "", 24, TICKET, WHITE, X.Left, { TextTruncate = Enum.TextTruncate.AtEnd })
	label("Value", row, O(180, 0), O(110, 44), "0", 34, NUMBER, WHITE, X.Right)
end
local ticket = mk("Frame", "LocalCard", points, { Size = O(330, 100), BackgroundColor3 = PAPER, LayoutOrder = 10 })
corner(ticket, UDim.new(0, 8))
mk("UIGradient", "Paper", ticket, { Rotation = 80, Color = ColorSequence.new(Color3.new(1, 1, 1), Color3.fromRGB(206, 190, 160)) })
local stub = mk("Frame", "Stub", ticket, { Position = U(1, -56, 0, 0), Size = U(0, 56, 1, 0), BackgroundColor3 = BLOOD })
corner(stub, UDim.new(0, 8))
label("Admit", stub, S(0.5, 0.5), O(100, 40), "ADMIT\nONE", 20, TICKET, PAPER, nil, { AnchorPoint = V(0.5, 0.5), Rotation = 90 })
local tear = mk("Frame", "Tear", ticket, { Position = U(1, -66, 0, 6), Size = U(0, 3, 1, -12), BackgroundTransparency = 1 })
list(tear, VERT, 6, HA.Center, VA.Center)
for i = 1, 8 do
	mk("Frame", "Dash" .. i, tear, { Size = O(3, 5), BackgroundColor3 = INK, BackgroundTransparency = 0.4, LayoutOrder = i })
end
label("PlayerName", ticket, O(18, 8), O(236, 28), "", 24, TICKET, INK, X.Left, { TextTruncate = Enum.TextTruncate.AtEnd })
label("Value", ticket, O(18, 34), O(236, 62), "0", 68, NUMBER, INK, X.Left)
local gains = mk("Frame", "Gains", ticket, { Position = U(1, 14, 0, 0), Size = O(140, 100), BackgroundTransparency = 1 })
for i = 1, 8 do
	local gain = label("Gain" .. i, gains, O(0, 56), O(140, 36), "", 32, NUMBER, BULB, X.Left, { Visible = false })
	stroke(gain, NIGHT, 2, 0.2)
end

-- Perks ------------------------------------------------------------------------------------------
local perks = mk("Frame", "Perks", canvas, { AnchorPoint = V(0.5, 1), Position = U(0.5, 0, 1, -28), Size = O(310, 70), BackgroundTransparency = 1 })
list(perks, HORIZ, 10, HA.Center, VA.Center)
for i, p in { { "SecondAct", "SA", Color3.fromRGB(40, 190, 180) }, { "StrongmanTonic", "ST", Color3.fromRGB(200, 40, 40) }, { "JitterFizz", "JF", Color3.fromRGB(190, 210, 40) }, { "BarkersBrew", "BB", Color3.fromRGB(230, 130, 30) } } do
	local tile = mk("Frame", p[1], perks, { Size = O(68, 68), BackgroundColor3 = p[3], LayoutOrder = i, Visible = false })
	corner(tile, UDim.new(0.5, 0))
	stroke(tile, PAPER, 3, 0.1)
	mk("UIScale", "Pop", tile, { Scale = 1 })
	label("Initials", tile, O(0, 0), S(1, 1), p[2], 32, NUMBER, NIGHT)
end

-- Ammo and power -----------------------------------------------------------------------------------
local ammo = mk("Frame", "Ammo", canvas, { AnchorPoint = V(1, 1), Position = U(1, -28, 1, -28), Size = O(330, 236), BackgroundTransparency = 1 })
local power = mk("Frame", "Power", ammo, { AnchorPoint = V(1, 0), Position = U(1, 0, 0, 0), Size = O(186, 36), BackgroundColor3 = NIGHT, BackgroundTransparency = 0.35 })
corner(power, UDim.new(0.5, 0))
local lamp = mk("Frame", "Lamp", power, { Position = O(12, 11), Size = O(14, 14), BackgroundColor3 = Color3.fromRGB(96, 74, 52) })
corner(lamp, UDim.new(1, 0))
label("Label", power, O(38, 0), O(142, 36), "POWER OUT", 24, TICKET, DIM, X.Left)
local hint = label("Hint", ammo, U(0, 0, 0, 44), U(1, 0, 0, 34), "", 26, TICKET, BULB, X.Right)
stroke(hint, NIGHT, 2, 0.2)
local panel = mk("Frame", "Panel", ammo, { Position = O(0, 84), Size = O(330, 152), BackgroundColor3 = NIGHT, BackgroundTransparency = 0.28 })
corner(panel, UDim.new(0, 10))
label("Weapon", panel, O(18, 10), O(294, 30), "-", 26, TICKET, PAPER, X.Right, { TextTruncate = Enum.TextTruncate.AtEnd })
label("Mag", panel, O(18, 38), O(178, 88), "--", 98, NUMBER, WHITE, X.Right)
label("Reserve", panel, O(204, 66), O(108, 48), "/ --", 38, NUMBER, DIM, X.Left)
local bar = mk("Frame", "Bar", panel, { Position = O(18, 132), Size = O(294, 8), BackgroundColor3 = Color3.fromRGB(60, 54, 56) })
corner(bar, UDim.new(1, 0))
local fill = mk("Frame", "Fill", bar, { Size = S(1, 1), BackgroundColor3 = BULB })
corner(fill, UDim.new(1, 0))

-- Crosshair and hit marker ---------------------------------------------------------------------------
local cross = mk("Frame", "Crosshair", canvas, { AnchorPoint = V(0.5, 0.5), Position = S(0.5, 0.5), Size = O(0, 0), BackgroundTransparency = 1 })
for _, c in { { "Top", V(0.5, 1), O(0, -10), O(3, 14) }, { "Bottom", V(0.5, 0), O(0, 10), O(3, 14) }, { "Left", V(1, 0.5), O(-10, 0), O(14, 3) }, { "Right", V(0, 0.5), O(10, 0), O(14, 3) }, { "Dot", V(0.5, 0.5), O(0, 0), O(4, 4) } } do
	local line = mk("Frame", c[1], cross, { AnchorPoint = c[2], Position = c[3], Size = c[4], BackgroundColor3 = WHITE, BackgroundTransparency = 0.1 })
	stroke(line, NIGHT, 1, 0.4)
end
local marker = mk("Frame", "HitMarker", canvas, { AnchorPoint = V(0.5, 0.5), Position = S(0.5, 0.5), Size = O(0, 0), BackgroundTransparency = 1, Rotation = 45 })
mk("UIScale", "Pop", marker, { Scale = 1 })
for _, c in { { "Top", V(0.5, 1), O(0, -12) }, { "Bottom", V(0.5, 0), O(0, 12) }, { "Left", V(1, 0.5), O(-12, 0) }, { "Right", V(0, 0.5), O(12, 0) } } do
	local vertical = c[1] == "Top" or c[1] == "Bottom"
	mk("Frame", c[1], marker, { AnchorPoint = c[2], Position = c[3], Size = if vertical then O(4, 16) else O(16, 4), BackgroundColor3 = WHITE, BackgroundTransparency = 1 })
end

-- Toasts -------------------------------------------------------------------------------------------------
local toasts = mk("Frame", "Toasts", canvas, { AnchorPoint = V(0.5, 0), Position = U(0.5, 0, 0, 178), Size = O(640, 146), BackgroundTransparency = 1 })
list(toasts, VERT, 6, HA.Center, VA.Top)
for i = 1, 3 do
	local t = label("Toast" .. i, toasts, O(0, 0), O(640, 44), "", 28, TICKET, WHITE, nil, { BackgroundColor3 = NIGHT, BackgroundTransparency = 0.25, LayoutOrder = i, Visible = false, TextTruncate = Enum.TextTruncate.AtEnd })
	local band = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.16, 0), NumberSequenceKeypoint.new(0.84, 0), NumberSequenceKeypoint.new(1, 1) })
	mk("UIGradient", "Band", t, { Transparency = band })
end

-- Downed, spectating, title, game over ----------------------------------------------------------------------
local downed = mk("Frame", "Downed", canvas, { AnchorPoint = V(0.5, 0.5), Position = S(0.5, 0.66), Size = O(620, 170), BackgroundTransparency = 1, Visible = false })
stroke(label("Title", downed, O(0, 0), U(1, 0, 0, 76), "YOU'RE DOWN", 72, TITLE, BLOOD), NIGHT, 3, 0.1)
local bleed = mk("Frame", "Bar", downed, { AnchorPoint = V(0.5, 0), Position = U(0.5, 0, 0, 88), Size = O(460, 16), BackgroundColor3 = NIGHT, BackgroundTransparency = 0.2 })
corner(bleed, UDim.new(1, 0))
stroke(bleed, PAPER, 2, 0.4)
corner(mk("Frame", "Fill", bleed, { Size = S(1, 1), BackgroundColor3 = BLOOD }), UDim.new(1, 0))
stroke(label("Info", downed, U(0.5, -380, 0, 116), O(760, 40), "", 28, TICKET, WHITE), NIGHT, 2, 0.2) -- wide enough for a 20-letter name

local spectate = mk("Frame", "Spectate", canvas, { AnchorPoint = V(0.5, 1), Position = U(0.5, 0, 1, -270), Size = O(620, 96), BackgroundColor3 = NIGHT, BackgroundTransparency = 0.25, Visible = false })
corner(spectate, UDim.new(0, 10))
stroke(spectate, BULB, 2, 0.5)
label("Title", spectate, O(0, 10), U(1, 0, 0, 42), "SPECTATING", 38, NUMBER, BULB)
label("Info", spectate, O(0, 52), U(1, 0, 0, 34), "You're back in at the next intermission", 26, TICKET, WHITE)

local title = mk("Frame", "TitleCard", canvas, { AnchorPoint = V(0.5, 0.5), Position = S(0.5, 0.33), Size = U(0.94, 0, 0, 260), BackgroundTransparency = 1, Visible = false })
local big = label("Title", title, O(0, 0), U(1, 0, 0, 180), "MIDNIGHT MIDWAY", 150, TITLE, BULB, nil, { TextScaled = true })
mk("UITextSizeConstraint", "Limit", big, { MaxTextSize = 160, MinTextSize = 40 })
stroke(big, DEEP, 5, 0)
stroke(label("Sub", title, O(0, 184), U(1, 0, 0, 44), "ONE NIGHT ONLY", 36, TICKET, PAPER), NIGHT, 2, 0.2)

local over = mk("Frame", "GameOver", canvas, { AnchorPoint = V(0.5, 0.5), Position = S(0.5, 0.52), Size = U(0.94, 0, 0, 560), BackgroundColor3 = PAPER, Visible = false })
mk("UISizeConstraint", "Limit", over, { MaxSize = V(1040, 560) })
corner(over, UDim.new(0, 12))
mk("UIGradient", "Paper", over, { Rotation = 80, Color = ColorSequence.new(Color3.new(1, 1, 1), Color3.fromRGB(206, 190, 160)) })
label("Title", over, O(0, 24), U(1, 0, 0, 84), "THE SHOW IS OVER", 76, TITLE, BLOOD)
label("Rounds", over, O(0, 110), U(1, 0, 0, 44), "", 36, TICKET, INK)
local tbl = mk("Frame", "Table", over, { Position = O(30, 172), Size = U(1, -60, 0, 290), BackgroundTransparency = 1 })
list(tbl, VERT, 6, HA.Center, VA.Top)
local COLUMNS = { { "PlayerName", 0, 0.32, "PLAYER" }, { "Points", 0.32, 0.16, "POINTS" }, { "Kills", 0.48, 0.12, "KILLS" }, { "Headshots", 0.6, 0.15, "HEADS" }, { "Downs", 0.75, 0.12, "DOWNS" }, { "Revives", 0.87, 0.13, "SAVES" } }
for i = 0, 4 do
	local head = i == 0
	local row = mk("Frame", if head then "Header" else "Row" .. i, tbl, { Size = U(1, 0, 0, if head then 36 else 56), BackgroundColor3 = INK, BackgroundTransparency = if head then 1 else 0.88, LayoutOrder = i, Visible = head })
	corner(row, UDim.new(0, 6))
	for _, c in COLUMNS do
		local first = c[1] == "PlayerName"
		label(c[1], row, U(c[2], if first then 14 else 0, 0, 0), U(c[3], if first then -14 else 0, 1, 0), if head then c[4] else "", if head then 24 elseif first then 28 else 38, if head or first then TICKET else NUMBER, INK, if first then X.Left else X.Center, { TextTruncate = Enum.TextTruncate.AtEnd })
	end
end
label("Next", over, U(0, 0, 1, -72), U(1, 0, 0, 40), "", 30, TICKET, INK)
-- While a Modal button is visible the engine unlocks the mouse, which first person otherwise pins to the centre.
mk("TextButton", "FreePointer", over, { Size = S(1, 1), BackgroundTransparency = 1, Text = "", ZIndex = 0, Modal = true, AutoButtonColor = false, Selectable = false })

-- Optional touch buttons: builder 02 binds them by name, this HUD only shows or hides them ----------------------
local touch = mk("Frame", "Touch", hud, { Size = S(1, 1), BackgroundTransparency = 1, ZIndex = 4, Visible = false })
for _, b in { { "Fire", -176, -150, 84, "FIRE" }, { "Aim", -96, -178, 64, "AIM" }, { "Reload", -256, -112, 56, "LOAD" }, { "SwitchWeapon", -24, -176, 56, "SWAP" }, { "Melee", -260, -40, 56, "HIT" }, { "Sprint", -186, -40, 56, "RUN" } } do
	local button = mk("TextButton", b[1], touch, { AnchorPoint = V(1, 1), Position = U(1, b[2], 1, b[3]), Size = O(b[4], b[4]), BackgroundColor3 = NIGHT, BackgroundTransparency = 0.45, Text = b[5], TextSize = 14, Font = NUMBER, TextColor3 = WHITE, Active = true, AutoButtonColor = true })
	corner(button, UDim.new(1, 0))
	stroke(button, BULB, 2, 0.4).ApplyStrokeMode = Enum.ApplyStrokeMode.Border
end

-- Template for the marker over a downed teammate (cloned into PlayerGui at runtime) ---------------------------------
local folder = RS:FindFirstChild("MM_UI")
if not folder then
	folder = Instance.new("Folder")
	folder.Name = "MM_UI"
	folder.Parent = RS
end
local old = folder:FindFirstChild("DownedMarker")
if old then old:Destroy() end
local billboard = mk("BillboardGui", "DownedMarker", folder, { Size = O(150, 62), StudsOffsetWorldSpace = Vector3.new(0, 2.5, 0), AlwaysOnTop = true, LightInfluence = 0, MaxDistance = 400, ResetOnSpawn = false, Enabled = false })
stroke(label("PlayerName", billboard, O(0, 0), U(1, 0, 0, 22), "", 18, TICKET, WHITE, nil, { TextTruncate = Enum.TextTruncate.AtEnd }), NIGHT, 2, 0.2)
stroke(label("Status", billboard, O(0, 22), U(1, 0, 0, 24), "DOWN", 20, NUMBER, BLOOD), NIGHT, 2, 0.2)
local mbar = mk("Frame", "Bar", billboard, { AnchorPoint = V(0.5, 0), Position = U(0.5, 0, 0, 50), Size = O(100, 8), BackgroundColor3 = NIGHT, BackgroundTransparency = 0.2 })
corner(mbar, UDim.new(1, 0))
corner(mk("Frame", "Fill", mbar, { Size = S(1, 1), BackgroundColor3 = BLOOD }), UDim.new(1, 0))

game:GetService("ChangeHistoryService"):SetWaypoint("MM 05: build HUD")
return count
