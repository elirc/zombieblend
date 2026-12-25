-- Tests that the public API of ARCHITECTURE.md 5.2 exists.
return function(t)
	local WeaponService = require(game:GetService("ServerScriptService").MM_Weapons.WeaponService)
	local expect = t.expect

	-- Builder 03 calls these by name.
	for _, name in { "Start", "GiveWeapon", "HasWeapon", "RefillAmmo", "GetLoadout", "ResetLoadout" } do
		t.test("exposes " .. name, function()
			expect.equal(type(WeaponService[name]), "function")
		end)
	end
end
