--!nonstrict
-- MM_Economy.Perks (owner: 03). ARCHITECTURE.md section 8.4, brief item 8.
-- Selling perks. PlayerLife owns the Perk_* attributes and takes them away.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local EconomyConfig = require(ReplicatedStorage:WaitForChild("MM_Economy"):WaitForChild("EconomyConfig"))
local Interact = require(script.Parent:WaitForChild("Interact"))
local PlayerLife = require(script.Parent:WaitForChild("PlayerLife"))
local Points = require(script.Parent:WaitForChild("Points"))

local Perks = {}

local fixtures = {}

export type Offer = { needsPower: boolean, powerOn: boolean, owned: boolean, soldOut: boolean, points: number, cost: number }

-- nil when the perk may be bought, else the Denied reason.
function Perks.denial(offer: Offer): string?
	if offer.needsPower and not offer.powerOn then
		return "NoPower"
	elseif offer.owned then
		return "AlreadyOwned"
	elseif offer.soldOut then
		return "Busy"
	elseif offer.points < offer.cost then
		return "NotEnoughPoints"
	end
	return nil
end

function Perks.onTriggered(entry, player)
	Interact.transact(player, entry.prompt, function()
		local id, def = entry.perkId, entry.def
		local solo = PlayerLife.IsSolo()
		local state = Interact.state()
		local cost = EconomyConfig.perkCost(id, solo) :: number
		local reason = Perks.denial({
			needsPower = def.NeedsPower,
			powerOn = state ~= nil and state:GetAttribute("PowerOn") == true,
			owned = player:GetAttribute("Perk_" .. id) == true,
			soldOut = id == "SecondAct" and solo and PlayerLife.SoloSecondActBuys(player) >= EconomyConfig.SoloSecondActLimit,
			points = Points.Get(player),
			cost = cost,
		})
		if reason then
			Interact.deny(player, reason, if reason == "NotEnoughPoints" then cost else nil)
			return
		end
		if not Points.TrySpend(player, cost, "Perk") then
			Interact.deny(player, "NotEnoughPoints", cost)
			return
		end
		if not PlayerLife.GrantPerk(player, id) then
			Points.Add(player, cost, "Refund")
			Interact.deny(player, "Busy")
			return
		end
		Interact.purchased(player, "Perk", id, cost)
		Interact.notify(player, "PerkGained", { perkId = id })
	end)
end

-- Second Act costs less when playing alone, so its price tag follows the player count.
function Perks.refreshPrices()
	local solo = PlayerLife.IsSolo()
	for _, entry in fixtures do
		local text = EconomyConfig.priceText(EconomyConfig.perkCost(entry.perkId, solo) :: number)
		if entry.prompt.ObjectText ~= text then
			entry.prompt.ObjectText = text
		end
	end
end

function Perks.bind(fixture: Instance)
	local perkId = fixture:GetAttribute("PerkId")
	local def = EconomyConfig.Perks[perkId]
	assert(def, "unknown PerkId " .. tostring(perkId))
	local entry = { fixture = fixture, perkId = perkId, def = def }
	entry.prompt = Interact.makePrompt(Interact.promptPart(fixture), {
		Name = "PerkPrompt",
		ActionText = "Buy " .. def.Name,
		ObjectText = EconomyConfig.priceText(EconomyConfig.perkCost(perkId, PlayerLife.IsSolo()) :: number),
	})
	entry.prompt.Triggered:Connect(function(player)
		Perks.onTriggered(entry, player)
	end)
	fixtures[fixture] = entry
	return entry
end

function Perks.Start()
	Interact.bindTagged("MM_PerkMachine", Perks.bind)
	task.spawn(function()
		while true do
			task.wait(1)
			Perks.refreshPrices()
		end
	end)
end

return Perks
