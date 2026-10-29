--!strict
-- Inventory and stash menu (brief §7.2). Holds the latest server snapshot for
-- the HUD, and runs the menu: Tab / I toggles it, Q / E switch tabs, F is the
-- item's main action (equip, unequip, use, take), G stores at a stash, X twice
-- discards. While open, gameplay input is sunk, movement stops and the cursor
-- is free. Every change is a request; the server answers with a new snapshot.

local ContextActionService = game:GetService("ContextActionService")
local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local StarterGui = game:GetService("StarterGui")
local TweenService = game:GetService("TweenService")

local Signal = require(ReplicatedStorage.Packages.Signal)

local Shared = ReplicatedStorage.Shared
local Types = require(Shared.Types)
local Net = require(Shared.Net)
local Items = require(Shared.Config.Items)
local InputConfig = require(Shared.Config.Input)
local CameraController = require(script.Parent.CameraController)
local Panel = require(script.Panel)

type Item = Types.ItemInstance

local DISCARD_CONFIRM_SECONDS = 2
local BLUR_SIZE = 12
local TABS = { "Weapons", "Gear", "Supplies", "Stash" }

local player = Players.LocalPlayer

local snapshot: Types.InventorySnapshot? = nil
local isOpen = false
local stashMode = false
local tabIndex = 1
local selectedId: string? = nil
local discardArmedAt = -math.huge
local discardArmedId: string? = nil
local panel: Panel.Panel? = nil
local blur: BlurEffect? = nil

local InventoryController = {
	priority = 40,
	-- Fires (snapshot) after every server update.
	Changed = Signal.new(),
}

function InventoryController.getSnapshot(): Types.InventorySnapshot?
	return snapshot
end

function InventoryController.isOpen(): boolean
	return isOpen
end

-- The item equipped in a slot ("Primary", "Chest", ...), if any.
function InventoryController.getEquipped(slot: string): Item?
	local current = snapshot
	local itemId = current and current.equipped[slot]
	if current == nil or itemId == nil then
		return nil
	end
	for _, item in current.inventory do
		if item.id == itemId then
			return item
		end
	end
	return nil
end

local function isEquipped(itemId: string): boolean
	local current = snapshot
	if current == nil then
		return false
	end
	for _, equippedId in current.equipped do
		if equippedId == itemId then
			return true
		end
	end
	return false
end

local function tabs(): { string }
	return if stashMode then TABS else { TABS[1], TABS[2], TABS[3] }
end

local function inTab(item: Item, tab: string): boolean
	local template = Items.get(item.itemId)
	if template == nil then
		return false
	end
	if tab == "Weapons" then
		return template.kind == "Weapon"
	elseif tab == "Gear" then
		return template.kind == "Gear"
	end
	return template.kind == "Ammo" or template.kind == "Consumable" or template.kind == "Material"
end

-- Items shown in the current tab, already sorted for display.
local function visibleItems(): { Item }
	local current = snapshot
	if current == nil then
		return {}
	end
	local tab = tabs()[tabIndex]
	if tab == "Stash" then
		return Panel.sorted(current.stash, isEquipped)
	end
	local list = {}
	for _, item in current.inventory do
		if inTab(item, tab) then
			table.insert(list, item)
		end
	end
	return Panel.sorted(list, isEquipped)
end

local function findItem(itemId: string?): (Item?, boolean)
	local current = snapshot
	if current == nil or itemId == nil then
		return nil, false
	end
	for _, item in current.inventory do
		if item.id == itemId then
			return item, false
		end
	end
	for _, item in current.stash do
		if item.id == itemId then
			return item, true
		end
	end
	return nil, false
end

-- The F action for an item: "Take" from the stash, else equip / unequip / use.
local function primaryAction(item: Item, stored: boolean): Types.InventoryActionKind?
	if stored then
		return "Take"
	end
	local template = Items.get(item.itemId)
	if template == nil then
		return nil
	end
	if template.slot then
		return if isEquipped(item.id) then "Unequip" else "Equip"
	end
	return if template.use then "Use" else nil
end

