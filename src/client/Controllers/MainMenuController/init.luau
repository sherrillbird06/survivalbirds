--!strict
-- Main menu (brief §7.1): shown on join over the live key-art scene. Large
-- distressed logo top-left; a left-aligned, grouped text menu in white caps
-- (CONTINUE / LOAD · TUTORIAL / PLAY / JOIN SQUAD · CUSTOMIZE / OPTIONS / STORE ·
-- QUIT) with an orange underline that slides in on hover; music credit
-- top-right; version and DETAILS bottom-right. PLAY opens the creator for a new
-- survivor, then deploys; CONTINUE deploys straight away.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Net = require(Shared.Net)
local Theme = require(Shared.Config.Theme)
local GameConfig = require(Shared.Config.Game)
local SettingsConfig = require(Shared.Config.Settings)
local MenuController = require(script.Parent.MenuController)
local CameraController = require(script.Parent.CameraController)
local ProfileController = require(script.Parent.ProfileController)
local CustomizerController = require(script.Parent.CustomizerController)
local KeyArt = require(script.KeyArt)

type Item = { id: string, text: string, enabled: () -> boolean, soon: boolean? }

local MENU = "MainMenu"
local LOGO_FONT = Font.new("rbxasset://fonts/families/Oswald.json", Enum.FontWeight.Bold)
local KEYS = {
	Enum.KeyCode.W,
	Enum.KeyCode.S,
	Enum.KeyCode.Up,
	Enum.KeyCode.Down,
	Enum.KeyCode.Return,
	Enum.KeyCode.Backspace,
	Enum.KeyCode.DPadUp,
	Enum.KeyCode.DPadDown,
	Enum.KeyCode.ButtonA,
	Enum.KeyCode.ButtonB,
}
local SETTING_LABELS: { [string]: string } = {
	mouseSensitivity = "Mouse sensitivity",
	aimSensitivity = "Aim sensitivity",
	fieldOfView = "Field of view",
	rightShoulder = "Right shoulder",
	toggleAim = "Toggle aim",
	toggleCrouch = "Toggle crouch",
}
local SETTING_ORDER =
	{ "mouseSensitivity", "aimSensitivity", "fieldOfView", "rightShoulder", "toggleAim", "toggleCrouch" }

local player = Players.LocalPlayer

local scene: KeyArt.Scene? = nil
local gui: ScreenGui? = nil
local panel: Frame? = nil
local fade: Frame? = nil
local buttons: { { item: Item, button: TextButton, underline: Frame } } = {}
local selected = 0
local showing = false
local deploying = false

local MainMenuController = { priority = 90 }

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

local function created(): boolean
	local profile = ProfileController.get()
	return profile ~= nil and profile.created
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

local function closePanel()
	if panel then
		panel:Destroy()
		panel = nil
	end
end

local function openPanel(title: string): Frame
	closePanel()
	local root = gui :: ScreenGui
	local frame = Instance.new("Frame")
	frame.AnchorPoint = Vector2.new(1, 0.5)
	frame.Position = UDim2.new(1, -60, 0.5, 0)
	frame.Size = UDim2.fromOffset(440, 0)
	frame.AutomaticSize = Enum.AutomaticSize.Y
	frame.BackgroundColor3 = Theme.PANEL
	frame.BackgroundTransparency = 0.12
	frame.BorderSizePixel = 0
	local stroke = Instance.new("UIStroke")
	stroke.Color = Theme.LINE
	stroke.Transparency = 0.8
	stroke.Parent = frame
	local padding = Instance.new("UIPadding")
	padding.PaddingLeft = UDim.new(0, 20)
	padding.PaddingRight = UDim.new(0, 20)
	padding.PaddingTop = UDim.new(0, 18)
	padding.PaddingBottom = UDim.new(0, 18)
	padding.Parent = frame
	local layout = Instance.new("UIListLayout")
	layout.Padding = UDim.new(0, 10)
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.Parent = frame
	label(frame, title, 18, true).LayoutOrder = 0
	frame.Parent = root
	panel = frame
	return frame
end

