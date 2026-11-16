--!strict
-- Character creator and wardrobe (brief §3.2): a full creator on first join and an editor at
-- safehouse wardrobes. Laid out the way Deepwoken's creator is: the character stands front and
-- centre with their name and a Finalize button under them, categories down the left, and on the
-- right every choice in the category as a grid of pictures (face parts drawn on a blank head,
-- colour swatches, named tiles for gear). Every pick dresses the dressing-room rig at once.
-- Drag to rotate, wheel to zoom, 1-3 poses, R randomize, Enter saves, Backspace backs out.
-- Saving sends the look to the server, which validates it and dresses the real character.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Net = require(Shared.Net)
local Theme = require(Shared.Config.Theme)
local AppearanceConfig = require(Shared.Config.Appearance)
local MenuController = require(script.Parent.MenuController)
local CameraController = require(script.Parent.CameraController)
local ProfileController = require(script.Parent.ProfileController)
local Room = require(script.Room)

type Appearance = AppearanceConfig.Appearance
type Mode = "Create" | "Menu" | "Wardrobe"
-- One block on the right: "Face" tiles draw the option's face layers on a blank head,
-- "Swatch" picks from a palette, "Name" shows the option's name, "Preset" applies a look.
type Section = {
	key: string,
	title: string,
	kind: "Face" | "Swatch" | "Name" | "Preset",
	palette: { Color3 }?,
}

local MENU = "Customizer"
local CATEGORIES = { "Body", "Face", "Hair", "Gear", "Faction", "Looks" }
local KEYS = {
	Enum.KeyCode.R,
	Enum.KeyCode.One,
	Enum.KeyCode.Two,
	Enum.KeyCode.Three,
	Enum.KeyCode.Return,
	Enum.KeyCode.Backspace,
	Enum.KeyCode.ButtonL1,
	Enum.KeyCode.ButtonR1,
	Enum.KeyCode.ButtonA,
	Enum.KeyCode.ButtonB,
}
local POSE_KEYS: { [Enum.KeyCode]: string } = {
	[Enum.KeyCode.One] = "Stand",
	[Enum.KeyCode.Two] = "Ready",
	[Enum.KeyCode.Three] = "Crouch",
}
local GEAR_SLOTS = {
	"headwear",
	"eyewear",
	"faceCover",
	"gasMask",
	"neck",
	"jacket",
	"coat",
	"chestRig",
	"armor",
	"backpack",
	"belt",
	"gloves",
	"pants",
	"boots",
	"holster",
}

-- the blank head the face tiles are drawn on, and the panels' greys
local HEAD = Color3.fromRGB(232, 230, 224)
local TILE_BG = Color3.fromRGB(30, 31, 33)
local PANEL_BG = Color3.fromRGB(44, 46, 49)
local SECTION_BG = Color3.fromRGB(36, 38, 41)
local BUTTON_BG = Color3.fromRGB(68, 82, 84)
local BUTTON_ON = Color3.fromRGB(104, 128, 128)
local TILE = 56
-- where a face tile centres the painting, for parts drawn low on the face (the rest show the eyes)
local LOW: { [string]: number } = { mouth = 0.2, facialHair = 0.2, pierceLip = 0.2, nose = 0.45 }

