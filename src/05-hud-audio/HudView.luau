--!strict
-- MM_UI.HudView: draws HUD state onto an MM_HUD instance tree. It knows nothing about game state or players;
-- HudController feeds it. instant = true applies tween goals at once (used for layout checks in Edit mode).
local TweenService = game:GetService("TweenService")

local Format = require(script.Parent.Format)
local HudLayout = require(script.Parent.HudLayout)
local Theme = require(script.Parent.Theme)

local HudView = {}
HudView.__index = HudView

export type PointsRow = { name: string, points: number?, state: string?, color: Color3 }
export type ScoreRow = { name: string, points: number, kills: number, headshots: number, downs: number, revives: number }

local QUICK = TweenInfo.new(0.18, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)

local function setText(label: any, text: string)
	if label.Text ~= text then
		label.Text = text
	end
end

function HudView.new(root: Instance, instant: boolean?)
	local canvas = root:WaitForChild("Canvas", 10) :: any
	assert(canvas, "MM_HUD.Canvas is missing")
	local self = setmetatable({
		root = root :: any,
		canvas = canvas,
		instant = instant == true,
		scale = 1,
		touch = false,
		playable = true,
		tweens = {} :: { [Instance]: Tween },
		nextGain = 1,
		nextToast = 0,
		toastIds = {} :: { [any]: number },
		vignette = 0,
		pulse = false,
		pulseId = 0,
		titleShown = false,
		reloading = false,
		flourishId = 0,
	}, HudView)
	return self
end

export type View = typeof(HudView.new(nil :: any))

function HudView.tween(self: View, target: Instance, info: TweenInfo, goal: { [string]: any })
	local old = self.tweens[target]
	if old then
		old:Cancel()
		self.tweens[target] = nil
	end
	if self.instant then
		for key, value in goal do
			(target :: any)[key] = value
		end
		return
	end
	local tween = TweenService:Create(target, info, goal)
	self.tweens[target] = tween
	tween.Completed:Once(function()
		if self.tweens[target] == tween then
			self.tweens[target] = nil
		end
	end)
	tween:Play()
end

function HudView.layout(self: View, size: Vector2, isTouch: boolean, centre: Vector2?, viewport: Vector2?)
	local spec = HudLayout.compute(size, isTouch)
	self.scale = spec.scale
	HudLayout.apply(self.root, spec, centre, viewport)
	self.touch = isTouch
	self:setPlayable(self.playable)
	return spec
end

-- Round sign -----------------------------------------------------------------------------------

function HudView.setRound(self: View, round: any)
	setText(self.canvas.Marquee.Number, Format.roundText(round))
end

local function setBulbs(marquee: any, lit: (number) -> boolean)
	for row, name in { "BulbsTop", "BulbsBottom" } do
		for i = 1, 11 do
			marquee[name]["Bulb" .. i].BackgroundColor3 = if lit(i + row) then Theme.Bulb else Theme.BulbOff
		end
	end
end

