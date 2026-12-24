--!strict
-- First-person weapon while aiming down sights. In first person the character
-- (and the gun in its hand) is hidden, so a local copy of the weapon is posed in
-- front of the camera with its Sight attachment on the screen center, plus
-- the drift of its sights as it swings (CameraController.getDrift; guns without one sway with the
-- mouse) and a kick per shot: each gun its own (Config/Weapons kick),
-- pivoting at the grip, half its muzzle climb so the sight stays readable through a string.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local WeaponHolds = require(Shared.Config.WeaponHolds)
local Weapons = require(Shared.Config.Weapons)
local Spring = require(Shared.Util.Spring)
local GunFeel = require(Shared.Util.GunFeel)
local WeaponModel = require(Shared.Util.WeaponModel)
local CameraController = require(script.Parent.CameraController)
local WeaponController = require(script.Parent.WeaponController)

type WeaponDef = Weapons.WeaponDef

local SWAY_PER_PIXEL = 0.0025
local SWAY_LIMIT = 0.06
local KICK_IMPULSE = 14 -- a gun without its own kick
local AIMED_CLIMB = 0.5 -- the share of a gun's muzzle climb seen down the sight
local DRIFT_ROLL = 1.5 -- a gun swung sideways also tips over, this many times its sideways drift
local RAISE_OFFSET = CFrame.new(0.3, -0.4, 0.1) -- where the gun starts as it comes up to the eye

local model: Model? = nil
local builtLook: string? = nil -- the item's own look the model was built with (Config/Items model)
local sightOffset = CFrame.identity
local muzzle: Attachment? = nil
local sway = Spring.vector(Vector3.zero, 12, 0.7)
local kick = Spring.new(0, 18, 0.55)
local tilt = Spring.new(0, 18, 0.55) -- degrees the kick tips the gun sideways

local ViewmodelController = { priority = 55 }

-- World position of the viewmodel muzzle while it is on screen, else nil.
function ViewmodelController.getMuzzlePosition(): Vector3?
	if model and model.Parent and muzzle then
		return muzzle.WorldPosition
	end
	return nil
end

-- Blocky arms on the gun, coloured like the character's own, so the aimed view is hands
-- holding a weapon and not a floating one.
local function addArms(built: Model, handle: BasePart, def: WeaponDef)
	local hold = WeaponHolds[def.hold or def.class]
	local character = Players.LocalPlayer.Character
	local function limb(name: string, source: string, size: Vector3, frame: CFrame)
		local part = Instance.new("Part")
		part.Name = name
		part.Size = size
		part.CanCollide = false
		part.CanQuery = false
		part.CanTouch = false
		part.Massless = true
		part.Material = Enum.Material.SmoothPlastic
		local body = character and character:FindFirstChild(source)
		part.Color = if body and body:IsA("BasePart") then body.Color else Color3.fromRGB(120, 110, 95)
		local sleeve = character and character:GetAttribute("SleeveColor")
		if typeof(sleeve) == "Color3" and string.find(name, "Forearm") then
			part.Color = sleeve
		end
		part.CFrame = handle.CFrame * frame
		local weld = Instance.new("WeldConstraint")
		weld.Part0 = handle
		weld.Part1 = part
		weld.Parent = part
		part.Parent = built
	end
	-- elbows stay in front of the eye: past it, a forearm runs through the camera and fills
	-- the corner of the screen
	local sight = (handle:FindFirstChild("Sight") :: Attachment).Position
	local nearest = sight.Z + def.ads.eyeDistance - 0.45
	local function arm(side: string, hand: Vector3, elbow: Vector3)
		elbow = Vector3.new(elbow.X, elbow.Y, math.min(elbow.Z, nearest))
		local toward = (elbow - hand).Unit
		local length = (elbow - hand).Magnitude
		limb(side .. "Hand", side .. "Hand", Vector3.new(0.3, 0.26, 0.34), CFrame.lookAlong(hand, toward))
		limb(
			side .. "Forearm",
			side .. "LowerArm",
			Vector3.new(0.3, 0.3, length),
			CFrame.lookAlong(hand + toward * (length / 2 + 0.12), toward)
		)
	end
	arm("Right", Vector3.new(0.02, -0.14, 0.06), Vector3.new(0.75, -1.0, 1.4))
	if hold and hold.support then
		local support = hold.support
		arm("Left", support - Vector3.new(0, 0.12, 0), support + Vector3.new(-1.0, -0.75, 1.15))
	end
end

-- The look of the gun in hand: the item's own (CombatService sets WeaponModel), else the gun's.
local function lookInHand(def: WeaponDef?): string?
	local character = Players.LocalPlayer.Character
	-- only the look of the gun the server says is in hand (the two attributes land one at a time)
	if character == nil or def == nil or character:GetAttribute("Weapon") ~= def.id then
		return nil
	end
	local look = character:GetAttribute("WeaponModel")
	return if type(look) == "string" then look else nil
