--!strict
-- Shared mode for full-screen menus (main menu, customizer, inventory, quest
-- dialog and log): while a menu is open, gameplay keys are sunk, movement
-- stops, the cursor is free, world prompts hide, the world blurs and the
-- gameplay HUD hides (TLOU2-style). One menu at a time: opening another closes
-- the current one through its onClose, without leaving menu mode in between.
-- Exclusive menus (main menu, customizer) can only be replaced by other
-- exclusive menus, so gameplay menus can't open on top of them. Exclusive
-- menus draw their own scene, so they skip the blur.

local ContextActionService = game:GetService("ContextActionService")
local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local InputConfig = require(ReplicatedStorage.Shared.Config.Input)
local CameraController = require(script.Parent.CameraController)

type Menu = { name: string, onClose: () -> (), onKey: (Enum.KeyCode) -> (), exclusive: boolean }

local BLUR_SIZE = 12
local SINK_ACTION = "AG_MenuSink"
local KEYS_ACTION = "AG_MenuKeys"

local player = Players.LocalPlayer
local current: Menu? = nil
local blur: BlurEffect? = nil

local MenuController = { priority = 25 }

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

local function setHudVisible(visible: boolean)
	local playerGui = player:FindFirstChild("PlayerGui")
	local hud = playerGui and playerGui:FindFirstChild("AG_Hud")
	if hud and hud:IsA("ScreenGui") then
		hud.Enabled = visible
	end
end

-- Every gameplay key, so nothing fires, aims or crouches behind a menu.
local function gameplayKeys(): { InputConfig.Input }
	local list = {}
	for _, binding in InputConfig.BINDINGS do
		for _, key in binding.keys do
			table.insert(list, key)
		end
	end
	return list
end

local function setBlur(on: boolean)
	if blur then
		TweenService
			:Create(blur, TweenInfo.new(if on then 0.2 else 0.15), { Size = if on then BLUR_SIZE else 0 })
			:Play()
	end
end

local function enter(exclusive: boolean)
	ContextActionService:BindActionAtPriority(SINK_ACTION, function(): Enum.ContextActionResult
		return Enum.ContextActionResult.Sink
	end, false, InputConfig.PRIORITY + 10, table.unpack(gameplayKeys()))
	CameraController.setMenuOpen(true)
	setControlsEnabled(false)
	ProximityPromptService.Enabled = false
	setBlur(not exclusive)
	setHudVisible(false)
end

local function exit()
	ContextActionService:UnbindAction(SINK_ACTION)
	ContextActionService:UnbindAction(KEYS_ACTION)
	CameraController.setMenuOpen(false)
	setControlsEnabled(true)
	ProximityPromptService.Enabled = true
	setBlur(false)
	setHudVisible(true)
end

-- Whether a menu (exclusive or not) may open now.
function MenuController.canOpen(exclusive: boolean?): boolean
	local menu = current
	return menu == nil or not menu.exclusive or exclusive == true
end

-- Opens menu `name`; `onKey` gets each press of `keys`; `onClose` runs when it
-- closes for any reason. Returns false when an exclusive menu is in the way.
function MenuController.open(
	name: string,
	keys: { Enum.KeyCode },
	onKey: (Enum.KeyCode) -> (),
	onClose: () -> (),
	exclusive: boolean?
): boolean
	local previous = current
	if previous and previous.name == name then
		return true
	end
	if not MenuController.canOpen(exclusive) then
		return false
	end
	current = { name = name, onClose = onClose, onKey = onKey, exclusive = exclusive == true }
	if previous then
		previous.onClose()
		setBlur(not exclusive)
	else
		enter(exclusive == true)
	end
	ContextActionService:UnbindAction(KEYS_ACTION)
	ContextActionService:BindActionAtPriority(
		KEYS_ACTION,
		function(_: string, state: Enum.UserInputState, input: InputObject): Enum.ContextActionResult
			if state == Enum.UserInputState.Begin then
				onKey(input.KeyCode)
			end
			return Enum.ContextActionResult.Sink
		end,
		false,
		InputConfig.PRIORITY + 20,
		table.unpack(keys)
	)
	return true
end

-- The open menu's name, if any.
function MenuController.current(): string?
	local menu = current
	return if menu then menu.name else nil
end

-- Presses one of the open menu's keys from something other than a keyboard (touch buttons).
function MenuController.press(key: Enum.KeyCode)
	local menu = current
	if menu then
		menu.onKey(key)
	end
end

-- Closes menu `name` if it is the open one.
function MenuController.close(name: string)
	local menu = current
	if menu == nil or menu.name ~= name then
		return
	end
	current = nil
	exit()
	menu.onClose()
end

function MenuController.isOpen(name: string?): boolean
	local menu = current
	return menu ~= nil and (name == nil or menu.name == name)
end

function MenuController.start()
	local effect = Instance.new("BlurEffect")
	effect.Name = "AG_MenuBlur"
	effect.Size = 0
	effect.Parent = Lighting
	blur = effect

	player.CharacterAdded:Connect(function()
		local menu = current
		if menu and not menu.exclusive then
			MenuController.close(menu.name)
		end
	end)
end

return MenuController
