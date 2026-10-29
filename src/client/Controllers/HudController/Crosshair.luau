--!strict
-- Tight circular crosshair whose radius matches the weapon's current spread cone,
-- and the red-dot reticle shown when aiming through a red-dot sight. Iron sights
-- need no overlay: the viewmodel's posts line up with the screen center.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Theme = require(ReplicatedStorage.Shared.Config.Theme)
local CameraController = require(script.Parent.Parent.CameraController)
local WeaponController = require(script.Parent.Parent.WeaponController)

local MIN_DIAMETER = 8
local MAX_DIAMETER = 160
local RED_DOT = Color3.fromRGB(255, 48, 40)

local Crosshair = {}

local function circle(parent: Instance, name: string): Frame
	local frame = Instance.new("Frame")
	frame.Name = name
	frame.AnchorPoint = Vector2.new(0.5, 0.5)
	frame.Position = UDim2.fromScale(0.5, 0.5)
	frame.BackgroundTransparency = 1
	frame.Parent = parent
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(1, 0)
	corner.Parent = frame
	return frame
end

function Crosshair.mount(gui: ScreenGui): ((dt: number) -> ())?
	local ring = circle(gui, "Crosshair")
	ring.Size = UDim2.fromOffset(MIN_DIAMETER, MIN_DIAMETER)
	local stroke = Instance.new("UIStroke")
	stroke.Color = Theme.TEXT
	stroke.Thickness = 1.25
	stroke.Transparency = 0.15
	stroke.Parent = ring

	local dot = circle(gui, "RedDot")
	dot.Size = UDim2.fromOffset(4, 4)
	dot.BackgroundColor3 = RED_DOT
	dot.BackgroundTransparency = 0
	dot.Visible = false

	return function()
		local camera = Workspace.CurrentCamera
		if camera == nil then
			return
		end
		local def = WeaponController.getEquipped()
		local aimedIn = CameraController.getAimAlpha() > CameraController.FIRST_PERSON_THRESHOLD

		ring.Visible = not aimedIn
		dot.Visible = aimedIn and def ~= nil and def.ads.sight == "RedDot"

		-- Project the spread cone onto the screen: tan(spread) / tan(fov / 2) of half the viewport height.
		local spread = math.rad(WeaponController.getSpread())
		local halfHeight = camera.ViewportSize.Y / 2
		local radius = math.tan(spread) / math.tan(math.rad(camera.FieldOfView / 2)) * halfHeight
		local diameter = math.clamp(radius * 2, MIN_DIAMETER, MAX_DIAMETER)
		ring.Size = UDim2.fromOffset(diameter, diameter)
	end
end

return Crosshair
