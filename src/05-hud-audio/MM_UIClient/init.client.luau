--!strict
-- MM_UIClient: starts the HUD and the sound. Each runs on its own, so a fault in one cannot stop the other.
local function start(name: string)
	task.spawn(function()
		local ok, message = pcall(function()
			(require(script:WaitForChild(name)) :: any).Start()
		end)
		if not ok then
			warn("[MM_UI] " .. name .. " failed to start: " .. tostring(message))
		end
	end)
end

script:WaitForChild("Await")
start("HudController")
start("AudioController")
