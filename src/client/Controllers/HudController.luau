--!strict
-- Milestone 1 HUD: tight center crosshair and bottom-center health (green) and
-- stamina (blue) bars in the slate/thin-line style of brief §7.2. The full HUD
-- (compass, XP, ammo readout, hotbar, kill feed) is built on this in M2.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local StarterGui = game:GetService("StarterGui")

local Theme = require(ReplicatedStorage.Shared.Config.Theme)
local MovementController = require(script.Parent.MovementController)

local BAR_WIDTH = 210
local BAR_HEIGHT = 5
local BAR_GAP = 8
local BOTTOM_MARGIN = 26

local player = Players.LocalPlayer

local HudController = { priority = 40 }

local function makeBar(parent: Instance, name: string, color: Color3, order: number): Frame
	local track = Instance.new("Frame")
	track.Name = name
	track.LayoutOrder = order
	track.Size = UDim2.fromOffset(BAR_WIDTH, BAR_HEIGHT)
	track.BackgroundColor3 = Theme.PANEL
	track.BackgroundTransparency = Theme.PANEL_TRANSPARENCY
	track.BorderSizePixel = 0
	track.Parent = parent

	local fill = Instance.new("Frame")
	fill.Name = "Fill"
	fill.Size = UDim2.fromScale(1, 1)
	fill.BackgroundColor3 = color
	fill.BorderSizePixel = 0
	fill.Parent = track
	return fill
end

local function build(): (Frame, Frame)
	local gui = Instance.new("ScreenGui")
	gui.Name = "AG_Hud"
	gui.IgnoreGuiInset = true
	gui.ResetOnSpawn = false
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling

	local crosshair = Instance.new("Frame")
	crosshair.Name = "Crosshair"
	crosshair.AnchorPoint = Vector2.new(0.5, 0.5)
	crosshair.Position = UDim2.fromScale(0.5, 0.5)
	crosshair.Size = UDim2.fromOffset(9, 9)
	crosshair.BackgroundTransparency = 1
	crosshair.Parent = gui
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(1, 0)
	corner.Parent = crosshair
	local stroke = Instance.new("UIStroke")
	stroke.Color = Theme.TEXT
	stroke.Thickness = 1.25
	stroke.Transparency = 0.15
	stroke.Parent = crosshair

	local bars = Instance.new("Frame")
	bars.Name = "Vitals"
	bars.AnchorPoint = Vector2.new(0.5, 1)
	bars.Position = UDim2.new(0.5, 0, 1, -BOTTOM_MARGIN)
	bars.Size = UDim2.fromOffset(BAR_WIDTH * 2 + BAR_GAP, BAR_HEIGHT)
	bars.BackgroundTransparency = 1
	bars.Parent = gui
	local layout = Instance.new("UIListLayout")
	layout.FillDirection = Enum.FillDirection.Horizontal
	layout.Padding = UDim.new(0, BAR_GAP)
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.Parent = bars

	local health = makeBar(bars, "Health", Theme.HEALTH, 1)
	local staminaFill = makeBar(bars, "Stamina", Theme.STAMINA, 2)

	gui.Parent = player:WaitForChild("PlayerGui")
	return health, staminaFill
end

function HudController.start()
	-- Our own vitals and (from M2) hotbar replace these Roblox defaults.
	StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.Health, false)
	StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.Backpack, false)

	local healthFill, staminaFill = build()
	RunService.RenderStepped:Connect(function()
		local character = player.Character
		local humanoid = character and character:FindFirstChildOfClass("Humanoid")
		local healthRatio = if humanoid and humanoid.MaxHealth > 0
			then humanoid.Health / humanoid.MaxHealth
			else 0
		healthFill.Size = UDim2.fromScale(math.clamp(healthRatio, 0, 1), 1)

		local current, max = MovementController.getStamina()
		staminaFill.Size = UDim2.fromScale(current / max, 1)
	end)
end

return HudController
