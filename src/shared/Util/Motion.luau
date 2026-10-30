--!strict
-- Small UI motion helpers (brief §10: UI animation). Panels ease in when they
-- open; buttons and selected slots give a quick pop.

local TweenService = game:GetService("TweenService")

local REVEAL = TweenInfo.new(0.2, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
local POP = TweenInfo.new(0.16, Enum.EasingStyle.Back, Enum.EasingDirection.Out)
local SCALE_NAME = "AG_MotionScale"

local Motion = {}

-- The object's own motion UIScale; nil when it already has another UIScale (one
-- fitting it to the screen), since an object can only use one.
local function motionScale(object: GuiObject): UIScale?
	local existing = object:FindFirstChildOfClass("UIScale")
	if existing and existing.Name ~= SCALE_NAME then
		return nil
	end
	if existing then
		return existing
	end
	local made = Instance.new("UIScale")
	made.Name = SCALE_NAME
	made.Parent = object
	return made
end

-- Eases a screen's panels in: each visible top-level element rises 12px into
-- place and grows from 96%.
function Motion.reveal(gui: LayerCollector)
	for _, child in gui:GetChildren() do
		if child:IsA("GuiObject") and child.Visible then
			local home = child:GetAttribute("MotionHome")
			if typeof(home) ~= "UDim2" then
				home = child.Position
				child:SetAttribute("MotionHome", home)
			end
			child.Position = (home :: UDim2) + UDim2.fromOffset(0, 12)
			TweenService:Create(child, REVEAL, { Position = home }):Play()
			local scale = motionScale(child)
			if scale then
				scale.Scale = 0.96
				TweenService:Create(scale, REVEAL, { Scale = 1 }):Play()
			end
		end
	end
end

-- A quick pop (pressed, selected): grows by `amount` and springs back.
function Motion.pop(object: GuiObject, amount: number?)
	local scale = motionScale(object)
	if scale then
		scale.Scale = 1 + (amount or 0.08)
		TweenService:Create(scale, POP, { Scale = 1 }):Play()
	end
end

-- Held down: shrinks slightly until released.
function Motion.press(object: GuiObject, down: boolean)
	local scale = motionScale(object)
	if scale then
		TweenService:Create(scale, TweenInfo.new(0.08), { Scale = if down then 0.92 else 1 }):Play()
	end
end

return Motion