local function sections(category: string): { Section }
	if category == "Body" then
		return {
			{ key = "body", title = "Build", kind = "Name" },
			{ key = "skin", title = "Skin", kind = "Swatch", palette = AppearanceConfig.SKIN_TONES },
			{ key = "tattoo", title = "Tattoo", kind = "Name" },
		}
	elseif category == "Face" then
		return {
			{ key = "brows", title = "Brows", kind = "Face" },
			{ key = "eyes", title = "Eyes", kind = "Face" },
			{
				key = "eyeColor",
				title = "Eye colour",
				kind = "Swatch",
				palette = AppearanceConfig.EYE_COLORS,
			},
			{ key = "mouth", title = "Mouth", kind = "Face" },
			{ key = "nose", title = "Nose", kind = "Face" },
			{ key = "marks", title = "Marking", kind = "Face" },
			{ key = "pierceBrow", title = "Brow piercing", kind = "Face" },
			{ key = "pierceNose", title = "Nose piercing", kind = "Face" },
			{ key = "pierceLip", title = "Lip piercing", kind = "Face" },
		}
	elseif category == "Hair" then
		return {
			{ key = "hair", title = "Hair", kind = "Name" },
			{
				key = "hairColor",
				title = "Hair colour",
				kind = "Swatch",
				palette = AppearanceConfig.HAIR_COLORS,
			},
			{ key = "facialHair", title = "Facial hair", kind = "Face" },
		}
	elseif category == "Gear" then
		local list: { Section } = {}
		for _, slot in GEAR_SLOTS do
			table.insert(list, { key = slot, title = AppearanceConfig.SLOT_NAMES[slot], kind = "Name" })
		end
		return list
	elseif category == "Faction" then
		return {
			{ key = "emblem", title = "Emblem", kind = "Name" },
			{ key = "accent1", title = "Accent colour", kind = "Swatch", palette = AppearanceConfig.ACCENTS },
			{ key = "accent2", title = "Emblem colour", kind = "Swatch", palette = AppearanceConfig.ACCENTS },
		}
	end
	return { { key = "preset", title = "Looks", kind = "Preset" } }
end

local player = Players.LocalPlayer

local isOpen = false
local mode: Mode = "Wardrobe"
local onDone: ((saved: boolean) -> ())? = nil
local look: Appearance = table.clone(AppearanceConfig.DEFAULT)
local category = 1
local room: Room.Room? = nil
local gui: ScreenGui? = nil
local categoryFrame: Frame? = nil
local optionsFrame: ScrollingFrame? = nil
local footerFrame: Frame? = nil
local finalizeButton: TextButton? = nil
local nameLabel: TextLabel? = nil
local dragging = false
local rng = Random.new()

local CustomizerController = { priority = 44 }

-- Scales a screen to the viewport height so the layout fits small windows.
local function fitToViewport(screen: ScreenGui, reference: number)
	local uiScale = Instance.new("UIScale")
	uiScale.Parent = screen
	local function fit()
		local camera = Workspace.CurrentCamera
		local height = if camera then camera.ViewportSize.Y else reference
		uiScale.Scale = math.clamp(height / reference, 0.55, 1.25)
	end
	fit()
	local camera = Workspace.CurrentCamera
	if camera then
		camera:GetPropertyChangedSignal("ViewportSize"):Connect(fit)
	end
end

local function corner(parent: Instance, radius: number)
	local c = Instance.new("UICorner")
	c.CornerRadius = UDim.new(0, radius)
	c.Parent = parent
end

local function outline(parent: Instance, color: Color3, transparency: number, thickness: number?)
	local stroke = Instance.new("UIStroke")
	stroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	stroke.Color = color
	stroke.Transparency = transparency
	stroke.Thickness = thickness or 1
	stroke.Parent = parent
end

local function text(parent: Instance, value: string, size: number, bold: boolean?, color: Color3?): TextLabel
	local label = Instance.new("TextLabel")
	label.BackgroundTransparency = 1
	label.FontFace = if bold then Theme.FONT_BOLD else Theme.FONT
	label.Text = value
	label.TextSize = size
	label.TextColor3 = color or Theme.TEXT
	label.TextXAlignment = Enum.TextXAlignment.Left
	label.AutomaticSize = Enum.AutomaticSize.XY
	label.Size = UDim2.fromOffset(0, 0)
	label.Parent = parent
	return label
end

local function button(parent: Instance, value: string, size: UDim2, on: boolean): TextButton
	local b = Instance.new("TextButton")
	b.AutoButtonColor = true
	b.BackgroundColor3 = if on then BUTTON_ON else BUTTON_BG
	b.BorderSizePixel = 0
	b.Size = size
	b.FontFace = Theme.FONT
	b.TextSize = 13
	b.TextColor3 = Theme.TEXT
	b.Text = value
	corner(b, 3)
	outline(b, Color3.fromRGB(150, 170, 170), if on then 0.2 else 0.6)
	b.Parent = parent
	return b
