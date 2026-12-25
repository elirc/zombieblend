--!strict
-- ZombieConfig: zombie tuning constants (ARCHITECTURE.md section 8.2).

local ZombieConfig = {}

ZombieConfig.Speeds = { Walk = 7, Run = 13, Sprint = 17 } -- player walk 14, sprint 20
ZombieConfig.AttackRange = 4.5
ZombieConfig.AttackDamage = 34 -- three hits from 100 health; two would make one zombie as deadly as a pack
ZombieConfig.AttackWindup = 0.35
ZombieConfig.AttackCooldown = 1.2
ZombieConfig.MinDownSeconds = 1.5 -- no pack takes a player from 100 health to 0 faster than this
-- Least time between two hits on the same player. Follows from the two values above, so tuning keeps the promise.
ZombieConfig.HitGrace = ZombieConfig.MinDownSeconds / math.max(1, math.ceil(100 / ZombieConfig.AttackDamage) - 1)
ZombieConfig.BoardTearTime = 1.6
ZombieConfig.MaxTearersPerBarricade = 2
ZombieConfig.RepathInterval = 0.6 -- per zombie, staggered
ZombieConfig.StuckSeconds = 8 -- no progress -> remove and re-queue
ZombieConfig.CorpseSeconds = 1.5
ZombieConfig.Variants = 3

-- All seven ids checked in Edit mode: asset type Animation, creator Roblox (user id 1), clip loads.
ZombieConfig.Animations = {
	Walk = "rbxassetid://616168032", -- Zombie_Walk
	Run = "rbxassetid://616168032", -- Zombie_Walk again, played faster: Zombie_Run (616163682) fails to load on clients (HTTP 403)
	Idle = "rbxassetid://616158929", -- Zombie_Idle
	Attack = "rbxassetid://522635514", -- R15 Sword Slash (0.5 s, right arm)
	FallbackWalk = "rbxassetid://507777826", -- R15Walk
	FallbackRun = "rbxassetid://507767714", -- R15Run
	FallbackIdle = "rbxassetid://507766388", -- R15Idle
}

return ZombieConfig
