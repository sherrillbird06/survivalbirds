--!strict
-- Where on the screen the next round will go. The sights drift as the gun swings and a shot's punch
-- moves the picture, so it isn't always the centre; the reticle and the hit marks both sit on it.

local Workspace = game:GetService("Workspace")

local CameraController = require(script.Parent.Parent.CameraController)

local DEPTH = 500 -- studs down the aim line
local CENTRE = UDim2.fromScale(0.5, 0.5)
-- Past this the camera is looking at something else (the watch close-up), not along the aim.
local AWAY = math.cos(math.rad(12))

return function(): UDim2
	local camera = Workspace.CurrentCamera
	local aim = CameraController.getAimCFrame()
	if camera == nil or camera.CFrame.LookVector:Dot(aim.LookVector) < AWAY then
		return CENTRE
	end
	local at = camera:WorldToViewportPoint(aim.Position + aim.LookVector * DEPTH)
	local size = camera.ViewportSize
	return UDim2.new(0.5, math.round(at.X - size.X / 2), 0.5, math.round(at.Y - size.Y / 2))
end
