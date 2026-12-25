-- Tests for where ZombieAI thinks the boards are. Behaviour around repairs: src/01-core/tests/breach_edit_check.luau.
return function(t)
	local ZombieAI = require(game:GetService("ServerScriptService").MM_Core.ZombieAI)
	local expect = t.expect

	local function makeFixture(rootCFrame: CFrame, boardOffsets: { CFrame }): Model
		local model = Instance.new("Model")
		local root = Instance.new("Part")
		root.Name = "Root"
		root.CFrame = rootCFrame
		root.Parent = model
		local boards = Instance.new("Folder")
		boards.Name = "Boards"
		boards.Parent = model
		for _, offset in boardOffsets do
			local board = Instance.new("Part")
			board.Size = Vector3.new(7, 0.8, 0.3)
			board.CFrame = rootCFrame * offset
			board.Parent = boards
		end
		return model
	end

	-- The plane is measured in the barricade's own frame, whichever way it faces.
	t.test("board plane follows a turned barricade", function()
		local turned = CFrame.new(40, 5, -60) * CFrame.Angles(0, math.rad(130), 0)
		local plane = ZombieAI._GetBoardPlane(makeFixture(turned, { CFrame.new(0, 1, -0.7), CFrame.new(0, 2, -0.8) }))
		expect.truthy(math.abs(plane + 0.75) < 0.001)
	end)

	-- Boards mounted on the outer face are found too, so the plane is not a fixed number.
	t.test("board plane follows the boards", function()
		local plane = ZombieAI._GetBoardPlane(makeFixture(CFrame.new(), { CFrame.new(0, 1, 0.9) }))
		expect.truthy(math.abs(plane - 0.9) < 0.001)
	end)

	-- A fixture without boards still gets a usable plane.
	t.test("board plane has a default", function()
		expect.truthy(ZombieAI._GetBoardPlane(Instance.new("Model")) < 0)
	end)

	-- Every barricade in the map has its boards between the Inside and Outside marks.
	t.test("every barricade in the map has a readable board plane", function()
		local count = 0
		for _, barricade in game:GetService("CollectionService"):GetTagged("MM_Barricade") do
			if barricade:IsDescendantOf(workspace) then
				count += 1
				local plane = ZombieAI._GetBoardPlane(barricade)
				expect.truthy(#barricade.Boards:GetChildren() == 6)
				expect.truthy(plane < barricade.Root.Outside.Position.Z and plane > barricade.Root.Inside.Position.Z)
				for _, board in barricade.Boards:GetChildren() do
					local z = barricade.Root.CFrame:PointToObjectSpace(board.Position).Z
					expect.truthy(math.abs(z - plane) < 0.2)
				end
			end
		end
		expect.equal(count, 8)
	end)
end
