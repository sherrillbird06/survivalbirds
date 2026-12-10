--!strict
-- The combat HUD's look as one StyleSheet (Roblox UI styling), linked to AG_Hud: condensed white
-- type, thin white rules and a dark see-through backing. Widgets tag what they build (.Hud,
-- .HudBig, .HudSmall, .HudRule, .HudBacking) and leave those properties unset, so the sheet
-- decides them.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local CONDENSED = Font.fromEnum(Enum.Font.RobotoCondensed).Family
local WHITE = Color3.fromRGB(236, 236, 230)
local BLACK = Color3.fromRGB(8, 9, 10)

local HudStyle = {}

HudStyle.FONT = Font.new(CONDENSED, Enum.FontWeight.Medium)
HudStyle.FONT_BOLD = Font.new(CONDENSED, Enum.FontWeight.Bold)
HudStyle.WHITE = WHITE
HudStyle.BLACK = BLACK
-- The backing's see-through strength at full alpha.
HudStyle.BACKING = 0.55

local function rule(sheet: StyleSheet, selector: string, priority: number, properties: { [string]: any })
	local made = Instance.new("StyleRule")
	made.Selector = selector
	made.Priority = priority
	made:SetProperties(properties)
	made.Parent = sheet
end

local function build(): StyleSheet
	local sheet = Instance.new("StyleSheet")
	sheet.Name = "HudStyle"
	rule(sheet, ".Hud", 1, {
		BackgroundTransparency = 1,
		FontFace = HudStyle.FONT,
		TextColor3 = WHITE,
		TextStrokeColor3 = BLACK,
		TextStrokeTransparency = 0.8,
		TextSize = 18,
	})
	rule(sheet, ".HudBig", 2, { FontFace = HudStyle.FONT_BOLD, TextSize = 30 })
	rule(sheet, ".HudSmall", 2, { TextSize = 14 })
	rule(
		sheet,
		".HudRule",
		1,
		{ BackgroundColor3 = WHITE, BackgroundTransparency = 0.3, BorderSizePixel = 0 }
	)
	rule(
		sheet,
		".HudBacking",
		1,
		{ BackgroundColor3 = BLACK, BackgroundTransparency = HudStyle.BACKING, BorderSizePixel = 0 }
	)
	sheet.Parent = ReplicatedStorage
	return sheet
end

-- Links the HUD's StyleSheet to `gui`, building it the first time.
function HudStyle.link(gui: LayerCollector)
	local found = ReplicatedStorage:FindFirstChild("HudStyle")
	local sheet = if found and found:IsA("StyleSheet") then found else build()
	local link = Instance.new("StyleLink")
	link.StyleSheet = sheet
	link.Parent = gui
end

-- Tags `object` with the given HUD styles and returns it.
function HudStyle.tag<T>(object: T & Instance, ...: string): T
	for _, name in { ... } do
		object:AddTag(name)
	end
	return object
end

return HudStyle
