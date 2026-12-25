--!nonstrict
-- Pure rules: config values (ARCHITECTURE.md 8.4), prices, awards, caps, decisions.
return function(t)
	local expect = t.expect
	local Config = require(game:GetService("ReplicatedStorage").MM_Economy.EconomyConfig)
	local sandbox = require(script.Parent.FixtureKit)("kit").sandbox()

	t.test("config matches the contract table", function()
		expect.equal(Config.StartPoints, 500)
		expect.deepEqual(Config.Points, { Hit = 10, Kill = 50, HeadshotKill = 90, MeleeKill = 120, Repair = 10 })
		expect.equal(Config.RepairPointsCapPerRound, 50)
		expect.deepEqual(Config.LuckyDip, { Cost = 950, SpinTime = 4, PickupTime = 10 })
		local life = { MaxHealth = 100, RegenDelay = 5, BleedOut = 30, ReviveTime = 3, SelfReviveTime = 6, ReviveImmunity = 2 }
		for key, value in life do
			expect.equal(Config.Life[key], value)
		end
		local perks = {
			SecondAct = { "Second Act Soda", 1500, 500, false, Color3.fromRGB(40, 190, 180) },
			StrongmanTonic = { "Strongman Tonic", 2500, nil, true, Color3.fromRGB(200, 40, 40) },
			JitterFizz = { "Jitter Fizz", 3000, nil, true, Color3.fromRGB(190, 210, 40) },
			BarkersBrew = { "Barker's Brew", 2000, nil, true, Color3.fromRGB(230, 130, 30) },
		}
		for id, want in perks do
			local perk = Config.Perks[id]
			expect.equal(perk.Name, want[1])
			expect.equal(perk.Cost, want[2])
			expect.equal(perk.SoloCost, want[3])
			expect.equal(perk.NeedsPower, want[4])
			expect.equal(perk.Color, want[5])
		end
	end)

	t.test("ammo costs half the wall price rounded up to 50", function()
		expect.equal(Config.ammoCost(600), 300)
		expect.equal(Config.ammoCost(1000), 500)
		expect.equal(Config.ammoCost(1200), 600)
		expect.equal(Config.ammoCost(1500), 750)
		expect.equal(Config.ammoCost(1550), 800)
	end)

	t.test("only Second Act is cheaper solo", function()
		expect.equal(Config.perkCost("SecondAct", true), 500)
		expect.equal(Config.perkCost("SecondAct", false), 1500)
		expect.equal(Config.perkCost("StrongmanTonic", true), 2500)
		expect.equal(Config.perkCost("nope", true), nil)
	end)

	t.test("awards per hit", function()
		local award = sandbox.Points.awardFor
		local hit, kill = { applied = true, killed = false }, { applied = true, killed = true }
		expect.equal(award({ headshot = false, melee = false }, hit), 10)
		expect.equal(award({ headshot = true, melee = false }, hit), 10)
		expect.equal(award({ headshot = false, melee = false }, kill), 50)
		expect.equal(award({ headshot = true, melee = false }, kill), 90)
		expect.equal(award({ headshot = false, melee = true }, kill), 120)
		expect.equal(award({ headshot = true, melee = true }, { applied = false, killed = false }), 0)
		expect.equal(award({}, nil), 0)
	end)

	t.test("repair pay stops at the cap", function()
		local payout = sandbox.Barricades.repairPayout
		expect.equal(payout(0), 10)
		expect.equal(payout(40), 10)
		expect.equal(payout(45), 5)
		expect.equal(payout(50), 0)
		expect.equal(payout(500), 0)
	end)

	t.test("lucky dip pool leaves out held and excluded weapons", function()
		local weapons = require(script.Parent.FixtureKit)("kit").Weapons
		local pool = sandbox.LuckyDip.eligible(weapons, { "coaster_ar", "" })
		expect.deepEqual(pool, { "high_striker", "midway_carbine", "rattler_smg" })
	end)

	t.test("preview cycle adds up to the spin time and slows down", function()
		local delays, sum = sandbox.LuckyDip.cycleDelays(4), 0
		for _, delay in delays do
			sum += delay
		end
		expect.near(sum, 4, 1e-6)
		expect.truthy(delays[#delays] > delays[1])
	end)

	t.test("perk denial reasons, in order", function()
		local denial = sandbox.Perks.denial
		local function offer(change)
			local base = { needsPower = true, powerOn = true, owned = false, soldOut = false, points = 5000, cost = 2500 }
			for key, value in change do
				base[key] = value
			end
			return base
		end
		expect.equal(denial(offer({})), nil)
		expect.equal(denial(offer({ points = 2500 })), nil)
		expect.equal(denial(offer({ points = 2499 })), "NotEnoughPoints")
		expect.equal(denial(offer({ powerOn = false, points = 0 })), "NoPower")
		expect.equal(denial(offer({ powerOn = false, needsPower = false })), nil)
		expect.equal(denial(offer({ owned = true })), "AlreadyOwned")
		expect.equal(denial(offer({ soldOut = true })), "Busy")
	end)

	t.test("life rules", function()
		local life = sandbox.PlayerLife
		expect.equal(life.joinState(nil), "Alive")
		expect.equal(life.joinState("Waiting"), "Alive")
		expect.equal(life.joinState("Intermission"), "Alive")
		expect.equal(life.joinState("InRound"), "Spectating")
		expect.equal(life.joinState("GameOver"), "Spectating")
		expect.equal(life.downState(true, true), "SelfReviving")
		expect.equal(life.downState(true, false), "Downed")
		expect.equal(life.downState(false, true), "Downed")
		expect.equal(life.reviveTime(false), 3)
		expect.equal(life.reviveTime(true), 1.5)
		expect.equal(life.maxHealth(false), 100)
		expect.equal(life.maxHealth(true), 250)
	end)

	t.test("regeneration waits, then never overshoots", function()
		local regen = sandbox.PlayerLife.regenerate
		expect.equal(regen(40, 100, 4.9, 0.1), 40)
		expect.near(regen(40, 100, 5, 0.1), 45, 1e-6)
		expect.equal(regen(99, 100, 60, 1), 100)
		expect.equal(regen(100, 100, 60, 1), 100)
	end)
end
