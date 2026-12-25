--!nonstrict
-- MM_Economy.Main (owner: 03). The only script that starts anything in this folder.
-- Each module starts on its own thread: one that waits for a missing piece, or fails, must not
-- stop players from spawning.

local folder = script.Parent

for _, name in { "PlayerLife", "Points", "Barricades", "Doors", "Power", "Perks", "WallBuys", "LuckyDip" } do
	task.spawn(function()
		local ok, err = pcall(function()
			require(folder:WaitForChild(name)).Start()
		end)
		if not ok then
			warn("[MM_Economy] " .. name .. " did not start: " .. tostring(err))
		end
	end)
end
