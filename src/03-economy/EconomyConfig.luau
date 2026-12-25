--!strict
-- MM_Economy.EconomyConfig (owner: 03). ARCHITECTURE.md section 8.4.
-- Shared by server and client: constants plus pure price rules. No side effects.

export type PerkDef = {
	Name: string,
	Cost: number,
	SoloCost: number?,
	NeedsPower: boolean,
	Color: Color3,
}

local EconomyConfig = {}

EconomyConfig.StartPoints = 500
EconomyConfig.Points = { Hit = 10, Kill = 50, HeadshotKill = 90, MeleeKill = 120, Repair = 10 }
EconomyConfig.RepairPointsCapPerRound = 50 -- per player
EconomyConfig.LuckyDip = { Cost = 950, SpinTime = 4, PickupTime = 10 }
EconomyConfig.Life = {
	MaxHealth = 100,
	RegenDelay = 5,
	BleedOut = 30,
	ReviveTime = 3,
	SelfReviveTime = 6,
	ReviveImmunity = 2,
	-- Additions (not in the contract table; effects are described in 5.3 / 8.4 text)
	TonicMaxHealth = 250,
	RegenTime = 2, -- seconds to refill a whole health bar
	FastReviveTime = 1.5, -- reviver owns Second Act
}
EconomyConfig.Perks = {
	SecondAct = { Name = "Second Act Soda", Cost = 1500, SoloCost = 500, NeedsPower = false, Color = Color3.fromRGB(40, 190, 180) },
	StrongmanTonic = { Name = "Strongman Tonic", Cost = 2500, NeedsPower = true, Color = Color3.fromRGB(200, 40, 40) },
	JitterFizz = { Name = "Jitter Fizz", Cost = 3000, NeedsPower = true, Color = Color3.fromRGB(190, 210, 40) },
	BarkersBrew = { Name = "Barker's Brew", Cost = 2000, NeedsPower = true, Color = Color3.fromRGB(230, 130, 30) },
} :: { [string]: PerkDef }

-- Additions: display order and the solo self-revive limit from section 8.4's text.
EconomyConfig.PerkOrder = { "SecondAct", "StrongmanTonic", "JitterFizz", "BarkersBrew" }
EconomyConfig.SoloSecondActLimit = 3

-- Price of a perk; Second Act is cheaper when playing alone. nil for an unknown perk.
function EconomyConfig.perkCost(perkId: string, solo: boolean): number?
	local def = EconomyConfig.Perks[perkId]
	if def == nil then
		return nil
	end
	if solo and def.SoloCost ~= nil then
		return def.SoloCost
	end
	return def.Cost
end

-- Ammo costs half the wall price, rounded up to a multiple of 50.
function EconomyConfig.ammoCost(wallCost: number): number
	return math.ceil(wallCost / 2 / 50) * 50
end

function EconomyConfig.priceText(cost: number): string
	return string.format("%d points", cost)
end

return EconomyConfig
