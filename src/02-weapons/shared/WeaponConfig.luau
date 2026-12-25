--!strict
-- ReplicatedStorage.MM_Weapons.WeaponConfig
-- Weapon data shared by server, client, economy and HUD. The table is ARCHITECTURE.md section 8.3.

export type WeaponDef = {
	Id: string,
	Name: string,
	Class: "Pistol" | "Rifle" | "SMG" | "Shotgun" | "LMG",
	Damage: number,
	HeadMultiplier: number,
	Pellets: number,
	RPM: number,
	Auto: boolean,
	MagSize: number,
	ReserveMax: number,
	ReloadTime: number,
	HipSpread: number, -- degrees, half-angle of the cone
	AimSpread: number, -- degrees, half-angle of the cone
	Range: number, -- studs
	Cost: number?, -- wall price; ammo costs half, rounded up to 50
	InLuckyDip: boolean,
	Length: number, -- model length in studs
}

local WeaponConfig = {}

WeaponConfig.Starter = "ticket_puncher"
WeaponConfig.Melee = { Damage = 120, Cooldown = 0.7, Range = 6.5 }

local weapons: { [string]: WeaponDef } = {
	ticket_puncher = {
		Id = "ticket_puncher", Name = "Ticket Puncher", Class = "Pistol",
		Damage = 25, HeadMultiplier = 2.0, Pellets = 1,
		RPM = 300, Auto = false, MagSize = 8, ReserveMax = 80, ReloadTime = 1.5,
		HipSpread = 1.2, AimSpread = 0.3, Range = 300,
		Cost = nil, InLuckyDip = false, Length = 1.4,
	},
	midway_carbine = {
		Id = "midway_carbine", Name = "Midway Carbine", Class = "Rifle",
		Damage = 60, HeadMultiplier = 2.5, Pellets = 1,
		RPM = 240, Auto = false, MagSize = 10, ReserveMax = 100, ReloadTime = 2.2,
		HipSpread = 1.5, AimSpread = 0.15, Range = 400,
		Cost = 600, InLuckyDip = true, Length = 4.0,
	},
	rattler_smg = {
		Id = "rattler_smg", Name = "Rattler", Class = "SMG",
		Damage = 28, HeadMultiplier = 1.8, Pellets = 1,
		RPM = 720, Auto = true, MagSize = 32, ReserveMax = 192, ReloadTime = 2.0,
		HipSpread = 2.5, AimSpread = 0.8, Range = 220,
		Cost = 1000, InLuckyDip = true, Length = 2.6,
	},
	ringmaster_12 = {
		Id = "ringmaster_12", Name = "Ringmaster 12", Class = "Shotgun",
		Damage = 30, HeadMultiplier = 1.2, Pellets = 8,
		RPM = 70, Auto = false, MagSize = 6, ReserveMax = 48, ReloadTime = 3.0,
		HipSpread = 5.0, AimSpread = 3.5, Range = 70,
		Cost = 1200, InLuckyDip = true, Length = 3.8,
	},
	coaster_ar = {
		Id = "coaster_ar", Name = "Coaster AR", Class = "Rifle",
		Damage = 40, HeadMultiplier = 2.0, Pellets = 1,
		RPM = 600, Auto = true, MagSize = 30, ReserveMax = 210, ReloadTime = 2.4,
		HipSpread = 2.0, AimSpread = 0.4, Range = 350,
		Cost = 1500, InLuckyDip = true, Length = 3.6,
	},
	high_striker = {
		Id = "high_striker", Name = "High Striker", Class = "Pistol",
		Damage = 200, HeadMultiplier = 2.0, Pellets = 1,
		RPM = 110, Auto = false, MagSize = 6, ReserveMax = 60, ReloadTime = 2.8,
		HipSpread = 1.5, AimSpread = 0.2, Range = 300,
		Cost = nil, InLuckyDip = true, Length = 1.8,
	},
	calliope_lmg = {
		Id = "calliope_lmg", Name = "Calliope", Class = "LMG",
		Damage = 45, HeadMultiplier = 2.0, Pellets = 1,
		RPM = 520, Auto = true, MagSize = 80, ReserveMax = 320, ReloadTime = 5.0,
		HipSpread = 3.0, AimSpread = 1.2, Range = 350,
		Cost = nil, InLuckyDip = true, Length = 4.4,
	},
}
WeaponConfig.Weapons = weapons

return WeaponConfig
