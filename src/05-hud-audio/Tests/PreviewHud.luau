--!strict
-- Edit-mode layout preview (not used by the game). Draws a filled-in copy of the HUD at a chosen screen size
-- inside MM_HUD.Preview, scaled to fit the Studio viewport. Usage, in Edit:
--   local ui = game.ReplicatedStorage.MM_UI:Clone(); local P = require(ui.Tests.PreviewHud)
--   P.show(game.StarterGui.MM_HUD, "phone", "play")   ... take a screenshot ...   P.clear(game.StarterGui.MM_HUD)
local ui = script.Parent.Parent
local HudView = require(ui.HudView)
local Theme = require(ui.Theme)

local Preview = {}

-- size in pixels, touch, safe-area insets (left, top, right, bottom)
Preview.Screens = {
	phone = { Vector2.new(874, 402), true, { 62, 0, 62, 21 } },
	smallphone = { Vector2.new(667, 375), true, { 0, 0, 0, 0 } },
	portrait = { Vector2.new(402, 874), true, { 0, 59, 0, 34 } },
	tablet = { Vector2.new(1180, 820), true, { 0, 0, 0, 0 } },
	laptop = { Vector2.new(1280, 720), false, { 0, 0, 0, 0 } },
	desktop = { Vector2.new(1920, 1080), false, { 0, 0, 0, 0 } },
	wide = { Vector2.new(3440, 1440), false, { 0, 0, 0, 0 } },
	superwide = { Vector2.new(3840, 1080), false, { 0, 0, 0, 0 } },
	window = { Vector2.new(800, 600), false, { 0, 0, 0, 0 } },
}

local LAYERS = { "Shade", "Vignette", "Canvas", "Touch" }

function Preview.clear(hud: any)
	local old = hud:FindFirstChild("Preview")
	if old then
		old:Destroy()
	end
	hud.Canvas.Visible = true
	hud.Enabled = false
end

function Preview.fill(view: any, state: string)
	view:setRound(17)
	view:setStatus(if state == "play" then "INTERMISSION 0:08" else "")
	view:setLocalPoints("LongDisplayName_Here", 112450)
	view:setTeammate(1, { name = "Marigold", points = 3120, state = "Alive", color = Theme.PlayerColors[2] })
	view:setTeammate(2, { name = "Barnaby_The_Second", points = 880, state = "Downed", color = Theme.PlayerColors[3] })
	view:setTeammate(3, { name = "Otto", points = 90, state = "Spectating", color = Theme.PlayerColors[4] })
	view:setPower(state == "play")
	view:setAmmo({ name = "Midway Carbine", mag = 2, magSize = 10, reserve = 100, reloading = false }, "R")
	view:setCrosshair(state == "play" or state == "title", 14)
	view:setPlayable(state == "play" or state == "title")
	if state == "play" then
		for _, delta in { 10, 90, -950 } do
			view:gain(delta)
		end
		for _, id in Theme.PerkOrder do
			view:setPerk(id, true)
		end
		view:hit(true, false)
		view:toast("Wheel Yard Gate is open", "info")
		view:toast("Not enough points. Need 1,500", "bad")
		view:toast("Barnaby_The_Second is back up", "good")
		view:setVignette(0.35, false)
	elseif state == "title" then
		view:showTitle()
	elseif state == "downed" then
		view:setVignette(0.9, false)
		view:setDowned(0.6, "YOU'RE DOWN", "WWWWWWWWWWWWWWWWWWWW is close enough to help")
	elseif state == "spectate" then
		view:setSpectating(true, nil)
	elseif state == "gameover" then
		view:setShade(0.35)
		local row = { name = "Barnaby_The_Second", points = 112450, kills = 1204, headshots = 318, downs = 4, revives = 12 }
		view:setGameOver(true, 17, { row, row, row, row })
		view:setNextGame("NEXT SHOW IN 0:11")
	end
end

