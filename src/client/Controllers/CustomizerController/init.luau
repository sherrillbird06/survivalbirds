--!strict
-- Character creator and wardrobe (brief §3.2): a full creator on first join
-- and an editor at safehouse wardrobes. Tabs: Body, Head, Gear, Faction and
-- Looks (presets); every change dresses the dressing-room rig at once. Q/E
-- tabs, W/S rows, A/D values (or click), drag to rotate, wheel to zoom, 1-3
-- poses, R randomize, Enter saves, Backspace backs out. Saving sends the look
-- to the server, which validates it and dresses the real character.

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
type Row = {
	key: string,
	label: string,
	kind: string, -- "List" | "Color" | "Preset"
	palette: { Color3 }?,
	preset: string?,
}

local MENU = "Customizer"
local TABS = { "Body", "Head", "Gear", "Faction", "Looks" }
local KEYS = {
	Enum.KeyCode.Q,
	Enum.KeyCode.E,
	Enum.KeyCode.W,
	Enum.KeyCode.S,
	Enum.KeyCode.A,
	Enum.KeyCode.D,
	Enum.KeyCode.Up,
	Enum.KeyCode.Down,
	Enum.KeyCode.Left,
	Enum.KeyCode.Right,
	Enum.KeyCode.R,
	Enum.KeyCode.One,
	Enum.KeyCode.Two,
	Enum.KeyCode.Three,
	Enum.KeyCode.Return,
	Enum.KeyCode.Backspace,
	Enum.KeyCode.ButtonL1,
	Enum.KeyCode.ButtonR1,
	Enum.KeyCode.DPadUp,
	Enum.KeyCode.DPadDown,
	Enum.KeyCode.DPadLeft,
	Enum.KeyCode.DPadRight,
	Enum.KeyCode.ButtonA,
	Enum.KeyCode.ButtonB,
}
local POSE_KEYS: { [Enum.KeyCode]: string } = {
	[Enum.KeyCode.One] = "Stand",
	[Enum.KeyCode.Two] = "Ready",
	[Enum.KeyCode.Three] = "Crouch",
}

