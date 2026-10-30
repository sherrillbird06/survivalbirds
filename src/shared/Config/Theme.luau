--!strict
-- UI palette (brief §7): dark translucent slate panels, thin 1px lines, white
-- all-caps labels, one orange accent for selection/objectives, red for danger.

return table.freeze({
	PANEL = Color3.fromRGB(18, 22, 26),
	PANEL_TRANSPARENCY = 0.35,
	LINE = Color3.fromRGB(200, 205, 210),
	TEXT = Color3.fromRGB(235, 236, 238),
	TEXT_DIM = Color3.fromRGB(150, 155, 160),
	ACCENT = Color3.fromRGB(255, 120, 30),
	DANGER = Color3.fromRGB(215, 45, 40),
	HEALTH = Color3.fromRGB(110, 196, 112),
	ARMOR = Color3.fromRGB(214, 222, 230),
	STAMINA = Color3.fromRGB(104, 150, 230),
	AMMO = Color3.fromRGB(90, 230, 220),
	HAZARD = Color3.fromRGB(230, 196, 60), -- contaminated loot (Contested Zone)
	FONT = Font.new("rbxasset://fonts/families/GothamSSm.json", Enum.FontWeight.Medium),
	FONT_BOLD = Font.new("rbxasset://fonts/families/GothamSSm.json", Enum.FontWeight.Bold),
})
