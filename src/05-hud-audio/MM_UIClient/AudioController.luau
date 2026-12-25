--!strict
-- MM_UIClient.AudioController: listens to published game state and plays the matching sounds. Sends nothing.
local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SoundService = game:GetService("SoundService")
local TweenService = game:GetService("TweenService")

local UI = ReplicatedStorage:WaitForChild("MM_UI")
local AudioEngine = require(UI:WaitForChild("AudioEngine"))
local AudioLogic = require(UI:WaitForChild("AudioLogic"))
local AudioManifest = require(UI:WaitForChild("AudioManifest"))
local Await = require(script.Parent.Await)

local AudioController = {}

local GROAN_RANGE = 100

local function cameraPosition(): Vector3
	local camera = workspace.CurrentCamera
	return if camera then camera.CFrame.Position else Vector3.zero
end

local function bindZombies(engine: AudioEngine.Engine)
	local live: { [Instance]: RBXScriptConnection } = {}
	local function added(zombie: Instance)
		if live[zombie] then
			return
		end
		live[zombie] = zombie:GetAttributeChangedSignal("State"):Connect(function()
			if zombie:GetAttribute("State") == "Attacking" then
				engine:playAt("zombie_attack", zombie, { zombie = true })
			end
		end)
	end
	CollectionService:GetInstanceAddedSignal("MM_Zombie"):Connect(added)
	CollectionService:GetInstanceRemovedSignal("MM_Zombie"):Connect(function(zombie)
		local connection = live[zombie]
		if not connection then
			return
		end
		connection:Disconnect()
		live[zombie] = nil
		-- The signal also fires when a zombie streams out or a stuck one is taken away; only Dead is a death.
		if zombie:GetAttribute("State") == "Dead" and zombie:IsA("Model") then
			engine:playAt("zombie_death", zombie:GetPivot().Position, { zombie = true })
		end
	end)
	for _, zombie in CollectionService:GetTagged("MM_Zombie") do
		added(zombie)
	end

	task.spawn(function()
		local random = Random.new()
		while true do
			task.wait(random:NextNumber(0.4, 0.7))
			local from, near = cameraPosition(), {}
			for zombie in live do
				if zombie:IsA("Model") and zombie:GetAttribute("State") ~= "Dead" and (zombie:GetPivot().Position - from).Magnitude < GROAN_RANGE then
					table.insert(near, zombie)
				end
			end
			if random:NextNumber() < AudioLogic.groanChance(#near) then
				engine:playAt("zombie_groan", near[random:NextInteger(1, #near)], { zombie = true })
			end
		end
	end)
end

-- lastReset() = os.clock() time of the last new game, when every barricade refills.
local function bindBarricades(engine: AudioEngine.Engine, lastReset: () -> number)
	local live: { [Instance]: RBXScriptConnection } = {}
	local function added(barricade: Instance)
		if live[barricade] then
			return
		end
		local last = barricade:GetAttribute("Boards")
		live[barricade] = barricade:GetAttributeChangedSignal("Boards"):Connect(function()
			local now = barricade:GetAttribute("Boards")
			local cue = AudioLogic.boards(last, now)
			last = now
			if cue and os.clock() - lastReset() > 1.5 then
				engine:playAt(cue, if barricade:IsA("Model") then barricade:GetPivot().Position + Vector3.new(0, 3, 0) else nil)
			end
		end)
	end
	CollectionService:GetInstanceAddedSignal("MM_Barricade"):Connect(added)
	CollectionService:GetInstanceRemovedSignal("MM_Barricade"):Connect(function(barricade)
		local connection = live[barricade]
		if connection then
			connection:Disconnect()
			live[barricade] = nil
		end
	end)
	for _, barricade in CollectionService:GetTagged("MM_Barricade") do
		added(barricade)
	end
end

local function bindDoors(engine: AudioEngine.Engine, lastReset: () -> number)
	local bound: { [Instance]: boolean } = {}
	local function added(door: Instance)
		if bound[door] then
			return
		end
		bound[door] = true
		door:GetAttributeChangedSignal("Open"):Connect(function()
			if door:GetAttribute("Open") == true and door:IsA("Model") and os.clock() - lastReset() > 1.5 then
				engine:playAt("door_open", door:GetPivot().Position + Vector3.new(0, 4, 0), { important = true })
			end
		end)
	end
	CollectionService:GetInstanceAddedSignal("MM_Door"):Connect(added)
	for _, door in CollectionService:GetTagged("MM_Door") do
		added(door)
	end
end

local function bindWeapons(engine: AudioEngine.Engine)
	local classes: { [string]: string } = {}
	Await.module(ReplicatedStorage, { "MM_Weapons", "WeaponConfig" }, function(config)
		for id, def in config.Weapons or {} do
			classes[id] = def.Class
		end
	end)
	local function playAll(name: string, data: any)
		for _, cue in AudioLogic.weaponEvent(name, data) do
			engine:play(cue)
		end
	end
	local onHit = Await.mergeHits(function(headshot, killed)
		playAll("Hit", { headshot = headshot, killed = killed })
	end)
	local reloadAt, reloadTime = 0, nil :: any
	Await.path(ReplicatedStorage, { "MM_Weapons", "ClientEvents", "WeaponEvent" }, function(event)
		event.Event:Connect(function(name: any, data: any)
			local d: any = if type(data) == "table" then data else {}
			if name == "Fire" then
				engine:play(AudioLogic.gun(classes[d.weaponId]))
			elseif name == "RemoteFire" then
				engine:playAt(AudioLogic.gun(classes[d.weaponId]), d.position)
			elseif name == "Hit" then
				onHit(d)
			elseif name == "ReloadEnd" and not AudioLogic.reloadFinished(reloadAt, reloadTime, os.clock()) then
				engine:stop("reload")
			else
				if name == "ReloadStart" then
					reloadAt, reloadTime = os.clock(), d.duration
				end
				playAll(name, data)
			end
		end)
	end)
end

-- quiet() = true while the game-over screen is up.
local function bindPlayer(engine: AudioEngine.Engine, lastReset: () -> number, quiet: () -> boolean)
	local player = Players.LocalPlayer
	local health: number?, maxHealth: number? = nil, nil
	local life: any = player:GetAttribute("LifeState")
	player:GetAttributeChangedSignal("LifeState"):Connect(function()
		local now = player:GetAttribute("LifeState")
		local cue = AudioLogic.life(life, now)
		life = now
		-- Standing up because a new game began is not a revive.
		if cue and not (cue == "revived" and os.clock() - lastReset() < 5) then
			engine:play(cue)
		end
	end)
	Await.health(player, function(now, max, before)
		health, maxHealth = now, max
		if now and before and now < before - 0.5 and life == "Alive" then
			engine:play("player_hurt")
		end
	end)
	task.spawn(function()
		while true do
			local gap = if quiet() then nil else AudioLogic.heartbeat(health, maxHealth, life)
			if gap then
				engine:play("heartbeat")
				task.wait(0.22)
				engine:play("heartbeat", { volume = 0.6 })
				task.wait(math.max(0.2, gap - 0.22))
			else
				task.wait(0.25)
			end
		end
	end)
end

-- Wind gusts, plus a distant sound from a random direction every so often.
local function runAmbience(engine: AudioEngine.Engine, root: any)
	engine:startAmbience("ambience")
	local random = Random.new()
	task.spawn(function()
		while true do
			local seconds = random:NextNumber(3, 7)
			TweenService:Create(root.Ambience, TweenInfo.new(seconds, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut), {
				Frequency = random:NextNumber(220, 760),
			}):Play()
			task.wait(seconds)
		end
	end)
	task.spawn(function()
		while true do
			task.wait(random:NextNumber(16, 36))
			local angle = random:NextNumber(0, math.pi * 2)
			local away = Vector3.new(math.cos(angle), 0.15, math.sin(angle)) * random:NextNumber(60, 110)
			engine:playAt("distant", cameraPosition() + away)
		end
	end)
end

function AudioController.Start()
	Await.path(SoundService, { "MM_Audio" }, function(root)
		local engine = AudioEngine.new(root, AudioManifest)
		local resetAt = os.clock()
		local function lastReset(): number
			return resetAt
		end
		local phase: any = nil

		Await.path(ReplicatedStorage, { "MM_Core", "State" }, function(state)
			phase = state:GetAttribute("Phase")
			state:GetAttributeChangedSignal("GameId"):Connect(function()
				resetAt = os.clock()
			end)
			state:GetAttributeChangedSignal("Phase"):Connect(function()
				local now = state:GetAttribute("Phase")
				local cue = AudioLogic.phase(phase, now)
				phase = now
				if cue then
					engine:play(cue)
				end
			end)
		end)
		Await.path(ReplicatedStorage, { "MM_Economy", "State" }, function(state)
			local on = state:GetAttribute("PowerOn")
			state:GetAttributeChangedSignal("PowerOn"):Connect(function()
				local now = state:GetAttribute("PowerOn")
				if now == true and on ~= true then
					engine:play("power_on")
				end
				on = now
			end)
		end)
		Await.path(ReplicatedStorage, { "MM_Economy", "Remotes", "Notify" }, function(notify)
			notify.OnClientEvent:Connect(function(kind: any, data: any)
				local cue = AudioLogic.notify(kind, data)
				if kind == "LuckyDipResult" then
					engine:stop("lucky_spin")
				end
				if cue then
					engine:play(cue)
				end
			end)
		end)

		bindWeapons(engine)
		bindPlayer(engine, lastReset, function()
			return phase == "GameOver"
		end)
		bindZombies(engine)
		bindBarricades(engine, lastReset)
		bindDoors(engine, lastReset)
		runAmbience(engine, root)

		task.spawn(function()
			while true do
				task.wait(0.1)
				engine:step()
			end
		end)
		-- Load every sound early, a few per frame, so the first shot is not late.
		task.spawn(function()
			local made = 0
			for key in AudioManifest do
				engine:warm(key)
				made += 1
				if made % 4 == 0 then
					task.wait()
				end
			end
		end)
	end)
end

return AudioController
