--!strict
-- A trader's shop in the Undercroft (Config/Traders, TraderService): opened when you talk to one.
-- BUY lists what they sell with the price; SELL lists what's in your pack that they'll take and
-- what they'll pay (things in your hands or on your back aren't listed). Your scrip is at the top.
-- Prices here are only shown; the server settles every sale.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Net = require(Shared.Net)
local Theme = require(Shared.Config.Theme)
local Items = require(Shared.Config.Items)
local Traders = require(Shared.Config.Traders)
local MenuController = require(script.Parent.MenuController)
local ProfileController = require(script.Parent.ProfileController)
local InventoryController = require(script.Parent.InventoryController)

local MENU = "Trader"
local KEYS = { Enum.KeyCode.Escape, Enum.KeyCode.Backspace, Enum.KeyCode.ButtonB, Enum.KeyCode.Tab }

local player = Players.LocalPlayer
local gui: ScreenGui? = nil
local list: ScrollingFrame? = nil
local header: TextLabel? = nil
local greeting: TextLabel? = nil
local wallet: TextLabel? = nil
local tabButtons: { [string]: TextButton } = {}
local current: Traders.Trader? = nil
local tab = "Buy"

local TraderController = { priority = 62 }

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

local function row(
	order: number,
	title: string,
	detail: string,
	price: string,
	action: string,
	enabled: boolean,
	onClick: () -> ()
)
	local frame = Instance.new("Frame")
	frame.BackgroundColor3 = Color3.fromRGB(30, 30, 28)
	frame.BackgroundTransparency = 0.15
	frame.BorderSizePixel = 0
	-- long descriptions wrap to three lines, short of the price
	frame.Size = UDim2.new(1, -8, 0, if #detail > 55 then 74 else 46)
	frame.LayoutOrder = order
	local name = label(frame, title, 15, true)
	name.Position = UDim2.fromOffset(12, 6)
	local sub = label(frame, detail, 15, false, Theme.TEXT_DIM)
	sub.Position = UDim2.fromOffset(12, 25)
	sub.AutomaticSize = Enum.AutomaticSize.Y
	sub.Size = UDim2.fromOffset(370, 0)
	sub.TextWrapped = true
	sub.TextYAlignment = Enum.TextYAlignment.Top
	local cost = label(frame, price, 15, true, Theme.ACCENT)
	cost.AnchorPoint = Vector2.new(1, 0)
	cost.Position = UDim2.new(1, -110, 0, 13)
	local b = button(frame, action, 86, enabled)
	b.AnchorPoint = Vector2.new(1, 0.5)
	b.Position = UDim2.new(1, -12, 0.5, 0)
	b.Activated:Connect(function()
		if enabled then
			onClick()
		end
	end)
	frame.Parent = list
end

local function render()
	local trader = current
	local scroller = list
	if trader == nil or scroller == nil then
		return
	end
	for _, child in scroller:GetChildren() do
		if child:IsA("GuiObject") then
			child:Destroy()
		end
	end
	local profile = ProfileController.get()
	local scrip = if profile then profile.currency.scrip else 0
	if header then
		header.Text = `{string.upper(trader.name)}  ·  {string.upper(trader.title)}`
	end
	if greeting then
		greeting.Text = `"{trader.greeting}"`
	end
	if wallet then
		wallet.Text = `{scrip} SCRIP`
	end
	for name, b in tabButtons do
		b.TextColor3 = if name == tab then Theme.ACCENT else Theme.TEXT_DIM
		b.Visible = name == "Buy" and #trader.sells > 0 or name == "Sell" and trader.buys
	end
	if tab == "Buy" then
		for index, offer in trader.sells do
			local template = Items.get(offer.item)
			if template then
				local count = offer.count or 1
				local title = template.displayName .. (if count > 1 then `  x{count}` else "")
				local detail = if offer.rarity
					then `{offer.rarity}  ·  {template.description}`
					else template.description
				row(index, title, detail, `{offer.price}`, "BUY", scrip >= offer.price, function()
					Net.TraderAction:fireServer({ traderId = trader.id, action = "Buy", index = index })
				end)
			end
		end
	else
		local snapshot = InventoryController.getSnapshot()
		if snapshot == nil then
			return
		end
		local held: { [string]: boolean } = {}
		for _, id in snapshot.equipped do
			held[id] = true
		end
		local order = 0
		for _, item in snapshot.inventory do
			local template = Items.get(item.itemId)
			if template and not held[item.id] then
				local count = item.count or 1
				local price = Traders.sellPrice(template.id, template.kind, item.rarity, count)
				if price then
					order += 1
					local title = template.displayName .. (if count > 1 then `  x{count}` else "")
					local detail = if template.kind == "Weapon" or template.kind == "Gear"
						then `{item.rarity}  ·  gear score {item.level}`
						elseif template.kind == "Clothing" then `{item.rarity}  ·  clothing`
						else template.kind
					row(order, title, detail, `+{price}`, "SELL", true, function()
						Net.TraderAction:fireServer({
							traderId = trader.id,
							action = "Sell",
							itemId = item.id,
							count = count,
						})
					end)
				end
			end
		end
		if order == 0 then
			local none = label(
				scroller,
				"Nothing in your pack they'll buy. (Take things off to sell them.)",
				13,
				false,
				Theme.TEXT_DIM
			)
			none.LayoutOrder = 1
		end
	end
end

local function close()
	MenuController.close(MENU)
end

local function onKey(key: Enum.KeyCode)
	if key == Enum.KeyCode.Tab then
		tab = if tab == "Buy" then "Sell" else "Buy"
		render()
	else
		close()
	end
end

function TraderController.open(traderId: string)
	local trader = Traders.get(traderId)
	if trader == nil then
		return
	end
	local opened = MenuController.open(MENU, KEYS, onKey, function()
		current = nil
		if gui then
			gui.Enabled = false
		end
	end)
	if not opened then
		return
	end
	current = trader
	tab = if #trader.sells > 0 then "Buy" else "Sell"
	if gui then
		gui.Enabled = true
	end
	render()
end

local function build()
	local screen = Instance.new("ScreenGui")
	screen.Name = "AG_Trader"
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
	local words = label(panel, "", 15, false, Theme.TEXT_DIM)
	words.Position = UDim2.fromOffset(20, 46)
	words.AutomaticSize = Enum.AutomaticSize.Y
	words.Size = UDim2.fromOffset(440, 0)
	words.TextWrapped = true
	greeting = words
	local money = label(panel, "", 18, true, Theme.ACCENT)
	money.AnchorPoint = Vector2.new(1, 0)
	money.Position = UDim2.new(1, -60, 0, 16)
	wallet = money

	local closeButton = button(panel, "X", 32, true)
	closeButton.AnchorPoint = Vector2.new(1, 0)
	closeButton.Position = UDim2.new(1, -12, 0, 12)
	closeButton.Activated:Connect(close)

	for i, name in { "Buy", "Sell" } do
		local b = Instance.new("TextButton")
		b.BackgroundTransparency = 1
		b.Size = UDim2.fromOffset(80, 26)
		b.Position = UDim2.fromOffset(20 + (i - 1) * 90, 86)
		b.FontFace = Theme.FONT_BOLD
		b.TextSize = 16
		b.Text = string.upper(name)
		b.TextXAlignment = Enum.TextXAlignment.Left
		b.Activated:Connect(function()
			tab = name
			render()
		end)
		b.Parent = panel
		tabButtons[name] = b
	end
	local hint = label(panel, "TAB  switch     ESC  leave", 12, true, Theme.TEXT_DIM)
	hint.AnchorPoint = Vector2.new(1, 0)
	hint.Position = UDim2.new(1, -20, 0, 92)

	local scroller = Instance.new("ScrollingFrame")
	scroller.BackgroundTransparency = 1
	scroller.BorderSizePixel = 0
	scroller.Position = UDim2.fromOffset(16, 122)
	scroller.Size = UDim2.new(1, -32, 1, -138)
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

function TraderController.init()
	Net.OpenTrader:onClient(function(traderId: string)
		TraderController.open(traderId)
	end)
end

function TraderController.start()
	build()
	ProfileController.Changed:Connect(function()
		if current then
			render()
		end
	end)
	InventoryController.Changed:Connect(function()
		if current then
			render()
		end
	end)
end

return TraderController
