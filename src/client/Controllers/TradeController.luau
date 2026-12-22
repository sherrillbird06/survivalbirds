--!strict
-- Trading with other players in the Undercroft (TradeService). While you're down there, every
-- other player has a "Trade" prompt; asking sends them a request they can take or turn down. The
-- trade window: the crafting materials in your pack on the left (Util/DropRules; click to put a
-- stack on the table), the two tables in the middle (click yours to take a thing back), and
-- READY. Both ready and the server swaps everything at once; any change takes the readies down.
-- On a controller the D-pad moves a highlight (Util/TradeCursor), A presses it and B calls the
-- trade off; on the request popup A takes it and B turns it down.

local ContextActionService = game:GetService("ContextActionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Net = require(Shared.Net)
local Types = require(Shared.Types)
local Theme = require(Shared.Config.Theme)
local InputConfig = require(Shared.Config.Input)
local Items = require(Shared.Config.Items)
local DropRules = require(Shared.Util.DropRules)
local TradeCursor = require(Shared.Util.TradeCursor)
local MenuController = require(script.Parent.MenuController)
local InventoryController = require(script.Parent.InventoryController)

local MENU = "Trade"
local MOVES: { [Enum.KeyCode]: TradeCursor.Direction } = {
	[Enum.KeyCode.DPadUp] = "Up",
	[Enum.KeyCode.DPadDown] = "Down",
	[Enum.KeyCode.DPadLeft] = "Left",
	[Enum.KeyCode.DPadRight] = "Right",
}
local KEYS = {
	Enum.KeyCode.Escape,
	Enum.KeyCode.Backspace,
	Enum.KeyCode.ButtonB,
	Enum.KeyCode.ButtonA,
	Enum.KeyCode.DPadUp,
	Enum.KeyCode.DPadDown,
	Enum.KeyCode.DPadLeft,
	Enum.KeyCode.DPadRight,
}
local ROW_HEIGHT = 46
local ROW_GAP = 4
local REQUEST_ACTION = "AG_TradeRequest"
local REQUEST_SHOWN = 18 -- seconds; the server forgets a request at 20
local REQUEST_GRACE = 0.4 -- a jump or crouch pressed just as the popup appears doesn't answer it

local player = Players.LocalPlayer
local gui: ScreenGui? = nil
local packList: ScrollingFrame? = nil
local mineList: ScrollingFrame? = nil
local theirsList: ScrollingFrame? = nil
local titleLabel: TextLabel? = nil
local statusLabel: TextLabel? = nil
local readyButton: TextButton? = nil
local requestFrame: Frame? = nil
local requestLabel: TextLabel? = nil
local requestCount = 0 -- which request the popup shows, so an older one's timer leaves it alone
local cursor: TradeCursor.Cursor = { list = "Pack", row = 1 }
local cursorShown = false
local highlight: UIStroke? = nil
local rowActions: { [Instance]: () -> () } = {} -- what pressing each row does
local padIcons: { ImageLabel } = {}
local state: Types.TradeEvent? = nil
local prompts: { [Model]: ProximityPrompt } = {}

local TradeController = { priority = 63 }

local function text(parent: Instance, value: string, size: number, bold: boolean?, color: Color3?): TextLabel
	local t = Instance.new("TextLabel")
	t.BackgroundTransparency = 1
	t.FontFace = if bold then Theme.FONT_BOLD else Theme.FONT
	t.Text = value
	t.TextSize = size
	t.TextColor3 = color or Theme.TEXT
	t.TextXAlignment = Enum.TextXAlignment.Left
	t.AutomaticSize = Enum.AutomaticSize.XY
	t.Size = UDim2.fromOffset(0, 0)
	t.Parent = parent
	return t
end

local function button(parent: Instance, value: string, size: UDim2): TextButton
	local b = Instance.new("TextButton")
	b.BackgroundColor3 = Color3.fromRGB(96, 84, 58)
	b.BorderSizePixel = 0
	b.Size = size
	b.FontFace = Theme.FONT_BOLD
	b.TextSize = 16
	b.TextColor3 = Theme.TEXT
	b.Text = value
	b.Parent = parent
	return b
end

local function onPad(): boolean
	return UserInputService.PreferredInput == Enum.PreferredInput.Gamepad
end

-- The controller button that presses `b`, shown on it only while a controller is in use.
local function padIcon(b: TextButton, key: Enum.KeyCode)
	local icon = Instance.new("ImageLabel")
	icon.Name = "PadIcon"
	icon.BackgroundTransparency = 1
	icon.AnchorPoint = Vector2.new(0, 0.5)
	icon.Position = UDim2.new(0, 6, 0.5, 0)
	icon.Size = UDim2.fromOffset(18, 18)
	icon.Image = UserInputService:GetImageForKeyCode(key)
	icon.Visible = onPad()
	icon.Parent = b
	table.insert(padIcons, icon)
end

local function column(parent: Instance, title: string, x: number, width: number): ScrollingFrame
	local head = text(parent, title, 13, true, Theme.TEXT_DIM)
	head.Position = UDim2.fromOffset(x, 70)
	local scroller = Instance.new("ScrollingFrame")
	scroller.BackgroundColor3 = Color3.fromRGB(16, 16, 15)
	scroller.BackgroundTransparency = 0.2
	scroller.BorderSizePixel = 0
	scroller.Position = UDim2.fromOffset(x, 92)
	scroller.Size = UDim2.fromOffset(width, 366)
	scroller.ScrollBarThickness = 4
	scroller.AutomaticCanvasSize = Enum.AutomaticSize.Y
	scroller.CanvasSize = UDim2.new()
	local layout = Instance.new("UIListLayout")
	layout.Padding = UDim.new(0, ROW_GAP)
	layout.Parent = scroller
	scroller.Parent = parent
	return scroller
end

local function line(list: ScrollingFrame, label: string, detail: string, onClick: (() -> ())?)
	local b = Instance.new("TextButton")
	b.AutoButtonColor = onClick ~= nil
	b.BackgroundColor3 = Color3.fromRGB(34, 33, 30)
	b.BorderSizePixel = 0
	b.Size = UDim2.new(1, -6, 0, ROW_HEIGHT)
	b.Text = ""
	local name = text(b, label, 15, true)
	name.Position = UDim2.fromOffset(8, 4)
	local sub = text(b, detail, 15, false, Theme.TEXT_DIM)
	sub.Position = UDim2.fromOffset(8, 23)
	if onClick then
		b.Activated:Connect(onClick)
		rowActions[b] = onClick
	end
	b.Parent = list
end

local function clear(list: ScrollingFrame?)
	if list then
		for _, child in list:GetChildren() do
			if child:IsA("GuiObject") then
				child:Destroy()
			end
		end
	end
end

local function rows(list: ScrollingFrame?): { TextButton }
	local found = {}
	if list then
		for _, child in list:GetChildren() do
			if child:IsA("TextButton") then
				table.insert(found, child)
			end
		end
	end
	return found
end

local function counts(): TradeCursor.Counts
	return { Pack = #rows(packList), Mine = #rows(mineList), Theirs = #rows(theirsList) }
end

local function cursorList(): ScrollingFrame?
	if cursor.list == "Pack" then
		return packList
	elseif cursor.list == "Mine" then
		return mineList
	elseif cursor.list == "Theirs" then
		return theirsList
	end
	return nil
end

local function cursorButton(): TextButton?
	local list = cursorList()
	return if list then rows(list)[cursor.row] else readyButton
end

-- Outlines the button the controller is on and scrolls its row into view.
local function drawCursor()
	local stroke = highlight
	if stroke == nil then
		return
	end
	stroke.Parent = if cursorShown then cursorButton() else nil
	local list = cursorList()
	if cursorShown and list then
		-- CanvasPosition is in screen pixels, after the window's UIScale
		local scale = list.AbsoluteSize.Y / list.Size.Y.Offset
		local top = (cursor.row - 1) * (ROW_HEIGHT + ROW_GAP) * scale
		local seen = list.CanvasPosition.Y
		local height = list.AbsoluteSize.Y
		if top < seen then
			list.CanvasPosition = Vector2.new(0, top)
		elseif top + ROW_HEIGHT * scale > seen + height then
			list.CanvasPosition = Vector2.new(0, top + ROW_HEIGHT * scale - height)
		end
	end
end

local function toggleReady()
	Net.TradeAction:fireServer({ action = "Ready", ready = not (state and state.myReady) })
end

local function hideRequest()
	requestCount += 1
	ContextActionService:UnbindAction(REQUEST_ACTION)
	if requestFrame then
		requestFrame.Visible = false
	end
end

local function answerRequest(action: "Accept" | "Decline")
	hideRequest()
	Net.TradeAction:fireServer({ action = action })
end

local function showRequest(partner: string)
	local frame, label = requestFrame, requestLabel
	if frame == nil or label == nil then
		return
	end
	hideRequest()
	label.Text = `{partner} wants to trade`
	frame.Visible = true
	local this = requestCount
	task.delay(REQUEST_GRACE, function()
		if this ~= requestCount then
			return
		end
		-- over the gameplay keys, under a menu's: an open menu keeps its own A and B
		ContextActionService:BindActionAtPriority(
			REQUEST_ACTION,
			function(_: string, inputState: Enum.UserInputState, input: InputObject): Enum.ContextActionResult
				if inputState ~= Enum.UserInputState.Begin then
					return Enum.ContextActionResult.Pass -- letting go of a jump or crouch begun before
				end
				answerRequest(if input.KeyCode == Enum.KeyCode.ButtonA then "Accept" else "Decline")
				return Enum.ContextActionResult.Sink
			end,
			false,
			InputConfig.PRIORITY + 5,
			Enum.KeyCode.ButtonA,
			Enum.KeyCode.ButtonB
		)
	end)
	task.delay(REQUEST_SHOWN, function()
		if this == requestCount then
			hideRequest()
		end
	end)
end

local function render()
	local current = state
	local pack, mine, theirs = packList, mineList, theirsList
	if current == nil or pack == nil or mine == nil or theirs == nil then
		return
	end
	if highlight then
		highlight.Parent = nil -- its row is about to go
	end
	table.clear(rowActions)
	clear(pack)
	clear(mine)
	clear(theirs)
	if titleLabel then
		titleLabel.Text = `TRADING WITH {string.upper(current.partner or "?")}`
	end
	local onTable: { [string]: boolean } = {}
	local giving: { Types.TradeLine } = current.mine or {}
	for _, entry in giving do
		onTable[entry.id] = true
		line(
			mine,
			`{entry.name}{if entry.count > 1 then ` x{entry.count}` else ""}`,
			`{entry.rarity}  ·  click to take back`,
			function()
				Net.TradeAction:fireServer({ action = "Remove", itemId = entry.id })
			end
		)
	end
	local getting: { Types.TradeLine } = current.theirs or {}
	for _, entry in getting do
		line(theirs, `{entry.name}{if entry.count > 1 then ` x{entry.count}` else ""}`, entry.rarity, nil)
	end
	local snapshot = InventoryController.getSnapshot()
	if snapshot then
		local worn: { [string]: boolean } = {}
		for _, id in snapshot.equipped do
			worn[id] = true
		end
		for _, item in snapshot.inventory do
			local template = Items.get(item.itemId)
			local offerable = DropRules.tradeRefusal(item, worn[item.id] == true) == nil
			if template and offerable and not onTable[item.id] and not item.contaminated then
				local count = item.count or 1
				line(
					pack,
					`{template.displayName}{if count > 1 then ` x{count}` else ""}`,
					`{item.rarity}  ·  click to offer`,
					function()
						Net.TradeAction:fireServer({ action = "Offer", itemId = item.id, count = count })
					end
				)
			end
		end
	end
	if readyButton then
		readyButton.Text = if current.myReady then "READY ✓ (click to undo)" else "READY"
		readyButton.BackgroundColor3 = if current.myReady
			then Color3.fromRGB(70, 110, 70)
			else Color3.fromRGB(96, 84, 58)
	end
	if statusLabel then
		statusLabel.Text = if current.theirReady
			then `{current.partner} is ready`
			else `{current.partner} is not ready yet`
		statusLabel.TextColor3 = if current.theirReady then Color3.fromRGB(150, 210, 150) else Theme.TEXT_DIM
	end
	cursor = TradeCursor.settle(cursor, counts())
	drawCursor()
end

local function close(sendCancel: boolean)
	if sendCancel and state then
		Net.TradeAction:fireServer({ action = "Cancel" })
	end
	MenuController.close(MENU)
end

local function onKey(key: Enum.KeyCode)
	local direction: TradeCursor.Direction? = MOVES[key]
	if direction then
		-- the first press only shows where you are, if the highlight wasn't up yet
		if cursorShown then
			cursor = TradeCursor.move(cursor, counts(), direction)
		end
		cursorShown = true
		drawCursor()
	elseif key == Enum.KeyCode.ButtonA then
		local target = if cursorShown then cursorButton() else nil
		if target and target == readyButton then
			toggleReady()
		elseif target and rowActions[target] then
			rowActions[target]()
		end
	else
		close(true)
	end
end

local function open()
	if MenuController.current() == MENU then
		render()
		return
	end
	hideRequest()
	cursor = { list = "Pack", row = 1 }
	cursorShown = onPad()
	local opened = MenuController.open(MENU, KEYS, onKey, function()
		if gui then
			gui.Enabled = false
		end
		if state then
			Net.TradeAction:fireServer({ action = "Cancel" })
			state = nil
		end
	end)
	if opened and gui then
		gui.Enabled = true
		render()
	end
end

local function onEvent(event: Types.TradeEvent)
	if event.kind == "Request" then
		showRequest(event.partner or "Someone")
	elseif event.kind == "State" then
		state = event
		open()
	elseif event.kind == "Done" or event.kind == "Cancelled" then
		state = nil
		close(false)
	end
end

local function build()
	local screen = Instance.new("ScreenGui")
	screen.Name = "AG_Trade"
	screen.IgnoreGuiInset = true
	screen.ResetOnSpawn = false
	screen.DisplayOrder = 14
	screen.Enabled = false
	local panel = Instance.new("Frame")
	panel.AnchorPoint = Vector2.new(0.5, 0.5)
	panel.Position = UDim2.fromScale(0.5, 0.5)
	panel.Size = UDim2.fromOffset(820, 520)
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
		scale.Scale = math.clamp((if camera then camera.ViewportSize.Y else 820) / 820, 0.55, 1.2)
	end
	fit()
	if Workspace.CurrentCamera then
		Workspace.CurrentCamera:GetPropertyChangedSignal("ViewportSize"):Connect(fit)
	end
	panel.Parent = screen

	local title = text(panel, "", 20, true)
	title.Position = UDim2.fromOffset(20, 18)
	titleLabel = title
	packList = column(panel, "YOUR MATERIALS", 20, 250)
	mineList = column(panel, "YOU GIVE", 290, 250)
	theirsList = column(panel, "YOU GET", 560, 240)

	local ready = button(panel, "READY", UDim2.fromOffset(250, 34))
	ready.Position = UDim2.fromOffset(290, 470)
	ready.Activated:Connect(toggleReady)
	readyButton = ready
	local cancel = button(panel, "CANCEL", UDim2.fromOffset(110, 34))
	cancel.BackgroundColor3 = Color3.fromRGB(110, 50, 44)
	cancel.Position = UDim2.fromOffset(20, 470)
	padIcon(cancel, Enum.KeyCode.ButtonB)
	cancel.Activated:Connect(function()
		close(true)
	end)
	local status = text(panel, "", 13, true, Theme.TEXT_DIM)
	status.Position = UDim2.fromOffset(560, 478)
	statusLabel = status
	local outline = Instance.new("UIStroke")
	outline.Color = Theme.ACCENT
	outline.Thickness = 2
	outline.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	outline.BorderStrokePosition = Enum.BorderStrokePosition.Inner -- the lists clip anything outside
	highlight = outline
	screen.Parent = player:WaitForChild("PlayerGui")
	gui = screen

	-- the request popup, top centre, outside the trade window
	local popupGui = Instance.new("ScreenGui")
	popupGui.Name = "AG_TradeRequest"
	popupGui.ResetOnSpawn = false
	popupGui.DisplayOrder = 16
	local popup = Instance.new("Frame")
	popup.AnchorPoint = Vector2.new(0.5, 0)
	popup.Position = UDim2.new(0.5, 0, 0, 90)
	popup.Size = UDim2.fromOffset(360, 84)
	popup.BackgroundColor3 = Color3.fromRGB(22, 21, 19)
	popup.BorderSizePixel = 0
	popup.Visible = false
	local popupText = text(popup, "", 15, true)
	popupText.Position = UDim2.fromOffset(16, 12)
	requestLabel = popupText
	local accept = button(popup, "TRADE", UDim2.fromOffset(150, 30))
	accept.Position = UDim2.fromOffset(16, 44)
	padIcon(accept, Enum.KeyCode.ButtonA)
	accept.Activated:Connect(function()
		answerRequest("Accept")
	end)
	local decline = button(popup, "NO THANKS", UDim2.fromOffset(150, 30))
	decline.BackgroundColor3 = Color3.fromRGB(70, 66, 60)
	decline.Position = UDim2.fromOffset(190, 44)
	padIcon(decline, Enum.KeyCode.ButtonB)
	decline.Activated:Connect(function()
		answerRequest("Decline")
	end)
	popup.Parent = popupGui
	requestFrame = popup
	popupGui.Parent = player:WaitForChild("PlayerGui")
end

-- A "Trade" prompt on every other player while you're both in the Undercroft (clean air).
local function updatePrompts()
	local me = player.Character
	local here = me ~= nil and me:GetAttribute("CleanAir") == true
	for _, other in Players:GetPlayers() do
		local character = other.Character
		if other ~= player and character then
			local root = character:FindFirstChild("HumanoidRootPart")
			local prompt: ProximityPrompt? = prompts[character]
			if prompt == nil and root then
				local made = Instance.new("ProximityPrompt")
				made.Style = Enum.ProximityPromptStyle.Custom -- drawn by HudController/Prompts
				made.ActionText = "Trade"
				made.ObjectText = other.DisplayName
				made.KeyboardKeyCode = Enum.KeyCode.G
				made.GamepadKeyCode = Enum.KeyCode.DPadUp -- X is dive roll
				made.HoldDuration = 0.3
				made.MaxActivationDistance = 10
				made.RequiresLineOfSight = false
				made.Triggered:Connect(function()
					Net.TradeAction:fireServer({ action = "Request", target = other.UserId })
				end)
				made.Parent = root
				prompts[character] = made
				prompt = made
			end
			if prompt then
				prompt.Enabled = here and character:GetAttribute("CleanAir") == true
			end
		end
	end
	for character, prompt in prompts do
		if character.Parent == nil then
			prompt:Destroy()
			prompts[character] = nil
		end
	end
end

function TradeController.init()
	Net.TradeEvent:onClient(onEvent)
end

function TradeController.start()
	build()
	-- picking up a controller shows the highlight and its buttons; the mouse puts them away
	UserInputService:GetPropertyChangedSignal("PreferredInput"):Connect(function()
		for _, icon in padIcons do
			icon.Visible = onPad()
		end
		cursorShown = onPad()
		drawCursor()
	end)
	InventoryController.Changed:Connect(function()
		if state then
			render()
		end
	end)
	local elapsed = 0
	local function profiledTrade(dt: number)
		elapsed += dt
		if elapsed >= 0.5 then
			elapsed = 0
			updatePrompts()
		end
	end
	RunService.Heartbeat:Connect(function(dt: number)
		debug.profilebegin("AG_Trade")
		profiledTrade(dt)
		debug.profileend()
	end)
end

return TradeController
