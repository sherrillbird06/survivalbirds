--!strict
-- Inventory and stash menu (brief §7.2). Holds the latest server snapshot for
-- the HUD, and runs the menu: Tab / I toggles it, Q / E switch tabs, F is the
-- item's main action (equip, unequip, use, take), G stores at a stash, X drops
-- crafting materials for anyone to take, and twice discards anything else. It runs in MenuController's menu mode (input sunk, cursor free,
-- world blurred). Every change is a request; the server answers with a new snapshot.

local ContextActionService = game:GetService("ContextActionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local StarterGui = game:GetService("StarterGui")

local Signal = require(ReplicatedStorage.Packages.Signal)

local Shared = ReplicatedStorage.Shared
local Types = require(Shared.Types)
local Net = require(Shared.Net)
local Items = require(Shared.Config.Items)
local DropRules = require(Shared.Util.DropRules)
local InputConfig = require(Shared.Config.Input)
local MenuController = require(script.Parent.MenuController)
local SoundController = require(script.Parent.SoundController)
local Panel = require(script.Panel)

type Item = Types.ItemInstance

local DISCARD_CONFIRM_SECONDS = 2
local DROP_COOLDOWN = 0.5 -- X rests after a drop, so a double tap can't drop the next stack too
local MENU = "Inventory"
local TABS = { "Weapons", "Gear", "Supplies", "Stash" }

local player = Players.LocalPlayer

local snapshot: Types.InventorySnapshot? = nil
-- item ids owned as of the last time the pack was closed: anything else is tagged NEW
local known: { [string]: boolean }? = nil
local isOpen = false
local stashMode = false
local tabIndex = 1
local selectedId: string? = nil
local discardArmedAt = -math.huge
local discardArmedId: string? = nil
local droppedAt = -math.huge
local panel: Panel.Panel? = nil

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
		return template.kind == "Gear" or template.kind == "Clothing"
	end
	return template.kind == "Ammo"
		or template.kind == "Consumable"
		or template.kind == "Material"
		or template.kind == "Quest"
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

-- X puts it on the ground for others rather than destroying it. The server decides again.
local function canDrop(item: Item): boolean
	return DropRules.refusal(item, isEquipped(item.id)) == nil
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
		canStore = stashMode
			and selected ~= nil
			and not stored
			and not isEquipped(selected.id)
			and not selected.issued,
		canDiscard = selected ~= nil and not stored and not isEquipped(selected.id) and not selected.issued,
		canDrop = selected ~= nil and not stored and canDrop(selected),
		discardArmed = selected ~= nil
			and discardArmedId == selected.id
			and os.clock() - discardArmedAt < DISCARD_CONFIRM_SECONDS,
		isEquipped = isEquipped,
		isNew = function(itemId: string): boolean
			return known ~= nil and not known[itemId]
		end,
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
	elseif os.clock() - droppedAt < DROP_COOLDOWN then
		return
	elseif not stored and canDrop(item) then
		droppedAt = os.clock()
		Net.DropItem:fireServer(item.id)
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
	Enum.KeyCode.ButtonY,
	Enum.KeyCode.ButtonB,
}

local function onMenuKey(key: Enum.KeyCode)
	if key == Enum.KeyCode.Q or key == Enum.KeyCode.ButtonL1 then
		setTab(tabIndex - 1)
	elseif key == Enum.KeyCode.E or key == Enum.KeyCode.ButtonR1 then
		setTab(tabIndex + 1)
	elseif key == Enum.KeyCode.F or key == Enum.KeyCode.ButtonA then
		act("Primary")
	elseif key == Enum.KeyCode.G or key == Enum.KeyCode.ButtonY then
		act("Store")
	elseif key == Enum.KeyCode.X or key == Enum.KeyCode.ButtonX then
		act("Discard")
	elseif key == Enum.KeyCode.ButtonB then
		InventoryController.close()
	end
end

function InventoryController.open(stash: boolean)
	if not MenuController.canOpen() then
		return -- main menu or customizer is up
	end
	stashMode = stash
	if isOpen then
		setTab(if stash then 4 else tabIndex)
		return
	end
	isOpen = true
	SoundController.play("Pack_Open") -- the bag comes off your back and opens
	tabIndex = if stash then 4 else math.min(tabIndex, #tabs())
	selectedId = nil
	MenuController.open(MENU, MENU_KEYS, onMenuKey, function()
		isOpen = false
		stashMode = false
		-- seen now: nothing in the pack is NEW next time
		if snapshot then
			known = table.clone(snapshot.seen)
		end
		if panel then
			panel.setVisible(false)
		end
	end)
	if panel then
		panel.setVisible(true)
	end
	render()
end

function InventoryController.close()
	MenuController.close(MENU)
end

function InventoryController.init()
	Net.InventorySnapshot:onClient(function(next: Types.InventorySnapshot)
		snapshot = next
		if known == nil then
			known = table.clone(next.seen) -- what you came in with isn't news
		end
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
		onAction = act,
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
end

return InventoryController
