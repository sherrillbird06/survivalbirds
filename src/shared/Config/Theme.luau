--!strict
-- UI palette: charcoal and ash panels, thin lines, dirty off-white labels, one pale
-- restrained accent for selection and objectives. Colour is kept for what must read at a
-- glance (danger, health), and even that is muted.

return table.freeze({
	PANEL = Color3.fromRGB(26, 27, 28),
	PANEL_TRANSPARENCY = 0.35,
	LINE = Color3.fromRGB(150, 150, 146),
	TEXT = Color3.fromRGB(214, 212, 204),
	TEXT_DIM = Color3.fromRGB(136, 136, 132),
	ACCENT = Color3.fromRGB(196, 180, 150),
	DANGER = Color3.fromRGB(176, 58, 48),
	HEALTH = Color3.fromRGB(126, 156, 112),
	ARMOR = Color3.fromRGB(180, 182, 180),
	STAMINA = Color3.fromRGB(116, 134, 158),
	AMMO = Color3.fromRGB(176, 184, 178),
	HAZARD = Color3.fromRGB(176, 154, 92), -- contaminated loot (Contested Zone)
	FONT = Font.new("rbxasset://fonts/families/GothamSSm.json", Enum.FontWeight.Medium),
	FONT_BOLD = Font.new("rbxasset://fonts/families/GothamSSm.json", Enum.FontWeight.Bold),
})
