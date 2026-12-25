--!strict
-- MM_UI.Format: pure text and number mapping for the HUD. No instances, no services, no side effects.
local Format = {}

export type Toast = { text: string, tone: string } -- tone: "good" | "bad" | "info"
export type Lookup = {
	perk: (string) -> string,
	weapon: (string) -> string,
	door: (string) -> string,
	player: (any) -> string,
	isLocal: (any) -> boolean,
}

local function num(value: any, default: number): number
	if type(value) == "number" and value == value then
		return value
	end
	return default
end

-- 12500 -> "12,500"
function Format.commas(value: any): string
	local n = math.floor(num(value, 0) + 0.5)
	local text = string.format("%d", math.abs(n))
	local out = text:reverse():gsub("(%d%d%d)", "%1,"):reverse()
	if out:sub(1, 1) == "," then
		out = out:sub(2)
	end
	return (if n < 0 then "-" else "") .. out
end

function Format.signed(delta: number): string
	return (if delta >= 0 then "+" else "") .. Format.commas(delta)
end

function Format.secondsLeft(endsAt: any, now: number): number
	return math.max(0, num(endsAt, 0) - now)
end

-- Rounds up, so the display reads 0:01 until time is really over.
function Format.countdown(seconds: number): string
	local s = math.max(0, math.ceil(num(seconds, 0)))
	return string.format("%d:%02d", s // 60, s % 60)
end

-- The line under the round sign. "" hides it.
function Format.statusLine(phase: any, round: any, secondsLeft: number): string
	if phase == "Intermission" then
		local lead = if num(round, 0) <= 0 then "GATES OPEN IN " else "INTERMISSION "
		return lead .. Format.countdown(secondsLeft)
	elseif phase == "Waiting" or phase == nil then
		return "WAITING FOR PLAYERS"
	end
	return ""
end

function Format.roundText(round: any): string
	local r = num(round, 0)
	return if r <= 0 then "-" else tostring(math.floor(r))
end

-- Game-over line. The team died in this round, so it was reached, not survived.
function Format.roundReached(round: any): string
	local r = num(round, 0)
	return if r < 1 then "" else "You reached round " .. math.floor(r)
end

-- "none" (no data), "ok", "low", "reload" (mag empty, reserve left), "empty" (nothing left), "reloading"
function Format.ammoState(mag: any, magSize: any, reserve: any, reloading: any): string
	if type(mag) ~= "number" then
		return "none"
	elseif reloading == true then
		return "reloading"
	end
	local left = num(reserve, 0)
	if mag <= 0 then
		return if left > 0 then "reload" else "empty"
	end
	local size = math.max(1, num(magSize, 1))
	return if mag / size <= 0.25 then "low" else "ok"
end

function Format.ammoHint(state: string, reserve: any, glyph: string?): string
	if state == "reload" or (state == "low" and num(reserve, 0) > 0) then
		return if glyph and glyph ~= "" then "PRESS " .. glyph .. " TO RELOAD" else "RELOAD"
	elseif state == "empty" then
		return "OUT OF AMMO"
	elseif state == "reloading" then
		return "RELOADING"
	elseif state == "low" then
		return "LAST ROUNDS"
	end
	return ""
end

local GLYPHS: { [string]: string } = {
	ButtonA = "A", ButtonB = "B", ButtonX = "X", ButtonY = "Y",
	ButtonCross = "CROSS", ButtonCircle = "CIRCLE", ButtonSquare = "SQUARE", ButtonTriangle = "TRIANGLE",
	ButtonL1 = "L1", ButtonR1 = "R1", ButtonL2 = "L2", ButtonR2 = "R2", ButtonL3 = "L3", ButtonR3 = "R3",
	ButtonLB = "LB", ButtonRB = "RB", ButtonLT = "LT", ButtonRT = "RT",
}
-- keyText = UserInputService:GetStringForKeyCode(); keyName = KeyCode.Name, used when keyText is blank.
function Format.glyph(keyText: string?, keyName: string?): string
	local text = keyText or ""
	if text == "" then
		text = keyName or ""
	end
	if text == "Unknown" or text == "None" then
		return ""
	end
	return GLYPHS[text] or text:upper()
end

-- 0 at 75% health and above, rising to 1 at 0 health.
function Format.vignette(health: any, maxHealth: any): number
	local max = num(maxHealth, 100)
	if max <= 0 then
		return 0
	end
	local fraction = math.clamp(num(health, max) / max, 0, 1)
	return math.clamp((0.75 - fraction) / 0.75, 0, 1)
end

function Format.isLowHealth(health: any, maxHealth: any): boolean
	local max = num(maxHealth, 100)
	local h = num(health, max)
	return max > 0 and h > 0 and h / max <= 0.35
end

-- The pointer is hidden while the player looks through the character's eyes, and shown on the spectator and
-- game-over screens and while a Roblox menu is open.
function Format.hidesPointer(life: any, phase: any, firstPerson: boolean, menuOpen: boolean): boolean
	local inBody = life == "Alive" or life == "Downed" or life == "SelfReviving"
	return inBody and firstPerson and not menuOpen and phase ~= "GameOver"
end

-- Pixels from the screen centre to the edge of a cone of spreadDeg, for a vertical field of view.
function Format.crosshairGap(spreadDeg: any, fovDeg: number, viewportHeight: number): number
	local spread = math.clamp(num(spreadDeg, 1.5), 0, 20)
	local half = math.tan(math.rad(math.clamp(fovDeg, 20, 120) / 2))
	return math.max(4, math.tan(math.rad(spread)) / half * viewportHeight / 2)
end

local DENIED: { [string]: string } = {
	NoPower = "No power. Find the switch.",
	AlreadyOwned = "You don't need that right now", -- also sent for full ammo
	Busy = "Not available right now", -- in use, or the solo Second Act limit
	NotAlive = "You can't do that right now",
}

-- Notify kind -> toast, or nil for kinds that show nothing (including unknown kinds).
function Format.toast(kind: any, data: any, look: Lookup): Toast?
	local d: any = if type(data) == "table" then data else {}
	local cost = if type(d.cost) == "number" then d.cost else nil
	local function toast(text: string, tone: string): Toast
		return { text = text, tone = tone }
	end
	if kind == "Denied" then
		if d.reason == "NotEnoughPoints" then
			return toast(if cost then "Not enough points. Need " .. Format.commas(cost) else "Not enough points", "bad")
		end
		return toast(DENIED[d.reason] or "Not available", "bad")
	elseif kind == "Purchased" then
		local tail = if cost then "  -" .. Format.commas(cost) else ""
		if d.what == "Weapon" then
			return toast(look.weapon(tostring(d.id)) .. tail, "good")
		elseif d.what == "Ammo" then
			return toast(look.weapon(tostring(d.id)) .. " ammo" .. tail, "good")
		elseif d.what == "LuckyDip" then
			return toast("Lucky Dip" .. tail, "good")
		end
		return nil -- Door and Perk are announced by DoorOpened / PerkGained
	elseif kind == "LuckyDipResult" then
		return toast("You drew the " .. look.weapon(tostring(d.weaponId)), "info")
	elseif kind == "PerkGained" then
		return toast(look.perk(tostring(d.perkId)), "good")
	elseif kind == "PerksLost" then
		return toast("Your perks wore off", "bad")
	elseif kind == "PowerOn" then
		return toast("The power is on", "good")
	elseif kind == "DoorOpened" then
		return toast(look.door(tostring(d.doorId)) .. " is open", "info")
	elseif kind == "PlayerDowned" and d.player and not look.isLocal(d.player) then
		return toast(look.player(d.player) .. " is down", "bad")
	elseif kind == "PlayerBledOut" and d.player and not look.isLocal(d.player) then
		return toast(look.player(d.player) .. " bled out", "bad")
	elseif kind == "PlayerRevived" and d.player then
		if look.isLocal(d.player) then
			return toast(if d.by and not look.isLocal(d.by) then look.player(d.by) .. " got you up" else "Back on your feet", "good")
		end
		return toast(look.player(d.player) .. " is back up", "good")
	end
	return nil
end

return Format
