--!strict
-- MM_UI.AudioEngine: plays manifest sounds through the Audio API.
-- 2D: AudioPlayer -> Wire -> Bus -> Limiter -> Output.  3D: AudioPlayer -> Wire -> one of 12 pooled AudioEmitters,
-- heard by the listener SoundService puts on the camera. A sound that is missing or fails to load stays silent.
local AudioLogic = require(script.Parent.AudioLogic)

local AudioEngine = {}
AudioEngine.__index = AudioEngine

AudioEngine.MaxEmitters = 12
AudioEngine.MaxZombieVoices = 4

export type Slot = { part: Part, emitter: AudioEmitter, busyUntil: number, voice: any, isZombie: boolean, follow: Instance? }
export type Options = { volume: number?, zombie: boolean?, important: boolean? }

-- root = SoundService.MM_Audio, built in Edit mode.
function AudioEngine.new(root: Instance, manifest: any, random: Random?)
	local self = setmetatable({
		root = root :: any,
		manifest = manifest,
		random = random or Random.new(),
		voices = {} :: { [string]: { any } },
		nextVoice = {} :: { [string]: number },
		slots = {} :: { Slot },
	}, AudioEngine)
	return self
end

export type Engine = typeof(AudioEngine.new(nil :: any, nil))

local function wire(source: Instance, target: Instance, parent: Instance): Wire
	local w = Instance.new("Wire")
	w.SourceInstance = source
	w.TargetInstance = target
	w.Parent = parent
	return w
end

function AudioEngine.entry(self: Engine, key: string): any
	local entry = self.manifest[key]
	return if entry and entry.id ~= "" then entry else nil
end

local function makeVoice(self: Engine, key: string, entry: any): any
	local player = Instance.new("AudioPlayer")
	player.Name = key
	player.Asset = entry.id
	player.Looping = entry.looped == true
	if entry.region then
		player.PlaybackRegion = entry.region
	end
	local last: Instance = player
	if entry.gain then
		local fader = Instance.new("AudioFader")
		fader.Name = "Gain"
		fader.Volume = entry.gain
		fader.Parent = player
		wire(player, fader, fader)
		last = fader
	end
	player.Parent = self.root.Voices
	return { player = player, wire = wire(last, self.root.Bus, player), slot = nil }
end

-- Creates (and so loads) every copy of a sound ahead of time.
function AudioEngine.warm(self: Engine, key: string)
	local entry = self:entry(key)
	if not entry or self.voices[key] then
		return
	end
	local list = {}
	for i = 1, entry.voices or 1 do
		list[i] = makeVoice(self, key, entry)
	end
	self.voices[key] = list
	self.nextVoice[key] = 1
end

-- A free copy of the sound. With none free: the next one in turn if steal, else nil.
local function takeVoice(self: Engine, key: string, steal: boolean): any
	self:warm(key)
	local list = self.voices[key]
	for _, voice in list do
		if not voice.player.IsPlaying then
			return voice
		end
	end
	if not steal then
		return nil
	end
	local index = self.nextVoice[key]
	self.nextVoice[key] = index % #list + 1
	return list[index]
end

local function release(slot: Slot)
	local voice = slot.voice
	if voice and voice.slot == slot then
		voice.player:Stop()
		voice.slot = nil
	end
	slot.voice = nil
	slot.follow = nil
	slot.isZombie = false
	slot.busyUntil = 0
end

-- Starts one layer on one voice. Returns its length in seconds.
local function start(self: Engine, key: string, entry: any, voice: any, target: Instance, volume: number): number
	local player: AudioPlayer = voice.player
	if player.IsPlaying then
		player:Stop()
	end
	if voice.slot then
		local old = voice.slot
		voice.slot = nil
		old.voice = nil
		old.busyUntil = 0
	end
	local jitter = entry.jitter or 0
	local speed = (entry.speed or 1) * (1 + self.random:NextNumber(-jitter, jitter))
	if voice.wire.TargetInstance ~= target then
		voice.wire.TargetInstance = target
	end
	player.PlaybackSpeed = speed
	player.Volume = entry.volume * volume
	player.TimePosition = if entry.region then entry.region.Min else 0
	player:Play()
	local length = if entry.region then entry.region.Max - entry.region.Min elseif player.TimeLength > 0 then player.TimeLength else 2
	return length / speed
end

function AudioEngine.play(self: Engine, cue: string, options: Options?)
	local volume = if options and options.volume then options.volume else 1
	for _, layer in AudioLogic.cue(cue) do
		local key = AudioLogic.pick(layer, self.random:NextNumber(0, 0.9999))
		local entry = self:entry(key)
		if entry then
			start(self, key, entry, takeVoice(self, key, true), self.root.Bus, volume)
		end
	end
