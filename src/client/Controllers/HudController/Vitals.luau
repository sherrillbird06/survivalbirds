--!strict
-- Health (green) and stamina (blue) bars side by side above the hotbar.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Theme = require(ReplicatedStorage.Shared.Config.Theme)
local MovementController = require(script.Parent.Parent.MovementController)
local Style = require(script.Parent.Style)

local BAR_HEIGHT = 5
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

	return function()
		local character = player.Character
		local humanoid = character and character:FindFirstChildOfClass("Humanoid")
		local ratio = if humanoid and humanoid.MaxHealth > 0 then humanoid.Health / humanoid.MaxHealth else 0
		healthFill.Size = UDim2.fromScale(math.clamp(ratio, 0, 1), 1)

		local current, max = MovementController.getStamina()
		staminaFill.Size = UDim2.fromScale(current / max, 1)
	end
end

return Vitals
