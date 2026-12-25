--!strict
-- MM_WeaponsClient.Effects
-- Pooled tracers, impact marks, hit puffs and one muzzle light. Everything is created once in Start;
-- a shot only moves existing parts.

local Workspace = game:GetService("Workspace")

local TRACERS = 24
local MARKS = 30
local EMITTERS = 8
local TRACER_SPEED = 900
local TRACER_LENGTH = 12
local MARK_SECONDS = 6
local FLASH_SECONDS = 0.05

local Effects = {}

type Tracer = { part: Part, from: Vector3, dir: Vector3, distance: number, travelled: number, active: boolean }

local tracers: { Tracer } = {}
local marks: { { part: Part, hideAt: number } } = {}
local dust: { Attachment } = {}
local ichor: { Attachment } = {}
local nextTracer, nextMark, nextDust, nextIchor = 1, 1, 1, 1
local flashPart: Part
local flashLight: PointLight
local flashUntil = 0

local function effectPart(name: string, size: Vector3, color: Color3, material: Enum.Material, parent: Instance): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Size = size
	part.Color = color
	part.Material = material
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	part.Transparency = 1
	part.Parent = parent
	return part
end

local function emitterPool(name: string, host: BasePart, color: Color3, size: number, speed: number): { Attachment }
	local pool = {}
	for index = 1, EMITTERS do
		local attachment = Instance.new("Attachment")
		attachment.Name = name .. index
		local emitter = Instance.new("ParticleEmitter")
		emitter.Name = "Emitter"
		emitter.Texture = "rbxasset://textures/particles/smoke_main.dds"
		emitter.Color = ColorSequence.new(color)
		emitter.Size = NumberSequence.new({
			NumberSequenceKeypoint.new(0, size * 0.4),
			NumberSequenceKeypoint.new(1, size),
		})
		emitter.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 0.2),
			NumberSequenceKeypoint.new(1, 1),
		})
		emitter.Lifetime = NumberRange.new(0.2, 0.4)
		emitter.Speed = NumberRange.new(speed * 0.5, speed)
		emitter.SpreadAngle = Vector2.new(35, 35)
		emitter.Acceleration = Vector3.new(0, -12, 0)
		emitter.Rate = 0
		emitter.Enabled = false
		emitter.Parent = attachment
		attachment.Parent = host
		pool[index] = attachment
	end
	return pool
end

function Effects.Start(parent: Instance)
	local folder = Instance.new("Folder")
	folder.Name = "ClientEffects"
	for index = 1, TRACERS do
		local part = effectPart("Tracer", Vector3.new(0.06, 0.06, TRACER_LENGTH), Color3.fromRGB(255, 214, 140), Enum.Material.Neon, folder)
		tracers[index] = { part = part, from = Vector3.zero, dir = Vector3.zAxis, distance = 0, travelled = 0, active = false }
	end
	for index = 1, MARKS do
		marks[index] = {
			part = effectPart("Mark", Vector3.new(0.24, 0.24, 0.04), Color3.fromRGB(22, 20, 20), Enum.Material.SmoothPlastic, folder),
			hideAt = 0,
		}
	end
	flashPart = effectPart("MuzzleFlash", Vector3.new(0.3, 0.3, 0.3), Color3.fromRGB(255, 200, 110), Enum.Material.Neon, folder)
	flashPart.Shape = Enum.PartType.Ball
	flashLight = Instance.new("PointLight")
	flashLight.Color = Color3.fromRGB(255, 190, 110)
	flashLight.Brightness = 4
	flashLight.Range = 16
	flashLight.Shadows = false
	flashLight.Enabled = false
	flashLight.Parent = flashPart

	local host = effectPart("EmitterHost", Vector3.one, Color3.new(), Enum.Material.SmoothPlastic, folder)
	host.CFrame = CFrame.identity
	dust = emitterPool("Dust", host, Color3.fromRGB(120, 110, 98), 1.1, 7)
	ichor = emitterPool("Ichor", host, Color3.fromRGB(38, 52, 30), 1.3, 9)
	folder.Parent = parent
end

function Effects.Tracer(from: Vector3, to: Vector3)
	local offset = to - from
	if offset.Magnitude < TRACER_LENGTH * 0.5 then
		return
	end
	local tracer = tracers[nextTracer]
	nextTracer = nextTracer % TRACERS + 1
	tracer.from, tracer.dir, tracer.distance = from, offset.Unit, offset.Magnitude
	tracer.travelled = 0
	tracer.active = true
end

function Effects.Muzzle(position: Vector3)
	flashPart.Position = position
	flashPart.Transparency = 0.1
	flashLight.Enabled = true
	flashUntil = os.clock() + FLASH_SECONDS
end

local function burst(attachment: Attachment, position: Vector3, direction: Vector3, count: number)
	-- Particles leave along the attachment's up axis.
	attachment.WorldCFrame = CFrame.lookAlong(position, direction) * CFrame.Angles(-math.pi / 2, 0, 0)
	local emitter = attachment:FindFirstChildOfClass("ParticleEmitter")
	if emitter then
		emitter:Emit(count)
	end
end

function Effects.Impact(position: Vector3, normal: Vector3)
	local mark = marks[nextMark]
	nextMark = nextMark % MARKS + 1
	mark.part.CFrame = CFrame.lookAlong(position + normal * 0.01, normal)
	mark.part.Transparency = 0.25
	mark.hideAt = os.clock() + MARK_SECONDS
	burst(dust[nextDust], position, normal, 5)
	nextDust = nextDust % EMITTERS + 1
end

function Effects.Flesh(position: Vector3, direction: Vector3)
	burst(ichor[nextIchor], position, direction, 8)
	nextIchor = nextIchor % EMITTERS + 1
end

function Effects.Update(dt: number)
	local now = os.clock()
	for _, tracer in tracers do
		if tracer.active then
			local part = tracer.part
			if tracer.travelled >= tracer.distance then
				tracer.active = false
				part.Transparency = 1
			else
				local centre = math.min(tracer.travelled + TRACER_LENGTH / 2, tracer.distance - TRACER_LENGTH / 2)
				part.CFrame = CFrame.lookAlong(tracer.from + tracer.dir * math.max(centre, 0), tracer.dir)
				part.Transparency = 0.35
				tracer.travelled += TRACER_SPEED * dt
			end
		end
	end
	for _, mark in marks do
		if mark.hideAt > 0 and now >= mark.hideAt then
			mark.hideAt = 0
			mark.part.Transparency = 1
		end
	end
	if flashUntil > 0 and now >= flashUntil then
		flashUntil = 0
		flashPart.Transparency = 1
		flashLight.Enabled = false
	end
end

return Effects