local function render()
	local view = panel
	if view == nil or not isOpen then
		return
	end
	local items = visibleItems()
	local selected, stored = findItem(selectedId)
	if selected == nil or (stored ~= (tabs()[tabIndex] == "Stash")) or not table.find(items, selected) then
		selected = items[1]
		selectedId = if selected then selected.id else nil
		stored = tabs()[tabIndex] == "Stash"
	end
	view.render({
		snapshot = snapshot,
		tabs = tabs(),
		tabIndex = tabIndex,
		items = items,
		selected = selected,
		primary = if selected then primaryAction(selected, stored) else nil,
		canStore = stashMode and selected ~= nil and not stored and not isEquipped(selected.id),
		canDiscard = selected ~= nil and not stored and not isEquipped(selected.id),
		discardArmed = selected ~= nil
			and discardArmedId == selected.id
			and os.clock() - discardArmedAt < DISCARD_CONFIRM_SECONDS,
		isEquipped = isEquipped,
	})
end

local function request(action: Types.InventoryActionKind, item: Item)
	Net.InventoryAction:fireServer({ action = action, itemId = item.id })
end

local function act(kind: "Primary" | "Store" | "Discard")
	local item, stored = findItem(selectedId)
	if item == nil then
		return
	end
	if kind == "Primary" then
		local action: Types.InventoryActionKind? = primaryAction(item, stored)
		if action then
			request(action :: Types.InventoryActionKind, item)
		end
	elseif kind == "Store" then
		if stashMode and not stored and not isEquipped(item.id) then
			request("Store", item)
		end
	elseif not stored and not isEquipped(item.id) then
		if discardArmedId == item.id and os.clock() - discardArmedAt < DISCARD_CONFIRM_SECONDS then
			discardArmedId = nil
			request("Discard", item)
		else
			discardArmedId = item.id
			discardArmedAt = os.clock()
			render()
			task.delay(DISCARD_CONFIRM_SECONDS, render)
		end
	end
end

local function setTab(index: number)
	local count = #tabs()
	tabIndex = (index - 1) % count + 1
	selectedId = nil
	render()
end

local function setControlsEnabled(enabled: boolean)
	local playerScripts = player:FindFirstChild("PlayerScripts")
	local module = playerScripts and playerScripts:FindFirstChild("PlayerModule")
	if module == nil then
		return
	end
	local ok, controls = pcall(function()
		return (require :: any)(module):GetControls()
	end)
	if ok and controls then
		if enabled then
			controls:Enable()
		else
			controls:Disable()
		end
	end
end

-- The gameplay HUD hides behind the menu, as in TLOU2's backpack screen.
local function setHudVisible(visible: boolean)
	local playerGui = player:FindFirstChild("PlayerGui")
	local hud = playerGui and playerGui:FindFirstChild("AG_Hud")
	if hud and hud:IsA("ScreenGui") then
		hud.Enabled = visible
	end
end

local MENU_KEYS = {
	Enum.KeyCode.Q,
	Enum.KeyCode.E,
	Enum.KeyCode.F,
	Enum.KeyCode.G,
	Enum.KeyCode.X,
	Enum.KeyCode.ButtonL1,
	Enum.KeyCode.ButtonR1,
	Enum.KeyCode.ButtonA,
	Enum.KeyCode.ButtonX,
	Enum.KeyCode.ButtonB,
}

local function onMenuKey(_: string, state: Enum.UserInputState, input: InputObject): Enum.ContextActionResult
	if state ~= Enum.UserInputState.Begin then
		return Enum.ContextActionResult.Sink
	end
	local key = input.KeyCode
	if key == Enum.KeyCode.Q or key == Enum.KeyCode.ButtonL1 then
		setTab(tabIndex - 1)
	elseif key == Enum.KeyCode.E or key == Enum.KeyCode.ButtonR1 then
		setTab(tabIndex + 1)
	elseif key == Enum.KeyCode.F or key == Enum.KeyCode.ButtonA then
		act("Primary")
	elseif key == Enum.KeyCode.G then
		act("Store")
	elseif key == Enum.KeyCode.X or key == Enum.KeyCode.ButtonX then
		act("Discard")
	elseif key == Enum.KeyCode.ButtonB then
		InventoryController.close()
	end
	return Enum.ContextActionResult.Sink
