--!strict
-- Floating ammo readout beside the character (brief §7.2, CQB reference): a
-- slanted panel with a cyan segmented bar, "29/30", reserve, caliber and fire
-- mode. It follows the character's right side in third person, sits low-right
-- of center while aiming, and fades out a few seconds after the last action.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Theme = require(Shared.Config.Theme)
local Weapons = require(Shared.Config.Weapons)
local CameraController = require(script.Parent.Parent.CameraController)
local WeaponController = require(script.Parent.Parent.WeaponController)
local Style = require(script.Parent.Style)

local PANEL_SIZE = Vector2.new(250, 58)
local BAR_HEIGHT = 7
local SLANT = -5 -- degrees
local VISIBLE_SECONDS = 3
local FADE_SPEED = 6
local FOLLOW_SPEED = 14
local ANCHOR_OFFSET = Vector3.new(1.9, 0.2, 0) -- studs from the root: right (camera space), up
local AIMED_POSITION = Vector2.new(0.6, 0.62) -- viewport scale while aiming

local player = Players.LocalPlayer

local AmmoPanel = {}

function AmmoPanel.mount(gui: ScreenGui): ((dt: number) -> ())?
	local group = Instance.new("CanvasGroup")
	group.Name = "AmmoPanel"
	group.Size = UDim2.fromOffset(PANEL_SIZE.X, PANEL_SIZE.Y)
	group.AnchorPoint = Vector2.new(0, 0.5)
	group.BackgroundTransparency = 1
	group.Rotation = SLANT
	group.GroupTransparency = 1
	group.Parent = gui

	local mode = Style.label(group, "AUTO", 10, true)
	mode.Position = UDim2.fromOffset(2, 0)
	mode.TextColor3 = Theme.TEXT_DIM

	local mag = Style.label(group, "30", 26, true)
	mag.Position = UDim2.fromOffset(0, 12)
	local magSize = Style.label(group, "/30", 14)
	magSize.TextColor3 = Theme.TEXT_DIM

	local caliber = Style.label(group, "", 10)
	caliber.AnchorPoint = Vector2.new(1, 0)
	caliber.Position = UDim2.new(1, -2, 0, 0)
	caliber.TextColor3 = Theme.TEXT_DIM

	local reserve = Style.label(group, "0", 22, true)
	reserve.AnchorPoint = Vector2.new(1, 0)
	reserve.Position = UDim2.new(1, -2, 0, 14)

	local bar = Instance.new("Frame")
	bar.Name = "Segments"
	bar.AnchorPoint = Vector2.new(0, 1)
	bar.Position = UDim2.fromScale(0, 1)
	bar.Size = UDim2.new(1, 0, 0, BAR_HEIGHT)
	bar.BackgroundTransparency = 1
	bar.Parent = group
	local layout = Instance.new("UIListLayout")
	layout.FillDirection = Enum.FillDirection.Horizontal
	layout.Padding = UDim.new(0, 1)
	layout.Parent = bar

	local progress = Style.fill(group, Theme.ACCENT)
	progress.Name = "ReloadProgress"
	progress.AnchorPoint = Vector2.new(0, 1)
	progress.Position = UDim2.new(0, 0, 1, 2)
	progress.Size = UDim2.fromOffset(0, 2)

	local segments: { Frame } = {}
	local function rebuild(def: Weapons.WeaponDef?)
		for _, segment in segments do
			segment:Destroy()
		end
		table.clear(segments)
		if def == nil then
			return
		end
		for _ = 1, def.magSize do
			local segment = Instance.new("Frame")
			segment.BorderSizePixel = 0
			segment.BackgroundColor3 = Theme.AMMO
			segment.Size = UDim2.new(1 / def.magSize, -1, 1, 0)
			segment.Parent = bar
			table.insert(segments, segment)
		end
		caliber.Text = def.caliber
		magSize.Text = `/{def.magSize}`
	end
	WeaponController.EquippedChanged:Connect(rebuild)

	local screenPosition = Vector2.zero
	local shownRounds = -1

	return function(dt: number)
		local camera = Workspace.CurrentCamera
		local def = WeaponController.getEquipped()
		local character = player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
		local reloadProgress = WeaponController.getReloadProgress()
		local active = def ~= nil
			and (
				os.clock() - WeaponController.getLastActivity() < VISIBLE_SECONDS
				or CameraController.isAiming()
				or reloadProgress ~= nil
			)
		local targetAlpha = if active then 0 else 1
		group.GroupTransparency += (targetAlpha - group.GroupTransparency) * math.min(1, dt * FADE_SPEED)
		if def == nil or camera == nil or root == nil then
			return
		end

		local current, spare = WeaponController.getAmmo()
		mag.Text = tostring(current)
		mag.TextColor3 = if current == 0 then Theme.DANGER else Theme.TEXT
		magSize.Position = UDim2.fromOffset(mag.AbsoluteSize.X + 2, 22)
		reserve.Text = tostring(spare)
		mode.Text = if reloadProgress then "RELOADING" else string.upper(def.fireMode)
		mode.TextColor3 = if reloadProgress then Theme.ACCENT else Theme.TEXT_DIM
		progress.Size = UDim2.new(reloadProgress or 0, 0, 0, 2)
		if current ~= shownRounds then
			shownRounds = current
			for index, segment in segments do
				segment.BackgroundTransparency = if index <= current then 0.05 else 0.8
			end
		end

		local target: Vector2
		local viewport = camera.ViewportSize
		if CameraController.getAimAlpha() > CameraController.FIRST_PERSON_THRESHOLD then
			target = viewport * AIMED_POSITION
		else
			local anchor = root.Position
				+ camera.CFrame.RightVector * ANCHOR_OFFSET.X
				+ Vector3.yAxis * ANCHOR_OFFSET.Y
			local point = camera:WorldToViewportPoint(anchor)
			target = Vector2.new(
				math.clamp(point.X, 0, viewport.X - PANEL_SIZE.X),
				math.clamp(point.Y, PANEL_SIZE.Y, viewport.Y - PANEL_SIZE.Y)
			)
		end
		screenPosition = if screenPosition == Vector2.zero
			then target
			else screenPosition:Lerp(target, math.min(1, dt * FOLLOW_SPEED))
		group.Position = UDim2.fromOffset(screenPosition.X, screenPosition.Y)
	end
end

return AmmoPanel
