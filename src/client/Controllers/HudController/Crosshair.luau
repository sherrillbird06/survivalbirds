--!strict
-- The combat HUD's reticle (docs/superpowers/specs/2026-12-10-combat-ui-design.md): a thin circle
-- whose radius matches the weapon's current spread cone, a small dot for a blade, and the red dot
-- shown when aiming through a red-dot sight. All of it sits where the round will go (AimPoint). Iron
-- sights need no overlay: the viewmodel's own posts line up with that point.

local Workspace = game:GetService("Workspace")

local CameraController = require(script.Parent.Parent.CameraController)
local WeaponController = require(script.Parent.Parent.WeaponController)
local HudStyle = require(script.Parent.HudStyle)
local aimPoint = require(script.Parent.AimPoint)

local MIN_DIAMETER = 10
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

function Crosshair.mount(_gui: ScreenGui, combat: Frame): ((dt: number) -> ())?
	local holder = Instance.new("Frame")
	holder.Name = "Reticle"
	holder.AnchorPoint = Vector2.new(0.5, 0.5)
	holder.Position = UDim2.fromScale(0.5, 0.5)
	holder.Size = UDim2.fromOffset(MAX_DIAMETER + 8, MAX_DIAMETER + 8)
	holder.BackgroundTransparency = 1
	holder.Parent = combat

	local ring = circle(holder, "Ring")
	ring.Size = UDim2.fromOffset(MIN_DIAMETER, MIN_DIAMETER)
	local stroke = Instance.new("UIStroke")
	stroke.Color = HudStyle.WHITE
	stroke.Thickness = 1
	stroke.Transparency = 0.25
	stroke.Parent = ring

	local bladeDot = circle(holder, "BladeDot")
	bladeDot.Size = UDim2.fromOffset(3, 3)
	bladeDot.BackgroundColor3 = HudStyle.WHITE
	bladeDot.BackgroundTransparency = 0.2
	bladeDot.Visible = false

	local dot = circle(holder, "RedDot")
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

		local blade = def ~= nil and def.melee == true
		ring.Visible = not aimedIn and not blade
		bladeDot.Visible = blade
		dot.Visible = aimedIn and def ~= nil and not blade and def.ads.sight == "RedDot"

		-- Project the spread cone onto the screen: tan(spread) / tan(fov / 2) of half the viewport height.
		local spread = math.rad(WeaponController.getSpread())
		local halfHeight = camera.ViewportSize.Y / 2
		local radius = math.tan(spread) / math.tan(math.rad(camera.FieldOfView / 2)) * halfHeight
		local diameter = math.clamp(radius * 2, MIN_DIAMETER, MAX_DIAMETER)
		ring.Size = UDim2.fromOffset(diameter, diameter)
		holder.Position = aimPoint()
	end
end

return Crosshair