end

local function rebuild(def: WeaponDef?)
	if model then
		model:Destroy()
		model = nil
		muzzle = nil
	end
	kick:reset(0)
	tilt:reset(0)
	builtLook = lookInHand(def)
	if def == nil or def.melee then
		return -- the aim view is for guns; a blade can't aim (and has no sight)
	end
	local built = WeaponModel.build(def, true, builtLook)
	local handle = built.PrimaryPart :: BasePart
	local sight = handle:FindFirstChild("Sight")
	sightOffset = if sight and sight:IsA("Attachment") then sight.CFrame else CFrame.identity
	muzzle = handle:FindFirstChild("Muzzle") :: Attachment?
	addArms(built, handle, def)
	for _, descendant in built:GetDescendants() do
		if descendant:IsA("BasePart") then
			descendant.CastShadow = false
		end
	end
	model = built
end

local function render(dt: number)
	local camera = Workspace.CurrentCamera
	local def = WeaponController.getEquipped()
	if def and lookInHand(def) ~= builtLook then
		rebuild(def) -- the same gun, another look (a scrap pistol after a P9)
	end
	local current = model
	local threshold = CameraController.FIRST_PERSON_THRESHOLD
	local alpha = CameraController.getAimAlpha()
	-- a scoped sight shows the scope's view instead of the gun (HudController/Scope)
	local scoped = def ~= nil and def.ads.sight == "Scope"
	-- the kick settles whether or not the gun is on screen, so shots from the hip don't pile up
	-- and all let go at once on the next aim
	kick:step(dt)
	tilt:step(dt)
	if camera == nil or current == nil or def == nil or alpha <= threshold or scoped then
		if current and current.Parent then
			current.Parent = nil
		end
		return
	end
	if current.Parent ~= camera then
		current.Parent = camera
	end

	local mouse = UserInputService:GetMouseDelta()
	sway.target = Vector3.new(
		math.clamp(-mouse.Y * SWAY_PER_PIXEL, -SWAY_LIMIT, SWAY_LIMIT),
		math.clamp(-mouse.X * SWAY_PER_PIXEL, -SWAY_LIMIT, SWAY_LIMIT),
		0
	)
	sway:step(dt)

	local raise = (alpha - threshold) / (1 - threshold)
	local eased = 1 - (1 - raise) ^ 3
	local aimed = CFrame.new(0, 0, -def.ads.eyeDistance) * sightOffset:Inverse()
	-- a drifting gun turns about the eye, so its sights stay on the line its rounds take
	local drifts = def.handling ~= nil and def.handling.drift ~= nil
	local drift = CameraController.getDrift()
	local driftFrame = if drifts
		then CFrame.Angles(drift.Y, drift.X, 0) * CFrame.Angles(0, 0, drift.X * DRIFT_ROLL)
		else CFrame.identity
	local swayFrame = if drifts
		then CFrame.identity
		else CFrame.Angles(sway.position.X, sway.position.Y, sway.position.Y * 0.6)
	local felt = def.kick
	local back = if felt then felt.back else 0.1
	local climb = if felt then math.rad(felt.pitch) * AIMED_CLIMB else 0.04
	local kickFrame = CFrame.new(0, 0, kick.position * back)
		* CFrame.Angles(kick.position * climb, 0, math.rad(tilt.position))
	current:PivotTo(
		camera.CFrame * driftFrame * (RAISE_OFFSET * aimed):Lerp(aimed, eased) * swayFrame * kickFrame
	)
end

function ViewmodelController.init()
	WeaponController.EquippedChanged:Connect(rebuild)
	WeaponController.Fired:Connect(function(def: WeaponDef)
		local felt = def.kick
		if felt then
			kick.frequency, kick.damping = felt.frequency, felt.damping
			kick.velocity += GunFeel.impulseForPeak(1, felt.frequency, felt.damping)
			if felt.roll then
				tilt.frequency, tilt.damping = felt.frequency, felt.damping
				local side = if math.random() < 0.5 then -1 else 1
				tilt.velocity += side * GunFeel.impulseForPeak(felt.roll, felt.frequency, felt.damping)
			end
		else
			kick.frequency, kick.damping = 18, 0.55
			kick.velocity += KICK_IMPULSE
		end
	end)
end

function ViewmodelController.start()
	RunService:BindToRenderStep("AG_Viewmodel", Enum.RenderPriority.Camera.Value + 3, function(dt: number)
		debug.profilebegin("AG_Viewmodel")
		render(dt)
		debug.profileend()
	end)
end

return ViewmodelController
