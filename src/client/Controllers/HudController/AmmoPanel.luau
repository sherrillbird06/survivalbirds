--!strict
-- Ammo readout beside the hotbar: rounds in the magazine, spare rounds, and a thin bar
-- during a reload. It shows reloads and an empty gun in words, and dims when idle.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local Theme = require(Shared.Config.Theme)
local Weapons = require(Shared.Config.Weapons)
local CameraController = require(script.Parent.Parent.CameraController)
local WeaponController = require(script.Parent.Parent.WeaponController)
local Style = require(script.Parent.Style)

local PANEL_SIZE = Vector2.new(120, Style.SLOT_SIZE.Y + 10) -- room for the mode over the count
local ACTIVE_SECONDS = 3
local IDLE_TRANSPARENCY = 0.45
local FADE_SPEED = 8

local AmmoPanel = {}

function AmmoPanel.mount(gui: ScreenGui): ((dt: number) -> ())?
	local group = Instance.new("CanvasGroup")
	group.Name = "AmmoPanel"
	group.AnchorPoint = Vector2.new(0, 1)
	group.Position = UDim2.new(0.5, Style.HOTBAR_WIDTH / 2 + 14, 1, -Style.BOTTOM_MARGIN)
	group.Size = UDim2.fromOffset(PANEL_SIZE.X, PANEL_SIZE.Y)
	group.BackgroundTransparency = 1
	group.GroupTransparency = 1
	group.Parent = gui

	local mag = Style.label(group, "30", 30, true)
	mag.AnchorPoint = Vector2.new(0, 1)
	mag.Position = UDim2.new(0, 0, 1, -1)

	local reserve = Style.label(group, "/ 120", 14)
	reserve.AnchorPoint = Vector2.new(0, 1)
	reserve.TextColor3 = Theme.TEXT_DIM

	local mode = Style.label(group, "AUTO", 14, true)
	mode.Position = UDim2.fromOffset(1, -1)
	mode.TextColor3 = Theme.TEXT_DIM

	local progress = Style.fill(group, Theme.ACCENT)
	progress.Name = "ReloadProgress"
	progress.AnchorPoint = Vector2.new(0, 1)
	progress.Position = UDim2.fromScale(0, 1)
	progress.Size = UDim2.fromOffset(0, 2)

	WeaponController.EquippedChanged:Connect(function(def: Weapons.WeaponDef?)
		if def then
			mode.Text = string.upper(def.fireMode)
		end
	end)

	return function(dt: number)
		local def = WeaponController.getEquipped()
		local reloadProgress = WeaponController.getReloadProgress()
		local current, spare = WeaponController.getAmmo()
		local active = reloadProgress ~= nil
			or current == 0
			or CameraController.isAiming()
			or os.clock() - WeaponController.getLastActivity() < ACTIVE_SECONDS
		local target = if def == nil or def.melee then 1 elseif active then 0 else IDLE_TRANSPARENCY
		group.GroupTransparency += (target - group.GroupTransparency) * math.min(1, dt * FADE_SPEED)
		if def == nil then
			return
		end
		mag.Text = tostring(current)
		mag.TextColor3 = if current == 0 then Theme.DANGER else Theme.TEXT
		reserve.Text = `/ {spare}`
		reserve.Position = UDim2.new(0, mag.AbsoluteSize.X + 5, 1, -5)
		if reloadProgress then
			mode.Text = "RELOADING"
			mode.TextColor3 = Theme.ACCENT
		elseif current == 0 and spare == 0 then
			mode.Text = "NO AMMO"
			mode.TextColor3 = Theme.DANGER
		else
			mode.Text = string.upper(def.fireMode)
			mode.TextColor3 = Theme.TEXT_DIM
		end
		progress.Size = UDim2.new(reloadProgress or 0, 0, 0, 2)
	end
end

return AmmoPanel
