--!strict
-- The testers' weapon menu (TestKitService): P, or hold D-pad down. Every weapon in Config/Items,
-- by slot; picking one asks the server for it. Only offered when the server marked this player a
-- tester (the TestKit attribute), and the server checks again on every pick.

local ContextActionService = game:GetService("ContextActionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage.Shared
local Net = require(Shared.Net)
local Theme = require(Shared.Config.Theme)
local Items = require(Shared.Config.Items)
local InputConfig = require(Shared.Config.Input)
local InputController = require(script.Parent.InputController)
local InventoryController = require(script.Parent.InventoryController)
local MenuController = require(script.Parent.MenuController)

local MENU = "TestKit"
local OPEN_KEY = Enum.KeyCode.P
local PAD_KEY = Enum.KeyCode.DPadDown -- a tap still wipes the mask
local STEPS: { [Enum.KeyCode]: number } = {
	[Enum.KeyCode.W] = -1,
	[Enum.KeyCode.Up] = -1,
	[Enum.KeyCode.DPadUp] = -1,
	[Enum.KeyCode.S] = 1,
	[Enum.KeyCode.Down] = 1,
	[Enum.KeyCode.DPadDown] = 1,
}
local PICK: { [Enum.KeyCode]: boolean } = {
	[Enum.KeyCode.Return] = true,
	[Enum.KeyCode.F] = true,
	[Enum.KeyCode.ButtonA] = true,
}
local CLOSE: { [Enum.KeyCode]: boolean } = {
	[OPEN_KEY] = true,
	[Enum.KeyCode.Escape] = true,
	[Enum.KeyCode.Backspace] = true,
	[Enum.KeyCode.ButtonB] = true,
}
local WIDTH = 440
local ROW = 38
local TOP = 92
local FULL_HEIGHT = 720 -- the screen height the sizes are for

type Row = { itemId: string, slot: string, button: TextButton, state: TextLabel }

local player = Players.LocalPlayer
local gui: ScreenGui? = nil
local hint: TextLabel? = nil
local rows: { Row } = {}
local cursor = 1

local TestKitController = { priority = 96 }

local function label(parent: Instance, text: string, size: number, bold: boolean, color: Color3): TextLabel
	local made = Instance.new("TextLabel")
	made.BackgroundTransparency = 1
	made.FontFace = if bold then Theme.FONT_BOLD else Theme.FONT
	made.Text = text
	made.TextSize = size
	made.TextColor3 = color
	made.TextXAlignment = Enum.TextXAlignment.Left
	made.Size = UDim2.new(1, -44, 0, size + 6)
	made.Parent = parent
	return made
end

local function render()
	for index, row in rows do
		local on = InventoryController.getEquipped(row.slot)
		local worn = on ~= nil and on.itemId == row.itemId
		local selected = index == cursor
		row.button.BackgroundTransparency = if selected then 0.2 else 1
		row.button.TextColor3 = if selected then Theme.ACCENT else Theme.TEXT
		row.state.Text = if worn then "EQUIPPED" else string.upper(row.slot)
		row.state.TextColor3 = if worn then Theme.ACCENT else Theme.TEXT_DIM
	end
	if hint then
		hint.Text = if UserInputService.PreferredInput == Enum.PreferredInput.Gamepad
			then "D-pad to choose, A to equip, B to close, R1 to draw."
			else "W and S to choose, F to equip, P to close, 1 2 3 to draw."
	end
end

local function pick()
	local row = rows[cursor]
	if row then
		Net.TestKit:fireServer(row.itemId)
	end
end

local function close()
	MenuController.close(MENU)
end

local function build(): ScreenGui
	local screen = Instance.new("ScreenGui")
	screen.Name = "AG_TestKit"
	screen.ResetOnSpawn = false
	screen.DisplayOrder = 14
	screen.Enabled = false

	local list = Items.weapons()
	local panel = Instance.new("Frame")
	panel.AnchorPoint = Vector2.new(0.5, 0.5)
	panel.Position = UDim2.fromScale(0.5, 0.5)
	panel.Size = UDim2.fromOffset(WIDTH, TOP + #list * ROW + 16)
	panel.BackgroundColor3 = Theme.PANEL
	panel.BackgroundTransparency = 0.08 -- a long list has to read over a bright sky
	panel.BorderSizePixel = 0
	local stroke = Instance.new("UIStroke")
	stroke.Color = Theme.LINE
	stroke.Transparency = 0.6
	stroke.Parent = panel
	local scale = Instance.new("UIScale")
	scale.Parent = panel
	local function fit()
		scale.Scale = math.clamp(screen.AbsoluteSize.Y / FULL_HEIGHT, 0.55, 2)
	end
	screen:GetPropertyChangedSignal("AbsoluteSize"):Connect(fit)
	panel.Parent = screen

	label(panel, "TEST KIT", 20, true, Theme.TEXT).Position = UDim2.fromOffset(22, 16)
	label(panel, "Pick a weapon to equip it with full ammo.", 15, false, Theme.TEXT_DIM).Position =
		UDim2.fromOffset(22, 42)
	local keys = label(panel, "", 15, false, Theme.TEXT)
	keys.Position = UDim2.fromOffset(22, 64)
	hint = keys

	for index, template in list do
		local button = Instance.new("TextButton")
		button.Selectable = false -- the cursor is ours, for keys and controller alike
		button.AutoButtonColor = false
		button.BackgroundColor3 = Theme.PANEL
		button.BorderSizePixel = 0
		button.Position = UDim2.fromOffset(12, TOP + (index - 1) * ROW)
		button.Size = UDim2.new(1, -24, 0, ROW - 4)
		button.FontFace = Theme.FONT_BOLD
		button.TextSize = 16
		button.Text = template.displayName
		button.TextXAlignment = Enum.TextXAlignment.Left
		local pad = Instance.new("UIPadding")
		pad.PaddingLeft = UDim.new(0, 12)
		pad.PaddingRight = UDim.new(0, 12)
		pad.Parent = button
		local state = label(button, "", 14, true, Theme.TEXT_DIM)
		state.AnchorPoint = Vector2.new(1, 0.5)
		state.Position = UDim2.fromScale(1, 0.5)
		state.Size = UDim2.fromOffset(110, 20)
		state.TextXAlignment = Enum.TextXAlignment.Right
		button.MouseEnter:Connect(function()
			cursor = index
			render()
		end)
		button.Activated:Connect(function()
			cursor = index
			render()
			pick()
		end)
		button.Parent = panel
		rows[index] = { itemId = template.id, slot = template.slot or "", button = button, state = state }
	end

	screen.Parent = player:WaitForChild("PlayerGui")
	fit()
	return screen
end

local function onKey(key: Enum.KeyCode)
	if CLOSE[key] then
		close()
	elseif PICK[key] then
		pick()
	elseif STEPS[key] then
		cursor = (cursor - 1 + STEPS[key]) % #rows + 1
		render()
	end
end

local function open()
	local keys = {}
	for _, set in { STEPS, PICK, CLOSE } :: { { [Enum.KeyCode]: any } } do
		for key in set do
			table.insert(keys, key)
		end
	end
	local screen = gui or build()
	gui = screen
	if MenuController.open(MENU, keys, onKey, function()
		screen.Enabled = false
	end) then
		screen.Enabled = true
		render()
	end
end

local function bind()
	ContextActionService:BindActionAtPriority(
		"AG_TestKit",
		function(_: string, state: Enum.UserInputState): Enum.ContextActionResult
			if state == Enum.UserInputState.Begin then
				open()
			end
			return Enum.ContextActionResult.Sink
		end,
		false,
		InputConfig.PRIORITY,
		OPEN_KEY
	)
	local press = 0
	InputController.on("WipeMask", function(pressed: boolean, key: Enum.KeyCode): boolean?
		if key ~= PAD_KEY then
			return nil
		end
		press += 1
		local this = press
		if pressed then
			task.delay(InputConfig.GAMEPAD.MENU_HOLD, function()
				if this == press and not MenuController.isOpen() then
					open()
				end
			end)
		end
		return nil
	end)
	local function refresh()
		if gui and gui.Enabled then
			render()
		end
	end
	InventoryController.Changed:Connect(refresh)
	UserInputService:GetPropertyChangedSignal("PreferredInput"):Connect(refresh)
end

function TestKitController.start()
	if player:GetAttribute("TestKit") == true then
		bind()
		return
	end
	local connection: RBXScriptConnection
	connection = player:GetAttributeChangedSignal("TestKit"):Connect(function()
		if player:GetAttribute("TestKit") == true then
			connection:Disconnect()
			bind()
		end
	end)
end

return TestKitController
