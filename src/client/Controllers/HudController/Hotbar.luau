--!strict
-- Bottom-center hotbar: V (unarmed) and the weapon slots, with the held slot outlined in the
-- accent color. Slots 1 and 2 show the equipped Primary and Sidearm items, named
-- in their rarity color.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Shared = ReplicatedStorage.Shared
local Theme = require(Shared.Config.Theme)
local Items = require(Shared.Config.Items)
local Rarities = require(Shared.Config.Rarities)
local Weapons = require(Shared.Config.Weapons)
local InputConfig = require(Shared.Config.Input)
local Motion = require(Shared.Util.Motion)
local InputController = require(script.Parent.Parent.InputController)
local WeaponController = require(script.Parent.Parent.WeaponController)
local InventoryController = require(script.Parent.Parent.InventoryController)
local Style = require(script.Parent.Style)

local KEY_LABELS = { "V", "1", "2", "3", "4", "5", "6", "7", "8", "9" }

-- the key each slot is drawn with, for tapping a slot
local SLOT_KEYS: { [number]: Enum.KeyCode } = {}
for keyCode, slot in InputConfig.HOTBAR_SLOTS do
	SLOT_KEYS[slot] = keyCode
end

local Hotbar = {}

function Hotbar.mount(gui: ScreenGui): ((dt: number) -> ())?
	local bar = Instance.new("Frame")
	bar.Name = "Hotbar"
	bar.AnchorPoint = Vector2.new(0.5, 1)
	bar.Position = UDim2.new(0.5, 0, 1, -Style.BOTTOM_MARGIN)
	bar.Size = UDim2.fromOffset(Style.HOTBAR_WIDTH, Style.SLOT_SIZE.Y)
	bar.BackgroundTransparency = 1
	bar.Parent = gui

	local strokes: { [number]: UIStroke } = {}
	local frames: { [number]: Frame } = {}
	local names: { [number]: TextLabel } = {}
	for index = 1, Style.SLOT_COUNT do
		local key = KEY_LABELS[index]
		local slot = index - 1
		local frame = Style.panel(bar, UDim2.fromOffset(Style.SLOT_SIZE.X, Style.SLOT_SIZE.Y))
		frame.Name = `Slot{slot}`
		frame.Position = UDim2.fromOffset((index - 1) * (Style.SLOT_SIZE.X + Style.SLOT_GAP), 0)

		local keyLabel = Style.label(frame, key, 14, true)
		keyLabel.Position = UDim2.fromOffset(4, 2)
		keyLabel.TextColor3 = Theme.TEXT_DIM

		local nameLabel = Style.label(frame, if slot == 0 then "UNARMED" else "", 12)
		nameLabel.AutomaticSize = Enum.AutomaticSize.None
		nameLabel.AnchorPoint = Vector2.new(0, 1)
		nameLabel.Position = UDim2.new(0, 4, 1, -3)
		nameLabel.Size = UDim2.new(1, -8, 0, 12)
		nameLabel.TextXAlignment = Enum.TextXAlignment.Left
		nameLabel.TextTruncate = Enum.TextTruncate.AtEnd
		names[slot] = nameLabel

		strokes[slot] = frame:FindFirstChildOfClass("UIStroke") :: UIStroke
		frames[slot] = frame

		-- tap a slot to draw it, as if its key were pressed. Touch screens only: with a mouse
		-- these would swap weapons whenever a shot was fired with the cursor over the bar.
		if UserInputService.TouchEnabled then
			local tap = Instance.new("TextButton")
			tap.Name = "Tap"
			tap.Text = ""
			tap.BackgroundTransparency = 1
			tap.Size = UDim2.fromScale(1, 1)
			tap.Parent = frame
			tap.Activated:Connect(function()
				local keyCode = SLOT_KEYS[slot]
				if keyCode then
					InputController.press("Hotbar", true, keyCode)
					InputController.press("Hotbar", false, keyCode)
				end
			end)
		end
	end

	-- weapon id drawn from each hotbar slot, from the equipped items
	local slotWeapons: { [number]: string } = {}
	local shownSlot = -2

	local function highlight()
		local def = WeaponController.getEquipped()
		local heldSlot = 0
		if def then
			heldSlot = -1
			for slot, weaponId in slotWeapons do
				if weaponId == def.id then
					heldSlot = slot
				end
			end
		end
		for slot, stroke in strokes do
			local held = slot == heldSlot
			stroke.Color = if held then Theme.ACCENT else Theme.LINE
			stroke.Transparency = if held then 0 else 0.8
			stroke.Thickness = if held then 1.5 else 1
		end
		if heldSlot ~= shownSlot then
			shownSlot = heldSlot
			local frame = frames[heldSlot]
			if frame then
				Motion.pop(frame, 0.12)
			end
		end
	end

	local function refresh()
		table.clear(slotWeapons)
		for slot, slotName in Items.HOTBAR_SLOTS do
			local item = InventoryController.getEquipped(slotName)
			local template = if item then Items.get(item.itemId) else nil
			local label = names[slot]
			if item and template then
				label.Text = string.upper(template.displayName)
				label.TextColor3 = Rarities.get(item.rarity).color
				local def = if template.weaponId then Weapons.get(template.weaponId) else nil
				if def then
					slotWeapons[slot] = def.id
				end
			elseif label then
				label.Text = ""
			end
		end
		highlight()
	end

	refresh()
	InventoryController.Changed:Connect(refresh)
	WeaponController.EquippedChanged:Connect(highlight)
	return nil
end

return Hotbar