end

-- Every gameplay key, so nothing fires, aims or crouches behind the menu.
local function gameplayKeys(): { InputConfig.Input }
	local list = {}
	for _, binding in InputConfig.BINDINGS do
		for _, key in binding.keys do
			table.insert(list, key)
		end
	end
	return list
end

function InventoryController.open(stash: boolean)
	stashMode = stash
	if isOpen then
		setTab(if stash then 4 else tabIndex)
		return
	end
	isOpen = true
	tabIndex = if stash then 4 else math.min(tabIndex, #tabs())
	selectedId = nil
	ContextActionService:BindActionAtPriority("AG_MenuSink", function(): Enum.ContextActionResult
		return Enum.ContextActionResult.Sink
	end, false, InputConfig.PRIORITY + 10, table.unpack(gameplayKeys()))
	ContextActionService:BindActionAtPriority(
		"AG_InventoryKeys",
		onMenuKey,
		false,
		InputConfig.PRIORITY + 20,
		table.unpack(MENU_KEYS)
	)
	CameraController.setMenuOpen(true)
	setControlsEnabled(false)
	ProximityPromptService.Enabled = false
	if blur then
		TweenService:Create(blur, TweenInfo.new(0.2), { Size = BLUR_SIZE }):Play()
	end
	setHudVisible(false)
	if panel then
		panel.setVisible(true)
	end
	render()
end

function InventoryController.close()
	if not isOpen then
		return
	end
	isOpen = false
	stashMode = false
	ContextActionService:UnbindAction("AG_MenuSink")
	ContextActionService:UnbindAction("AG_InventoryKeys")
	CameraController.setMenuOpen(false)
	setControlsEnabled(true)
	ProximityPromptService.Enabled = true
	if blur then
		TweenService:Create(blur, TweenInfo.new(0.15), { Size = 0 }):Play()
	end
	setHudVisible(true)
	if panel then
		panel.setVisible(false)
	end
end

function InventoryController.init()
	Net.InventorySnapshot:onClient(function(next: Types.InventorySnapshot)
		snapshot = next
		if isOpen and stashMode and not next.atStash then
			stashMode = false -- walked away from the stash
			tabIndex = math.min(tabIndex, #tabs())
		end
		render()
		InventoryController.Changed:Fire(next)
	end)
	Net.OpenInventory:onClient(function(mode: string)
		InventoryController.open(mode == "Stash")
	end)
end

function InventoryController.start()
	-- Tab is the inventory key, so the Roblox player list (also on Tab) is turned off.
	StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.PlayerList, false)

	local effect = Instance.new("BlurEffect")
	effect.Name = "AG_MenuBlur"
	effect.Size = 0
	effect.Parent = Lighting
	blur = effect

	panel = Panel.mount(player:WaitForChild("PlayerGui"), {
		onSelect = function(item: Item)
			-- loadout rows can point at an item outside the current tab
			local _, stored = findItem(item.id)
			for index, tab in tabs() do
				if if stored then tab == "Stash" else (tab ~= "Stash" and inTab(item, tab)) then
					tabIndex = index
					break
				end
			end
			selectedId = item.id
			render()
		end,
		onTab = setTab,
		onClose = InventoryController.close,
	})

	ContextActionService:BindActionAtPriority(
		"AG_InventoryToggle",
		function(_: string, state: Enum.UserInputState): Enum.ContextActionResult
			if state == Enum.UserInputState.Begin then
				if isOpen then
					InventoryController.close()
				else
					InventoryController.open(false)
				end
			end
			return Enum.ContextActionResult.Sink
		end,
		false,
		InputConfig.PRIORITY + 30,
		Enum.KeyCode.Tab,
		Enum.KeyCode.I,
		Enum.KeyCode.ButtonSelect
	)

	player.CharacterAdded:Connect(function()
		InventoryController.close()
	end)
end

return InventoryController
