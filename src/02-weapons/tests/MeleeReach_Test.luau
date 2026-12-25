-- Tests for BulletCast.swingReaches: a swing gets through where a bullet does. Uses short-lived copies of
-- the real barricades, gates and zombie, placed far from the map.
return function(t)
	local CollectionService = game:GetService("CollectionService")
	local Workspace = game:GetService("Workspace")
	local BulletCast = require(game:GetService("ReplicatedStorage").MM_Weapons.BulletCast)
	local map = Workspace.MM_Map
	local expect = t.expect
	local ORIGIN = CFrame.new(3000, 2000, 3000) -- ground level of the test area; players look along +Z
	local PLAYER_ROOT, ZOMBIE_ROOT = 3, 3.19 -- heights above the ground

	-- Runs body with a scene that is removed afterwards even if the body fails. No yields inside.
	local function scene(body)
		local s = { made = {}, zombies = {} }
		function s.add(instance)
			for _, thing in { instance, table.unpack(instance:GetDescendants()) } do
				for _, tag in CollectionService:GetTags(thing) do
					CollectionService:RemoveTag(thing, tag)
				end
				if thing:IsA("BasePart") then
					thing.Anchored = true
				end
			end
			instance.Parent = Workspace.MM_Fx
			table.insert(s.made, instance)
			return instance
		end
		-- A copy of a map fixture with its Root on the ground, its play area towards the player.
		function s.fixture(source)
			local copy = s.add(source:Clone())
			copy:PivotTo(ORIGIN * copy.Root.CFrame:ToObjectSpace(copy:GetPivot()))
			return copy
		end
		function s.block(size, at, rotation)
			local part = Instance.new("Part")
			part.Size = size
			part.CFrame = ORIGIN * CFrame.new(at) * (rotation or CFrame.identity)
			return s.add(part)
		end
		function s.zombie(x, z, ground)
			local zombie = s.add(game:GetService("ServerStorage").MM_Core.Assets.ZombieTemplate:Clone())
			zombie:PivotTo(ORIGIN * CFrame.new(x, (ground or 0) + ZOMBIE_ROOT, z))
			table.insert(s.zombies, zombie)
			return zombie
		end
		-- Player at (x, z) on ground height ground.
		function s.reaches(zombie, x, z, ground)
			local root = (ORIGIN * CFrame.new(x, (ground or 0) + PLAYER_ROOT, z)).Position
			return BulletCast.swingReaches(root, zombie, table.clone(s.zombies))
		end
		-- Does a shot from the player's eyes at this part of the zombie land on the zombie?
		function s.shotLands(zombie, partName, x, z)
			local eyes = (ORIGIN * CFrame.new(x, PLAYER_ROOT + 1.5, z)).Position
			local result = BulletCast.cast(eyes, (zombie[partName].Position - eyes) * 1.2, {})
			return result ~= nil and result.Instance:IsDescendantOf(zombie)
		end
		local ok, err = pcall(body, s)
		for _, instance in s.made do
			instance:Destroy()
		end
		if not ok then
			error(err, 0)
		end
	end

	local function setShown(root, shown) -- what MM_Economy does to torn boards and open gates
		for _, part in { root, table.unpack(root:GetDescendants()) } do
			if part:IsA("BasePart") then
				part.CanCollide = shown
				part.CanQuery = shown
			end
		end
	end

	local function setBoards(barricade, count)
		for index = 1, 6 do
			setShown(barricade.Boards["Board" .. index], index <= count)
		end
	end

	t.test("a solid wall stops a swing at any distance", function()
		scene(function(s)
			local near, far = s.zombie(0, 2), s.zombie(1, 5)
			expect.equal(s.reaches(near, 0, 0), true)
			expect.equal(s.reaches(far, 0, 0), true)
			s.block(Vector3.new(20, 14, 0.4), Vector3.new(0, 7, 1))
			expect.equal(s.reaches(near, 0, 0), false)
			expect.equal(s.reaches(far, 0, 0), false)
		end)
	end)

	-- The invisible player clip collides but is not solid to bullets, so not to swings either.
	t.test("an invisible wall does not stop a swing", function()
		scene(function(s)
			local zombie = s.zombie(0, 4)
			local clip = s.block(Vector3.new(20, 14, 1), Vector3.new(0, 7, 2))
			clip.CanQuery = false
			expect.equal(s.reaches(zombie, 0, 0), true)
		end)
	end)

	t.test("a closed gate stops a swing, an open one does not", function()
		for _, source in map.Doors:GetChildren() do
			scene(function(s)
				local gate = s.fixture(source)
				local zombies = { s.zombie(-3, 2.5), s.zombie(3, 2.5) }
				setShown(gate.Blocker, true)
				for index, x in { -3, 3 } do
					expect.equal(s.reaches(zombies[index], x, -2.5), false)
				end
				setShown(gate.Blocker, false)
				for index, x in { -3, 3 } do
					expect.equal(s.reaches(zombies[index], x, -2.5), true)
				end
			end)
		end
	end)

	-- Every barricade on the map, with zombies pressed against it and standing where they tear boards.
	t.test("an open or half-torn barricade lets a swing through", function()
		for _, source in map.Barricades:GetChildren() do
			scene(function(s)
				local barricade = s.fixture(source)
				local close, tearing = s.zombie(0, 1.4), s.zombie(1, 4)
				for boards = 0, 4 do
					setBoards(barricade, boards)
					for _, x in { -1.5, 0, 1.5 } do
						expect.equal(s.reaches(close, x, -1.6), true)
						expect.equal(s.reaches(tearing, x, -1.6), true)
					end
				end
			end)
		end
	end)

	-- The window post hides the zombie's middle and head, but half of its body is in plain view.
	t.test("a zombie half hidden by a post can be hit", function()
		scene(function(s)
			setBoards(s.fixture(map.Barricades:GetChildren()[1]), 0)
			for _, side in { -1, 1 } do
				local zombie = s.zombie(4 * side, 1.4)
				expect.equal(s.reaches(zombie, 3 * side, -1.6), true)
				zombie:PivotTo(zombie:GetPivot() + Vector3.new(2 * side, 0, 0)) -- now fully behind the wall
				expect.equal(s.reaches(zombie, 3 * side, -1.6), false)
			end
		end)
	end)

	-- Full boards slope, so they close the window on one side and leave a gap on the other. A swing gets
	-- through that gap only because a shot does.
	t.test("a full barricade stops a swing except where a shot fits", function()
		for _, source in map.Barricades:GetChildren() do
			scene(function(s)
				local barricade = s.fixture(source)
				setBoards(barricade, 6)
				local shut, gap = s.zombie(2, 3), s.zombie(-2, 3)
				expect.equal(s.reaches(shut, 2, -1.6), false)
				expect.equal(s.shotLands(shut, "Head", 2, -1.6), false)
				expect.equal(s.shotLands(shut, "UpperTorso", 2, -1.6), false)
				expect.equal(s.reaches(gap, -2, -1.6), true)
				expect.equal(s.shotLands(gap, "Head", -2, -1.6), true)
			end)
		end
	end)

	-- Touching, overlapping, and with a wall right behind the zombie or the player.
	t.test("a zombie right against the player can always be hit", function()
		scene(function(s)
			s.block(Vector3.new(20, 14, 1), Vector3.new(0, 7, 2.2))
			s.block(Vector3.new(20, 14, 1), Vector3.new(0, 7, -1.2))
			for _, distance in { 0, 0.3, 1, 1.1 } do
				expect.equal(s.reaches(s.zombie(0, distance), 0, 0), true)
			end
		end)
	end)

	t.test("steps and slopes do not get in the way", function()
		scene(function(s)
			s.block(Vector3.new(20, 2, 8), Vector3.new(0, 1, 5.5)) -- a ledge 2 studs high from z = 1.5
			expect.equal(s.reaches(s.zombie(0, 3, 2), 0, 0), true) -- hitting up
			expect.equal(s.reaches(s.zombie(0, 0), 0, 3, 2), true) -- and down
		end)
		scene(function(s)
			local slope = math.rad(35)
			s.block(Vector3.new(20, 1, 30), Vector3.new(0, -0.5 / math.cos(slope), 0), CFrame.Angles(-slope, 0, 0))
			local rise = 4 * math.tan(slope)
			expect.equal(s.reaches(s.zombie(0, 4, rise), 0, 0), true)
			expect.equal(s.reaches(s.zombie(0, -4, -rise), 0, 0), true)
		end)
	end)

	t.test("zombies do not shield each other", function()
		scene(function(s)
			s.zombie(0, 2)
			s.zombie(0.5, 3.5)
			expect.equal(s.reaches(s.zombie(0, 5), 0, 0), true)
		end)
	end)
end
