--!strict
-- MM_UIClient.Await: reaching other builders' pieces, which may be missing or arrive late.
local Await = {}

-- Calls callback(instance) once the whole path exists. Warns once after 10 s and keeps waiting.
function Await.path(root: Instance, names: { string }, callback: (any) -> (), quiet: boolean?)
	task.spawn(function()
		local node: any = root
		local warned = quiet == true
		for _, name in names do
			local child = node:WaitForChild(name, 10)
			while not child do
				if not warned then
					warned = true
					warn(("[MM_UI] waiting for %s.%s; the HUD and sounds that use it stay at their defaults"):format(node:GetFullName(), name))
				end
				child = node:WaitForChild(name, 30)
			end
			node = child
		end
		callback(node)
	end)
end

-- Like path, for a config ModuleScript. A module that errors counts as missing.
function Await.module(root: Instance, names: { string }, callback: (any) -> ())
	Await.path(root, names, function(module)
		local ok, result = pcall(require, module)
		if ok and type(result) == "table" then
			callback(result)
		else
			warn("[MM_UI] could not load " .. module:GetFullName())
		end
	end)
end

-- Runs fn(value) now and on every change.
function Await.attribute(instance: Instance, name: string, fn: (any) -> ()): RBXScriptConnection
	local connection = instance:GetAttributeChangedSignal(name):Connect(function()
		fn(instance:GetAttribute(name))
	end)
	fn(instance:GetAttribute(name))
	return connection
end

-- One shotgun blast can hit several zombies, and each arrives as its own Hit event. Returns a function to feed
-- them to; fn(headshot, killed) then runs once per blast, true if any of the hits was one.
function Await.mergeHits(fn: (boolean, boolean) -> ()): (any) -> ()
	local headshot, killed, pending = false, false, false
	return function(data)
		headshot = headshot or data.headshot == true
		killed = killed or data.killed == true
		if not pending then
			pending = true
			task.defer(function()
				local h, k = headshot, killed
				headshot, killed, pending = false, false, false
				fn(h, k)
			end)
		end
	end
end

-- Runs fn(health, maxHealth, previousHealth?) for the player's current humanoid; fn(nil, nil, nil) when there is none.
function Await.health(player: Player, fn: (number?, number?, number?) -> ())
	local connections: { RBXScriptConnection } = {}
	local generation = 0
	local function drop()
		generation += 1
		for _, connection in connections do
			connection:Disconnect()
		end
		table.clear(connections)
	end
	local function watch(character: Model)
		drop()
		local mine = generation
		local humanoid = character:FindFirstChildOfClass("Humanoid") or character:WaitForChild("Humanoid", 10) :: any
		if mine ~= generation or not humanoid or not humanoid:IsA("Humanoid") then
			return
		end
		local last = humanoid.Health
		local function update()
			local before = last
			last = humanoid.Health
			fn(last, humanoid.MaxHealth, before)
		end
		table.insert(connections, humanoid.HealthChanged:Connect(update))
		table.insert(connections, humanoid:GetPropertyChangedSignal("MaxHealth"):Connect(update))
		fn(last, humanoid.MaxHealth, nil)
	end
	player.CharacterAdded:Connect(function(character)
		task.spawn(watch, character)
	end)
	player.CharacterRemoving:Connect(function()
		drop()
		fn(nil, nil, nil)
	end)
	if player.Character then
		task.spawn(watch, player.Character)
	end
end

return Await
