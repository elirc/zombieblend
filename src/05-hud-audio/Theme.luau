--!strict
-- MM_UI.Theme: colours, fonts and perk fallbacks shared by the HUD. Data only.
local Theme = {}

Theme.Night = Color3.fromRGB(14, 13, 20)
Theme.Paper = Color3.fromRGB(226, 209, 172)
Theme.PaperShade = Color3.fromRGB(196, 174, 132)
Theme.Ink = Color3.fromRGB(46, 30, 24)
Theme.Bulb = Color3.fromRGB(255, 196, 96)
Theme.BulbOff = Color3.fromRGB(96, 74, 52)
Theme.Blood = Color3.fromRGB(206, 40, 36)
Theme.BloodDeep = Color3.fromRGB(120, 10, 12)
Theme.Good = Color3.fromRGB(120, 214, 170)
Theme.White = Color3.fromRGB(242, 236, 224)
Theme.Dim = Color3.fromRGB(176, 168, 156)

Theme.TicketFont = Enum.Font.SpecialElite
Theme.NumberFont = Enum.Font.Oswald
Theme.TitleFont = Enum.Font.Creepster

-- One stripe colour per player slot (slot 1 = the local player).
Theme.PlayerColors = {
	Color3.fromRGB(206, 40, 36),
	Color3.fromRGB(70, 160, 220),
	Color3.fromRGB(110, 190, 90),
	Color3.fromRGB(190, 120, 220),
}

Theme.PerkOrder = { "SecondAct", "StrongmanTonic", "JitterFizz", "BarkersBrew" }
-- Copied from ARCHITECTURE.md 8.4; EconomyConfig overrides Name/Color at runtime when it exists.
Theme.Perks = {
	SecondAct = { Name = "Second Act Soda", Initials = "SA", Color = Color3.fromRGB(40, 190, 180) },
	StrongmanTonic = { Name = "Strongman Tonic", Initials = "ST", Color = Color3.fromRGB(200, 40, 40) },
	JitterFizz = { Name = "Jitter Fizz", Initials = "JF", Color = Color3.fromRGB(190, 210, 40) },
	BarkersBrew = { Name = "Barker's Brew", Initials = "BB", Color = Color3.fromRGB(230, 130, 30) },
}

return Theme
