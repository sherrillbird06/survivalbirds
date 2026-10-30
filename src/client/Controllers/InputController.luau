--!strict
-- Binds gameplay actions from Config.Input through ContextActionService, so a
-- menu can sink them by binding the same keys at a higher priority.
-- Listeners return true to consume the input; `passThrough` actions otherwise
-- fall through to Roblox defaults (e.g. Jump still jumps when nothing vaulted).

local ContextActionService = game:GetService("ContextActionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local InputConfig = require(ReplicatedStorage.Shared.Config.Input)

type Action = InputConfig.Action
-- `keyCode` tells multi-key actions (Hotbar) which key fired; Unknown for mouse buttons.
export type Listener = (pressed: boolean, keyCode: Enum.KeyCode) -> boolean?

local listeners: { [Action]: { Listener } } = {}
local held: { [Action]: boolean } = {}

local InputController = { priority = 10 }

-- Subscribes to an action. Returns a function that unsubscribes.
function InputController.on(action: Action, listener: Listener): () -> ()
	local list = listeners[action]
	if list == nil then
		list = {}
		listeners[action] = list
	end
	table.insert(list, listener)
	return function()
		local index = table.find(list, listener)
		if index then
			table.remove(list, index)
		end
	end
end

function InputController.isHeld(action: Action): boolean
	return held[action] == true
end

-- Presses or releases an action from something other than a key (the touch
-- buttons). Returns whether a listener consumed it.
function InputController.press(action: Action, pressed: boolean, keyCode: Enum.KeyCode?): boolean
	held[action] = pressed
	local consumed = false
	local list = listeners[action]
	if list then
		for _, listener in list do
			if listener(pressed, keyCode or Enum.KeyCode.None) then
				consumed = true
			end
		end
	end
	return consumed
end

local function dispatch(
	action: Action,
	binding: InputConfig.Binding,
	inputState: Enum.UserInputState,
	keyCode: Enum.KeyCode
): Enum.ContextActionResult
	local pressed = inputState == Enum.UserInputState.Begin
	if not pressed and inputState ~= Enum.UserInputState.End and inputState ~= Enum.UserInputState.Cancel then
		return Enum.ContextActionResult.Pass
	end

	held[action] = pressed
	local consumed = not binding.passThrough
	local list = listeners[action]
	if list then
		for _, listener in list do
			if listener(pressed, keyCode) then
				consumed = true
			end
		end
	end
	return if consumed then Enum.ContextActionResult.Sink else Enum.ContextActionResult.Pass
end

function InputController.init()
	for action, binding in InputConfig.BINDINGS do
		ContextActionService:BindActionAtPriority(
			`AG_{action}`,
			function(_: string, inputState: Enum.UserInputState, input: InputObject): Enum.ContextActionResult
				return dispatch(action :: Action, binding, inputState, input.KeyCode)
			end,
			false,
			InputConfig.PRIORITY,
			table.unpack(binding.keys)
		)
	end
end

return InputController
