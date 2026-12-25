--!nonstrict
-- The player life cycle, driven by a fake clock with real Humanoids and ProximityPrompts.
return function(t)
	local expect = t.expect
	local Kit = require(script.Parent.FixtureKit)("kit")

	-- names[1..n] join during the intermission, then round 1 starts.
	local function inRound(...)
		local sb = Kit.sandbox()
		local players = {}
		for index, name in { ... } do
			players[index] = sb:player(name)
			sb:beside(players[index], Vector3.new(index * 4, 5, 0))
		end
		sb:round(1)
		return sb, table.unpack(players)
	end

	local function expectClean(sb, player)
		local rec = sb:record(player)
		expect.equal(player:GetAttribute("DownedEndsAt"), 0)
		expect.equal(rec.prompt, nil)
		expect.equal(next(rec.holds), nil)
		expect.equal(sb:prompt(player), nil)
	end

	-- Joining ----------------------------------------------------------------------------------

	t.test("no LifeState until the player is connected", function()
		local sb = Kit.sandbox()
		local ann = sb:player("Ann", false)
		sb:advance(5)
		expect.equal(ann:GetAttribute("LifeState"), nil)
		expect.equal(ann.Character, nil)
		sb.life:Connected(ann)
		expect.equal(ann:GetAttribute("LifeState"), "Alive")
		sb.life:Connected(ann)
		expect.equal(sb.loads, 1)
	end)

	t.test("joining between rounds spawns at the player's own spawn point", function()
		local sb = Kit.sandbox()
		local ann, bob = sb:player("Ann"), sb:player("Bob")
		expect.near(ann.Character.HumanoidRootPart.Position.X, 4, 1e-3)
		expect.near(bob.Character.HumanoidRootPart.Position.X, 8, 1e-3)
		expect.equal(sb:health(ann), 100)
		expect.equal(ann.Character:FindFirstChildOfClass("ForceField"), nil)
	end)

	t.test("the character cannot die by design", function()
		local sb = Kit.sandbox()
		local humanoid = sb:player("Ann").Character.Humanoid
		expect.equal(humanoid:GetStateEnabled(Enum.HumanoidStateType.Dead), false)
		expect.equal(humanoid.BreakJointsOnDeath, false)
		expect.equal(humanoid.RequiresNeck, false)
	end)

	t.test("joining mid-round or at game over spectates until the next intermission", function()
		for _, phase in { "InRound", "GameOver" } do
			local sb = Kit.sandbox()
			sb:phase(phase)
			local ann = sb:player("Ann")
			sb:advance(10)
			expect.equal(ann:GetAttribute("LifeState"), "Spectating")
			expect.equal(ann.Character, nil)
			sb:phase("Intermission")
			expect.equal(ann:GetAttribute("LifeState"), "Alive")
			expect.equal(sb.loads, 1)
		end
	end)

	-- Going down -------------------------------------------------------------------------------

	t.test("zero health means Downed, never dead", function()
		local sb, ann = inRound("Ann", "Bob")
		ann:SetAttribute("Perk_JitterFizz", true)
		local character = ann.Character
		sb:hit(ann, 500)
		expect.equal(ann:GetAttribute("LifeState"), "Downed")
		expect.near(ann:GetAttribute("DownedEndsAt"), sb.time + 30, 1e-6)
		expect.equal(ann.Character, character)
		expect.equal(sb:health(ann), 1)
		expect.equal(ann:GetAttribute("Downs"), 1)
		expect.equal(ann:GetAttribute("Perk_JitterFizz"), false)
		expect.equal(sb:count("PlayerDowned"), 1)
		expect.equal(sb:count("PerksLost", ann), 1)
		local prompt = sb:prompt(ann)
		expect.equal(prompt.KeyboardKeyCode, Enum.KeyCode.F)
		expect.equal(prompt.HoldDuration, 3)
	end)

	t.test("the health event alone is enough to go down", function()
		local sb, ann = inRound("Ann", "Bob")
		ann.Character.Humanoid:TakeDamage(100)
		task.wait(0.1)
		expect.equal(ann:GetAttribute("LifeState"), "Downed")
	end)

	t.test("several hits in one frame, and hits while down, count once", function()
		local sb, ann = inRound("Ann", "Bob")
		for _ = 1, 4 do
			ann.Character.Humanoid:TakeDamage(50)
		end
		sb:advance(1)
		sb:hit(ann, 500)
		sb:advance(1)
		expect.equal(ann:GetAttribute("Downs"), 1)
		expect.equal(sb:count("PlayerDowned"), 1)
		expect.equal(sb:health(ann), 1)
		expect.equal(ann:GetAttribute("LifeState"), "Downed")
	end)

	t.test("losing Strongman Tonic takes the extra health away", function()
		local sb, ann = inRound("Ann", "Bob")
		expect.equal(sb.life:GrantPerk(ann, "StrongmanTonic"), true)
		expect.equal(sb:health(ann), 250)
		sb:hit(ann, 200)
		expect.equal(ann:GetAttribute("LifeState"), "Alive")
		sb:hit(ann, 50)
		expect.equal(ann:GetAttribute("LifeState"), "Downed")
		expect.equal(ann.Character.Humanoid.MaxHealth, 100)
		sb:phase("Intermission")
		expect.equal(sb:health(ann), 100)
	end)

	-- Bleeding out -----------------------------------------------------------------------------

	t.test("bleed-out after 30 s, back at the next intermission", function()
		local sb, ann = inRound("Ann", "Bob")
		local character = ann.Character
		sb:hit(ann, 100)
		sb:advance(29.8)
		expect.equal(ann:GetAttribute("LifeState"), "Downed")
		sb:advance(0.4)
		expect.equal(ann:GetAttribute("LifeState"), "Spectating")
		expect.equal(ann.Character, nil)
		expect.equal(character.Parent, nil)
		expect.equal(sb:count("PlayerBledOut"), 1)
		expectClean(sb, ann)
		sb:advance(60)
		expect.equal(ann:GetAttribute("LifeState"), "Spectating")
		sb:phase("Intermission")
		expect.equal(ann:GetAttribute("LifeState"), "Alive")
		expect.equal(sb:health(ann), 100)
		expect.equal(sb:count("PlayerBledOut"), 1)
	end)

	-- Reviving ---------------------------------------------------------------------------------

	t.test("a 3 s hold revives, and 2.9 s does not", function()
		local sb, ann, bob = inRound("Ann", "Bob")
		sb:hit(ann, 100)
		sb.life:HoldBegan(sb:record(ann), bob)
		sb:advance(2.9)
		expect.equal(ann:GetAttribute("LifeState"), "Downed")
		sb:advance(0.2)
		expect.equal(ann:GetAttribute("LifeState"), "Alive")
		expect.equal(sb:health(ann), 100)
		expect.equal(bob:GetAttribute("Revives"), 1)
		expect.equal(ann:GetAttribute("Revives"), 0)
		expectClean(sb, ann)
		for _, entry in sb.log do
			if entry.kind == "PlayerRevived" then
				expect.equal(entry.data.player, ann)
				expect.equal(entry.data.by, bob)
			end
		end
		expect.equal(sb:count("PlayerRevived"), 1)
	end)

	t.test("Second Act halves the hold for the reviver", function()
		local sb, ann, bob = inRound("Ann", "Bob")
		sb.life:GrantPerk(bob, "SecondAct")
		sb:hit(ann, 100)
		sb.life:HoldBegan(sb:record(ann), bob)
		sb:advance(1.4)
		expect.equal(ann:GetAttribute("LifeState"), "Downed")
		sb:advance(0.2)
		expect.equal(ann:GetAttribute("LifeState"), "Alive")
	end)

	t.test("letting go early cancels, and the next hold starts from zero", function()
		local sb, ann, bob = inRound("Ann", "Bob")
		sb:hit(ann, 100)
		local rec = sb:record(ann)
		sb.life:HoldBegan(rec, bob)
		sb:advance(2)
		sb.life:HoldEnded(rec, bob)
		sb:advance(2)
		sb.life:HoldBegan(rec, bob)
		sb:advance(2)
		expect.equal(ann:GetAttribute("LifeState"), "Downed")
		sb:advance(1.2)
		expect.equal(ann:GetAttribute("LifeState"), "Alive")
	end)

	t.test("a reviver who walks off, goes down or leaves stops the revive", function()
		for _, how in { "walk", "down", "leave" } do
			local sb, ann, bob = inRound("Ann", "Bob", "Cat")
			sb:hit(ann, 100)
			sb.life:HoldBegan(sb:record(ann), bob)
			sb:advance(1)
			if how == "walk" then
				sb:beside(bob, Vector3.new(100, 5, 0))
			elseif how == "down" then
				sb:hit(bob, 100)
			else
				sb:leave(bob)
			end
			sb:advance(5)
			expect.equal(ann:GetAttribute("LifeState"), "Downed")
			expect.equal(next(sb:record(ann).holds), nil)
			expect.equal(bob:GetAttribute("Revives"), 0)
		end
	end)

	t.test("trigger, step and a second reviver together revive once and credit one", function()
		local sb, ann, bob, cat = inRound("Ann", "Bob", "Cat")
		sb:hit(ann, 100)
		local rec = sb:record(ann)
		sb.life:HoldBegan(rec, bob)
		sb.life:HoldBegan(rec, cat)
		sb:advance(2.9)
		sb.life:ReviveTriggered(rec, bob)
		sb.life:ReviveTriggered(rec, cat)
		sb:advance(1)
		sb.life:ReviveTriggered(rec, bob)
		expect.equal(ann:GetAttribute("LifeState"), "Alive")
		expect.equal(bob:GetAttribute("Revives") + cat:GetAttribute("Revives"), 1)
		expect.equal(sb:count("PlayerRevived"), 1)
	end)

	t.test("hold-ended may arrive before the trigger", function()
		local sb, ann, bob = inRound("Ann", "Bob")
		sb:hit(ann, 100)
		local rec = sb:record(ann)
		sb.life:HoldBegan(rec, bob)
		sb:advance(2.9)
		sb.life:HoldEnded(rec, bob)
		sb.life:ReviveTriggered(rec, bob)
		expect.equal(ann:GetAttribute("LifeState"), "Alive")
	end)

	t.test("forged, self and too-early triggers are refused", function()
		local sb, ann, bob, cat = inRound("Ann", "Bob", "Cat")
		sb:hit(ann, 100)
		local rec = sb:record(ann)
		sb.life:HoldBegan(rec, bob)
		sb:advance(0.5)
		sb.life:ReviveTriggered(rec, bob) -- too early
		sb.life:ReviveTriggered(rec, cat) -- never held
		sb.life:HoldBegan(rec, ann) -- own prompt
		sb.life:ReviveTriggered(rec, ann)
		expect.equal(ann:GetAttribute("LifeState"), "Downed")
		expect.equal(rec.holds[ann], nil)
	end)

	t.test("two seconds of immunity after a revive, then damage counts again", function()
		local sb, ann, bob = inRound("Ann", "Bob")
		sb:hit(ann, 100)
		sb.life:HoldBegan(sb:record(ann), bob)
		sb:advance(3.1)
		sb:hit(ann, 100)
		expect.equal(sb:health(ann), 100)
		sb:advance(2.1)
		expect.equal(ann.Character:FindFirstChildOfClass("ForceField"), nil)
		sb:hit(ann, 40)
		expect.equal(sb:health(ann), 60)
		sb:hit(ann, 60)
		expect.equal(ann:GetAttribute("LifeState"), "Downed")
		expect.equal(ann:GetAttribute("Downs"), 2)
		expect.near(ann:GetAttribute("DownedEndsAt"), sb.time + 30, 1e-6)
	end)

	-- Solo self-revive -------------------------------------------------------------------------

	t.test("solo with Second Act revives itself and never shows as Downed", function()
		local sb, ann = inRound("Ann")
		sb.life:GrantPerk(ann, "SecondAct")
		sb:hit(ann, 100)
		expect.equal(ann:GetAttribute("LifeState"), "SelfReviving")
		expect.equal(ann:GetAttribute("DownedEndsAt"), 0)
		expect.equal(ann:GetAttribute("Perk_SecondAct"), false)
		expect.equal(sb:prompt(ann), nil)
		sb:advance(5.8)
		expect.equal(ann:GetAttribute("LifeState"), "SelfReviving")
		sb:advance(0.4)
		expect.equal(ann:GetAttribute("LifeState"), "Alive")
		expect.equal(sb:health(ann), 100)
		expect.deepEqual(ann.history, { "Alive", "SelfReviving", "Alive" })
		sb:advance(3)
		sb:hit(ann, 100)
		expect.equal(ann:GetAttribute("LifeState"), "Downed") -- the perk was used up
	end)

	t.test("with a teammate, Second Act does not self-revive", function()
		local sb, ann = inRound("Ann", "Bob")
		sb.life:GrantPerk(ann, "SecondAct")
		sb:hit(ann, 100)
		expect.equal(ann:GetAttribute("LifeState"), "Downed")
	end)

	-- Leaving ----------------------------------------------------------------------------------

	t.test("leaving while downed removes every trace", function()
		local sb, ann, bob = inRound("Ann", "Bob")
		sb:hit(ann, 100)
		local prompt = sb:prompt(ann)
		sb.life:HoldBegan(sb:record(ann), bob)
		sb:advance(1)
		sb:leave(ann)
		expect.equal(ann:GetAttribute("LifeState"), nil)
		expect.equal(ann:GetAttribute("DownedEndsAt"), 0)
		expect.equal(prompt.Parent, nil)
		expect.equal(sb:record(ann), nil)
		sb:advance(40) -- past the bleed-out and the hold
		expect.equal(ann:GetAttribute("LifeState"), nil)
		expect.equal(bob:GetAttribute("Revives"), 0)
		expect.equal(sb:count("PlayerBledOut"), 0)
		expect.equal(sb:count("PlayerRevived"), 0)
		expect.equal(bob:GetAttribute("LifeState"), "Alive")
		expect.equal(sb.life:IsSolo(), true)
		sb:newGame()
		expect.equal(bob:GetAttribute("LifeState"), "Alive")
		expect.equal(sb:record(sb:player("Cat")).slot, 1) -- the freed spawn slot is reused
	end)

	t.test("the last standing player leaving strands nobody", function()
		local sb, ann, bob = inRound("Ann", "Bob")
		sb:hit(ann, 100)
		sb:leave(bob)
		expect.equal(ann:GetAttribute("LifeState"), "Downed")
		expect.equal(bob:GetAttribute("LifeState"), nil)
		sb:phase("GameOver")
		sb:advance(12)
		sb:newGame()
		expect.equal(ann:GetAttribute("LifeState"), "Alive")
		expectClean(sb, ann)
	end)

	t.test("leaving while the character loads or while spectating is harmless", function()
		local sb = Kit.sandbox()
		sb.loadMode = "hang"
		local ann = sb:player("Ann")
		sb:leave(ann)
		sb:advance(30)
		expect.equal(ann:GetAttribute("LifeState"), nil)
		sb.loadMode = "ok"
		sb:phase("InRound")
		local bob = sb:player("Bob")
		sb:leave(bob)
		sb:newGame()
		expect.equal(bob:GetAttribute("LifeState"), nil)
		expect.equal(next(sb.life.records), nil)
	end)

	-- Wipe and new game ------------------------------------------------------------------------

	t.test("a full wipe, then everyone starts fresh exactly once", function()
		local sb, ann, bob, cat = inRound("Ann", "Bob", "Cat")
		sb.life:GrantPerk(ann, "StrongmanTonic")
		sb.life:GrantPerk(bob, "SecondAct")
		sb.Points.Add(ann, 4000, "test")
		sb:hit(ann, 250)
		sb:advance(25)
		sb:hit(bob, 100)
		sb:hit(cat, 100)
		for _, player in { ann, bob, cat } do
			expect.equal(player:GetAttribute("LifeState"), "Downed")
		end
		sb:phase("GameOver")
		sb:advance(12) -- Ann bleeds out during the result screen, the others are still down
		expect.equal(ann:GetAttribute("LifeState"), "Spectating")
		expect.equal(bob:GetAttribute("LifeState"), "Downed")
		local loads = sb.loads
		sb:newGame()
		expect.equal(sb.loads, loads + 1) -- only the one without a character
		sb:advance(5)
		expect.equal(sb.loads, loads + 1)
		for index, player in { ann, bob, cat } do
			expect.equal(player:GetAttribute("LifeState"), "Alive")
			expect.equal(sb:health(player), 100)
			expect.equal(player.Character.Humanoid.MaxHealth, 100)
			expect.equal(player:GetAttribute("Points"), 500)
			expect.equal(player:GetAttribute("Downs"), 0)
			expect.equal(player:GetAttribute("Perk_StrongmanTonic"), false)
			expect.equal(player:GetAttribute("Perk_SecondAct"), false)
			expect.equal(player.Character:FindFirstChildOfClass("ForceField"), nil)
			expect.near(player.Character.HumanoidRootPart.Position.X, index * 4, 1e-3)
			expectClean(sb, player)
		end
		sb:round(1)
		sb:hit(bob, 100)
		expect.equal(bob:GetAttribute("LifeState"), "Downed") -- and the new game plays normally
	end)

	t.test("everyone bled out: the new game brings them all back", function()
		local sb, ann, bob = inRound("Ann", "Bob")
		sb:hit(ann, 100)
		sb:hit(bob, 100)
		sb:advance(31)
		expect.equal(ann:GetAttribute("LifeState"), "Spectating")
		expect.equal(bob:GetAttribute("LifeState"), "Spectating")
		sb:phase("GameOver")
		sb:newGame()
		expect.equal(ann:GetAttribute("LifeState"), "Alive")
		expect.equal(bob:GetAttribute("LifeState"), "Alive")
	end)

	t.test("one player's error does not block the others from resetting", function()
		local sb, ann, bob = inRound("Ann", "Bob")
		sb:hit(ann, 100)
		sb:hit(bob, 100)
		sb:record(ann).root:Destroy() -- a broken character
		sb:phase("GameOver")
		sb:newGame()
		sb:advance(5)
		expect.equal(ann:GetAttribute("LifeState"), "Alive")
		expect.equal(bob:GetAttribute("LifeState"), "Alive")
	end)

	t.test("the first game does not reload a player who is already standing", function()
		local sb = Kit.sandbox()
		sb:phase("Waiting")
		local ann = sb:player("Ann")
		sb:beside(ann, Vector3.new(60, 5, 60))
		sb:newGame()
		expect.equal(sb.loads, 1)
		expect.near(ann.Character.HumanoidRootPart.Position.X, 4, 1e-3)
		expect.deepEqual(ann.history, { "Alive" })
	end)

	t.test("a new game while a character is still loading spawns it once", function()
		local sb = Kit.sandbox()
		sb.loadMode = "error"
		local ann = sb:player("Ann")
		sb:newGame()
		sb.loadMode = "ok"
		sb:advance(4)
		expect.equal(ann:GetAttribute("LifeState"), "Alive")
		expect.equal(sb.loads, 2)
	end)

	-- Between rounds ---------------------------------------------------------------------------

	t.test("the intermission revives the downed and respawns spectators, once", function()
		local sb, ann, bob = inRound("Ann", "Bob", "Cat")
		sb:hit(ann, 100)
		sb:advance(31)
		sb:hit(bob, 100)
		sb:phase("Intermission")
		sb:advance(5)
		expect.equal(ann:GetAttribute("LifeState"), "Alive")
		expect.equal(bob:GetAttribute("LifeState"), "Alive")
		expect.equal(sb.loads, 4)
		expect.equal(sb:count("PlayerRevived"), 1)
		expect.equal(ann:GetAttribute("Points"), 500) -- a respawn does not hand out points
	end)

	t.test("downed by the last hit after the intermission began: still revived", function()
		local sb, ann = inRound("Ann")
		sb:phase("Intermission")
		sb:hit(ann, 100)
		expect.equal(ann:GetAttribute("LifeState"), "Downed")
		sb:advance(1.2)
		expect.equal(ann:GetAttribute("LifeState"), "Alive")
	end)

	-- Falling and broken characters --------------------------------------------------------------

	t.test("falling out of the world counts as bled out", function()
		for _, how in { "low", "destroyed", "downed" } do
			local sb, ann = inRound("Ann", "Bob")
			sb.life:GrantPerk(ann, "JitterFizz")
			if how == "downed" then
				sb:hit(ann, 100)
			end
			if how == "destroyed" then
				ann.Character.HumanoidRootPart:Destroy()
			else
				sb:beside(ann, Vector3.new(0, -485, 0))
			end
			sb:advance(0.1)
			expect.equal(ann:GetAttribute("LifeState"), "Spectating")
			expect.equal(ann:GetAttribute("Perk_JitterFizz"), false)
			expect.equal(sb:count("PlayerBledOut"), 1)
			expectClean(sb, ann)
		end
	end)

	t.test("falling during the intermission respawns after a moment", function()
		local sb, ann = inRound("Ann")
		sb:phase("Intermission")
		sb:beside(ann, Vector3.new(0, -485, 0))
		sb:advance(0.1)
		expect.equal(ann:GetAttribute("LifeState"), "Spectating")
		sb:advance(1.2)
		expect.equal(ann:GetAttribute("LifeState"), "Alive")
	end)

	t.test("if the Humanoid dies anyway, the player is still only Downed and gets a new body", function()
		local sb, ann, bob = inRound("Ann", "Bob")
		local old = ann.Character
		sb.life:_onDied(sb:record(ann))
		expect.equal(ann:GetAttribute("LifeState"), "Downed")
		sb.life:HoldBegan(sb:record(ann), bob)
		sb:advance(3.2)
		expect.equal(ann:GetAttribute("LifeState"), "Alive")
		expect.truthy(ann.Character ~= old)
		expect.near(ann.Character.HumanoidRootPart.Position.X, 4, 1e-3) -- where they went down
		expect.equal(sb:record(ann).died, false)
		expectClean(sb, ann)
	end)

	t.test("a dead body is never brought back when its replacement fails to load", function()
		local sb, ann, bob = inRound("Ann", "Bob")
		local old = ann.Character
		sb.life:_onDied(sb:record(ann))
		sb.loadMode = "hang"
		sb.life:HoldBegan(sb:record(ann), bob)
		sb:advance(24)
		expect.equal(ann:GetAttribute("LifeState"), "Downed")
		sb.loadMode = "ok"
		sb:advance(4)
		expect.equal(ann:GetAttribute("LifeState"), "Alive")
		expect.truthy(ann.Character ~= old)
		expect.equal(sb:count("PlayerBledOut"), 0)
	end)

	t.test("failed, incomplete and hanging loads are retried until they work", function()
		for _, mode in { "error", "incomplete", "hang" } do
			local sb = Kit.sandbox()
			sb.loadMode = mode
			local ann = sb:player("Ann")
			sb:advance(1)
			expect.equal(ann:GetAttribute("LifeState"), nil)
			sb.loadMode = "ok"
			sb:advance(25)
			expect.equal(ann:GetAttribute("LifeState"), "Alive")
			expect.equal(sb.loads, 2)
		end
	end)

	t.test("a stray character load does not break Downed or Spectating", function()
		local sb, ann, bob = inRound("Ann", "Bob")
		sb:hit(ann, 100)
		sb:_load(ann)
		sb:advance(0.1)
		expect.equal(ann:GetAttribute("LifeState"), "Downed")
		expect.equal(sb:health(ann), 1)
		expect.truthy(sb:prompt(ann))
		sb:advance(31)
		expect.equal(ann:GetAttribute("LifeState"), "Spectating")
		sb:_load(ann)
		sb:advance(0.1)
		expect.equal(ann.Character, nil)
		expect.equal(bob:GetAttribute("LifeState"), "Alive")
		sb:_load(bob) -- a late load for someone already playing must not leave them immune
		sb:advance(0.1)
		sb:hit(bob, 40)
		expect.equal(sb:health(bob), 60)
	end)

	-- Regeneration -----------------------------------------------------------------------------

	t.test("regenerates 5 s after the last hit, full about 2 s later", function()
		local sb, ann = inRound("Ann", "Bob")
		sb:hit(ann, 80)
		sb:advance(4)
		sb:hit(ann, 10)
		sb:advance(4.8)
		expect.equal(sb:health(ann), 10)
		sb:advance(1.2)
		expect.truthy(sb:health(ann) > 10 and sb:health(ann) < 100)
		sb:advance(1.2)
		expect.equal(sb:health(ann), 100)
		expect.equal(ann:GetAttribute("LifeState"), "Alive")
	end)

	-- Stand-alone ------------------------------------------------------------------------------

	t.test("without MM_Core everyone spawns, and comes back after bleeding out", function()
		local sb = Kit.sandbox({ standalone = true })
		local ann = sb:player("Ann")
		expect.equal(ann:GetAttribute("LifeState"), "Alive")
		sb:hit(ann, 100)
		sb:advance(5)
		expect.equal(ann:GetAttribute("LifeState"), "Downed")
		sb:advance(27)
		expect.equal(ann:GetAttribute("LifeState"), "Alive")
	end)
end
