--!strict
-- What your own condition does to your sight: one colour correction on the camera, apart from the
-- world's (SkyController). Whatever wants a say (being hurt, the fallout, the menu's backdrop) sets
-- a layer by name each time it changes, and the layers are combined into the one effect.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local GradeLayers = require(ReplicatedStorage.Shared.Util.GradeLayers)

local layers: { [string]: GradeLayers.Layer } = {}

local effect: ColorCorrectionEffect

local function write()
	local grade = GradeLayers.combine(layers)
	effect.TintColor = grade.tint
	effect.Saturation = grade.saturation
	effect.Contrast = grade.contrast
	effect.Brightness = grade.brightness
end

-- A destroyed camera takes its effect with it, so each camera gets its own.
local function attach()
	if effect then
		effect:Destroy()
	end
	effect = Instance.new("ColorCorrectionEffect")
	effect.Name = "AG_PlayerGrade"
	write()
	effect.Parent = Workspace.CurrentCamera
end
attach()

local PlayerGrade = {}

-- Sets the layer called `name`, or takes it off (nil).
function PlayerGrade.set(name: string, layer: GradeLayers.Layer?)
	if layer == nil and layers[name] == nil then
		return
	end
	layers[name] = layer :: any
	write()
end

function PlayerGrade.start()
	Workspace:GetPropertyChangedSignal("CurrentCamera"):Connect(attach)
	attach()
end

return PlayerGrade
