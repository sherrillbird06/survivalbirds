--!strict
-- Health (green) and stamina (blue) bars side by side above the hotbar, with a
-- thin armor bar (white) over health when gear armor is equipped.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Theme = require(ReplicatedStorage.Shared.Config.Theme)
local MovementController = require(script.Parent.Parent.MovementController)
local Style = require(script.Parent.Style)

local BAR_HEIGHT = 4
local ARMOR_HEIGHT = 3
local BAR_GAP = 8

local player = Players.LocalPlayer

local Vitals = {}

function Vitals.mount(gui: ScreenGui): ((dt: number) -> ())?
	local row = Instance.new("Frame")
	row.Name = "Vitals"
	row.AnchorPoint = Vector2.new(0.5, 1)
	row.Position = UDim2.new(0.5, 0, 1, -(Style.BOTTOM_MARGIN + Style.SLOT_SIZE.Y + 8))
	row.Size = UDim2.fromOffset(Style.HOTBAR_WIDTH, BAR_HEIGHT)
	row.BackgroundTransparency = 1
	row.Parent = gui

	local barWidth = (Style.HOTBAR_WIDTH - BAR_GAP) / 2
	local health = Style.panel(row, UDim2.fromOffset(barWidth, BAR_HEIGHT))
	health.Name = "Health"
	local stamina = Style.panel(row, UDim2.fromOffset(barWidth, BAR_HEIGHT))
	stamina.Name = "Stamina"
	stamina.Position = UDim2.fromOffset(barWidth + BAR_GAP, 0)
	local healthFill = Style.fill(health, Theme.HEALTH)
	local staminaFill = Style.fill(stamina, Theme.STAMINA)

	-- Gear armor sits on top of health and is lost first; hidden with no armor equipped.
	local armor = Style.panel(row, UDim2.fromOffset(barWidth, ARMOR_HEIGHT))
	armor.Name = "Armor"
	armor.Position = UDim2.fromOffset(0, -(ARMOR_HEIGHT + 3))
	local armorFill = Style.fill(armor, Theme.ARMOR)

	return function()
		local character = player.Character
		local humanoid = character and character:FindFirstChildOfClass("Humanoid")
		local ratio = if humanoid and humanoid.MaxHealth > 0 then humanoid.Health / humanoid.MaxHealth else 0
		healthFill.Size = UDim2.fromScale(math.clamp(ratio, 0, 1), 1)

		local armorValue = character and character:GetAttribute("Armor")
		local armorMax = character and character:GetAttribute("MaxArmor")
		local hasArmor = type(armorValue) == "number" and type(armorMax) == "number" and armorMax > 0
		armor.Visible = hasArmor
		if hasArmor then
			armorFill.Size =
				UDim2.fromScale(math.clamp((armorValue :: number) / (armorMax :: number), 0, 1), 1)
		end

		local current, max = MovementController.getStamina()
		staminaFill.Size = UDim2.fromScale(current / max, 1)
	end
end

return Vitals
