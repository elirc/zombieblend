--!nonstrict
-- MM_Economy.WallBuys (owner: 03). ARCHITECTURE.md section 7, brief item 6.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local EconomyConfig = require(ReplicatedStorage:WaitForChild("MM_Economy"):WaitForChild("EconomyConfig"))
local Interact = require(script.Parent:WaitForChild("Interact"))
local Points = require(script.Parent:WaitForChild("Points"))

local WallBuys = {}

-- Charges, runs the hand-over, and gives the points back if it fails for any reason.
-- The refund is skipped when a new game began meanwhile: that already reset the balance.
local function charge(player, cost: number, handOver: () -> (boolean, string?)): (boolean, string?)
	if not Points.TrySpend(player, cost, "Weapon") then
		return false, "NotEnoughPoints"
	end
	local gameId = Interact.gameId()
	local ran, given, why = pcall(handOver)
	if ran and given then
		return true, nil
	end
	if not ran then
		warn("[MM_Economy] WeaponService failed: " .. tostring(given))
	end
	if gameId == Interact.gameId() then
		Points.Add(player, cost, "Refund")
	end
	return false, "Refunded"
end

function WallBuys.onTriggered(entry, player)
	Interact.transact(player, entry.prompt, function()
		local service = Interact.weaponService()
		if service == nil then
			Interact.deny(player, "Busy")
			return
		end
		local id, def = entry.weaponId, entry.def
		local isAmmo = service.HasWeapon(player, id) == true
		local cost = if isAmmo then EconomyConfig.ammoCost(def.Cost) else def.Cost
		local ok, reason = charge(player, cost, function()
			if isAmmo then
				return service.RefillAmmo(player, id)
			end
			return service.GiveWeapon(player, id)
		end)
		if ok then
			Interact.purchased(player, if isAmmo then "Ammo" else "Weapon", id, cost)
		elseif reason == "NotEnoughPoints" then
			Interact.deny(player, "NotEnoughPoints", cost)
		else
			-- Ammo already full, or the weapon could not be handed over: nothing was charged.
			Interact.deny(player, if isAmmo then "AlreadyOwned" else "Busy")
		end
	end)
end

function WallBuys.bind(fixture: Instance)
	local config = Interact.weaponConfig()
	local weaponId = fixture:GetAttribute("WeaponId")
	local def = config and config.Weapons[weaponId]
	assert(def and def.Cost, "no wall price for weapon " .. tostring(weaponId))
	local entry = { fixture = fixture, weaponId = weaponId, def = def }
	entry.prompt = Interact.makePrompt(Interact.promptPart(fixture), {
		Name = "BuyPrompt",
		ActionText = "Buy " .. def.Name,
		ObjectText = EconomyConfig.priceText(def.Cost),
	})
	entry.prompt.Triggered:Connect(function(player)
		WallBuys.onTriggered(entry, player)
	end)
	return entry
end

function WallBuys.Start()
	if Interact.weaponConfig() == nil then
		return -- warned already; the signs stay as decoration
	end
	Interact.weaponService()
	Interact.bindTagged("MM_WallBuy", WallBuys.bind)
end

return WallBuys
