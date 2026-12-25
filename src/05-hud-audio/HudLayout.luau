--!strict
-- MM_UI.HudLayout: turns a screen size and input type into a scale and element positions.
-- compute() is pure. apply() writes the result to a HUD root (the ScreenGui, or a test frame).
local HudLayout = {}

export type Spot = { anchor: Vector2, position: UDim2 }
export type Spec = {
	scale: number,
	canvas: Vector2, -- canvas size in design units (before scale)
	mode: string, -- "wide" | "narrow" | "touch"
	spots: { [string]: Spot },
	touchButtons: { [string]: { number } }, -- right, bottom, size in pixels
}

-- Placed around Roblox's own jump button, which is larger and higher on tablets (shorter side over 500 px).
local PHONE_BUTTONS = {
	Fire = { 104, 96, 80 }, Aim = { 28, 104, 60 }, SwitchWeapon = { 34, 172, 52 },
	Reload = { 192, 92, 52 }, Melee = { 168, 28, 52 }, Sprint = { 108, 28, 52 },
}
local TABLET_BUTTONS = {
	Fire = { 190, 150, 96 }, Aim = { 80, 230, 72 }, SwitchWeapon = { 80, 316, 64 },
	Reload = { 300, 150, 64 }, Melee = { 270, 70, 64 }, Sprint = { 190, 70, 64 },
}

local MARGIN = 28
local MAX_ASPECT = 2.4 -- wider screens keep the HUD inside a centred 2.4:1 area

function HudLayout.scaleFor(size: Vector2): number
	-- Design space is 1600 x 1000 units. The floor keeps 24-unit text at 12 px on small phones.
	return math.clamp(math.min(size.X / 1600, size.Y / 1000), 0.5, 2)
end

function HudLayout.compute(size: Vector2, isTouch: boolean): Spec
	local scale = HudLayout.scaleFor(size)
	local width = math.min(size.X, size.Y * MAX_ASPECT)
	local canvas = Vector2.new(width / scale, size.Y / scale)
	local mode = if isTouch then "touch" elseif canvas.X < 1080 then "narrow" else "wide"

	local spots: { [string]: Spot } = {
		Marquee = { anchor = Vector2.new(0.5, 0), position = UDim2.new(0.5, 0, 0, 14) },
		Toasts = { anchor = Vector2.new(0.5, 0), position = UDim2.new(0.5, 0, 0, 178) },
		Downed = { anchor = Vector2.new(0.5, 0.5), position = UDim2.fromScale(0.5, 0.66) },
		GameOver = { anchor = Vector2.new(0.5, 0.5), position = UDim2.fromScale(0.5, 0.52) },
	}
	if mode == "touch" and canvas.X < 1080 then
		-- Phone held upright: one column of panels below Roblox's top bar.
		local top = 62 / scale
		spots.Marquee = { anchor = Vector2.new(0.5, 0), position = UDim2.new(0.5, 0, 0, top) }
		spots.Points = { anchor = Vector2.new(0, 0), position = UDim2.new(0, 16, 0, top + 170) }
		spots.Ammo = { anchor = Vector2.new(1, 0), position = UDim2.new(1, -16, 0, top + 170) }
		spots.Perks = { anchor = Vector2.new(1, 0), position = UDim2.new(1, -16, 0, top + 440) }
		spots.Toasts = { anchor = Vector2.new(0.5, 0), position = UDim2.new(0.5, 0, 0.5, 60) }
		spots.Downed = { anchor = Vector2.new(0.5, 0.5), position = UDim2.fromScale(0.5, 0.72) }
	elseif mode == "touch" then
		-- Bottom corners belong to the thumbstick and the jump/fire buttons; the top left 58 px is Roblox's.
		spots.Points = { anchor = Vector2.new(0, 0), position = UDim2.new(0, 16, 0, 62 / scale) }
		spots.Ammo = { anchor = Vector2.new(0.5, 1), position = UDim2.new(0.5, 0, 1, -16) }
		spots.Perks = { anchor = Vector2.new(1, 0), position = UDim2.new(1, -16, 0, 62 / scale) }
		spots.Downed = { anchor = Vector2.new(0.5, 0.5), position = UDim2.fromScale(0.5, 0.54) }
		spots.GameOver = { anchor = Vector2.new(0.5, 0.5), position = UDim2.fromScale(0.5, 0.58) }
	elseif mode == "narrow" then
		spots.Points = { anchor = Vector2.new(0, 1), position = UDim2.new(0, MARGIN, 1, -MARGIN) }
		spots.Ammo = { anchor = Vector2.new(1, 1), position = UDim2.new(1, -MARGIN, 1, -MARGIN) }
		spots.Perks = { anchor = Vector2.new(1, 1), position = UDim2.new(1, -MARGIN, 1, -MARGIN - 262) }
	else
		spots.Points = { anchor = Vector2.new(0, 1), position = UDim2.new(0, MARGIN, 1, -MARGIN) }
		spots.Ammo = { anchor = Vector2.new(1, 1), position = UDim2.new(1, -MARGIN, 1, -MARGIN) }
		spots.Perks = { anchor = Vector2.new(0.5, 1), position = UDim2.new(0.5, 0, 1, -MARGIN) }
	end
	local buttons = if math.min(size.X, size.Y) > 500 then TABLET_BUTTONS else PHONE_BUTTONS
	return { scale = scale, canvas = canvas, mode = mode, spots = spots, touchButtons = buttons }
end

-- centre = offset in pixels from the middle of the root to the middle of the 3D view (non-zero only when
-- device cutouts make the safe area lopsided). view = the whole 3D view in pixels; the full-screen tints fill it.
function HudLayout.apply(root: Instance, spec: Spec, centre: Vector2?, view: Vector2?)
	local canvas = root:FindFirstChild("Canvas") :: any
	if not canvas then
		return
	end
	canvas.Size = UDim2.fromOffset(spec.canvas.X, spec.canvas.Y)
	canvas.UIScale.Scale = spec.scale
	for name, spot in spec.spots do
		local element = canvas:FindFirstChild(name)
		if element then
			element.AnchorPoint = spot.anchor
			element.Position = spot.position
		end
	end
	local touch = root:FindFirstChild("Touch") :: any
	if touch then
		for name, place in spec.touchButtons do
			local button = touch:FindFirstChild(name)
			if button then
				button.Position = UDim2.new(1, -place[1], 1, -place[2])
				button.Size = UDim2.fromOffset(place[3], place[3])
			end
		end
	end
	-- The local ticket sits against the anchored edge; teammates stack away from it.
	local fromTop = spec.spots.Points.anchor.Y == 0
	canvas.Points.List.VerticalAlignment = if fromTop then Enum.VerticalAlignment.Top else Enum.VerticalAlignment.Bottom
	canvas.Points.LocalCard.LayoutOrder = if fromTop then 0 else 10
	local shift = centre or Vector2.zero
	for _, name in { "Shade", "Vignette" } do
		local layer = root:FindFirstChild(name) :: any
		if layer then
			layer.AnchorPoint = Vector2.new(0.5, 0.5)
			layer.Position = UDim2.new(0.5, shift.X, 0.5, shift.Y)
			layer.Size = if view then UDim2.fromOffset(view.X, view.Y) else UDim2.fromScale(1, 1)
		end
	end
	local offset = shift / spec.scale
	for _, name in { "Crosshair", "HitMarker" } do
		canvas[name].Position = UDim2.new(0.5, offset.X, 0.5, offset.Y)
	end
end

return HudLayout
