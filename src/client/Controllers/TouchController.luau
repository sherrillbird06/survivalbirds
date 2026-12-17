--!strict
-- On-screen controls for phones and tablets (brief §10: mobile controls),
-- built only on touch devices (or when the player has the ForceTouchControls
-- attribute, for testing in Studio).
--   Moving: Roblox's thumbstick, on the left of the screen.
--   Looking: a swipe that starts on the right of the screen.
--   Buttons: press the same actions as the keyboard through InputController.
--            Fire holds; aim, crouch and sprint toggle; the rest tap. Hotbar
--            slots can be tapped (Hotbar). Top right: bag, quest log, manhunt
--            board and flashlight.
--   Menus:   while one is open, its row of buttons (Config/Touch) presses
--            that menu's keys.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Theme = require(Shared.Config.Theme)
local TouchConfig = require(Shared.Config.Touch)
local Motion = require(Shared.Util.Motion)
local InputController = require(script.Parent.InputController)
local CameraController = require(script.Parent.CameraController)
local MenuController = require(script.Parent.MenuController)
local ProfileController = require(script.Parent.ProfileController)
local InventoryController = require(script.Parent.InventoryController)
local QuestController = require(script.Parent.QuestController)
local Game = require(game:GetService("ReplicatedStorage").Shared.Config.Game)
local ManhuntController = require(script.Parent.ManhuntController)
local FlashlightController = require(script.Parent.FlashlightController)

type Toggle = { on: boolean, button: TextButton }

local player = Players.LocalPlayer
local gui: ScreenGui? = nil
local gameplay: Frame? = nil
local menuBar: Frame? = nil
local shownMenu: string? = nil
local lookTouch: InputObject? = nil
local lookLast = Vector3.zero -- where the look touch was on the last move
local toggles: { [string]: Toggle } = {}

local TouchController = { priority = 90 }

local function isPointer(input: InputObject): boolean
	return input.UserInputType == Enum.UserInputType.Touch
		or input.UserInputType == Enum.UserInputType.MouseButton1
end

local function makeButton(
	parent: Instance,
	label: string,
	size: Vector2,
	position: UDim2,
	round: boolean
): TextButton
	local button = Instance.new("TextButton")
	button.AutoButtonColor = false
	button.AnchorPoint = Vector2.new(0.5, 0.5)
	button.Size = UDim2.fromOffset(size.X, size.Y)
	button.Position = position
	button.BackgroundColor3 = Theme.PANEL
	button.BackgroundTransparency = 0.3
	button.FontFace = Theme.FONT_BOLD
	button.Text = label
	button.TextSize = math.clamp(math.floor(math.min(size.X, size.Y) * 0.22), 10, 16)
	button.TextColor3 = Theme.TEXT
	local corner = Instance.new("UICorner")
	corner.CornerRadius = if round then UDim.new(0.5, 0) else UDim.new(0, 8)
	corner.Parent = button
	local stroke = Instance.new("UIStroke")
	stroke.Color = Theme.LINE
	stroke.Transparency = 0.5
	stroke.Thickness = 1.5
	stroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	stroke.Parent = button
	button.Parent = parent
	return button
end

-- Calls down/up as the button is pressed and released (touch or mouse), with a press squish.
local function onHold(button: TextButton, down: () -> (), up: () -> ())
	button.InputBegan:Connect(function(input: InputObject)
		if isPointer(input) then
			Motion.press(button, true)
			down()
		end
	end)
	button.InputEnded:Connect(function(input: InputObject)
		if isPointer(input) then
			Motion.press(button, false)
			up()
		end
	end)
end

local function onTap(button: TextButton, tap: () -> ())
	onHold(button, tap, function() end)
end

local function tapAction(action: any)
	InputController.press(action, true)
	InputController.press(action, false)
end

local function showToggle(toggle: Toggle)
	local stroke = toggle.button:FindFirstChildOfClass("UIStroke")
	if stroke then
		stroke.Color = if toggle.on then Theme.ACCENT else Theme.LINE
		stroke.Transparency = if toggle.on then 0 else 0.5
	end
end

