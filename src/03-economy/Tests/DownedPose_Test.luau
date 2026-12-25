--!nonstrict
-- The pose teammates see on a downed player, on a real joint rig built to the standard R15 measurements.
return function(t)
	local expect = t.expect

	local HIP_HEIGHT = 2
	local SIZES = {
		HumanoidRootPart = Vector3.new(2, 2, 1),
		LowerTorso = Vector3.new(2, 0.4, 1),
		UpperTorso = Vector3.new(2, 1.6, 1),
		Head = Vector3.new(1.2, 1.2, 1.2),
		UpperArm = Vector3.new(1, 1.169, 1),
		LowerArm = Vector3.new(1, 1.052, 1),
		Hand = Vector3.new(1, 0.3, 1),
		UpperLeg = Vector3.new(1, 1.217, 1),
		LowerLeg = Vector3.new(1, 1.193, 1),
		Foot = Vector3.new(1, 0.3, 1),
	}
	-- { joint, parent part, offset in it, moved part, offset in it }, parents first
	local JOINTS = {
		{ "Root", "HumanoidRootPart", Vector3.new(0, -1, 0), "LowerTorso", Vector3.new(0, -0.2, 0) },
		{ "Waist", "LowerTorso", Vector3.new(0, 0.2, 0), "UpperTorso", Vector3.new(0, -0.8, 0) },
		{ "Neck", "UpperTorso", Vector3.new(0, 0.8, 0), "Head", Vector3.new(0, -0.6, 0) },
	}
	for side, x in { Left = -1, Right = 1 } do
		for _, joint in {
			{ side .. "Shoulder", "UpperTorso", Vector3.new(x, 0.563, 0), side .. "UpperArm", Vector3.new(-0.5 * x, 0.394, 0) },
			{ side .. "Elbow", side .. "UpperArm", Vector3.new(0, -0.334, 0), side .. "LowerArm", Vector3.new(0, 0.259, 0) },
			{ side .. "Wrist", side .. "LowerArm", Vector3.new(0, -0.501, 0), side .. "Hand", Vector3.new(0, 0.125, 0) },
			{ side .. "Hip", "LowerTorso", Vector3.new(0.5 * x, -0.2, 0), side .. "UpperLeg", Vector3.new(0, 0.421, 0) },
			{ side .. "Knee", side .. "UpperLeg", Vector3.new(0, -0.401, 0), side .. "LowerLeg", Vector3.new(0, 0.379, 0) },
			{ side .. "Ankle", side .. "LowerLeg", Vector3.new(0, -0.547, 0), side .. "Foot", Vector3.new(0, 0.102, 0) },
		} do
			table.insert(JOINTS, joint)
		end
	end

	local function sizeOf(name: string): Vector3
		return SIZES[name] or SIZES[string.gsub(string.gsub(name, "^Left", ""), "^Right", "")]
	end

	local function rig(jointClass: string)
		local character = Instance.new("Model")
		local humanoid = Instance.new("Humanoid")
		humanoid.HipHeight = HIP_HEIGHT
		humanoid.Parent = character
		local parts, joints = {}, {}
		local function part(name: string)
			if parts[name] == nil then
				local new = Instance.new("Part")
				new.Name = name
				new.Size = sizeOf(name)
				new.Parent = character
				parts[name] = new
			end
			return parts[name]
		end
		for _, spec in JOINTS do
			local joint = Instance.new(jointClass)
			joint.Name = spec[1]
			local part0, part1 = part(spec[2]), part(spec[4])
			if jointClass == "Motor6D" then
				joint.Part0, joint.Part1 = part0, part1
				joint.C0, joint.C1 = CFrame.new(spec[3]), CFrame.new(spec[5])
			else
				for index, end_ in { { part0, spec[3] }, { part1, spec[5] } } do
					local attachment = Instance.new("Attachment")
					attachment.Position = end_[2]
					attachment.Parent = end_[1]
					joint["Attachment" .. (index - 1)] = attachment
				end
			end
			joint.Parent = part1
			joints[spec[4]] = joint
		end
		return character, joints
	end

	-- Where every body part ends up over a floor at y = 0: highest point, lowest point, length front to back.
	local function measure(joints): (number, number, number)
		local frames = { HumanoidRootPart = CFrame.new(0, HIP_HEIGHT + 1, 0) }
		local low, high, front, back = math.huge, -math.huge, math.huge, -math.huge
		for _, spec in JOINTS do
			local joint = joints[spec[4]]
			local frame = frames[spec[2]] * joint.C0 * joint.Transform * joint.C1:Inverse()
			frames[spec[4]] = frame
			local half = sizeOf(spec[4]) / 2
			for x = -1, 1, 2 do
				for y = -1, 1, 2 do
					for z = -1, 1, 2 do
						local corner = frame * Vector3.new(half.X * x, half.Y * y, half.Z * z)
						low, high = math.min(low, corner.Y), math.max(high, corner.Y)
						front, back = math.min(front, corner.Z), math.max(back, corner.Z)
					end
				end
			end
		end
		return high, low, back - front
	end

	local Fake = {}
	Fake.__index = Fake
	function Fake:GetAttribute(name: string)
		return if name == "LifeState" then self.life else nil
	end

	local function setup(jointClass: string?)
		local module = game:GetService("ReplicatedStorage").MM_Economy.DownedPose:Clone()
		local character, joints = rig(jointClass or "AnimationConstraint")
		local player = setmetatable({ Parent = true, Character = character, life = "Alive" }, Fake)
		return require(module), player, joints
	end

	local function near(a: CFrame, b: CFrame): boolean
		return a:FuzzyEq(b, 1e-3)
	end

	t.test("a downed player lies low on the ground, on old and new joints", function()
		for _, jointClass in { "AnimationConstraint", "Motor6D" } do
			local DownedPose, bob, joints = setup(jointClass)
			local standing, _, depth = measure(joints)
			expect.near(standing, 5.2, 0.1)
			expect.equal(depth <= 1.3, true)
			bob.life = "Downed"
			DownedPose.step({ bob }, nil, 10)
			DownedPose.step({ bob }, nil, 11)
			local high, low, length = measure(joints)
			expect.equal(high < standing * 0.65, true) -- about 3.2 studs instead of 5.2
			expect.equal(low > -0.2 and low < 0.1, true) -- touching the floor, not through it
			expect.equal(length > 4, true) -- stretched out, so it reads from any side
		end
	end)

	t.test("every part of the body has a place in the pose", function()
		local DownedPose, _, joints = setup()
		for name in joints do
			expect.truthy(DownedPose.Pose[name])
		end
	end)

	t.test("the player sinks into the pose instead of snapping", function()
		local DownedPose, bob, joints = setup()
		bob.life = "Downed"
		DownedPose.step({ bob }, nil, 10)
		expect.near(measure(joints), 5.2, 0.1)
		DownedPose.step({ bob }, nil, 10.125)
		local halfway = measure(joints)
		expect.equal(halfway < 5 and halfway > 3.4, true)
	end)

	t.test("only downed and self-reviving players are posed, never the local one", function()
		local DownedPose, bob, joints = setup()
		for _, life in { "Alive", "Spectating" } do
			bob.life = life
			DownedPose.step({ bob }, nil, 1)
			DownedPose.step({ bob }, nil, 2)
			expect.near(measure(joints), 5.2, 0.1)
		end
		bob.life = "SelfReviving"
		DownedPose.step({ bob }, bob, 3)
		DownedPose.step({ bob }, bob, 4)
		expect.near(measure(joints), 5.2, 0.1)
		DownedPose.step({ bob }, nil, 5)
		DownedPose.step({ bob }, nil, 6)
		expect.equal(measure(joints) < 3.4, true)
	end)

	t.test("running animations do not break the pose, and get their joints back", function()
		local DownedPose, bob, joints = setup()
		local animated = CFrame.Angles(0.3, 0, 0)
		bob.life = "Downed"
		DownedPose.step({ bob }, nil, 10)
		for time = 11, 13 do
			joints.LeftUpperLeg.Transform = animated -- what the Animator does before every step
			DownedPose.step({ bob }, nil, time)
			expect.equal(near(joints.LeftUpperLeg.Transform, animated), false)
			expect.equal(measure(joints) < 3.4, true)
		end
		bob.life = "Alive"
		joints.LeftUpperLeg.Transform = animated
		DownedPose.step({ bob }, nil, 14)
		expect.equal(near(joints.LeftUpperLeg.Transform, animated), true)
		expect.equal(near(joints.Head.Transform, CFrame.identity), true) -- nothing animates it: reset by hand
		expect.equal(near(joints.LowerTorso.Transform, CFrame.identity), true)
	end)

	t.test("a new body stands up, and a player who leaves is forgotten", function()
		local DownedPose, bob, oldJoints = setup()
		bob.life = "Downed"
		DownedPose.step({ bob }, nil, 10)
		DownedPose.step({ bob }, nil, 11)
		local character, newJoints = rig("AnimationConstraint")
		bob.Character = character
		bob.life = "Alive"
		DownedPose.step({ bob }, nil, 12)
		expect.near(measure(newJoints), 5.2, 0.1)
		expect.near(measure(oldJoints), 5.2, 0.1)

		bob.life = "Downed"
		DownedPose.step({ bob }, nil, 13)
		DownedPose.step({ bob }, nil, 14)
		expect.equal(measure(newJoints) < 3.4, true)
		local replacement, lastJoints = rig("AnimationConstraint") -- swapped while still down
		bob.Character = replacement
		DownedPose.step({ bob }, nil, 14.1)
		DownedPose.step({ bob }, nil, 14.9)
		expect.near(measure(newJoints), 5.2, 0.1)
		expect.equal(measure(lastJoints) < 3.4, true)
		bob.Parent = nil
		DownedPose.step({}, nil, 15)
		expect.near(measure(lastJoints), 5.2, 0.1)
		bob.Character = nil
		DownedPose.step({}, nil, 16)
	end)

	t.test("a body that streams in late is posed too", function()
		local DownedPose, bob, joints = setup()
		local lateLeg = joints.LeftUpperLeg
		local home = lateLeg.Parent
		lateLeg.Parent = nil
		bob.life = "Downed"
		DownedPose.step({ bob }, nil, 10)
		DownedPose.step({ bob }, nil, 10.4)
		expect.equal(near(lateLeg.Transform, CFrame.identity), true)
		lateLeg.Parent = home
		DownedPose.step({ bob }, nil, 10.6)
		DownedPose.step({ bob }, nil, 11)
		expect.equal(near(lateLeg.Transform, DownedPose.Pose.LeftUpperLeg), true)
	end)
end
