--!strict
-- Inventory menu view, after TLOU2's backpack screen: the world stays visible
-- (blurred) behind a dark gradient, the loadout and gear totals sit on the
-- left, and a slate panel on the right holds tabs, an item grid with rarity
-- colors, the selected item's details and the key hints. Stateless: the
-- controller passes a view model to render() after every change.

local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local SafeTop = require(Shared.Util.SafeTop)
local Types = require(Shared.Types)
local Motion = require(Shared.Util.Motion)
local Theme = require(Shared.Config.Theme)
local Items = require(Shared.Config.Items)
local Pickups = require(Shared.Config.Pickups)
local Rarities = require(Shared.Config.Rarities)
local Weapons = require(Shared.Config.Weapons)
local GearStats = require(Shared.Util.GearStats)

type Item = Types.ItemInstance

export type ViewModel = {
	snapshot: Types.InventorySnapshot?,
	tabs: { string },
	tabIndex: number,
	items: { Item },
	selected: Item?,
	primary: Types.InventoryActionKind?,
	canStore: boolean,
	canDiscard: boolean,
	canDrop: boolean, -- X drops it for others instead of discarding it
	discardArmed: boolean,
	isEquipped: (itemId: string) -> boolean,
	isNew: (itemId: string) -> boolean, -- never owned before this look in the pack
}

export type Callbacks = {
	onSelect: (item: Item) -> (),
	onTab: (index: number) -> (),
	onClose: () -> (),
	-- a tapped or clicked key hint: the same as its key (touch has no keys)
	onAction: (kind: "Primary" | "Store" | "Discard") -> (),
}

export type Panel = {
	render: (model: ViewModel) -> (),
	setVisible: (visible: boolean) -> (),
}

local PANEL_WIDTH = 600
local LOADOUT_WIDTH = 330
local MARGIN = 40
local TILE = 70
local TILE_GAP = 6
local GRID_ROWS = 4
local PADDING = 20
local TOUCH_BAR = 48 -- the touch layout's bottom button row, in pixels from the bottom edge (a phone)
local TOUCH_REFERENCE = 414 -- the height the touch layout is drawn for (Config/Touch REFERENCE_HEIGHT)
local REFERENCE_HEIGHT = 780 -- viewport height the layout is drawn for; UIScale fits others

-- the three weapons, then everything worn, in the pack's order (Config/Items WEAR_SLOTS)
local LOADOUT_SLOTS = { "Primary", "Sidearm", "Melee" }
for _, slot in Items.WEAR_SLOTS do
	table.insert(LOADOUT_SLOTS, slot)
