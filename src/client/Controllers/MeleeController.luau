--!strict
-- The look of melee moves (Config/Melee) on every rig: a pale trail off the blade while it
-- moves fast relative to the body (a swing, not a walk), and the critical attack's tell, a red
-- glint flaring at the blade as it's wound up. The moves themselves are WeaponController's
-- (local) and the server's; the poses are Util/Pose's.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Debris = game:GetService("Debris")

local Shared = ReplicatedStorage.Shared
local CombatConfig = require(Shared.Config.Combat)
local Weapons = require(Shared.Config.Weapons)
local MeleeConfig = require(Shared.Config.Melee)
local WeaponController = require(script.Parent.WeaponController)
local SoundController = require(script.Parent.SoundController)

type Blade = { tool: Tool, tip: Attachment, trail: Trail, last: Vector3? }

local TRAIL_SPEED = 20 -- studs per second of the tip against the body before the trail shows
local GLINT = Color3.fromRGB(255, 70, 50)

local blades: { [Tool]: Blade } = {}

local MeleeController = { priority = 52 }

-- The blade's base and tip: the far end of the tool along its longest axis from the grip.
local function bladeOf(tool: Tool): Blade?
	local handle = tool:FindFirstChild("Handle")
	if handle == nil or not handle:IsA("BasePart") then
		return nil
	end
	local frame = handle.CFrame
	local far, farDistance = Vector3.zero, 0
	for _, part in tool:GetDescendants() do
		if part:IsA("BasePart") then
			local half = part.Size / 2
			for _, corner in
				{
					Vector3.new(half.X, half.Y, half.Z),
					Vector3.new(-half.X, -half.Y, -half.Z),
					Vector3.new(half.X, -half.Y, half.Z),
					Vector3.new(-half.X, half.Y, -half.Z),
				}
			do
				local point = frame:PointToObjectSpace(part.CFrame:PointToWorldSpace(corner))
				if point.Magnitude > farDistance then
					far, farDistance = point, point.Magnitude
				end
			end
		end
	end
	if farDistance < 0.3 then
		return nil
	end
	local base = Instance.new("Attachment")
	base.Name = "AG_BladeBase"
	base.Position = far * 0.35
	base.Parent = handle
	local tip = Instance.new("Attachment")
	tip.Name = "AG_BladeTip"
	tip.Position = far
	tip.Parent = handle
	local trail = Instance.new("Trail")
	trail.Attachment0 = base
	trail.Attachment1 = tip
	trail.Lifetime = 0.14
	trail.MinLength = 0.05
	trail.FaceCamera = false
	trail.LightEmission = 0.6
	trail.Color = ColorSequence.new(Color3.fromRGB(235, 232, 222))
	trail.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.35),
		NumberSequenceKeypoint.new(1, 1),
	})
	trail.Enabled = false
	trail.Parent = handle
	return { tool = tool, tip = tip, trail = trail, last = nil }
end

local function glint(model: Model, color: Color3?)
	local tint = color or GLINT
	-- a person flashes at the hand (the blade); a creature at the head (the jaws)
	local hand = model:FindFirstChild("RightHand")
		or model:FindFirstChild("Head")
		or model:FindFirstChild("HumanoidRootPart")
	if hand == nil or not hand:IsA("BasePart") then
		return
	end
	local tool = model:FindFirstChildOfClass("Tool")
	local blade = if tool then blades[tool] else nil
	local at: Instance = if blade then blade.tip else hand
	local gui = Instance.new("BillboardGui")
	gui.Size = UDim2.fromScale(0.1, 0.1)
	gui.LightInfluence = 0
	gui.AlwaysOnTop = true
	gui.Adornee = at :: any
	local star = Instance.new("ImageLabel")
	star.BackgroundTransparency = 1
	star.AnchorPoint = Vector2.new(0.5, 0.5)
	star.Position = UDim2.fromScale(0.5, 0.5)
	star.Size = UDim2.fromScale(1, 1)
	star.Image = "rbxasset://textures/particles/sparkles_main.dds"
	star.ImageColor3 = tint
	star.Parent = gui
	gui.Parent = hand
	local grow =
		TweenService:Create(gui, TweenInfo.new(0.16, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
			Size = UDim2.fromScale(3.4, 3.4),
		})
	local fade = TweenService:Create(
		star,
		TweenInfo.new(0.3, Enum.EasingStyle.Quad, Enum.EasingDirection.In, 0, false, 0.12),
		{
			ImageTransparency = 1,
			Rotation = 90,
		}
	)
	grow:Play()
	fade:Play()
	local light = Instance.new("PointLight")
	light.Color = tint
	light.Range = 10
	light.Brightness = 3
	light.Parent = hand
	Debris:AddItem(gui, 0.5)
	Debris:AddItem(light, 0.25)
	SoundController.playAt("Draw", hand.Position)
end

local function watch(instance: Instance)
	if not instance:IsA("Model") then
		return
	end
	local model = instance :: Model
	-- an enemy's tell before it strikes (Config/Melee TELLS): green parry, red dodge
	model:GetAttributeChangedSignal("TellAt"):Connect(function()
		local kind = model:GetAttribute("TellKind")
		if model:GetAttribute("TellAt") ~= nil then
			glint(
				model,
				if kind == "Dodge" then MeleeConfig.TELLS.dodgeColor else MeleeConfig.TELLS.parryColor
			)
		end
	end)
	model:GetAttributeChangedSignal("CritAt"):Connect(function()
		if model:GetAttribute("CritAt") ~= nil then
			glint(model)
		end
	end)
end

function MeleeController.start()
	local tag = CombatConfig.COMBATANT_TAG
	CollectionService:GetInstanceAddedSignal(tag):Connect(watch)
	for _, instance in CollectionService:GetTagged(tag) do
		watch(instance)
	end
	WeaponController.Swung:Connect(function(_def: Weapons.WeaponDef, kind: number)
		local character = Players.LocalPlayer.Character
		local root = character and character:FindFirstChild("HumanoidRootPart")
		if kind ~= 5 and root and root:IsA("BasePart") then
			SoundController.playAt("Draw", root.Position)
		end
	end)
	local function profiledMelee(dt: number)
		for _, instance in CollectionService:GetTagged(tag) do
			local tool = instance:FindFirstChildOfClass("Tool")
			if tool == nil or blades[tool] then
				continue
			end
			local def = Weapons.get(tool.Name)
			if def and def.melee then
				local blade = bladeOf(tool)
				if blade then
					blades[tool] = blade
				end
			end
		end
		for tool, blade in blades do
			local model = tool.Parent
			local root = if model then model:FindFirstChild("HumanoidRootPart") else nil
			if root == nil or not root:IsA("BasePart") or not tool:IsDescendantOf(game) then
				if not tool:IsDescendantOf(game) then
					blades[tool] = nil
				end
				continue
			end
			local relative = root.CFrame:PointToObjectSpace(blade.tip.WorldPosition)
			local last = blade.last
			blade.last = relative
			blade.trail.Enabled = last ~= nil and dt > 0 and (relative - last).Magnitude / dt > TRAIL_SPEED
		end
	end
	RunService.RenderStepped:Connect(function(dt: number)
		debug.profilebegin("AG_Melee")
		profiledMelee(dt)
		debug.profileend()
	end)
end

return MeleeController
