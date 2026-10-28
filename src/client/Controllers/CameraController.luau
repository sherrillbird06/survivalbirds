--!strict
-- Over-the-shoulder camera (brief §3.1): spring-smoothed shoulder swap,
-- spherecast wall collision, lean/peek, stance eye height, sprint FOV kick,
-- ADS that pushes into first person, and a trauma-based shake API.
-- The camera is Scriptable, so Roblox's default camera scripts stay out of the way.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Types = require(Shared.Types)
local CameraConfig = require(Shared.Config.Camera)
local Spring = require(Shared.Util.Spring)
local InputController = require(script.Parent.InputController)
local ProfileController = require(script.Parent.ProfileController)

local FIRST_PERSON_THRESHOLD = 0.85 -- aim spring position past which the character is hidden

local player = Players.LocalPlayer

local yaw = 0
local pitch = 0
local aiming = false
local sprinting = false
local leanLeft = false
local leanRight = false
local rightShoulder = ProfileController.settings().rightShoulder
local defaultShoulder = rightShoulder
local trauma = 0
local gamepadLook = Vector2.zero
local characterHidden = false

local function newSpring(initial: number, tuning: { frequency: number, damping: number })
	return Spring.new(initial, tuning.frequency, tuning.damping)
end

local shoulder = newSpring(if rightShoulder then 1 else -1, CameraConfig.SHOULDER_SPRING)
local aim = newSpring(0, CameraConfig.AIM_SPRING)
local lean = newSpring(0, CameraConfig.LEAN_SPRING)
local height = newSpring(0, CameraConfig.HEIGHT_SPRING)
local fov = newSpring(ProfileController.settings().fieldOfView, CameraConfig.FOV_SPRING)

local castParams = RaycastParams.new()
castParams.FilterType = Enum.RaycastFilterType.Exclude
castParams.RespectCanCollide = true -- foliage and decals (CanCollide off) never block the camera

local CameraController = { priority = 20 }

function CameraController.isAiming(): boolean
	return aiming
end

function CameraController.isLeaning(): boolean
	return leanLeft ~= leanRight
end

-- Horizontal look angle; MovementController faces the character along it while aiming.
function CameraController.getYaw(): number
	return yaw
end

-- Eye height offset for the current stance (driven by MovementController).
function CameraController.setStanceHeight(offset: number)
	height.target = offset
end

function CameraController.setSprinting(on: boolean)
	sprinting = on
end

-- Adds shake trauma in [0, 1]; it stacks and decays on its own (explosions, heavy hits).
function CameraController.shake(amount: number)
	trauma = math.clamp(trauma + amount, 0, 1)
end

local function setCharacterHidden(character: Model, hidden: boolean)
	characterHidden = hidden
	local modifier = if hidden then 1 else 0
	for _, descendant in character:GetDescendants() do
		if descendant:IsA("BasePart") then
			descendant.LocalTransparencyModifier = modifier
		end
	end
end

-- Moves from `from` toward `to`, stopping short of anything collidable in between.
local function sweep(from: Vector3, to: Vector3): Vector3
	local offset = to - from
	if offset.Magnitude < 1e-3 then
		return to
	end
	local hit = Workspace:Spherecast(from, CameraConfig.COLLISION_RADIUS, offset, castParams)
	if hit then
		return from + offset.Unit * hit.Distance
	end
	return to
end

local function readLookInput(dt: number, settings: Types.Settings)
	local sensitivity = settings.mouseSensitivity
		* (if aiming then settings.aimSensitivity else 1)
		* (fov.position / settings.fieldOfView) -- keep angular speed consistent when zoomed

	local mouse = UserInputService:GetMouseDelta()
	yaw -= mouse.X * CameraConfig.MOUSE_RADIANS_PER_PIXEL * sensitivity
	pitch -= mouse.Y * CameraConfig.MOUSE_RADIANS_PER_PIXEL * sensitivity

	if gamepadLook.Magnitude > CameraConfig.GAMEPAD_DEADZONE then
		local step = CameraConfig.GAMEPAD_RADIANS_PER_SECOND * sensitivity * dt
		yaw -= gamepadLook.X * step
		pitch += gamepadLook.Y * step
	end

	pitch = math.clamp(pitch, CameraConfig.PITCH_MIN, CameraConfig.PITCH_MAX)
end