local function tabRows(tab: string): { Row }
	if tab == "Body" then
		return {
			{ key = "body", label = "Body type", kind = "List" },
			{ key = "skin", label = "Skin tone", kind = "Color", palette = AppearanceConfig.SKIN_TONES },
			{ key = "tattoo", label = "Tattoo", kind = "List" },
		}
	elseif tab == "Head" then
		return {
			{ key = "eyes", label = "Eyes", kind = "List" },
			{ key = "brows", label = "Brows", kind = "List" },
			{ key = "nose", label = "Nose", kind = "List" },
			{ key = "mouth", label = "Mouth", kind = "List" },
			{ key = "eyeColor", label = "Eye color", kind = "Color", palette = AppearanceConfig.EYE_COLORS },
			{ key = "hair", label = "Hair", kind = "List" },
			{
				key = "hairColor",
				label = "Hair color",
				kind = "Color",
				palette = AppearanceConfig.HAIR_COLORS,
			},
			{ key = "facialHair", label = "Facial hair", kind = "List" },
			{ key = "marks", label = "Wear", kind = "List" },
			{ key = "pierceNose", label = "Nose piercing", kind = "List" },
			{ key = "pierceBrow", label = "Brow piercing", kind = "List" },
			{ key = "pierceLip", label = "Lip piercing", kind = "List" },
		}
	elseif tab == "Gear" then
		local rows: { Row } = {}
		for _, slot in
			{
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
		do
			table.insert(rows, { key = slot, label = AppearanceConfig.SLOT_NAMES[slot], kind = "List" })
		end
		return rows
	elseif tab == "Faction" then
		return {
			{ key = "emblem", label = "Emblem", kind = "List" },
			{ key = "accent1", label = "Accent color", kind = "Color", palette = AppearanceConfig.ACCENTS },
			{ key = "accent2", label = "Emblem color", kind = "Color", palette = AppearanceConfig.ACCENTS },
		}
	end
	local rows: { Row } = {}
	for _, preset in AppearanceConfig.PRESETS do
		table.insert(rows, { key = "preset", label = preset.name, kind = "Preset", preset = preset.id })
	end
	return rows
end

local player = Players.LocalPlayer

local isOpen = false
local mode: Mode = "Wardrobe"
local onDone: ((saved: boolean) -> ())? = nil
local look: Appearance = table.clone(AppearanceConfig.DEFAULT)
local tabIndex = 1
local rowIndex = 1
local room: Room.Room? = nil
local gui: ScreenGui? = nil
local rowsFrame: Frame? = nil
local tabsFrame: Frame? = nil
local titleLabel: TextLabel? = nil
local panelFrame: Frame? = nil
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

local function optionName(key: string, value: string | number): string
	local list = AppearanceConfig.options(key)
	if list then
		for _, entry in list do
			if entry.id == value then
				return entry.name
			end
		end
	end
	return tostring(value)
end

local function step(key: string, delta: number)
	local list, count = AppearanceConfig.options(key)
	if list then
		local index = 1
		for i, entry in list do
			if entry.id == look[key] then
				index = i
			end
		end
		look[key] = list[(index - 1 + delta) % #list + 1].id
	elseif count then
		local value = look[key]
		local current = if type(value) == "number" then value else 1
		look[key] = (current - 1 + delta) % count + 1
	end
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

local function setTab(index: number)
	tabIndex = (index - 1) % #TABS + 1
	rowIndex = 1
	if room then
		room.setFocus(if TABS[tabIndex] == "Head" then "Face" else "Body")
	end
	render()
end

local function activate(row: Row, delta: number)
	if row.kind == "Preset" and row.preset then
		applyPreset(row.preset)
	else
		step(row.key, delta)
	end
	refresh()
end

render = function()
	local list, tabs = rowsFrame, tabsFrame
	if list == nil or tabs == nil then
		return
	end
	for _, child in tabs:GetChildren() do
		if child:IsA("TextButton") then
			child:Destroy()
		end
	end
	for index, tab in TABS do
		local button = Instance.new("TextButton")
		button.BackgroundTransparency = 1
		button.AutomaticSize = Enum.AutomaticSize.X
		button.Size = UDim2.fromOffset(0, 22)
		button.FontFace = Theme.FONT_BOLD
		button.TextSize = 14
		button.Text = string.upper(tab)
		button.TextColor3 = if index == tabIndex then Theme.ACCENT else Theme.TEXT_DIM
		button.LayoutOrder = index
		button.Activated:Connect(function()
			setTab(index)
		end)
		button.Parent = tabs
	end
	for _, child in list:GetChildren() do
		if child:IsA("GuiObject") then
			child:Destroy()
		end
	end
	local rows = tabRows(TABS[tabIndex])
	rowIndex = math.clamp(rowIndex, 1, #rows)
	for index, row in rows do
		local selected = index == rowIndex
		local frame = Instance.new("TextButton")
		frame.Text = ""
		frame.AutoButtonColor = false
		frame.Size = UDim2.new(1, 0, 0, if row.kind == "Color" then 60 else 40)
		frame.BackgroundColor3 = if selected then Color3.fromRGB(40, 46, 52) else Color3.fromRGB(24, 28, 32)
		frame.BackgroundTransparency = 0.1
		frame.BorderSizePixel = 0
		frame.LayoutOrder = index
		local stroke = Instance.new("UIStroke")
		stroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
		stroke.Color = if selected then Theme.ACCENT else Theme.LINE
		stroke.Transparency = if selected then 0 else 0.85
		stroke.Parent = frame
		frame.Activated:Connect(function()
			rowIndex = index
			if row.kind == "Preset" then
				activate(row, 1)
			else
				render()
			end
		end)
		frame.Parent = list
		local name = label(frame, string.upper(row.label), 11, true, Theme.TEXT_DIM)
		name.Position = UDim2.fromOffset(12, 6)
		if row.kind == "Preset" then
			name.TextColor3 = Theme.TEXT
			name.TextSize = 14
			name.Position = UDim2.fromOffset(12, 12)
			continue
		end
		local value = label(frame, string.upper(optionName(row.key, look[row.key])), 14, true)
		value.AnchorPoint = Vector2.new(1, 0)
		value.Position = UDim2.new(1, -40, 0, 11)
		for _, arrow in { { text = "<", x = -26, delta = -1 }, { text = ">", x = -10, delta = 1 } } do
			local button = Instance.new("TextButton")
			button.BackgroundTransparency = 1
			button.AnchorPoint = Vector2.new(0.5, 0)
			button.Position = UDim2.new(1, arrow.x, 0, 8)
			button.Size = UDim2.fromOffset(16, 22)
			button.FontFace = Theme.FONT_BOLD
			button.TextSize = 16
			button.Text = arrow.text
			button.TextColor3 = if selected then Theme.ACCENT else Theme.TEXT_DIM
			button.Activated:Connect(function()
				rowIndex = index
				activate(row, arrow.delta)
			end)
			button.Parent = frame
		end
		if row.kind == "Color" and row.palette then
			value.Visible = false
			local swatches = Instance.new("Frame")
			swatches.BackgroundTransparency = 1
			swatches.Position = UDim2.fromOffset(12, 26)
			swatches.Size = UDim2.new(1, -60, 0, 24)
			local layout = Instance.new("UIListLayout")
			layout.FillDirection = Enum.FillDirection.Horizontal
			layout.Padding = UDim.new(0, 4)
			layout.Parent = swatches
			for colorIndex, color in row.palette do
				local swatch = Instance.new("TextButton")
				swatch.Text = ""
				swatch.AutoButtonColor = false
				swatch.Size = UDim2.fromOffset(22, 22)
				swatch.BackgroundColor3 = color
				swatch.BorderSizePixel = 0
				swatch.LayoutOrder = colorIndex
				if look[row.key] == colorIndex then
					local ring = Instance.new("UIStroke")
					ring.Color = Theme.ACCENT
					ring.Thickness = 2
					ring.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
					ring.Parent = swatch
				end
				swatch.Activated:Connect(function()
					rowIndex = index
					look[row.key] = colorIndex
					refresh()
				end)
				swatch.Parent = swatches
			end
			swatches.Parent = frame
		end
	end
	local title = titleLabel
	if title then
		title.Text = if mode == "Create" then "CREATE YOUR SURVIVOR" else "WARDROBE"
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

local function onKey(key: Enum.KeyCode)
	local rows = tabRows(TABS[tabIndex])
	local row = rows[rowIndex]
	if key == Enum.KeyCode.Q or key == Enum.KeyCode.ButtonL1 then
		setTab(tabIndex - 1)
	elseif key == Enum.KeyCode.E or key == Enum.KeyCode.ButtonR1 then
		setTab(tabIndex + 1)
	elseif key == Enum.KeyCode.W or key == Enum.KeyCode.Up or key == Enum.KeyCode.DPadUp then
		rowIndex = math.max(1, rowIndex - 1)
		render()
	elseif key == Enum.KeyCode.S or key == Enum.KeyCode.Down or key == Enum.KeyCode.DPadDown then
		rowIndex = math.min(#rows, rowIndex + 1)
		render()
	elseif (key == Enum.KeyCode.A or key == Enum.KeyCode.Left or key == Enum.KeyCode.DPadLeft) and row then
		activate(row, -1)
	elseif (key == Enum.KeyCode.D or key == Enum.KeyCode.Right or key == Enum.KeyCode.DPadRight) and row then
		activate(row, 1)
	elseif key == Enum.KeyCode.R then
		randomize()
		refresh()
	elseif POSE_KEYS[key] and room then
		room.setPose(POSE_KEYS[key])
	elseif key == Enum.KeyCode.Return or key == Enum.KeyCode.ButtonA then
		if row and row.kind == "Preset" and key == Enum.KeyCode.ButtonA then
			activate(row, 1)
			return
		end
		Net.SaveAppearance:fireServer(look)
		finish(true)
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

	local panel = Instance.new("Frame")
	panel.AnchorPoint = Vector2.new(0, 0.5)
	panel.Position = UDim2.new(0, 40, 0.5, 0)
	panel.Size = UDim2.new(0, 380, 1, -80)
	panel.BackgroundColor3 = Theme.PANEL
	panel.BackgroundTransparency = 0.15
	panel.BorderSizePixel = 0
	local stroke = Instance.new("UIStroke")
	stroke.Color = Theme.LINE
	stroke.Transparency = 0.8
	stroke.Parent = panel
	local padding = Instance.new("UIPadding")
	padding.PaddingLeft = UDim.new(0, 18)
	padding.PaddingRight = UDim.new(0, 18)
	padding.PaddingTop = UDim.new(0, 18)
	padding.PaddingBottom = UDim.new(0, 18)
	padding.Parent = panel
	panel.Parent = screen
	panelFrame = panel

	titleLabel = label(panel, "WARDROBE", 20, true)
	local tabs = Instance.new("Frame")
	tabs.BackgroundTransparency = 1
	tabs.Position = UDim2.fromOffset(0, 36)
	tabs.Size = UDim2.new(1, 0, 0, 24)
	local tabLayout = Instance.new("UIListLayout")
	tabLayout.FillDirection = Enum.FillDirection.Horizontal
	tabLayout.Padding = UDim.new(0, 14)
	tabLayout.SortOrder = Enum.SortOrder.LayoutOrder
	tabLayout.Parent = tabs
	tabs.Parent = panel
	tabsFrame = tabs

	local rows = Instance.new("ScrollingFrame")
	rows.BackgroundTransparency = 1
	rows.BorderSizePixel = 0
	rows.Position = UDim2.fromOffset(0, 74)
	rows.Size = UDim2.new(1, 0, 1, -74 - 70)
	rows.ScrollBarThickness = 3
	rows.AutomaticCanvasSize = Enum.AutomaticSize.Y
	rows.CanvasSize = UDim2.new()
	local rowLayout = Instance.new("UIListLayout")
	rowLayout.Padding = UDim.new(0, 6)
	rowLayout.SortOrder = Enum.SortOrder.LayoutOrder
	rowLayout.Parent = rows
	rows.Parent = panel
	rowsFrame = rows :: any

	local hints = label(
		panel,
		"Q / E  TABS     W / S  ROWS     A / D  CHANGE\nDRAG  ROTATE     WHEEL  ZOOM     1-3  POSE\nR  RANDOMIZE     ENTER  SAVE     BACKSPACE  BACK",
		11,
		true,
		Theme.TEXT_DIM
	)
	hints.AnchorPoint = Vector2.new(0, 1)
	hints.Position = UDim2.fromScale(0, 1)
	hints.LineHeight = 1.4

	screen.Parent = player:WaitForChild("PlayerGui")
	gui = screen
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
	tabIndex, rowIndex = 1, 1
	CameraController.setOverride(true)
	room = Room.build()
	if gui then
		gui.Enabled = true
	end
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
		local panel = panelFrame
		local position = input.Position
		local overPanel = panel ~= nil
			and position.X >= panel.AbsolutePosition.X
			and position.X <= panel.AbsolutePosition.X + panel.AbsoluteSize.X
		dragging = not overPanel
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
		elseif input.UserInputType == Enum.UserInputType.MouseWheel then
			room.zoom(-input.Position.Z * 0.8)
		end
	end)
end

return CustomizerController