end

local function positionOf(where: any): Vector3?
	if typeof(where) == "Vector3" then
		return where
	elseif typeof(where) == "Instance" then
		if where:IsA("PVInstance") then
			return where:GetPivot().Position
		elseif where:IsA("Attachment") then
			return where.WorldPosition
		end
	end
	return nil
end

local function takeSlot(self: Engine, now: number, important: boolean): Slot?
	for _, slot in self.slots do
		if slot.busyUntil <= now then
			release(slot)
			return slot
		end
	end
	if #self.slots < AudioEngine.MaxEmitters then
		local part = Instance.new("Part")
		part.Name = "Emitter" .. #self.slots + 1
		part.Anchored = true
		part.Size = Vector3.new(0.2, 0.2, 0.2)
		part.Transparency = 1
		part.CanCollide, part.CanQuery, part.CanTouch, part.CastShadow = false, false, false, false
		local emitter = Instance.new("AudioEmitter")
		emitter.DistanceAttenuationMode = Enum.DistanceAttenuationMode.InverseTapered
		emitter.Parent = part
		part.Parent = self.root.Emitters
		local slot: Slot = { part = part, emitter = emitter, busyUntil = 0, voice = nil, isZombie = false, follow = nil }
		table.insert(self.slots, slot)
		return slot
	end
	if not important then
		return nil
	end
	local soonest = self.slots[1]
	for _, slot in self.slots do
		if slot.busyUntil < soonest.busyUntil then
			soonest = slot
		end
	end
	release(soonest)
	return soonest
end

function AudioEngine.zombieVoices(self: Engine): number
	local now, count = os.clock(), 0
	for _, slot in self.slots do
		if slot.isZombie and slot.busyUntil > now then
			count += 1
		end
	end
	return count
end

function AudioEngine.activeEmitters(self: Engine): number
	local now, count = os.clock(), 0
	for _, slot in self.slots do
		if slot.busyUntil > now then
			count += 1
		end
	end
	return count
end

-- where: a Vector3, or a Model / part / Attachment to follow while the sound plays. Returns false if nothing played.
function AudioEngine.playAt(self: Engine, cue: string, where: any, options: Options?): boolean
	local position = positionOf(where)
	if not position then
		return false
	end
	local opt: Options = options or {}
	if opt.zombie and self:zombieVoices() >= AudioEngine.MaxZombieVoices then
		return false
	end
	local played = false
	for _, layer in AudioLogic.cue(cue) do
		local key = AudioLogic.pick(layer, self.random:NextNumber(0, 0.9999))
		local entry = self:entry(key)
		local now = os.clock()
		local important = opt.important == true
		-- Cutting a sound off to start another is only worth it for the important ones.
		local voice = entry and takeVoice(self, key, important)
		local slot = voice and takeSlot(self, now, important)
		if entry and slot then
			slot.part.CFrame = CFrame.new(position)
			slot.emitter.DistanceAttenuationBounds = NumberRange.new(entry.near or 12, entry.far or 160)
			local length = start(self, key, entry, voice, slot.emitter, opt.volume or 1)
			voice.slot = slot
			slot.voice = voice
			slot.isZombie = opt.zombie == true
			slot.follow = if typeof(where) == "Instance" then where else nil
			slot.busyUntil = now + length + 0.05
			played = true
		end
	end
	return played
end

function AudioEngine.stop(self: Engine, cue: string)
	for _, layer in AudioLogic.cue(cue) do
		local keys: { string } = if type(layer) == "string" then { layer } else layer
		for _, key in keys do
			for _, voice in self.voices[key] or {} do
				voice.player:Stop()
			end
		end
	end
end

-- The one looping bed, sent through Ambience (a low-pass filter) instead of the effects bus.
function AudioEngine.startAmbience(self: Engine, key: string)
	local entry = self:entry(key)
	if entry then
		self:warm(key)
		local voice = self.voices[key][1]
		if not voice.player.IsPlaying then
			start(self, key, entry, voice, self.root.Ambience, 1)
		end
	end
end

-- Call about 10 times a second: keeps emitters on moving sources and frees finished ones.
function AudioEngine.step(self: Engine)
	local now = os.clock()
	for _, slot in self.slots do
		if slot.busyUntil > now then
			local follow = slot.follow
			if follow and follow.Parent then
				local position = positionOf(follow)
				if position then
					slot.part.CFrame = CFrame.new(position)
				end
			end
		elseif slot.voice then
			release(slot)
		end
	end
end

return AudioEngine
