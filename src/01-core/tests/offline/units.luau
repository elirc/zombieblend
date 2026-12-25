-- Runs the unit test modules that need no engine. Studio runs the same modules.
return function(E, SOURCES)
	local require = E.load(SOURCES)
	local passed, failed = 0, 0
	local expect = {}
	function expect.equal(a, b) if a ~= b then error(tostring(a) .. " ~= " .. tostring(b), 2) end end
	function expect.truthy(v) if not v then error("not truthy", 2) end end
	function expect.near(a, b) if math.abs(a - b) > 1e-6 then error(a .. " is not near " .. b, 2) end end
	for _, name in { "HitTurns_Test", "ZombiePlaces_Test" } do
		require(name)({ expect = expect, test = function(title, run)
			local ok, message = pcall(run)
			if ok then passed += 1 else failed += 1 print("FAIL " .. name .. ": " .. title .. " - " .. tostring(message)) end
		end })
	end
	print(string.format("%d unit tests passed, %d failed", passed, failed))
end
