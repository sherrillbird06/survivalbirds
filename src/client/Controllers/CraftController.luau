--!strict
-- Crafting (Config/Crafting, CraftingService): K opens what you can make here and now; the
-- workbench's prompt opens the same list with the bench recipes unlocked. Each row shows what it
-- takes against what's in your pack. Nothing is decided here: the server checks the bench, the
-- inputs and the room in your pack.

local CollectionService = game:GetService("CollectionService")
local ContextActionService = game:GetService("ContextActionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Net = require(Shared.Net)
local Theme = require(Shared.Config.Theme)
local Items = require(Shared.Config.Items)
local Crafting = require(Shared.Config.Crafting)
local InputConfig = require(Shared.Config.Input)
local MenuController = require(script.Parent.MenuController)
local InventoryController = require(script.Parent.InventoryController)

local MENU = "Craft"
local OPEN_KEY = Enum.KeyCode.K
local KEYS = { Enum.KeyCode.Escape, Enum.KeyCode.Backspace, Enum.KeyCode.ButtonB, OPEN_KEY }

local player = Players.LocalPlayer
local gui: ScreenGui? = nil
local list: ScrollingFrame? = nil
local header: TextLabel? = nil
local isOpen = false

local CraftController = { priority = 63 }

local function label(parent: Instance, text: string, size: number, bold: boolean?, color: Color3?): TextLabel
	local t = Instance.new("TextLabel")
	t.BackgroundTransparency = 1
	t.FontFace = if bold then Theme.FONT_BOLD else Theme.FONT
	t.Text = text
	t.TextSize = size
	t.TextColor3 = color or Theme.TEXT
	t.TextXAlignment = Enum.TextXAlignment.Left
	t.AutomaticSize = Enum.AutomaticSize.XY
	t.Size = UDim2.fromOffset(0, 0)
	t.Parent = parent
	return t
end

local function button(parent: Instance, text: string, width: number, enabled: boolean): TextButton
	local b = Instance.new("TextButton")
	b.AutoButtonColor = enabled
	b.BackgroundColor3 = if enabled then Color3.fromRGB(96, 84, 58) else Color3.fromRGB(50, 50, 50)
	b.BorderSizePixel = 0
	b.Size = UDim2.fromOffset(width, 28)
	b.FontFace = Theme.FONT_BOLD
	b.TextSize = 16
	b.TextColor3 = if enabled then Theme.TEXT else Theme.TEXT_DIM
	b.Text = text
	local stroke = Instance.new("UIStroke")
	stroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	stroke.Color = Theme.LINE
	stroke.Transparency = 0.7
	stroke.Parent = b
	b.Parent = parent
	return b
end

-- Near a workbench (the server checks again).
local function atBench(): boolean
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if root == nil then
		return false
	end
	for _, bench in CollectionService:GetTagged(Crafting.BENCH_TAG) do
		if bench:IsA("BasePart") and (bench.Position - root.Position).Magnitude <= Crafting.BENCH_REACH then
			return true
		end
	end
	return false
end

local function counts(): { [string]: number }
	local have: { [string]: number } = {}
	local snapshot = InventoryController.getSnapshot()
	if snapshot == nil then
		return have
	end
	local held: { [string]: boolean } = {}
	for _, id in snapshot.equipped do
		held[id] = true
	end
	for _, item in snapshot.inventory do
		if not held[item.id] then
			have[item.itemId] = (have[item.itemId] or 0) + (item.count or 1)
		end
	end
	return have
end

local function render()
	local scroller = list
	if scroller == nil then
		return
	end
	for _, child in scroller:GetChildren() do
		if child:IsA("GuiObject") then
			child:Destroy()
		end
	end
	local bench = atBench()
	if header then
		header.Text = if bench then "WORKBENCH" else "MAKE DO  ·  FIELD CRAFTING"
	end
	local have = counts()
	for order, recipe in Crafting.RECIPES do
		local parts = {}
		local enough = true
		for itemId, amount in recipe.inputs do
			local template = Items.get(itemId)
			local got = have[itemId] or 0
			enough = enough and got >= amount
			table.insert(parts, `{if template then template.displayName else itemId} {got}/{amount}`)
		end
		table.sort(parts)
		local usable = enough and (bench or not recipe.bench)
		local frame = Instance.new("Frame")
		frame.BackgroundColor3 = Color3.fromRGB(30, 30, 28)
		frame.BackgroundTransparency = if bench or not recipe.bench then 0.15 else 0.6
		frame.BorderSizePixel = 0
		local tall = if #recipe.description > 65 then 15 else 0 -- the description wraps
		frame.Size = UDim2.new(1, -8, 0, 62 + tall)
		frame.LayoutOrder = order
		local name = label(frame, recipe.name, 15, true, if usable then Theme.TEXT else Theme.TEXT_DIM)
		name.Position = UDim2.fromOffset(12, 6)
		local words = label(frame, recipe.description, 15, false, Theme.TEXT_DIM)
		words.Position = UDim2.fromOffset(12, 25)
		words.AutomaticSize = Enum.AutomaticSize.Y
		words.Size = UDim2.fromOffset(450, 0)
		words.TextWrapped = true
		words.TextYAlignment = Enum.TextYAlignment.Top
		local cost = label(
			frame,
			table.concat(parts, "  ·  ") .. (if recipe.bench and not bench then "   (BENCH)" else ""),
			12,
			true,
			if enough then Theme.ACCENT else Theme.TEXT_DIM
		)
		cost.Position = UDim2.fromOffset(12, 42 + tall)
		local b = button(frame, "MAKE", 76, usable)
		b.AnchorPoint = Vector2.new(1, 0.5)
		b.Position = UDim2.new(1, -12, 0.5, 0)
		b.Activated:Connect(function()
			if usable then
				Net.Craft:fireServer(recipe.id)
			end
		end)
		frame.Parent = scroller
	end
end

function CraftController.close()
	MenuController.close(MENU)
end

function CraftController.open()
	local opened = MenuController.open(MENU, KEYS, function()
		CraftController.close()
	end, function()
		isOpen = false
		if gui then
			gui.Enabled = false
		end
	end)
	if not opened then
		return
	end
	isOpen = true
	if gui then
		gui.Enabled = true
	end
	render()
end

local function build()
	local screen = Instance.new("ScreenGui")
	screen.Name = "AG_Craft"
	screen.IgnoreGuiInset = true
	screen.ResetOnSpawn = false
	screen.DisplayOrder = 14
	screen.Enabled = false

	local panel = Instance.new("Frame")
	panel.AnchorPoint = Vector2.new(0.5, 0.5)
	panel.Position = UDim2.fromScale(0.5, 0.5)
	panel.Size = UDim2.fromOffset(620, 560)
	panel.BackgroundColor3 = Color3.fromRGB(22, 21, 19)
	panel.BackgroundTransparency = 0.06
	panel.BorderSizePixel = 0
	local stroke = Instance.new("UIStroke")
	stroke.Color = Color3.fromRGB(150, 128, 90)
	stroke.Transparency = 0.4
	stroke.Parent = panel
	local scale = Instance.new("UIScale")
	scale.Parent = panel
	local function fit()
		local camera = Workspace.CurrentCamera
		local height = if camera then camera.ViewportSize.Y else 820
		scale.Scale = math.clamp(height / 820, 0.55, 1.2)
	end
	fit()
	if Workspace.CurrentCamera then
		Workspace.CurrentCamera:GetPropertyChangedSignal("ViewportSize"):Connect(fit)
	end
	panel.Parent = screen

	local title = label(panel, "", 20, true)
	title.Position = UDim2.fromOffset(20, 16)
	header = title
	local hint = label(panel, "K / ESC  close", 12, true, Theme.TEXT_DIM)
	hint.Position = UDim2.fromOffset(20, 46)

	local closeButton = button(panel, "X", 32, true)
	closeButton.AnchorPoint = Vector2.new(1, 0)
	closeButton.Position = UDim2.new(1, -12, 0, 12)
	closeButton.Activated:Connect(CraftController.close)

	local scroller = Instance.new("ScrollingFrame")
	scroller.BackgroundTransparency = 1
	scroller.BorderSizePixel = 0
	scroller.Position = UDim2.fromOffset(16, 74)
	scroller.Size = UDim2.new(1, -32, 1, -90)
	scroller.ScrollBarThickness = 4
	scroller.AutomaticCanvasSize = Enum.AutomaticSize.Y
	scroller.CanvasSize = UDim2.new()
	local layout = Instance.new("UIListLayout")
	layout.Padding = UDim.new(0, 6)
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.Parent = scroller
	scroller.Parent = panel
	list = scroller

	screen.Parent = player:WaitForChild("PlayerGui")
	gui = screen
end

function CraftController.init()
	Net.OpenCraft:onClient(function()
		CraftController.open()
	end)
end

function CraftController.start()
	build()
	InventoryController.Changed:Connect(function()
		if isOpen then
			render()
		end
	end)
	ContextActionService:BindActionAtPriority(
		"AG_CraftOpen",
		function(_, state: Enum.UserInputState): Enum.ContextActionResult
			if state == Enum.UserInputState.Begin and not isOpen then
				CraftController.open()
			end
			return Enum.ContextActionResult.Sink
		end,
		false,
		InputConfig.PRIORITY + 30,
		OPEN_KEY
	)
end

return CraftController