local function line(parent: Instance, text: string, order: number, color: Color3?): TextLabel
	local textLabel = label(parent, text, 13, false, color)
	textLabel.AutomaticSize = Enum.AutomaticSize.Y
	textLabel.Size = UDim2.fromScale(1, 0)
	textLabel.TextWrapped = true
	textLabel.LayoutOrder = order
	return textLabel
end

local function smallButton(parent: Instance, text: string, onClick: () -> ()): TextButton
	local button = Instance.new("TextButton")
	button.AutomaticSize = Enum.AutomaticSize.X
	button.Size = UDim2.fromOffset(28, 24)
	button.BackgroundColor3 = Color3.fromRGB(40, 46, 52)
	button.BorderSizePixel = 0
	button.FontFace = Theme.FONT_BOLD
	button.TextSize = 13
	button.TextColor3 = Theme.TEXT
	button.Text = text
	local padding = Instance.new("UIPadding")
	padding.PaddingLeft = UDim.new(0, 8)
	padding.PaddingRight = UDim.new(0, 8)
	padding.Parent = button
	button.Activated:Connect(onClick)
	button.Parent = parent
	return button
end

local function showOptions()
	local frame = openPanel("OPTIONS")
	local profile = ProfileController.get()
	local settings = if profile then profile.settings else SettingsConfig.DEFAULTS
	local current: { [string]: number | boolean } = table.clone(settings :: any)
	for order, key in SETTING_ORDER do
		local rule = SettingsConfig.RULES[key]
		local row = Instance.new("Frame")
		row.BackgroundTransparency = 1
		row.Size = UDim2.new(1, 0, 0, 26)
		row.LayoutOrder = order
		row.Parent = frame
		label(row, string.upper(SETTING_LABELS[key] or key), 12, true, Theme.TEXT_DIM).Position =
			UDim2.fromOffset(0, 5)
		local controls = Instance.new("Frame")
		controls.BackgroundTransparency = 1
		controls.AnchorPoint = Vector2.new(1, 0)
		controls.Position = UDim2.fromScale(1, 0)
		controls.Size = UDim2.fromOffset(180, 26)
		local layout = Instance.new("UIListLayout")
		layout.FillDirection = Enum.FillDirection.Horizontal
		layout.HorizontalAlignment = Enum.HorizontalAlignment.Right
		layout.VerticalAlignment = Enum.VerticalAlignment.Center
		layout.Padding = UDim.new(0, 8)
		layout.SortOrder = Enum.SortOrder.LayoutOrder
		layout.Parent = controls
		controls.Parent = row
		local valueLabel = label(controls, "", 13, true)
		valueLabel.LayoutOrder = 2
		local function show()
			local value = current[key]
			valueLabel.Text = if type(value) == "boolean"
				then (if value then "ON" else "OFF")
				else string.format(if key == "fieldOfView" then "%d" else "%.1f", value :: number)
		end
		if rule.kind == "number" then
			local stepSize = if key == "fieldOfView" then 5 else 0.1
			for _, spec in { { text = "-", delta = -1, order = 1 }, { text = "+", delta = 1, order = 3 } } do
				smallButton(controls, spec.text, function()
					local value =
						math.clamp((current[key] :: number) + spec.delta * stepSize, rule.min, rule.max)
					value = math.floor(value * 10 + 0.5) / 10
					current[key] = value
					ProfileController.updateSettings({ [key] = value })
					show()
				end).LayoutOrder =
					spec.order
			end
		else
			smallButton(controls, "TOGGLE", function()
				current[key] = not current[key]
				ProfileController.updateSettings({ [key] = current[key] :: boolean })
				show()
			end).LayoutOrder =
				3
		end
		show()
	end
	line(frame, "BACKSPACE  CLOSE", 100, Theme.TEXT_DIM)
end

local function showLoad()
	local frame = openPanel("LOAD SURVIVOR")
	local profile = ProfileController.get()
	local level = if profile then profile.level else 1
	line(
		frame,
		if created() then `SURVIVOR 1  ·  LEVEL {level}  ·  READY` else "SURVIVOR 1  ·  NOT CREATED YET",
		1
	)
	line(frame, "MORE SURVIVOR SLOTS  ·  SOON", 2, Theme.TEXT_DIM)
	line(frame, "BACKSPACE  CLOSE", 100, Theme.TEXT_DIM)
end