-- Bulbs chase around the sign and the number drops in.
function HudView.roundFlourish(self: View)
	local marquee = self.canvas.Marquee
	self.flourishId += 1
	local id = self.flourishId
	if self.instant then
		return
	end
	marquee.Number.TextColor3 = Theme.Blood
	marquee.Number.TextSize = 110
	self:tween(marquee.Number, TweenInfo.new(1.2, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { TextSize = 74, TextColor3 = Theme.Bulb })
	task.spawn(function()
		for step = 1, 20 do
			if self.flourishId ~= id then
				return
			end
			setBulbs(marquee, function(i)
				return (i + step) % 3 ~= 0
			end)
			task.wait(0.12)
		end
		setBulbs(marquee, function()
			return true
		end)
	end)
end

function HudView.setStatus(self: View, text: string)
	setText(self.canvas.Marquee.Status, text)
end

-- Points -----------------------------------------------------------------------------------------

function HudView.setLocalPoints(self: View, name: string, points: number?)
	local card = self.canvas.Points.LocalCard
	setText(card.PlayerName, name)
	setText(card.Value, Format.commas(points))
end

function HudView.setTeammate(self: View, slot: number, row: PointsRow?)
	local frame = self.canvas.Points:FindFirstChild("Team" .. slot)
	if not frame then
		return
	end
	frame.Visible = row ~= nil
	if not row then
		return
	end
	local down = row.state == "Downed" or row.state == "SelfReviving"
	local out = row.state == "Spectating"
	frame.Stripe.BackgroundColor3 = if down then Theme.Blood else row.color
	frame.BackgroundColor3 = if down then Theme.BloodDeep else Theme.Night
	setText(frame.PlayerName, row.name)
	setText(frame.Value, if down then "DOWN" elseif out then "OUT" else Format.commas(row.points))
	frame.Value.TextColor3 = if out then Theme.Dim else Theme.White
	frame.PlayerName.TextColor3 = if out then Theme.Dim else Theme.White
end

function HudView.gain(self: View, delta: number)
	local gains = self.canvas.Points.LocalCard.Gains
	local label = gains["Gain" .. self.nextGain]
	local lane = (self.nextGain - 1) % 4
	self.nextGain = self.nextGain % 8 + 1
	setText(label, Format.signed(delta))
	label.TextColor3 = if delta >= 0 then Theme.Bulb else Theme.Blood
	label.TextTransparency = 0
	label.Stroke.Transparency = 0.2
	label.Position = UDim2.fromOffset(lane * 14, 60)
	label.Visible = true
	local info = TweenInfo.new(1.1, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
	if self.instant then
		label.Position = UDim2.fromOffset(lane * 14, 60 - lane * 34)
		return
	end
	self:tween(label, info, { Position = UDim2.fromOffset(lane * 14, -30), TextTransparency = 1 })
	self:tween(label.Stroke, info, { Transparency = 1 })
end

-- Weapon -----------------------------------------------------------------------------------------

export type Ammo = { name: string?, mag: any, magSize: any, reserve: any, reloading: any }

function HudView.setAmmo(self: View, ammo: Ammo, glyph: string?)
	local panel = self.canvas.Ammo.Panel
	local state = Format.ammoState(ammo.mag, ammo.magSize, ammo.reserve, ammo.reloading)
	setText(panel.Weapon, if ammo.name and ammo.name ~= "" then ammo.name else "-")
	setText(panel.Mag, if state == "none" then "--" else tostring(math.floor(ammo.mag)))
	setText(panel.Reserve, "/ " .. (if type(ammo.reserve) == "number" then tostring(math.floor(ammo.reserve)) else "--"))
	local urgent = state == "low" or state == "reload" or state == "empty"
	panel.Mag.TextColor3 = if urgent then Theme.Blood else Theme.White
	setText(self.canvas.Ammo.Hint, Format.ammoHint(state, ammo.reserve, glyph))
	self.canvas.Ammo.Hint.TextColor3 = if state == "empty" then Theme.Blood else Theme.Bulb
	self.reloading = state == "reloading"
	if not self.reloading then
		local size = if type(ammo.magSize) == "number" then math.max(1, ammo.magSize) else 1
		local fraction = if state == "none" then 0 else math.clamp(ammo.mag / size, 0, 1)
		panel.Bar.Fill.BackgroundColor3 = if urgent then Theme.Blood else Theme.Bulb
		self:tween(panel.Bar.Fill, QUICK, { Size = UDim2.fromScale(fraction, 1) })
	end
end

function HudView.reloadProgress(self: View, duration: number)
	local fill = self.canvas.Ammo.Panel.Bar.Fill
	fill.BackgroundColor3 = Theme.White
	fill.Size = UDim2.fromScale(if self.instant then 0.6 else 0, 1)
	if not self.instant then
		self:tween(fill, TweenInfo.new(math.max(0.1, duration), Enum.EasingStyle.Linear), { Size = UDim2.fromScale(1, 1) })
	end
end

function HudView.setPower(self: View, on: boolean)
	local power = self.canvas.Ammo.Power
	power.Lamp.BackgroundColor3 = if on then Theme.Bulb else Theme.BulbOff
	power.Label.TextColor3 = if on then Theme.Bulb else Theme.Dim
	setText(power.Label, if on then "POWER ON" else "POWER OUT")
end

function HudView.setPerk(self: View, id: string, owned: boolean, color: Color3?)
	local tile = self.canvas.Perks:FindFirstChild(id)
	if not tile then
		return
	end
	if color then
		tile.BackgroundColor3 = color
	end
	if owned and not tile.Visible and not self.instant then
		tile.Pop.Scale = 1.5
		self:tween(tile.Pop, TweenInfo.new(0.4, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 })
	end
	tile.Visible = owned
end

-- Weapon panel and touch buttons only show while the player can act.
function HudView.setPlayable(self: View, playable: boolean)
	self.playable = playable
	self.canvas.Ammo.Panel.Visible = playable
	self.canvas.Ammo.Hint.Visible = playable
	self.root.Touch.Visible = playable and self.touch
end

-- gapPx is in screen pixels.
function HudView.setCrosshair(self: View, visible: boolean, gapPx: number)
	local cross = self.canvas.Crosshair
	cross.Visible = visible
	local gap = gapPx / self.scale
	cross.Top.Position = UDim2.fromOffset(0, -gap)
	cross.Bottom.Position = UDim2.fromOffset(0, gap)
	cross.Left.Position = UDim2.fromOffset(-gap, 0)
	cross.Right.Position = UDim2.fromOffset(gap, 0)
end

function HudView.hit(self: View, headshot: boolean, killed: boolean)
	local marker = self.canvas.HitMarker
	local color = if killed then Theme.Blood elseif headshot then Theme.Bulb else Theme.White
	local info = TweenInfo.new(if killed then 0.45 else 0.25, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
	marker.Pop.Scale = if killed then 1.5 elseif headshot then 1.25 else 1
	for _, name in { "Top", "Bottom", "Left", "Right" } do
		marker[name].BackgroundColor3 = color
		marker[name].BackgroundTransparency = 0
		if not self.instant then
			self:tween(marker[name], info, { BackgroundTransparency = 1 })
		end
	end
end

-- Toasts -------------------------------------------------------------------------------------------

function HudView.toast(self: View, text: string, tone: string)
	-- Three labels, reused oldest first; LayoutOrder keeps the newest at the bottom.
	self.nextToast += 1
	local id = self.nextToast
	local label = self.canvas.Toasts["Toast" .. ((id - 1) % 3 + 1)]
	self.toastIds[label] = id
	setText(label, text)
	label.TextColor3 = if tone == "bad" then Color3.fromRGB(255, 132, 120) elseif tone == "good" then Theme.Good else Theme.White
	label.LayoutOrder = id
	label.TextTransparency = 0
	label.BackgroundTransparency = 0.25
	label.Visible = true
	if self.instant then
		return
	end
	task.delay(3, function()
		if self.toastIds[label] ~= id then
			return
		end
		self:tween(label, TweenInfo.new(0.4), { TextTransparency = 1, BackgroundTransparency = 1 })
		task.wait(0.45)
		if self.toastIds[label] == id then
			label.Visible = false
		end
	end)
end

-- Damage ---------------------------------------------------------------------------------------------

local EDGES = { "Top", "Bottom", "Left", "Right" }

function HudView.tintEdges(self: View, strength: number, seconds: number)
	for _, name in EDGES do
		self:tween(self.root.Vignette[name], TweenInfo.new(seconds, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut), { BackgroundTransparency = 1 - strength })
	end
end

-- strength 0..1 is the resting level; low = true makes it pulse.
function HudView.setVignette(self: View, strength: number, low: boolean)
	self.vignette = strength
	if low == self.pulse and low then
		return -- the pulse loop reads self.vignette
	end
	self.pulse = low
	self.pulseId += 1
	local id = self.pulseId
	if self.instant or not low then
		self:tintEdges(strength, 0.3)
		return
	end
	task.spawn(function()
		while self.pulseId == id do
			self:tintEdges(math.min(1, self.vignette + 0.2), 0.4)
			task.wait(0.42)
			if self.pulseId ~= id then
				break
			end
			self:tintEdges(self.vignette * 0.6, 0.5)
			task.wait(0.52)
		end
	end)
end

function HudView.flashHurt(self: View)
	for _, name in EDGES do
		local edge = self.root.Vignette[name]
		self:tween(edge, TweenInfo.new(0), { BackgroundTransparency = 0.1 })
		edge.BackgroundTransparency = 0.1
	end
	if not self.pulse then
		self:tintEdges(self.vignette, 0.6)
	end
end

-- Overlays ----------------------------------------------------------------------------------------------

function HudView.setShade(self: View, transparency: number)
	self:tween(self.root.Shade, TweenInfo.new(0.5), { BackgroundTransparency = transparency })
end

-- fraction = time left 0..1. nil hides the overlay.
function HudView.setDowned(self: View, fraction: number?, title: string?, info: string?)
	local downed = self.canvas.Downed
	downed.Visible = fraction ~= nil
	if fraction then
		downed.Bar.Fill.Size = UDim2.fromScale(math.clamp(fraction, 0, 1), 1)
		setText(downed.Title, title or "YOU'RE DOWN")
		setText(downed.Info, info or "")
	end
end

function HudView.setSpectating(self: View, visible: boolean, info: string?)
	self.canvas.Spectate.Visible = visible
	if info then
		setText(self.canvas.Spectate.Info, info)
	end
end

function HudView.showTitle(self: View)
	if self.titleShown then
		return
	end
	self.titleShown = true
	local card = self.canvas.TitleCard
	card.Visible = true
	if self.instant then
		return
	end
	local parts = { card.Title, card.Title.Stroke, card.Sub, card.Sub.Stroke }
	for _, part in parts do
		local property = if part:IsA("UIStroke") then "Transparency" else "TextTransparency"
		part[property] = 1
		self:tween(part, TweenInfo.new(1.2), { [property] = 0 })
	end
	task.delay(4.2, function()
		for _, part in parts do
			local property = if part:IsA("UIStroke") then "Transparency" else "TextTransparency"
			self:tween(part, TweenInfo.new(1), { [property] = 1 })
		end
		task.wait(1.05)
		card.Visible = false
	end)
end

function HudView.setGameOver(self: View, visible: boolean, round: any, rows: { ScoreRow }?)
	local over = self.canvas.GameOver
	over.Visible = visible
	-- The table repeats the points, and small screens have no room for both.
	for _, name in { "Points", "Perks", "Ammo" } do
		self.canvas[name].Visible = not visible
	end
	if not visible then
		return
	end
	setText(over.Rounds, Format.roundReached(round))
	for i = 1, 4 do
		local frame = over.Table["Row" .. i]
		local row = rows and rows[i]
		frame.Visible = row ~= nil
		if row then
			setText(frame.PlayerName, row.name)
			setText(frame.Points, Format.commas(row.points))
			setText(frame.Kills, Format.commas(row.kills))
			setText(frame.Headshots, Format.commas(row.headshots))
			setText(frame.Downs, Format.commas(row.downs))
			setText(frame.Revives, Format.commas(row.revives))
		end
	end
end

function HudView.setNextGame(self: View, text: string)
	setText(self.canvas.GameOver.Next, text)
end

return HudView