local function shakeRotation(dt: number): CFrame
	if trauma <= 0 then
		return CFrame.identity
	end
	trauma = math.max(0, trauma - CameraConfig.SHAKE_DECAY * dt)
	local strength = trauma * trauma * CameraConfig.SHAKE_MAX_ANGLE
	local t = os.clock() * CameraConfig.SHAKE_FREQUENCY
	return CFrame.Angles(
		math.noise(t, 0.1) * strength,
		math.noise(t, 3.7) * strength,
		math.noise(t, 7.3) * strength * 0.5
	)
end

local function update(dt: number)
	local camera = Workspace.CurrentCamera
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if camera == nil or character == nil or root == nil then
		return
	end

	if camera.CameraType ~= Enum.CameraType.Scriptable then
		camera.CameraType = Enum.CameraType.Scriptable
	end
	UserInputService.MouseBehavior = Enum.MouseBehavior.LockCenter
	UserInputService.MouseIconEnabled = false

	local settings = ProfileController.settings()
	readLookInput(dt, settings)

	shoulder.target = if rightShoulder then 1 else -1
	aim.target = if aiming then 1 else 0
	lean.target = (if leanRight then 1 else 0) - (if leanLeft then 1 else 0)
	fov.target = if aiming
		then settings.fieldOfView * CameraConfig.AIM_FOV_SCALE
		elseif sprinting then settings.fieldOfView + CameraConfig.SPRINT_FOV_BONUS
		else settings.fieldOfView
	shoulder:step(dt)
	aim:step(dt)
	lean:step(dt)
	height:step(dt)
	fov:step(dt)

	castParams.FilterDescendantsInstances = { character }

	local rotation = CFrame.fromEulerAnglesYXZ(pitch, yaw, 0)
	local eye = root.Position + Vector3.yAxis * (CameraConfig.FOCUS_HEIGHT + height.position)
	-- Peek sideways from the eye first, so leaning never pushes the view through a wall.
	local pivot = sweep(eye, eye + rotation.RightVector * lean.position * CameraConfig.LEAN_OFFSET)

	local thirdPerson = 1 - aim.position
	local offset = CameraConfig.SHOULDER_OFFSET
	local localOffset = Vector3.new(offset.X * shoulder.position, offset.Y, offset.Z) * thirdPerson
	local position = sweep(pivot, pivot + rotation:VectorToWorldSpace(localOffset))

	camera.CFrame = CFrame.new(position)
		* rotation
		* CFrame.Angles(0, 0, -lean.position * CameraConfig.LEAN_ROLL)
		* shakeRotation(dt)
	camera.Focus = CFrame.new(eye)
	camera.FieldOfView = fov.position

	local shouldHide = aim.position > FIRST_PERSON_THRESHOLD
	if shouldHide ~= characterHidden then
		setCharacterHidden(character, shouldHide)
	end
end

local function onCharacterAdded(character: Model)
	local root = character:WaitForChild("HumanoidRootPart") :: BasePart
	local look = root.CFrame.LookVector
	yaw = math.atan2(-look.X, -look.Z)
	pitch = 0
	aiming = false
	characterHidden = false
	height:reset(0)
	aim:reset(0)
end

function CameraController.init()
	InputController.on("Aim", function(pressed: boolean): boolean?
		if ProfileController.settings().toggleAim then
			if pressed then
				aiming = not aiming
			end
		else
			aiming = pressed
		end
		return true
	end)
	InputController.on("LeanLeft", function(pressed: boolean): boolean?
		leanLeft = pressed
		return true
	end)
	InputController.on("LeanRight", function(pressed: boolean): boolean?
		leanRight = pressed
		return true
	end)
	InputController.on("SwapShoulder", function(pressed: boolean): boolean?
		if pressed then
			rightShoulder = not rightShoulder
		end
		return true
	end)

	UserInputService.InputChanged:Connect(function(input: InputObject)
		if input.KeyCode == Enum.KeyCode.Thumbstick2 then
			gamepadLook = Vector2.new(input.Position.X, input.Position.Y)
		end
	end)

	ProfileController.Changed:Connect(function(profile: Types.PublicProfile)
		if profile.settings.rightShoulder ~= defaultShoulder then
			defaultShoulder = profile.settings.rightShoulder
			rightShoulder = defaultShoulder
		end
	end)
end

function CameraController.start()
	player.CharacterAdded:Connect(onCharacterAdded)
	if player.Character then
		task.spawn(onCharacterAdded, player.Character)
	end
	RunService:BindToRenderStep("AG_Camera", Enum.RenderPriority.Camera.Value + 1, update)
end

return CameraController