local function showDetails()
	local frame = openPanel(`AFTERGROWTH  v{GameConfig.VERSION}`)
	for order, note in GameConfig.PATCH_NOTES do
		line(frame, note, order, if order == 1 then Theme.TEXT else Theme.TEXT_DIM)
	end
	line(frame, "BACKSPACE  CLOSE", 100, Theme.TEXT_DIM)
end

local function showQuit()
	local frame = openPanel("LEAVE AFTERGROWTH?")
	line(frame, "Your survivor is saved.", 1, Theme.TEXT_DIM)
	local row = Instance.new("Frame")
	row.BackgroundTransparency = 1
	row.Size = UDim2.new(1, 0, 0, 26)
	row.LayoutOrder = 2
	local layout = Instance.new("UIListLayout")
	layout.FillDirection = Enum.FillDirection.Horizontal
	layout.Padding = UDim.new(0, 10)
	layout.Parent = row
	row.Parent = frame
	smallButton(row, "LEAVE", function()
		player:Kick("You left AFTERGROWTH. See you out there.")
	end)
	smallButton(row, "STAY", closePanel)
end

local function hide()
	showing = false
	closePanel()
	if gui then
		gui.Enabled = false
	end
	if scene then
		scene.destroy() -- the customizer has its own scene and camera
		scene = nil
	end
end

local function deploy()
	if deploying then
		return
	end
	deploying = true
	local cover = fade
	if cover then
		cover.Visible = true
		cover.BackgroundTransparency = 1
		TweenService:Create(cover, TweenInfo.new(0.35), { BackgroundTransparency = 0 }):Play()
	end
	task.wait(0.4)
	Net.Deploy:fireServer(true)
	MenuController.close(MENU)
	if scene then
		scene.destroy()
		scene = nil
	end
	CameraController.setOverride(false)
	local character = player.Character or player.CharacterAdded:Wait()
	character:WaitForChild("HumanoidRootPart", 10)
	task.wait(0.3)
	if cover then
		TweenService:Create(cover, TweenInfo.new(0.6), { BackgroundTransparency = 1 }):Play()
		task.delay(0.6, function()
			cover.Visible = false
		end)
	end
	deploying = false
end

local open: () -> ()

local function activate(item: Item)
	if not item.enabled() then
		return
	end
	if item.id == "Continue" then
		task.spawn(deploy)
	elseif item.id == "Play" then
		if created() then
			task.spawn(deploy)
		else
			hide()
			CustomizerController.open("Create", function(saved: boolean)
				if saved then
					task.spawn(deploy)
				else
					open()
				end
			end)
		end
	elseif item.id == "Customize" then
		hide()
		CustomizerController.open("Menu", function()
			open()
		end)
	elseif item.id == "Options" then
		showOptions()
	elseif item.id == "Load" then
		showLoad()
	elseif item.id == "Details" then
		showDetails()
	elseif item.id == "Quit" then
		showQuit()
	end
end

local function highlight(index: number)
	selected = index
	for i, entry in buttons do
		local on = i == index and entry.item.enabled()
		TweenService:Create(entry.underline, TweenInfo.new(0.18), {
			Size = UDim2.fromOffset(if on then entry.button.TextBounds.X else 0, 2),
		}):Play()
		TweenService:Create(entry.button, TweenInfo.new(0.18), {
			Position = UDim2.fromOffset(if on then 10 else 0, 0),
			TextColor3 = if not entry.item.enabled()
				then Theme.TEXT_DIM
				elseif on then Theme.ACCENT
				else Theme.TEXT,
		}):Play()
	end
end