end

local function applyPreset(id: string)
	for _, preset in AppearanceConfig.PRESETS do
		if preset.id == id then
			for key, value in preset.look do
				look[key] = value
			end
		end
	end
end

local function randomize()
	for key in AppearanceConfig.DEFAULT do
		local list, count = AppearanceConfig.options(key)
		if list then
			look[key] = list[rng:NextInteger(1, #list)].id
		elseif count then
			look[key] = rng:NextInteger(1, count)
		end
	end
	-- keep it believable: one face covering at most
	if look.gasMask ~= "None" then
		look.faceCover = "None"
	end
end

local render: () -> ()

local function refresh()
	if room then
		room.dress(look)
	end
	render()
end

local function setCategory(index: number)
	category = (index - 1) % #CATEGORIES + 1
	if room then
		room.setFocus(
			if CATEGORIES[category] == "Face" or CATEGORIES[category] == "Hair" then "Face" else "Body"
		)
	end
	local scroller = optionsFrame
	if scroller then
		scroller.CanvasPosition = Vector2.zero
	end
	render()
end

-- The option's face layers on a blank head, the way the reference shows each part.
local function faceTile(tile: GuiObject, key: string, option: any)
	local head = Instance.new("Frame")
	head.AnchorPoint = Vector2.new(0.5, 0.5)
	head.Position = UDim2.fromScale(0.5, 0.54)
	head.Size = UDim2.fromScale(0.84, 0.84)
	head.BackgroundColor3 = HEAD
	head.BorderSizePixel = 0
	corner(head, 10)
	head.Parent = tile
	local function layer(image: string?, tint: Color3?)
		if image == nil or image == "" then
			return
		end
		local picture = Instance.new("ImageLabel")
		picture.BackgroundTransparency = 1
		-- the features sit in the middle of the painting: show that part of it, bigger
		picture.AnchorPoint = Vector2.new(0.5, 0.5)
		picture.Position = UDim2.fromScale(0.5, LOW[key] or 0.62)
		picture.Size = UDim2.fromScale(1.5, 1.5)
		picture.Image = image
		picture.ImageColor3 = tint or Color3.new(1, 1, 1)
		picture.Parent = head
	end
	local hairColor = AppearanceConfig.HAIR_COLORS[look.hairColor :: number] or Color3.fromRGB(30, 26, 24)
	local eyeColor = AppearanceConfig.EYE_COLORS[look.eyeColor :: number] or Color3.fromRGB(90, 70, 50)
	if key == "eyes" then
		layer(option.whites)
		layer(option.iris, eyeColor)
		layer(option.lines)
	elseif key == "brows" or key == "facialHair" then
		layer(option.image, hairColor)
	else
		layer(option.image)
	end
	head.ClipsDescendants = true
	if option.image == nil and key ~= "eyes" then
		local none = text(head, "—", 18, true, Color3.fromRGB(150, 150, 146))
		none.AnchorPoint = Vector2.new(0.5, 0.5)
		none.Position = UDim2.fromScale(0.5, 0.5)
	end
end

local function sectionBlock(list: ScrollingFrame, section: Section, order: number)
	local block = Instance.new("Frame")
	block.BackgroundColor3 = SECTION_BG
	block.BorderSizePixel = 0
	block.Size = UDim2.new(1, -6, 0, 0)
	block.AutomaticSize = Enum.AutomaticSize.Y
	block.LayoutOrder = order
	outline(block, Color3.fromRGB(120, 124, 128), 0.75)
	local padding = Instance.new("UIPadding")
	padding.PaddingLeft = UDim.new(0, 8)
	padding.PaddingRight = UDim.new(0, 8)
	padding.PaddingTop = UDim.new(0, 6)
	padding.PaddingBottom = UDim.new(0, 8)
	padding.Parent = block
	local stack = Instance.new("UIListLayout")
	stack.Padding = UDim.new(0, 6)
	stack.SortOrder = Enum.SortOrder.LayoutOrder
	stack.Parent = block
	local title = text(block, section.title, 13, true)
	title.LayoutOrder = 1

	local grid = Instance.new("Frame")
	grid.BackgroundTransparency = 1
	grid.Size = UDim2.fromScale(1, 0)
	grid.AutomaticSize = Enum.AutomaticSize.Y
	grid.LayoutOrder = 2
	local layout = Instance.new("UIGridLayout")
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.CellPadding = UDim2.fromOffset(6, 6)
	layout.CellSize = if section.kind == "Face"
		then UDim2.fromOffset(TILE, TILE)
		elseif section.kind == "Swatch" then UDim2.fromOffset(28, 28)
		else UDim2.new(0.5, -3, 0, 30)
	layout.Parent = grid
	grid.Parent = block

	if section.kind == "Swatch" and section.palette then
		for index, color in section.palette do
			local swatch = Instance.new("TextButton")
			swatch.Text = ""
			swatch.AutoButtonColor = false
			swatch.BackgroundColor3 = color
			swatch.BorderSizePixel = 0
			swatch.LayoutOrder = index
			corner(swatch, 4)
			local on = look[section.key] == index
			outline(
				swatch,
				if on then Color3.new(1, 1, 1) else Color3.new(0, 0, 0),
				if on then 0 else 0.6,
				if on then 2 else 1
			)
			swatch.Activated:Connect(function()
				look[section.key] = index
				refresh()
			end)
			swatch.Parent = grid
		end
	elseif section.kind == "Preset" then
		for index, preset in AppearanceConfig.PRESETS do
			local b = button(grid, preset.name, UDim2.new(), false)
			b.LayoutOrder = index
			b.Activated:Connect(function()
				applyPreset(preset.id)
				refresh()
			end)
		end
	else
		local found = AppearanceConfig.options(section.key)
		local options: { { id: string, name: string } } = if found then found else {}
		for index, option in options do
			local on = look[section.key] == option.id
			if section.kind == "Face" then
				local tile = Instance.new("TextButton")
				tile.Text = ""
				tile.AutoButtonColor = false
				tile.BackgroundColor3 = TILE_BG
				tile.BorderSizePixel = 0
				tile.LayoutOrder = index
				corner(tile, 4)
				outline(
					tile,
					if on then Color3.new(1, 1, 1) else Color3.fromRGB(110, 112, 116),
					if on then 0 else 0.5,
					if on then 2 else 1
				)
				faceTile(tile, section.key, option)
				tile.Activated:Connect(function()
					look[section.key] = option.id
					refresh()
				end)
				tile.Parent = grid
			else
				local b = button(grid, option.name, UDim2.new(), on)
				b.LayoutOrder = index
				b.Activated:Connect(function()
					look[section.key] = option.id
					refresh()
				end)
			end
		end
	end
	block.Parent = list
end

render = function()
	local left, list = categoryFrame, optionsFrame
	if left == nil or list == nil then
		return
	end
	for _, child in left:GetChildren() do
		if child:IsA("TextButton") then
			child:Destroy()
		end
	end
	for index, name in CATEGORIES do
		local b = button(left, name, UDim2.new(1, 0, 0, 24), index == category)
		b.TextXAlignment = Enum.TextXAlignment.Left
		b.LayoutOrder = index
		local pad = Instance.new("UIPadding")
		pad.PaddingLeft = UDim.new(0, 8)
		pad.Parent = b
		b.Activated:Connect(function()
			setCategory(index)
		end)
	end
	for _, child in list:GetChildren() do
		if child:IsA("GuiObject") then
			child:Destroy()
		end
	end
	for order, section in sections(CATEGORIES[category]) do
		sectionBlock(list, section, order)
	end
	local finalize = finalizeButton
	if finalize then
		finalize.Text = if mode == "Create" then "Finalize Character" else "Save"
	end
	local name = nameLabel
	if name then
		name.Text = player.DisplayName
	end
end

local function finish(saved: boolean)
	local callback = onDone
	onDone = nil
	MenuController.close(MENU)
	if callback then
		callback(saved)
	end
end

local function save()
	Net.SaveAppearance:fireServer(look)
	finish(true)
end

local function onKey(key: Enum.KeyCode)
	if key == Enum.KeyCode.ButtonL1 then
		setCategory(category - 1)
	elseif key == Enum.KeyCode.ButtonR1 then
		setCategory(category + 1)
	elseif key == Enum.KeyCode.R then
		randomize()
		refresh()
	elseif POSE_KEYS[key] and room then
		room.setPose(POSE_KEYS[key])
	elseif key == Enum.KeyCode.Return or key == Enum.KeyCode.ButtonA then
		save()
	elseif key == Enum.KeyCode.Backspace or key == Enum.KeyCode.ButtonB then
		finish(false)
	end
end

local function buildGui()
	local screen = Instance.new("ScreenGui")
	screen.Name = "AG_Customizer"
	screen.IgnoreGuiInset = true
	screen.ResetOnSpawn = false
	screen.DisplayOrder = 15
	screen.Enabled = false
	fitToViewport(screen, 820)

	-- categories, down the left
	local left = Instance.new("Frame")
	left.Name = "Categories"
	left.BackgroundTransparency = 1
	left.AnchorPoint = Vector2.new(0, 0.5)
	left.Position = UDim2.new(0, 120, 0.5, -20)
	left.Size = UDim2.fromOffset(120, 0)
	left.AutomaticSize = Enum.AutomaticSize.Y
	local leftLayout = Instance.new("UIListLayout")
	leftLayout.Padding = UDim.new(0, 4)
	leftLayout.SortOrder = Enum.SortOrder.LayoutOrder
	leftLayout.Parent = left
	left.Parent = screen
	categoryFrame = left

	-- every choice in the category, down the right
	local panel = Instance.new("Frame")
	panel.Name = "Options"
	panel.AnchorPoint = Vector2.new(1, 0.5)
	panel.Position = UDim2.new(1, -70, 0.5, 0)
	panel.Size = UDim2.new(0, 360, 1, -150)
	panel.BackgroundColor3 = PANEL_BG
	panel.BackgroundTransparency = 0.08
	panel.BorderSizePixel = 0
	outline(panel, Color3.fromRGB(140, 144, 148), 0.6)
	local padding = Instance.new("UIPadding")
	padding.PaddingLeft = UDim.new(0, 6)
	padding.PaddingRight = UDim.new(0, 4)
	padding.PaddingTop = UDim.new(0, 6)
	padding.PaddingBottom = UDim.new(0, 6)
	padding.Parent = panel
	local list = Instance.new("ScrollingFrame")
	list.BackgroundTransparency = 1
	list.BorderSizePixel = 0
	list.Size = UDim2.fromScale(1, 1)
	list.ScrollBarThickness = 4
	list.ScrollBarImageColor3 = Color3.fromRGB(170, 174, 178)
	list.AutomaticCanvasSize = Enum.AutomaticSize.Y
	list.CanvasSize = UDim2.new()
	local listLayout = Instance.new("UIListLayout")
	listLayout.Padding = UDim.new(0, 6)
	listLayout.SortOrder = Enum.SortOrder.LayoutOrder
	listLayout.Parent = list
	list.Parent = panel
	panel.Parent = screen
	optionsFrame = list

	-- the name and Finalize, under the character
	local footer = Instance.new("Frame")
	footer.Name = "Footer"
	footer.BackgroundTransparency = 1
	footer.AnchorPoint = Vector2.new(0.5, 1)
	footer.Position = UDim2.new(0.5, -60, 1, -40)
	footer.Size = UDim2.fromOffset(260, 74)
	footer.Parent = screen
	footerFrame = footer
	local name = text(footer, "", 20, false)
	name.FontFace = Font.new("rbxasset://fonts/families/Merriweather.json", Enum.FontWeight.Regular)
	name.AutomaticSize = Enum.AutomaticSize.None
	name.Size = UDim2.new(1, 0, 0, 26)
	name.TextXAlignment = Enum.TextXAlignment.Center
	nameLabel = name
	local finalize = button(footer, "Finalize Character", UDim2.fromOffset(150, 24), false)
	finalize.AnchorPoint = Vector2.new(0.5, 0)
	finalize.Position = UDim2.new(0.5, 0, 0, 30)
	finalize.Activated:Connect(save)
	finalizeButton = finalize
	local row = Instance.new("Frame")
	row.BackgroundTransparency = 1
	row.AnchorPoint = Vector2.new(0.5, 0)
	row.Position = UDim2.new(0.5, 0, 0, 58)
	row.Size = UDim2.fromOffset(150, 20)
	row.Parent = footer
	for i, caption in { "Randomize", "Back" } do
		local small = button(row, caption, UDim2.new(0.5, -2, 1, 0), false)
		small.TextSize = 11
		small.Position = UDim2.new(if i == 1 then 0 else 0.5, if i == 1 then 0 else 2, 0, 0)
		small.Activated:Connect(function()
			if i == 1 then
				randomize()
				refresh()
			else
				finish(false)
			end
		end)
	end

	screen.Parent = player:WaitForChild("PlayerGui")
	gui = screen
end

-- True when the point is over one of the creator's panels (so a drag there isn't a rotate).
local function overPanel(position: Vector3): boolean
	local panels: { GuiObject? } = { categoryFrame, optionsFrame, footerFrame }
	for _, frame in panels do
		if frame then
			local at, size = frame.AbsolutePosition, frame.AbsoluteSize
			if
				position.X >= at.X
				and position.X <= at.X + size.X
				and position.Y >= at.Y
				and position.Y <= at.Y + size.Y
			then
				return true
			end
		end
	end
	return false
end

-- Opens the customizer. Create: first-time creation from the main menu; Menu:
-- editing from the main menu; Wardrobe: editing at a safehouse in the world.
function CustomizerController.open(openMode: Mode, done: ((saved: boolean) -> ())?)
	if isOpen then
		return
	end
	local opened = MenuController.open(MENU, KEYS, onKey, function()
		isOpen = false
		CameraController.setOverride(false)
		if room then
			room.destroy()
			room = nil
		end
		if gui then
			gui.Enabled = false
		end
	end, true)
	if not opened then
		return
	end
	isOpen = true
	mode = openMode
	onDone = done
	local profile = ProfileController.get()
	look = AppearanceConfig.sanitize(if profile then profile.appearance else nil)
	category = 1
	CameraController.setOverride(true)
	room = Room.build()
	if gui then
		gui.Enabled = true
	end
	setCategory(1)
	refresh()
end

function CustomizerController.isOpen(): boolean
	return isOpen
end

function CustomizerController.init()
	Net.OpenCustomizer:onClient(function()
		CustomizerController.open("Wardrobe", nil)
	end)
end

function CustomizerController.start()
	buildGui()
	UserInputService.InputBegan:Connect(function(input: InputObject)
		if not isOpen or input.UserInputType ~= Enum.UserInputType.MouseButton1 then
			return
		end
		dragging = not overPanel(input.Position)
	end)
	UserInputService.InputEnded:Connect(function(input: InputObject)
		if input.UserInputType == Enum.UserInputType.MouseButton1 then
			dragging = false
		end
	end)
	UserInputService.InputChanged:Connect(function(input: InputObject)
		if not isOpen or room == nil then
			return
		end
		if input.UserInputType == Enum.UserInputType.MouseMovement and dragging then
			room.rotate(-input.Delta.X * 0.012)
		elseif input.UserInputType == Enum.UserInputType.MouseWheel and not overPanel(input.Position) then
			room.zoom(-input.Position.Z * 0.8)
		end
	end)
end

return CustomizerController