function Preview.show(hud: any, screen: string, state: string): any
	Preview.clear(hud)
	local def = Preview.Screens[screen]
	local size: Vector2, touch: boolean, inset: { number } = def[1] :: any, def[2] :: any, def[3] :: any
	local host = hud.AbsoluteSize
	local frame = Instance.new("Frame")
	frame.Name = "Preview"
	frame.BackgroundColor3 = Color3.fromRGB(40, 46, 60)
	frame.AnchorPoint = Vector2.new(0.5, 0.5)
	frame.Position = UDim2.fromScale(0.5, 0.5)
	frame.Size = UDim2.fromOffset(size.X, size.Y)
	frame.ClipsDescendants = true
	frame.ZIndex = 50
	local fit = Instance.new("UIScale")
	fit.Scale = math.min((host.X - 16) / size.X, (host.Y - 16) / size.Y)
	fit.Parent = frame
	-- Stand-in for Roblox's top bar buttons
	local bar = Instance.new("Frame")
	bar.Name = "TopBarStandIn"
	bar.Size = UDim2.fromOffset(96, 44)
	bar.Position = UDim2.fromOffset(inset[1] + 12, 12)
	bar.BackgroundColor3 = Color3.new(0, 0, 0)
	bar.BackgroundTransparency = 0.5
	bar.Parent = frame
	local safe = Instance.new("Frame")
	safe.Name = "Safe"
	safe.BackgroundTransparency = 1
	safe.Position = UDim2.fromOffset(inset[1], inset[2])
	safe.Size = UDim2.fromOffset(size.X - inset[1] - inset[3], size.Y - inset[2] - inset[4])
	safe.Parent = frame
	for _, name in LAYERS do
		hud[name]:Clone().Parent = safe
	end
	local view = HudView.new(safe, true)
	local area = safe.Size
	local centre = Vector2.new((inset[3] - inset[1]) / 2, (inset[4] - inset[2]) / 2)
	local spec = view:layout(Vector2.new(area.X.Offset, area.Y.Offset), touch, centre, size)
	Preview.fill(view, state)
	hud.Canvas.Visible = false
	frame.Parent = hud
	hud.Enabled = true
	return { spec = spec, fit = fit.Scale, frame = frame, safe = safe }
end

-- Every visible label, button and panel that pokes outside its screen, or whose text does not fit.
function Preview.problems(info: any): { string }
	local out = {}
	local fit = info.fit
	local lo, hi = info.safe.AbsolutePosition, info.safe.AbsolutePosition + info.safe.AbsoluteSize
	local function shown(g: Instance): boolean
		local node: any = g
		while node and node ~= info.safe do
			if node:IsA("GuiObject") and not node.Visible then
				return false
			end
			node = node.Parent
		end
		return true
	end
	for _, g in info.safe:GetDescendants() do
		if g:IsA("GuiObject") and shown(g) then
			local a, b = g.AbsolutePosition, g.AbsolutePosition + g.AbsoluteSize
			local drawn = g.BackgroundTransparency < 1 or (g:IsA("TextLabel") and g.Text ~= "")
			local tint = g.Name == "Shade" or g.Parent.Name == "Vignette" -- meant to cover the unsafe area too
			if drawn and not tint and (a.X < lo.X - 1 or a.Y < lo.Y - 1 or b.X > hi.X + 1 or b.Y > hi.Y + 1) then
				table.insert(out, "off-screen: " .. g:GetFullName():gsub("^.*Safe%.", ""))
			end
			if g:IsA("TextLabel") and g.Text ~= "" and g.Rotation == 0 then
				if not g.TextFits and g.TextTruncate == Enum.TextTruncate.None then
					table.insert(out, "text does not fit: " .. g:GetFullName():gsub("^.*Safe%.", ""))
				end
				local px = g.TextSize * info.spec.scale
				if not g.TextScaled and px < 10 then
					table.insert(out, ("text %.1f px: %s"):format(px, g.Name))
				end
			end
		end
	end
	-- Overlap between the main panels
	local canvas = info.safe.Canvas
	local rects = {}
	local function add(name: string, g: any)
		if g and shown(g) then
			table.insert(rects, { name, g.AbsolutePosition, g.AbsolutePosition + g.AbsoluteSize })
		end
	end
	add("Marquee", canvas.Marquee)
	for i = 1, 3 do
		add("Team" .. i, canvas.Points["Team" .. i])
		add("Toast" .. i, canvas.Toasts["Toast" .. i])
		-- toast bands fade out at the sides, so only the middle 68% counts
		if rects[#rects] and rects[#rects][1] == "Toast" .. i then
			local r = rects[#rects]
			local pad = Vector2.new((r[3].X - r[2].X) * 0.16, 0)
			r[2], r[3] = r[2] + pad, r[3] - pad
		end
	end
	add("LocalCard", canvas.Points.LocalCard)
	for _, id in Theme.PerkOrder do
		add("Perk " .. id, canvas.Perks[id])
	end
	add("AmmoPanel", canvas.Ammo.Panel)
	add("Power", canvas.Ammo.Power)
	add("Downed", canvas.Downed)
	add("Spectate", canvas.Spectate)
	add("GameOver", canvas.GameOver)
	if info.safe.Touch.Visible then
		for _, b in info.safe.Touch:GetChildren() do
			add("Touch." .. b.Name, b)
		end
	end
	for i = 1, #rects do
		for j = i + 1, #rects do
			local p, q = rects[i], rects[j]
			local w = math.min(p[3].X, q[3].X) - math.max(p[2].X, q[2].X)
			local h = math.min(p[3].Y, q[3].Y) - math.max(p[2].Y, q[2].Y)
			if w > 1.5 * fit and h > 1.5 * fit then
				table.insert(out, ("overlap: %s / %s (%.0f x %.0f px)"):format(p[1], q[1], w / fit, h / fit))
			end
		end
	end
	return out
end

return Preview
