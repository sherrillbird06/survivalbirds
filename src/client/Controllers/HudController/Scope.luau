--!strict
-- The scoped sight's view (the K-91's 4x scope, Config/Weapons ads.sight = "Scope"): aimed past the
-- first-person point, the screen goes black outside a round lens, with thin black crosshairs and a
-- thicker post rising from below. The gun's own model is hidden meanwhile (ViewmodelController).
-- Its own ScreenGui, under the HUD (so the weapon cluster still reads) and over the gas mask's visor.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local ScopeMath = require(ReplicatedStorage.Shared.Util.Scope)
local CameraController = require(script.Parent.Parent.CameraController)
local WeaponController = require(script.Parent.Parent.WeaponController)

local BLACK = Color3.new(0, 0, 0)
local HAIR = 2 -- px, the thin crosshairs
local POST = 6 -- px, the post from below
local RIM = 14 -- px, the soft dark edge just inside the lens

local Scope = {}

local function bar(parent: Instance, name: string): Frame
	local frame = Instance.new("Frame")
	frame.Name = name
	frame.BackgroundColor3 = BLACK
	frame.BorderSizePixel = 0
	frame.Parent = parent
	return frame
end

function Scope.mount(_gui: ScreenGui): ((dt: number) -> ())?
	local screen = Instance.new("ScreenGui")
	screen.Name = "AG_Scope"
	screen.IgnoreGuiInset = true
	screen.ScreenInsets = Enum.ScreenInsets.None
	screen.ResetOnSpawn = false
	screen.DisplayOrder = -1
	screen.Enabled = false

	local lens = Instance.new("Frame")
	lens.Name = "Lens"
	lens.AnchorPoint = Vector2.new(0.5, 0.5)
	lens.Position = UDim2.fromScale(0.5, 0.5)
	lens.BackgroundTransparency = 1
	lens.Parent = screen
	local round = Instance.new("UICorner")
	round.CornerRadius = UDim.new(0.5, 0)
	round.Parent = lens
	local ring = Instance.new("UIStroke")
	ring.Color = BLACK
	ring.BorderStrokePosition = Enum.BorderStrokePosition.Outer
	ring.Parent = lens
	-- the lens darkens toward its edge, as a real eyepiece does
	local rimFrame = Instance.new("Frame")
	rimFrame.Name = "Rim"
	rimFrame.Size = UDim2.fromScale(1, 1)
	rimFrame.BackgroundTransparency = 1
	rimFrame.Parent = lens
	round:Clone().Parent = rimFrame
	local rim = Instance.new("UIStroke")
	rim.Color = BLACK
	rim.Thickness = RIM
	rim.BorderStrokePosition = Enum.BorderStrokePosition.Inner
	rim.Parent = rimFrame

	local across = bar(lens, "Across")
	across.AnchorPoint = Vector2.new(0.5, 0.5)
	across.Position = UDim2.fromScale(0.5, 0.5)
	across.Size = UDim2.new(1, 0, 0, HAIR)
	local above = bar(lens, "Above")
	above.AnchorPoint = Vector2.new(0.5, 0)
	above.Position = UDim2.fromScale(0.5, 0)
	above.Size = UDim2.new(0, HAIR, 0.5, 0)
	local post = bar(lens, "Post")
	post.AnchorPoint = Vector2.new(0.5, 1)
	post.Position = UDim2.fromScale(0.5, 1)
	post.Size = UDim2.new(0, POST, 0.5, 0)

	local parts: { Frame } = { across, above, post }
	local shown = -1
	local sized = Vector2.zero
	screen.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")

	return function()
		local camera = Workspace.CurrentCamera
		local def = WeaponController.getEquipped()
		local alpha = 0
		if camera and def and not def.melee and def.ads.sight == "Scope" then
			alpha =
				ScopeMath.alpha(CameraController.getSightsAlpha(), CameraController.FIRST_PERSON_THRESHOLD)
		end
		if camera and camera.ViewportSize ~= sized then
			sized = camera.ViewportSize
			local diameter, stroke = ScopeMath.ring(sized)
			lens.Size = UDim2.fromOffset(diameter, diameter)
			ring.Thickness = stroke
		end
		if alpha == shown then
			return
		end
		shown = alpha
		screen.Enabled = alpha > 0
		ring.Transparency = 1 - alpha
		rim.Transparency = 1 - alpha * 0.55
		for _, part in parts do
			part.BackgroundTransparency = 1 - alpha
		end
	end
end

return Scope
