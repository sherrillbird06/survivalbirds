--!strict
-- Controller buttons for what the keyboard has keys for and a pad has no button left for
-- (Config/Input GAMEPAD):
--   R1               draws the next filled hotbar slot (unarmed, primary, sidearm, melee, round)
--   hold B           goes prone (a tap still crouches)
--   L1, gun drawn    leans toward the shoulder the camera is on; R3 swaps it. The block has L1
--                    with a knife or bare hands.
--   D-pad right      a tap turns the flashlight on or off; holding it opens the quest log

local ContextActionService = game:GetService("ContextActionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local Game = require(Shared.Config.Game)
local InputConfig = require(Shared.Config.Input)
local Items = require(Shared.Config.Items)
local Weapons = require(Shared.Config.Weapons)
local CameraController = require(script.Parent.CameraController)
local FlashlightController = require(script.Parent.FlashlightController)
local InputController = require(script.Parent.InputController)
local InventoryController = require(script.Parent.InventoryController)
local MenuController = require(script.Parent.MenuController)
local QuestController = require(script.Parent.QuestController)
local WeaponController = require(script.Parent.WeaponController)

local PAD = InputConfig.GAMEPAD

local GamepadController = { priority = 95 }

-- the key each hotbar slot is drawn with
local SLOT_KEYS: { [number]: Enum.KeyCode } = {}
for keyCode, slot in InputConfig.HOTBAR_SLOTS do
	SLOT_KEYS[slot] = keyCode
end

-- Hotbar slots that hold a weapon, in order, with unarmed (0) first.
local function filledSlots(): { [number]: string }
	local slots: { [number]: string } = { [0] = "" }
	for slot, slotName in Items.HOTBAR_SLOTS do
		local item = InventoryController.getEquipped(slotName)
		local template = if item then Items.get(item.itemId) else nil
		local def = if template and template.weaponId then Weapons.get(template.weaponId) else nil
		if def then
			slots[slot] = def.id
		end
	end
	return slots
end

local function nextWeapon()
	local slots = filledSlots()
	local held = WeaponController.getEquipped()
	local current = 0
	if held then
		for slot, weaponId in slots do
			if weaponId == held.id then
				current = slot
			end
		end
	end
	local last = 0
	for slot in Items.HOTBAR_SLOTS do
		last = math.max(last, slot)
	end
	for step = 1, last + 1 do
		local slot = (current + step) % (last + 1)
		if slots[slot] then
			local keyCode = SLOT_KEYS[slot]
			if keyCode and slot ~= current then
				InputController.press("Hotbar", true, keyCode)
				InputController.press("Hotbar", false, keyCode)
			end
			return
		end
	end
end

function GamepadController.init()
	InputController.on("NextWeapon", function(pressed: boolean): boolean?
		if pressed then
			nextWeapon()
		end
		return true
	end)

	-- hold B: prone, after the tap has already crouched
	local crouchPress = 0
	InputController.on("Crouch", function(pressed: boolean, keyCode: Enum.KeyCode): boolean?
		if keyCode ~= Enum.KeyCode.ButtonB then
			return nil
		end
		crouchPress += 1
		if pressed then
			local press = crouchPress
			task.delay(PAD.PRONE_HOLD, function()
				if press == crouchPress and InputController.isHeld("Crouch") then
					InputController.press("Prone", true)
					InputController.press("Prone", false)
				end
			end)
		end
		return nil
	end)

	-- L1 with a gun drawn: lean toward the camera's shoulder for as long as it's held
	local leaning: InputConfig.Action? = nil
	InputController.on("Block", function(pressed: boolean, keyCode: Enum.KeyCode): boolean?
		if keyCode ~= PAD.LEAN then
			return nil
		end
		if pressed then
			local def = WeaponController.getEquipped()
			if def == nil or def.melee then
				return nil -- the block's
			end
			local side: InputConfig.Action = if CameraController.isRightShoulder()
				then "LeanRight"
				else "LeanLeft"
			leaning = side
			InputController.press(side, true)
			return true
		end
		local was: InputConfig.Action? = leaning
		if was ~= nil then
			leaning = nil
			InputController.press(was, false)
			return true
		end
		return nil
	end)
end

function GamepadController.start()
	-- D-pad right: tap for the flashlight, hold for the quest log (closes it if it's open)
	local press = 0
	local opened = false
	ContextActionService:BindActionAtPriority(
		"AG_PadRight",
		function(_: string, state: Enum.UserInputState): Enum.ContextActionResult
			if MenuController.isOpen() and not QuestController.isOpen() then
				press += 1
				opened = true -- nothing on release, if the menu closes first
				return Enum.ContextActionResult.Pass -- the open menu's
			end
			if state == Enum.UserInputState.Begin then
				press += 1
				opened = false
				if QuestController.isOpen() then
					QuestController.close()
					opened = true -- nothing more on release
					return Enum.ContextActionResult.Sink
				end
				local this = press
				task.delay(PAD.MENU_HOLD, function()
					if this == press and not opened and Game.QUESTS and not MenuController.isOpen() then
						opened = true
						QuestController.open(nil)
					end
				end)
			elseif state == Enum.UserInputState.End then
				press += 1
				if not opened then
					FlashlightController.toggle()
				end
				opened = true
			end
			return Enum.ContextActionResult.Sink
		end,
		false,
		InputConfig.PRIORITY + 30,
		PAD.FLASHLIGHT_AND_LOG
	)
end

return GamepadController