local function onKey(key: Enum.KeyCode)
	if key == Enum.KeyCode.W or key == Enum.KeyCode.Up or key == Enum.KeyCode.DPadUp then
		highlight(math.max(1, selected - 1))
	elseif key == Enum.KeyCode.S or key == Enum.KeyCode.Down or key == Enum.KeyCode.DPadDown then
		highlight(math.min(#buttons, selected + 1))
	elseif key == Enum.KeyCode.Return or key == Enum.KeyCode.ButtonA then
		local entry = buttons[selected]
		if entry then
			activate(entry.item)
		end
	elseif key == Enum.KeyCode.Backspace or key == Enum.KeyCode.ButtonB then
		closePanel()
	end
end

-- Distressed title: the logo with chips and scratches knocked out of it.
local function logo(parent: Instance)
	local group = Instance.new("CanvasGroup")
	group.BackgroundTransparency = 1
	group.Position = UDim2.fromOffset(60, 54)
	group.Size = UDim2.fromOffset(620, 120)
	group.Parent = parent
	local title = Instance.new("TextLabel")
	title.BackgroundTransparency = 1
	title.Size = UDim2.fromScale(1, 1)
	title.FontFace = LOGO_FONT
	title.Text = "AFTERGROWTH"
	title.TextSize = 104
	title.TextColor3 = Color3.fromRGB(232, 228, 218)
	title.TextXAlignment = Enum.TextXAlignment.Left
	title.Parent = group
	local rng = Random.new(7)
	for _ = 1, 26 do
		local chip = Instance.new("Frame")
		chip.BorderSizePixel = 0
		chip.BackgroundColor3 = Color3.fromRGB(14, 14, 16)
		chip.BackgroundTransparency = rng:NextNumber(0.1, 0.5)
		chip.Position = UDim2.fromOffset(rng:NextNumber(0, 600), rng:NextNumber(10, 110))
		chip.Size = UDim2.fromOffset(rng:NextNumber(4, 40), rng:NextNumber(1, 4))
		chip.Rotation = rng:NextNumber(-25, 25)
		chip.ZIndex = 2
		chip.Parent = group
	end
	local tagline =
		label(parent, "T W E N T Y   Y E A R S   A F T E R   T H E   F A L L", 13, true, Theme.TEXT_DIM)
	tagline.Position = UDim2.fromOffset(66, 172)
	local rule = Instance.new("Frame")
	rule.BorderSizePixel = 0
	rule.BackgroundColor3 = Theme.ACCENT
	rule.Position = UDim2.fromOffset(66, 196)
	rule.Size = UDim2.fromOffset(120, 2)
	rule.Parent = parent
end

local function buildGui()
	local screen = Instance.new("ScreenGui")
	screen.Name = "AG_MainMenu"
	screen.IgnoreGuiInset = true
	screen.ResetOnSpawn = false
	screen.DisplayOrder = 20
	screen.Enabled = false
	fitToViewport(screen, 900)

	local shade = Instance.new("Frame")
	shade.Size = UDim2.fromScale(1, 1)
	shade.BackgroundColor3 = Color3.new(0, 0, 0)
	shade.BorderSizePixel = 0
	local gradient = Instance.new("UIGradient")
	gradient.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.15),
		NumberSequenceKeypoint.new(0.45, 0.85),
		NumberSequenceKeypoint.new(1, 1),
	})
	gradient.Parent = shade
	shade.Parent = screen

	logo(screen)

	local list = Instance.new("Frame")
	list.BackgroundTransparency = 1
	list.Position = UDim2.fromOffset(66, 240)
	list.Size = UDim2.fromOffset(360, 420)
	local layout = Instance.new("UIListLayout")
	layout.Padding = UDim.new(0, 6)
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.Parent = list
	list.Parent = screen

	local always = function(): boolean
		return true
	end
	local groups: { { Item } } = {
		{
			{ id = "Continue", text = "CONTINUE", enabled = created },
			{ id = "Load", text = "LOAD", enabled = always },
		},
		{
			{
				id = "Tutorial",
				text = "TUTORIAL",
				enabled = function(): boolean
					return false
				end,
				soon = true,
			},
			{ id = "Play", text = "PLAY", enabled = always },
			{
				id = "JoinSquad",
				text = "JOIN SQUAD",
				enabled = function(): boolean
					return false
				end,
				soon = true,
			},
		},
		{
			{ id = "Customize", text = "CUSTOMIZE", enabled = created },
			{ id = "Options", text = "OPTIONS", enabled = always },
			{
				id = "Store",
				text = "STORE",
				enabled = function(): boolean
					return false
				end,
				soon = true,
			},
		},
		{ { id = "Quit", text = "QUIT", enabled = always } },
	}
	local order = 0
	for groupIndex, group in groups do
		if groupIndex > 1 then
			order += 1
			local gap = Instance.new("Frame")
			gap.BackgroundTransparency = 1
			gap.Size = UDim2.fromOffset(10, 14)
			gap.LayoutOrder = order
			gap.Parent = list
		end
		for _, item in group do
			order += 1
			local holder = Instance.new("Frame")
			holder.BackgroundTransparency = 1
			holder.Size = UDim2.fromOffset(360, 32)
			holder.LayoutOrder = order
			holder.Parent = list
			local button = Instance.new("TextButton")
			button.BackgroundTransparency = 1
			button.AutomaticSize = Enum.AutomaticSize.X
			button.Size = UDim2.fromOffset(0, 30)
			button.FontFace = Theme.FONT_BOLD
			button.TextSize = 24
			button.Text = item.text
			button.TextColor3 = Theme.TEXT
			button.TextXAlignment = Enum.TextXAlignment.Left
			button.Parent = holder
			local underline = Instance.new("Frame")
			underline.BorderSizePixel = 0
			underline.BackgroundColor3 = Theme.ACCENT
			underline.Position = UDim2.new(0, 0, 1, -1)
			underline.Size = UDim2.fromOffset(0, 2)
			underline.Parent = button
			if item.soon then
				local tag = label(holder, "SOON", 10, true, Theme.TEXT_DIM)
				tag.AnchorPoint = Vector2.new(0, 0.5)
				tag.Position = UDim2.new(0, 230, 0.5, 0)
			end
			table.insert(buttons, { item = item, button = button, underline = underline })
			local index = #buttons
			button.MouseEnter:Connect(function()
				highlight(index)
			end)
			button.Activated:Connect(function()
				highlight(index)
				activate(item)
			end)
		end
	end

	local credit = label(screen, string.upper(GameConfig.MENU_MUSIC), 11, true, Theme.TEXT_DIM)
	credit.AnchorPoint = Vector2.new(1, 0)
	credit.Position = UDim2.new(1, -40, 0, 30)

	local version = Instance.new("Frame")
	version.BackgroundTransparency = 1
	version.AnchorPoint = Vector2.new(1, 1)
	version.Position = UDim2.new(1, -40, 1, -30)
	version.Size = UDim2.fromOffset(260, 24)
	local versionLayout = Instance.new("UIListLayout")
	versionLayout.FillDirection = Enum.FillDirection.Horizontal
	versionLayout.HorizontalAlignment = Enum.HorizontalAlignment.Right
	versionLayout.VerticalAlignment = Enum.VerticalAlignment.Center
	versionLayout.Padding = UDim.new(0, 12)
	versionLayout.Parent = version
	version.Parent = screen
	label(version, `v{GameConfig.VERSION}`, 12, true, Theme.TEXT_DIM)
	local details = Instance.new("TextButton")
	details.BackgroundTransparency = 1
	details.AutomaticSize = Enum.AutomaticSize.X
	details.Size = UDim2.fromOffset(0, 20)
	details.FontFace = Theme.FONT_BOLD
	details.TextSize = 12
	details.TextColor3 = Theme.TEXT
	details.Text = "DETAILS"
	details.Activated:Connect(showDetails)
	details.Parent = version

	local cover = Instance.new("Frame")
	cover.Size = UDim2.fromScale(1, 1)
	cover.BackgroundColor3 = Color3.new(0, 0, 0)
	cover.BorderSizePixel = 0
	cover.ZIndex = 50
	cover.Visible = false
	cover.Parent = screen
	fade = cover

	screen.Parent = player:WaitForChild("PlayerGui")
	gui = screen
end

open = function()
	if showing then
		return
	end
	local opened = MenuController.open(MENU, KEYS, onKey, function()
		hide()
	end, true)
	if not opened then
		return
	end
	showing = true
	CameraController.setOverride(true)
	if scene == nil then
		scene = KeyArt.build()
	end
	if gui then
		gui.Enabled = true
	end
	highlight(if created() then 1 else 4)
end

function MainMenuController.start()
	buildGui()
	-- wait for the profile so CONTINUE / CUSTOMIZE know whether a survivor exists
	while ProfileController.get() == nil do
		ProfileController.Changed:Wait()
	end
	if player.Character == nil then
		open()
	end
	ProfileController.Changed:Connect(function()
		if showing then
			highlight(selected)
		end
	end)
end

return MainMenuController