-- A toggle button for an action that may itself be hold-to-use or toggle (`toggleSetting`).
local function toggleButton(
	parent: Instance,
	name: string,
	label: string,
	size: Vector2,
	position: UDim2,
	toggleSetting: string?
)
	local button = makeButton(parent, label, size, position, true)
	local toggle: Toggle = { on = false, button = button }
	toggles[name] = toggle
	onTap(button, function()
		toggle.on = not toggle.on
		local settings = ProfileController.settings() :: any
		if toggleSetting and settings[toggleSetting] then
			tapAction(name) -- the game toggles it on each press
		else
			InputController.press(name :: any, toggle.on)
		end
		showToggle(toggle)
	end)
end

local function buildGameplay(parent: Instance): Frame
	local frame = Instance.new("Frame")
	frame.Name = "Gameplay"
	frame.Size = UDim2.fromScale(1, 1)
	frame.BackgroundTransparency = 1
	frame.Parent = parent

	-- right-hand cluster, laid out from the bottom-right corner
	local cluster = Instance.new("Frame")
	cluster.Name = "Cluster"
	cluster.AnchorPoint = Vector2.new(1, 1)
	cluster.Position = UDim2.new(1, -10, 1, -8)
	cluster.Size = UDim2.fromOffset(250, 230)
	cluster.BackgroundTransparency = 1
	cluster.Parent = frame
	local function at(x: number, y: number): UDim2
		return UDim2.fromOffset(x, y)
	end

	local fire = makeButton(cluster, "FIRE", Vector2.new(84, 84), at(200, 176), true)
	fire.BackgroundColor3 = Theme.ACCENT
	fire.BackgroundTransparency = 0.45
	onHold(fire, function()
		InputController.press("Fire", true)
	end, function()
		InputController.press("Fire", false)
	end)

	local jump = makeButton(cluster, "JUMP", Vector2.new(58, 58), at(110, 196), true)
	onHold(jump, function()
		if not InputController.press("Jump", true) then
			local humanoid = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
			if humanoid then
				humanoid.Jump = true -- nothing to vault: a plain jump
			end
		end
	end, function()
		InputController.press("Jump", false)
	end)

	toggleButton(cluster, "Aim", "AIM", Vector2.new(56, 56), at(128, 122), "toggleAim")
	local reload = makeButton(cluster, "RELOAD", Vector2.new(46, 46), at(222, 92), true)
	onTap(reload, function()
		tapAction("Reload")
	end)
	toggleButton(cluster, "Crouch", "CROUCH", Vector2.new(48, 48), at(40, 196), "toggleCrouch")
	toggleButton(cluster, "Sprint", "SPRINT", Vector2.new(48, 48), at(52, 132), nil)
	local roll = makeButton(cluster, "ROLL", Vector2.new(44, 44), at(170, 58), true)
	onTap(roll, function()
		tapAction("Roll")
	end)
	local shoulder = makeButton(cluster, "SWAP", Vector2.new(40, 40), at(228, 30), true)
	onTap(shoulder, function()
		tapAction("SwapShoulder")
	end)

	-- top-right: bag, quests, manhunt board, flashlight
	local menus = Instance.new("Frame")
	menus.Name = "Menus"
	menus.AnchorPoint = Vector2.new(1, 0)
	menus.Position = UDim2.new(1, -10, 0, 60)
	menus.BackgroundTransparency = 1
	menus.Parent = frame
	local entries: { { label: string, run: () -> () } } = {
		{
			label = "BAG",
			run = function()
				InventoryController.open(false)
			end,
		},
		{
			label = "QUESTS",
			run = function()
				QuestController.open()
			end,
		},
		{ label = "MAP", run = ManhuntController.open },
		{ label = "LIGHT", run = FlashlightController.toggle },
	}
	for index = #entries, 1, -1 do
		local label = entries[index].label
		-- no quest log without quests, and no Manhunt board without the season
		if
			(label == "QUESTS" and not Game.QUESTS) or (label == "MAP" and not (Game.QUESTS and Game.SEASON))
		then
			table.remove(entries, index)
		end
	end
	menus.Size = UDim2.fromOffset(#entries * 54, 40)
	for index, entry in entries do
		local button =
			makeButton(menus, entry.label, Vector2.new(50, 38), at(25 + (index - 1) * 54, 20), false)
		onTap(button, entry.run)
	end
	return frame
end

local function buildMenuBar(parent: Instance, name: string): Frame?
	local buttons = TouchConfig.MENUS[name]
	if buttons == nil then
		return nil
	end
	local width, gap = 70, 6
	local bar = Instance.new("Frame")
	bar.Name = "MenuBar"
	bar.AnchorPoint = Vector2.new(0.5, 1)
	bar.Position = UDim2.new(0.5, 0, 1, -8)
	bar.Size = UDim2.fromOffset(#buttons * (width + gap) - gap, 40)
	bar.BackgroundTransparency = 1
	bar.Parent = parent
	for index, entry in buttons do
		local x = (index - 1) * (width + gap) + width / 2
		local button = makeButton(bar, entry.label, Vector2.new(width, 38), UDim2.fromOffset(x, 20), false)
		onTap(button, function()
			MenuController.press(entry.key)
		end)
	end
	return bar
end

-- Gameplay buttons while playing; the open menu's buttons while one is up.
local function update()
	local current = MenuController.current()
	if gameplay then
		local alive = player.Character ~= nil and player.Character:FindFirstChildOfClass("Humanoid") ~= nil
		gameplay.Visible = current == nil and alive
	end
	if current ~= shownMenu then
		shownMenu = current
		if menuBar then
			menuBar:Destroy()
			menuBar = nil
		end
		if current and gui then
			menuBar = buildMenuBar(gui, current)
		end
		-- leaving gameplay drops held buttons and toggles
		InputController.press("Fire", false)
		for name, toggle in toggles do
			if toggle.on then
				toggle.on = false
				InputController.press(name :: any, false)
				showToggle(toggle)
			end
		end
	end
end

-- Roblox's own jump button would skip vaulting; ours replaces it.
local function hideDefaultJump(instance: Instance)
	if instance.Name == "JumpButton" and instance:IsA("GuiObject") then
		instance.Visible = false
		instance:GetPropertyChangedSignal("Visible"):Connect(function()
			instance.Visible = false
		end)
	end
end

local function build()
	if gui then
		return
	end
	local screen = Instance.new("ScreenGui")
	screen.Name = "AG_Touch"
	screen.ResetOnSpawn = false
	screen.IgnoreGuiInset = true
	screen.DisplayOrder = 30 -- above menus, so their buttons stay reachable
	screen.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	local scale = Instance.new("UIScale")
	scale.Parent = screen
	local function fit()
		local camera = Workspace.CurrentCamera
		local height = if camera then camera.ViewportSize.Y else TouchConfig.REFERENCE_HEIGHT
		scale.Scale = math.clamp(height / TouchConfig.REFERENCE_HEIGHT, 1, 1.5) -- never below finger size
	end
	fit()
	local camera = Workspace.CurrentCamera
	if camera then
		camera:GetPropertyChangedSignal("ViewportSize"):Connect(fit)
	end
	gameplay = buildGameplay(screen)
	screen.Parent = player:WaitForChild("PlayerGui")
	gui = screen

	local playerGui = player:WaitForChild("PlayerGui")
	for _, descendant in playerGui:GetDescendants() do
		hideDefaultJump(descendant)
	end
	playerGui.DescendantAdded:Connect(hideDefaultJump)
	RunService.RenderStepped:Connect(function()
		debug.profilebegin("AG_Touch")
		update()
		debug.profileend()
	end)
end

function TouchController.start()
	-- swipe-to-look: a touch that starts on open screen to the right turns the camera
	UserInputService.TouchStarted:Connect(function(touch: InputObject, processed: boolean)
		local camera = Workspace.CurrentCamera
		if gui and not processed and lookTouch == nil and camera then
			if touch.Position.X >= camera.ViewportSize.X * TouchConfig.LOOK_ZONE then
				lookTouch = touch
				lookLast = touch.Position
			end
		end
	end)
	UserInputService.TouchMoved:Connect(function(touch: InputObject)
		if touch == lookTouch then
			local delta = touch.Position - lookLast
			lookLast = touch.Position
			CameraController.addLook(Vector2.new(delta.X, delta.Y) * TouchConfig.LOOK_RADIANS_PER_PIXEL)
		end
	end)
	UserInputService.TouchEnded:Connect(function(touch: InputObject)
		if touch == lookTouch then
			lookTouch = nil
		end
	end)

	if UserInputService.TouchEnabled or player:GetAttribute("ForceTouchControls") then
		build()
	end
	player:GetAttributeChangedSignal("ForceTouchControls"):Connect(function()
		if player:GetAttribute("ForceTouchControls") then
			build()
		end
	end)
end

return TouchController
