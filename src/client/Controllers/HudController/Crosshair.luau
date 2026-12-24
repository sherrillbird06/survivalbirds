--!strict
-- The combat HUD's reticle (docs/superpowers/specs/2026-12-10-combat-ui-design.md): a thin circle
-- that never closes tighter than RING_SHARE of the screen, opens with the weapon's spread cone past
-- that and jumps open on every round (as Factions: Rearmed's does), a small dot for a blade, and the red dot
-- shown when aiming through a red-dot sight. All of it sits where the round will go (AimPoint). Iron
-- sights need no overlay: the viewmodel's own posts line up with that point.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Weapons = require(ReplicatedStorage.Shared.Config.Weapons)

local CameraController = require(script.Parent.Parent.CameraController)
local WeaponController = require(script.Parent.Parent.WeaponController)
local HudStyle = require(script.Parent.HudStyle)
local aimPoint = require(script.Parent.AimPoint)

local RING_SHARE = 0.05 -- of the screen's height, held steady
local POP = 0.3 -- each round opens the ring this much, and it is closed again in about 0.25 s
local POP_FADE = 11
local MAX_DIAMETER = 200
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
	ring.Size = UDim2.fromOffset(40, 40)
	local stroke = Instance.new("UIStroke")
	stroke.Color = HudStyle.WHITE
	stroke.Thickness = 2
	stroke.Transparency = 0.15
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

	local pop = 0
	WeaponController.Fired:Connect(function(def: Weapons.WeaponDef)
		if not def.melee then
			pop = 1
		end
	end)

	return function(dt: number)
		pop *= math.exp(-POP_FADE * dt)
		local camera = Workspace.CurrentCamera
		if camera == nil then
			return
		end
		local def = WeaponController.getEquipped()
		local aimedIn = CameraController.getSightsAlpha() > CameraController.FIRST_PERSON_THRESHOLD

		local blade = def ~= nil and def.melee == true
		ring.Visible = not aimedIn and not blade
		bladeDot.Visible = blade
		dot.Visible = aimedIn and def ~= nil and not blade and def.ads.sight == "RedDot"

		-- Project the spread cone onto the screen: tan(spread) / tan(fov / 2) of half the viewport height.
		local spread = math.rad(WeaponController.getSpread())
		local halfHeight = camera.ViewportSize.Y / 2
		local radius = math.tan(spread) / math.tan(math.rad(camera.FieldOfView / 2)) * halfHeight
		local diameter =
			math.min(math.max(radius * 2, camera.ViewportSize.Y * RING_SHARE) * (1 + POP * pop), MAX_DIAMETER)
		ring.Size = UDim2.fromOffset(diameter, diameter)
		holder.Position = aimPoint()
	end
end

return Crosshair
