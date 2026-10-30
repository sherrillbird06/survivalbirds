--!strict
-- Flashlight toggle (brief §5.4; Config/Flashlight). L asks the server to
-- switch the light; the server owns the beam and the battery and reports
-- both back for the HUD's battery tag.

local ContextActionService = game:GetService("ContextActionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local Types = require(Shared.Types)
local Net = require(Shared.Net)
local FlashlightConfig = require(Shared.Config.Flashlight)
local InputConfig = require(Shared.Config.Input)
local MenuController = require(script.Parent.MenuController)

local state: Types.FlashlightState? = nil

local FlashlightController = { priority = 47 }

-- Latest light state, for the HUD.
function FlashlightController.getState(): Types.FlashlightState?
	return state
end

-- Switches the light on or off (the L key, or the touch button).
function FlashlightController.toggle()
	if not MenuController.isOpen() then
		local current = state
		Net.Flashlight:fireServer(not (current ~= nil and current.on))
	end
end

function FlashlightController.init()
	Net.FlashlightState:onClient(function(payload: Types.FlashlightState)
		state = payload
	end)
end

function FlashlightController.start()
	ContextActionService:BindActionAtPriority(
		"AG_Flashlight",
		function(_: string, inputState: Enum.UserInputState): Enum.ContextActionResult
			if inputState == Enum.UserInputState.Begin then
				FlashlightController.toggle()
			end
			return Enum.ContextActionResult.Sink
		end,
		false,
		InputConfig.PRIORITY + 5,
		FlashlightConfig.KEY
	)
end

return FlashlightController
