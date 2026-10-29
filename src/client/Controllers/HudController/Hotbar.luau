--!strict
-- Bottom-center hotbar: V (unarmed) and 1-9, with the held slot outlined in the accent color.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local Theme = require(Shared.Config.Theme)
local Weapons = require(Shared.Config.Weapons)
local WeaponController = require(script.Parent.Parent.WeaponController)
local Style = require(script.Parent.Style)

local KEY_LABELS = { "V", "1", "2", "3", "4", "5", "6", "7", "8", "9" }

local Hotbar = {}

function Hotbar.mount(gui: ScreenGui): ((dt: number) -> ())?
	local bar = Instance.new("Frame")
	bar.Name = "Hotbar"
	bar.AnchorPoint = Vector2.new(0.5, 1)
	bar.Position = UDim2.new(0.5, 0, 1, -Style.BOTTOM_MARGIN)
	bar.Size = UDim2.fromOffset(Style.HOTBAR_WIDTH, Style.SLOT_SIZE.Y)
	bar.BackgroundTransparency = 1
	bar.Parent = gui

	local strokes: { [string]: UIStroke } = {}
	for index, key in KEY_LABELS do
		local slot = index - 1
		local frame = Style.panel(bar, UDim2.fromOffset(Style.SLOT_SIZE.X, Style.SLOT_SIZE.Y))
		frame.Name = `Slot{slot}`
		frame.Position = UDim2.fromOffset((index - 1) * (Style.SLOT_SIZE.X + Style.SLOT_GAP), 0)

		local keyLabel = Style.label(frame, key, 11, true)
		keyLabel.Position = UDim2.fromOffset(4, 2)
		keyLabel.TextColor3 = Theme.TEXT_DIM

		local weaponId = Weapons.STARTER_LOADOUT[slot]
		local def = if weaponId then Weapons.get(weaponId) else nil
		local name = if slot == 0 then "UNARMED" elseif def then string.upper(def.displayName) else ""
		local nameLabel = Style.label(frame, name, 8)
		nameLabel.AutomaticSize = Enum.AutomaticSize.None
		nameLabel.AnchorPoint = Vector2.new(0, 1)
		nameLabel.Position = UDim2.new(0, 4, 1, -3)
		nameLabel.Size = UDim2.new(1, -8, 0, 10)
		nameLabel.TextXAlignment = Enum.TextXAlignment.Left
		nameLabel.TextTruncate = Enum.TextTruncate.AtEnd

		local stroke = frame:FindFirstChildOfClass("UIStroke") :: UIStroke
		strokes[if slot == 0 then "" else weaponId or `empty{slot}`] = stroke
	end

	local function highlight(def: Weapons.WeaponDef?)
		local heldKey = if def then def.id else ""
		for key, stroke in strokes do
			local held = key == heldKey
			stroke.Color = if held then Theme.ACCENT else Theme.LINE
			stroke.Transparency = if held then 0 else 0.8
			stroke.Thickness = if held then 1.5 else 1
		end
	end
	highlight(nil)
	WeaponController.EquippedChanged:Connect(highlight)
	return nil
end

return Hotbar