end
local LOADOUT_ROW = 30
local STAT_ORDER = {
	"armor",
	"health",
	"weaponDamage",
	"headshotDamage",
	"creatureDamage",
	"reloadSpeed",
	"radResist",
	"concealment",
	"carry",
}
-- the loadout's totals: clothing's stats read as what they are
local TOTAL_NAMES: { [string]: string } = {
	radResist = "RADIATION RESISTANCE",
	concealment = "CONCEALMENT",
	carry = "CARRY",
}
local PERCENT_TOTALS: { [string]: boolean } = { radResist = true, concealment = true }
local RARE_RANK = 4 -- Superior and up (Config/Rarities)
-- What the loadout calls each slot: weapons ride on your back, in your holster and in your sheath,
-- and the number is the key that draws them (there's no hotbar on screen).
local SLOT_LABELS: { [string]: string } = {
	Primary = "1 · BACK",
	Sidearm = "2 · HOLSTER",
	Melee = "3 · SHEATH",
	Holster = "BELT",
}
-- What putting a weapon in its slot is called.
local EQUIP_VERBS: { [string]: string } = {
	Primary = "SLING ON BACK",
	Sidearm = "HOLSTER",
	Melee = "SHEATHE",
}
local ACTION_LABELS: { [string]: string } = {
	Equip = "EQUIP",
	Unequip = "UNEQUIP",
	Use = "USE",
	Take = "TAKE",
}

local Panel = {}

-- Equipped first, then rarer, then higher gear score, then by name.
function Panel.sorted(list: { Item }, isEquipped: (string) -> boolean): { Item }
	local copy = table.clone(list)
	table.sort(copy, function(a: Item, b: Item): boolean
		local ea, eb = isEquipped(a.id), isEquipped(b.id)
		if ea ~= eb then
			return ea
		end
		local ra, rb = Rarities.rank(a.rarity), Rarities.rank(b.rarity)
		if ra ~= rb then
			return ra > rb
		end
		if a.level ~= b.level then
			return a.level > b.level
		end
		local ta, tb = Items.get(a.itemId), Items.get(b.itemId)
		local na, nb = if ta then ta.displayName else a.itemId, if tb then tb.displayName else b.itemId
		if na ~= nb then
			return na < nb
		end
		return a.id < b.id
	end)
	return copy
end

local function label(parent: Instance, text: string, size: number, bold: boolean?, color: Color3?): TextLabel
	local textLabel = Instance.new("TextLabel")
	textLabel.BackgroundTransparency = 1
	textLabel.FontFace = if bold then Theme.FONT_BOLD else Theme.FONT
	textLabel.Text = text
	textLabel.TextSize = size
	textLabel.TextColor3 = color or Theme.TEXT
	textLabel.TextXAlignment = Enum.TextXAlignment.Left
	textLabel.AutomaticSize = Enum.AutomaticSize.XY
	textLabel.Size = UDim2.fromOffset(0, 0)
	textLabel.Parent = parent
	return textLabel
end

-- Full-width wrapped text line for list layouts.
local function line(parent: Instance, text: string, size: number, color: Color3?, bold: boolean?): TextLabel
	local textLabel = label(parent, text, size, bold, color)
	textLabel.AutomaticSize = Enum.AutomaticSize.Y
	textLabel.Size = UDim2.fromScale(1, 0)
	textLabel.TextWrapped = true
	return textLabel
end

local function stroke(parent: Instance, color: Color3, transparency: number, thickness: number): UIStroke
	local outline = Instance.new("UIStroke")
	outline.Color = color
	outline.Transparency = transparency
	outline.Thickness = thickness
	outline.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	outline.Parent = parent
	return outline
end

local function divider(parent: Instance)
	local rule = Instance.new("Frame")
	rule.Size = UDim2.new(1, 0, 0, 1)
	rule.BackgroundColor3 = Theme.LINE
	rule.BackgroundTransparency = 0.8
	rule.BorderSizePixel = 0
	rule.Parent = parent
end

local function list(parent: Instance, gap: number)
	local layout = Instance.new("UIListLayout")
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.Padding = UDim.new(0, gap)
	layout.Parent = parent
end

-- Key cap like "[F]" drawn as an outlined box.
local function keycap(parent: Instance, key: string): Frame
	local cap = Instance.new("Frame")
	cap.BackgroundTransparency = 1
	cap.AutomaticSize = Enum.AutomaticSize.X
	cap.Size = UDim2.fromOffset(20, 20)
	stroke(cap, Theme.LINE, 0.3, 1)
	local padding = Instance.new("UIPadding")
	padding.PaddingLeft = UDim.new(0, 5)
	padding.PaddingRight = UDim.new(0, 5)
	padding.Parent = cap
	local text = label(cap, key, 12, true)
	text.AutomaticSize = Enum.AutomaticSize.X
	text.Size = UDim2.fromScale(0, 1)
	text.TextXAlignment = Enum.TextXAlignment.Center
	cap.Parent = parent
	return cap
end

local function hint(parent: Instance, key: string, text: string, order: number, color: Color3?): TextButton
	local row = Instance.new("TextButton")
	row.Text = ""
	row.AutoButtonColor = false
	row.BackgroundTransparency = 1
	row.AutomaticSize = Enum.AutomaticSize.X
	row.Size = UDim2.fromOffset(0, 20)
	row.LayoutOrder = order
	local layout = Instance.new("UIListLayout")
	layout.FillDirection = Enum.FillDirection.Horizontal
	layout.VerticalAlignment = Enum.VerticalAlignment.Center
	layout.Padding = UDim.new(0, 6)
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.Parent = row
	keycap(row, key).LayoutOrder = 1
	local caption = label(row, text, 12, true, color)
	caption.LayoutOrder = 2
	row.Parent = parent
	return row
end

local function clear(container: Instance)
	for _, child in container:GetChildren() do
		if not child:IsA("UIListLayout") and not child:IsA("UIGridLayout") and not child:IsA("UIPadding") then
			child:Destroy()
		end
	end
end

local function rarityColor(item: Item): Color3
	return Rarities.get(item.rarity).color
end

local function itemName(item: Item): string
	local template = Items.get(item.itemId)
	return if template then template.displayName else item.itemId
end

-- An item's tags, most telling first: NEW (never owned before), EVENT (an event reward), RARE
-- (Superior and up), ISSUED (the respawn kit).
local function tags(item: Item, isNew: boolean): { { text: string, color: Color3 } }
	local template = Items.get(item.itemId)
	local found = {}
	if isNew then
		table.insert(found, { text = "NEW", color = Theme.ACCENT })
	end
	if template and template.event then
		table.insert(found, { text = "EVENT", color = Theme.TEXT })
	end
	if Rarities.rank(item.rarity) >= RARE_RANK then
		table.insert(found, { text = "RARE", color = rarityColor(item) })
	end
	if item.issued then
		table.insert(found, { text = "ISSUED", color = Theme.TEXT_DIM })
	end
	return found
end

local function tile(
	parent: Instance,
	item: Item,
	selected: boolean,
	equipped: boolean,
	isNew: boolean,
	onClick: () -> ()
)
	local template = Items.get(item.itemId)
	local color = rarityColor(item)
	local button = Instance.new("TextButton")
	button.Name = item.id
	button.Text = ""
	button.AutoButtonColor = false
	button.BackgroundColor3 = if selected then Color3.fromRGB(40, 46, 52) else Color3.fromRGB(24, 28, 32)
	button.BackgroundTransparency = 0.1
	button.BorderSizePixel = 0
	stroke(
		button,
		if selected then Theme.ACCENT else Theme.LINE,
		if selected then 0 else 0.85,
		if selected then 2 else 1
	)

	local icon = Pickups.icon(item.itemId)
	if icon then
		local image = Instance.new("ImageLabel")
		image.Name = "Icon"
		image.BackgroundTransparency = 1
		image.Image = icon
		image.ScaleType = Enum.ScaleType.Fit
		image.Position = UDim2.fromOffset(3, 2)
		image.Size = UDim2.new(1, -6, 1, -8)
		image.Parent = button
	else
		local glyph = label(button, if template then template.icon else "?", 16, true, color)
		glyph.AutomaticSize = Enum.AutomaticSize.None
		glyph.Size = UDim2.fromScale(1, 1)
		glyph.TextXAlignment = Enum.TextXAlignment.Center
	end

	local bar = Instance.new("Frame")
	bar.AnchorPoint = Vector2.new(0, 1)
	bar.Position = UDim2.fromScale(0, 1)
	bar.Size = UDim2.new(1, 0, 0, 3)
	bar.BackgroundColor3 = color
	bar.BorderSizePixel = 0
	bar.Parent = button

	if template and template.maxStack then
		local count = label(button, `x{item.count or 1}`, 12, true)
		count.AnchorPoint = Vector2.new(1, 1)
		count.Position = UDim2.new(1, -4, 1, -5)
	elseif item.level > 0 then
		local level = label(button, tostring(item.level), 12, false, Theme.TEXT_DIM)
		level.AnchorPoint = Vector2.new(1, 1)
		level.Position = UDim2.new(1, -4, 1, -5)
	end
	if equipped then
		local badge = label(button, "E", 12, true, Theme.ACCENT)
		badge.Position = UDim2.fromOffset(5, 3)
	end
	local first = tags(item, isNew)[1]
	if first then
		local tag = label(button, first.text, 12, true, first.color)
		tag.Name = "Tag"
		tag.AnchorPoint = Vector2.new(0.5, 0)
		tag.Position = UDim2.new(0.5, 0, 0, 4)
	end
	if item.contaminated then
		local hazard = Instance.new("Frame")
		hazard.AnchorPoint = Vector2.new(1, 0)
		hazard.Position = UDim2.new(1, -4, 0, 4)
		hazard.Size = UDim2.fromOffset(7, 7)
		hazard.BackgroundColor3 = Theme.HAZARD
		hazard.BorderSizePixel = 0
		hazard.Rotation = 45
		hazard.Parent = button
		local outline = button:FindFirstChildOfClass("UIStroke")
		if outline and not selected then
			outline.Color = Theme.HAZARD
			outline.Transparency = 0.3
		end
	end
	if item.talent and Rarities.rank(item.rarity) >= 3 then
		local dot = Instance.new("Frame")
		dot.AnchorPoint = Vector2.new(0, 1)
		dot.Position = UDim2.new(0, 5, 1, -8)
		dot.Size = UDim2.fromOffset(5, 5)
		dot.BackgroundColor3 = Theme.ACCENT
		dot.BorderSizePixel = 0
		dot.Rotation = 45
		dot.Parent = button
	end
	button.Activated:Connect(onClick)
	button.Parent = parent
end

local function statLines(parent: Instance, item: Item, template: Items.ItemTemplate)
	local coreId: string? = nil
	if template.kind == "Weapon" then
		coreId = "weaponDamage"
	elseif template.brand then
		local brand = Items.BRANDS[template.brand]
		coreId = if brand then brand.core else nil
	end
	local order = 0
	for _, statId in STAT_ORDER do
		local value = item.rolls[statId]
		if value then
			order += 1
			local isCore = statId == coreId
			local text = GearStats.formatStat(statId, value)
			local row = line(parent, if isCore then `{text}   CORE` else text, 15, Theme.TEXT, isCore)
			row.LayoutOrder = 10 + order
		end
	end
end

local function weaponLine(parent: Instance, template: Items.ItemTemplate, item: Item)
	local def = if template.weaponId then Weapons.get(template.weaponId) else nil
	if def == nil then
		return
	end
	local damage = def.damage * (1 + (item.rolls.weaponDamage or 0))
	local text = string.format(
		"DAMAGE %d   ·   %d RPM   ·   MAG %d   ·   %s",
		math.floor(damage + 0.5),
		def.rpm,
		def.magSize,
		string.upper(def.caliber)
	)
	line(parent, text, 12, Theme.TEXT_DIM, true).LayoutOrder = 5
end

local function details(container: GuiObject, model: ViewModel)
	clear(container)
	local item = model.selected
	local template = if item then Items.get(item.itemId) else nil
	if item == nil or template == nil then
		line(container, "NOTHING HERE", 14, Theme.TEXT_DIM, true)
		return
	end
	local rarity = Rarities.get(item.rarity)
	local equipped = model.isEquipped(item.id)

	line(container, string.upper(template.displayName), 22, rarity.color, true).LayoutOrder = 1
	local slotNames = {}
	for _, slot in Items.slotsOf(template) do
		table.insert(slotNames, string.upper(Items.SLOT_NAMES[slot] or slot))
	end
	local kindText = if (template.kind == "Gear" or template.kind == "Clothing") and #slotNames > 0
		then table.concat(slotNames, " + ")
		else string.upper(template.kind)
	local sub = if template.maxStack
		then `{kindText}   ·   x{item.count or 1}   ·   {string.format(
			"%.1f",
			template.weight * (item.count or 1)
		)} KG`
		elseif
			template.kind == "Clothing"
		then `{string.upper(rarity.displayName)} {kindText}   ·   {string.format(
			"%.1f",
			template.weight
		)} KG`
		else `{string.upper(rarity.displayName)} {kindText}   ·   GEAR SCORE {item.level}`
	line(container, if equipped then `{sub}   ·   EQUIPPED` else sub, 12, Theme.TEXT_DIM, true).LayoutOrder =
		2
	local itemTags = tags(item, model.isNew(item.itemId))
	if #itemTags > 0 then
		local texts = {}
		for _, tag in itemTags do
			table.insert(texts, tag.text)
		end
		line(container, table.concat(texts, "   ·   "), 12, itemTags[1].color, true).LayoutOrder = 2
	end
	line(container, template.description, 15, Theme.TEXT_DIM).LayoutOrder = 3
	if item.issued then
		line(
			container,
			"ISSUED KIT  ·  YOURS UNTIL YOU DIE: IT CAN'T BE STORED, DROPPED, SOLD OR TRADED",
			11,
			Theme.TEXT_DIM,
			true
		).LayoutOrder =
			4
	end
	if item.contaminated then
		line(
			container,
			"CONTAMINATED  ·  CAN'T BE EQUIPPED OR STASHED UNTIL EXTRACTED FROM THE CONTESTED ZONE",
			12,
			Theme.HAZARD,
			true
		).LayoutOrder =
			4
	end

	if template.kind == "Weapon" then
		weaponLine(container, template, item)
	end
	if next(item.rolls) ~= nil then
		local rule = Instance.new("Frame")
		rule.BackgroundTransparency = 1
		rule.Size = UDim2.new(1, 0, 0, 4)
		rule.LayoutOrder = 9
		rule.Parent = container
		divider(rule)
		statLines(container, item, template)
	end
	if item.talent then
		line(container, GearStats.talentText(item.talent), 15, Theme.ACCENT, true).LayoutOrder = 30
	end
	if template.brand then
		local brand = Items.BRANDS[template.brand]
		local stats = model.snapshot and model.snapshot.stats
		local pieces = if stats then stats.brands[template.brand] or 0 else 0
		if brand then
			line(
				container,
				`{string.upper(brand.displayName)}   ·   {pieces} EQUIPPED`,
				12,
				Theme.TEXT,
				true
			).LayoutOrder =
				40
			for index, bonus in GearStats.setBonusLines(template.brand, pieces) do
				line(container, bonus.text, 15, if bonus.active then Theme.TEXT else Theme.TEXT_DIM).LayoutOrder = 40
					+ index
			end
		end
	end
end

local function loadout(container: GuiObject, model: ViewModel, callbacks: Callbacks)
	clear(container)
	local snapshot = model.snapshot
	if snapshot == nil then
		return
	end
	local byId: { [string]: Item } = {}
	for _, item in snapshot.inventory do
		byId[item.id] = item
	end
	line(container, "LOADOUT", 14, Theme.TEXT, true).LayoutOrder = 0
	for index, slot in LOADOUT_SLOTS do
		local itemId = snapshot.equipped[slot]
		local item = if itemId then byId[itemId] else nil
		local row = Instance.new("TextButton")
		row.Text = ""
		row.AutoButtonColor = false
		row.Size = UDim2.new(1, -6, 0, LOADOUT_ROW)
		row.BackgroundColor3 = Theme.PANEL
		row.BackgroundTransparency = if item and model.selected == item then 0.2 else 0.55
		row.BorderSizePixel = 0
		row.LayoutOrder = index
		local accent = Instance.new("Frame")
		accent.Size = UDim2.new(0, 3, 1, 0)
		accent.BackgroundColor3 = if item then rarityColor(item) else Theme.LINE
		accent.BackgroundTransparency = if item then 0 else 0.85
		accent.BorderSizePixel = 0
		accent.Parent = row
		local slotName = SLOT_LABELS[slot] or string.upper(Items.SLOT_NAMES[slot] or slot)
		local slotLabel = label(row, slotName, 12, true, Theme.TEXT_DIM)
		slotLabel.Position = UDim2.fromOffset(12, 2)
		local name = label(row, if item then string.upper(itemName(item)) else "EMPTY", 12, true)
		name.Position = UDim2.fromOffset(12, 13)
		name.TextColor3 = if item then rarityColor(item) else Theme.TEXT_DIM
		local rowTag = if item then tags(item, model.isNew(item.itemId))[1] else nil
		if rowTag then
			local tag = label(row, rowTag.text, 12, true, rowTag.color)
			tag.AnchorPoint = Vector2.new(1, 0.5)
			tag.Position = UDim2.new(1, -10, 0.5, 0)
		elseif item and item.level > 0 then
			local level = label(row, tostring(item.level), 12, true, Theme.TEXT_DIM)
			level.AnchorPoint = Vector2.new(1, 0.5)
			level.Position = UDim2.new(1, -10, 0.5, 0)
		end
		if item then
			row.Activated:Connect(function()
				callbacks.onSelect(item)
			end)
		end
		row.Parent = container
	end

	local stats = snapshot.stats
	local statsHeader = line(container, "GEAR", 14, Theme.TEXT, true)
	statsHeader.LayoutOrder = 20
	local order = 20
	for _, statId in STAT_ORDER do
		local value = (stats :: any)[statId]
		if type(value) == "number" then
			order += 1
			local stat = Items.STATS[statId]
			local percent = (stat ~= nil and stat.percent) or PERCENT_TOTALS[statId] == true
			local shown = if percent
				then string.format("%.1f%%", value * 100)
				else tostring(math.floor(value + 0.5))
			local row = line(
				container,
				TOTAL_NAMES[statId] or string.upper(stat and stat.displayName or statId),
				12,
				Theme.TEXT_DIM,
				true
			)
			row.LayoutOrder = order
			local valueLabel = label(row, shown, 12, true, if value > 0 then Theme.TEXT else Theme.TEXT_DIM)
			valueLabel.AnchorPoint = Vector2.new(1, 0)
			valueLabel.Position = UDim2.fromScale(1, 0)
		end
	end
	for brandId, pieces in stats.brands do
		local brand = Items.BRANDS[brandId]
		if brand then
			order += 1
			line(container, `{string.upper(brand.displayName)}  {pieces}/4`, 12, Theme.ACCENT, true).LayoutOrder =
				order
		end
	end
	if #stats.talents > 0 then
		for _, talentId in stats.talents do
			order += 1
			line(container, GearStats.talentText(talentId), 15, Theme.TEXT_DIM).LayoutOrder = order
		end
	end
end

function Panel.mount(parent: Instance, callbacks: Callbacks): Panel
	local gui = Instance.new("ScreenGui")
	gui.Name = "AG_Inventory"
	gui.IgnoreGuiInset = true
	gui.ResetOnSpawn = false
	gui.DisplayOrder = 5
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	gui.Enabled = false

	local uiScale = Instance.new("UIScale")
	uiScale.Parent = gui
	local left: ScrollingFrame? = nil
	local function fitViewport()
		local camera = Workspace.CurrentCamera
		local height = if camera then camera.ViewportSize.Y else REFERENCE_HEIGHT
		uiScale.Scale = math.clamp(height / REFERENCE_HEIGHT, 0.55, 1.25)
		-- the loadout column starts MARGIN + 20 from the top: keep it clear of Roblox's top bar
		local column = left
		if column then
			local shift = SafeTop.shift(MARGIN + 20, uiScale.Scale, GuiService.TopbarInset.Height)
			-- and clear of the touch layout's button row along the bottom (TouchController)
			-- the touch layout scales up on tablets (TouchController), and can be forced on a PC
			local touch = UserInputService.TouchEnabled
				or Players.LocalPlayer:GetAttribute("ForceTouchControls")
			local bar = if touch then TOUCH_BAR * math.clamp(height / TOUCH_REFERENCE, 1, 1.5) else 0
			local lift = SafeTop.shift(MARGIN + 20, uiScale.Scale, bar)
			column.Position = UDim2.new(0, MARGIN, 0.5, (shift - lift) / 2)
			column.Size = UDim2.new(0, LOADOUT_WIDTH, 1, -2 * MARGIN - 40 - shift - lift)
		end
	end
	fitViewport()
	local camera = Workspace.CurrentCamera
	if camera then
		camera:GetPropertyChangedSignal("ViewportSize"):Connect(fitViewport)
	end
	GuiService:GetPropertyChangedSignal("TopbarInset"):Connect(fitViewport) -- known only after a moment

	-- Dark on the right where the panel is, lighter on the left so the world shows through.
	local backdrop = Instance.new("Frame")
	backdrop.Size = UDim2.fromScale(1, 1)
	backdrop.BackgroundColor3 = Color3.new(0, 0, 0)
	backdrop.BorderSizePixel = 0
	local gradient = Instance.new("UIGradient")
	gradient.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.55),
		NumberSequenceKeypoint.new(0.45, 0.7),
		NumberSequenceKeypoint.new(1, 0.25),
	})
	gradient.Parent = backdrop
	backdrop.Parent = gui

	-- fourteen slots and the totals: it scrolls when the screen is short
	local column = Instance.new("ScrollingFrame")
	left = column
	column.Name = "Loadout"
	column.AnchorPoint = Vector2.new(0, 0.5)
	column.Position = UDim2.new(0, MARGIN, 0.5, 0)
	column.Size = UDim2.new(0, LOADOUT_WIDTH, 1, -2 * MARGIN - 40)
	column.BackgroundTransparency = 1
	column.BorderSizePixel = 0
	column.ScrollBarThickness = 3
	column.ScrollBarImageColor3 = Theme.LINE
	column.AutomaticCanvasSize = Enum.AutomaticSize.Y
	column.CanvasSize = UDim2.new()
	list(column, 4)
	local clearance = Instance.new("UIPadding") -- keeps the values clear of the scroll bar
	clearance.PaddingRight = UDim.new(0, 12)
	clearance.Parent = column
	column.Parent = gui
	fitViewport() -- now the column is there to place

	local panel = Instance.new("Frame")
	panel.Name = "Panel"
	panel.AnchorPoint = Vector2.new(1, 0.5)
	panel.Position = UDim2.new(1, -MARGIN, 0.5, 0)
	panel.Size = UDim2.new(0, PANEL_WIDTH, 1, -2 * MARGIN)
	panel.BackgroundColor3 = Theme.PANEL
	panel.BackgroundTransparency = 0.15
	panel.BorderSizePixel = 0
	stroke(panel, Theme.LINE, 0.8, 1)
	local padding = Instance.new("UIPadding")
	padding.PaddingLeft = UDim.new(0, PADDING)
	padding.PaddingRight = UDim.new(0, PADDING)
	padding.PaddingTop = UDim.new(0, PADDING)
	padding.PaddingBottom = UDim.new(0, PADDING)
	padding.Parent = panel
	panel.Parent = gui

	-- Tabs: [Q] WEAPONS GEAR SUPPLIES (STASH) [E], weight on the right.
	local header = Instance.new("Frame")
	header.Size = UDim2.new(1, 0, 0, 26)
	header.BackgroundTransparency = 1
	header.Parent = panel
	local tabRow = Instance.new("Frame")
	tabRow.Size = UDim2.fromScale(1, 1)
	tabRow.BackgroundTransparency = 1
	local tabLayout = Instance.new("UIListLayout")
	tabLayout.FillDirection = Enum.FillDirection.Horizontal
	tabLayout.VerticalAlignment = Enum.VerticalAlignment.Center
	tabLayout.Padding = UDim.new(0, 16)
	tabLayout.SortOrder = Enum.SortOrder.LayoutOrder
	tabLayout.Parent = tabRow
	tabRow.Parent = header
	local weight = label(header, "", 12, true, Theme.TEXT_DIM)
	weight.AnchorPoint = Vector2.new(1, 0.5)
	weight.Position = UDim2.fromScale(1, 0.5)

	local underline = Instance.new("Frame")
	underline.Position = UDim2.fromOffset(0, 32)
	underline.Size = UDim2.new(1, 0, 0, 1)
	underline.BackgroundColor3 = Theme.LINE
	underline.BackgroundTransparency = 0.8
	underline.BorderSizePixel = 0
	underline.Parent = panel

	local gridHeight = GRID_ROWS * TILE + (GRID_ROWS - 1) * TILE_GAP
	local grid = Instance.new("ScrollingFrame")
	grid.Name = "Grid"
	grid.Position = UDim2.fromOffset(0, 46)
	grid.Size = UDim2.new(1, 0, 0, gridHeight)
	grid.BackgroundTransparency = 1
	grid.BorderSizePixel = 0
	grid.ScrollBarThickness = 3
	grid.ScrollBarImageColor3 = Theme.LINE
	grid.AutomaticCanvasSize = Enum.AutomaticSize.Y
	grid.CanvasSize = UDim2.new()
	local gridLayout = Instance.new("UIGridLayout")
	gridLayout.CellSize = UDim2.fromOffset(TILE, TILE)
	gridLayout.CellPadding = UDim2.fromOffset(TILE_GAP, TILE_GAP)
	gridLayout.SortOrder = Enum.SortOrder.LayoutOrder
	gridLayout.Parent = grid
	grid.Parent = panel

	local info = Instance.new("ScrollingFrame")
	info.BorderSizePixel = 0
	info.ScrollBarThickness = 4
	info.CanvasSize = UDim2.new()
	info.AutomaticCanvasSize = Enum.AutomaticSize.Y
	info.ScrollingDirection = Enum.ScrollingDirection.Y
	info.Name = "Details"
	info.Position = UDim2.fromOffset(0, 46 + gridHeight + 16)
	info.Size = UDim2.new(1, 0, 1, -(46 + gridHeight + 16 + 40))
	info.BackgroundTransparency = 1
	info.ClipsDescendants = true
	list(info, 6)
	info.Parent = panel

	local footer = Instance.new("Frame")
	footer.AnchorPoint = Vector2.new(0, 1)
	footer.Position = UDim2.fromScale(0, 1)
	footer.Size = UDim2.new(1, 0, 0, 24)
	footer.BackgroundTransparency = 1
	local footerLayout = Instance.new("UIListLayout")
	footerLayout.FillDirection = Enum.FillDirection.Horizontal
	footerLayout.VerticalAlignment = Enum.VerticalAlignment.Center
	footerLayout.Padding = UDim.new(0, 18)
	footerLayout.SortOrder = Enum.SortOrder.LayoutOrder
	footerLayout.Parent = footer
	footer.Parent = panel

	local function render(model: ViewModel)
		clear(tabRow)
		keycap(tabRow, "Q").LayoutOrder = 0
		for index, tab in model.tabs do
			local active = index == model.tabIndex
			local button = Instance.new("TextButton")
			button.BackgroundTransparency = 1
			button.AutomaticSize = Enum.AutomaticSize.X
			button.Size = UDim2.fromOffset(0, 20)
			button.FontFace = Theme.FONT_BOLD
			button.TextSize = 16
			button.Text = string.upper(tab)
			button.TextColor3 = if active then Theme.ACCENT else Theme.TEXT_DIM
			button.LayoutOrder = index
			button.Activated:Connect(function()
				callbacks.onTab(index)
			end)
			button.Parent = tabRow
		end
		keycap(tabRow, "E").LayoutOrder = #model.tabs + 1

		local snapshot = model.snapshot
		if snapshot then
			local tab = model.tabs[model.tabIndex]
			weight.Text = if tab == "Stash"
				then `STASH {#snapshot.stash}/{Items.STASH_CAPACITY}`
				else string.format("WEIGHT %.1f / %d", snapshot.weight, snapshot.maxWeight)
			weight.TextColor3 = if tab ~= "Stash" and snapshot.weight > snapshot.maxWeight * 0.9
				then Theme.DANGER
				else Theme.TEXT_DIM
		end

		clear(grid)
		for index, item in model.items do
			tile(
				grid,
				item,
				item == model.selected,
				model.isEquipped(item.id),
				model.isNew(item.itemId),
				function()
					callbacks.onSelect(item)
				end
			)
			local button = grid:FindFirstChild(item.id)
			if button and button:IsA("GuiObject") then
				button.LayoutOrder = index
			end
		end

		details(info, model)
		loadout(column, model, callbacks)

		clear(footer)
		local order = 0
		local function addHint(
			key: string,
			text: string,
			color: Color3?,
			kind: ("Primary" | "Store" | "Discard")?
		)
			order += 1
			local row = hint(footer, key, text, order, color)
			if kind then
				-- a hint is also a button: mouse and touch press it, controller and keys use the key
				row.Activated:Connect(function()
					callbacks.onAction(kind)
				end)
			end
		end
		if model.primary then
			local selectedTemplate = if model.selected then Items.get(model.selected.itemId) else nil
			local verb = if model.primary == "Equip"
					and selectedTemplate
					and selectedTemplate.slot
				then EQUIP_VERBS[selectedTemplate.slot]
				else nil
			addHint("F", verb or ACTION_LABELS[model.primary] or string.upper(model.primary), nil, "Primary")
		end
		if model.canStore then
			addHint("G", "STORE", nil, "Store")
		end
		if model.canDrop then
			addHint("X", "DROP", nil, "Discard")
		elseif model.canDiscard then
			if model.discardArmed then
				addHint("X", "CONFIRM DISCARD", Theme.DANGER, "Discard")
			else
				addHint("X", "DISCARD", nil, "Discard")
			end
		end
		addHint("TAB", "CLOSE")
	end

	gui.Parent = parent
	return {
		render = render,
		setVisible = function(visible: boolean)
			if visible and not gui.Enabled then
				Motion.reveal(gui)
			end
			gui.Enabled = visible
		end,
	}
end

return Panel
