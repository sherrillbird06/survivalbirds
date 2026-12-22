--!strict
-- Over-the-shoulder camera (brief §3.1): spring-smoothed shoulder swap,
-- spherecast wall collision, lean/peek, stance eye height, sprint FOV kick,
-- ADS that pushes into first person, weapon recoil, and a trauma-based shake API.
-- The camera is Scriptable, so Roblox's default camera scripts stay out of the way.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Types = require(Shared.Types)
local CameraConfig = require(Shared.Config.Camera)
local GlassConfig = require(Shared.Config.Glass)
local MeleeFeel = require(Shared.Util.MeleeFeel)
local Spring = require(Shared.Util.Spring)
local InputController = require(script.Parent.InputController)
local ProfileController = require(script.Parent.ProfileController)

local player = Players.LocalPlayer

local yaw = 0
local pitch = 0
local aimRequested = false
local aimEnabled = false -- only with a weapon in hand
local aimFovScale = CameraConfig.AIM_FOV_SCALE
local sprinting = false
local leanLeft = false
local leanRight = false
local rightShoulder = ProfileController.settings().rightShoulder
local defaultShoulder = rightShoulder
local trauma = 0
local nudged = Vector2.zero -- a melee hit's jolt, degrees (x right, y up), and when it came
local nudgedAt = -math.huge
local gamepadLook = Vector2.zero
local pendingLook = Vector2.zero -- touch swipes, radians
local characterHidden = false
local eyePosition = Vector3.zero
local recoilTarget = Vector3.zero -- x = pitch, y = yaw (radians), decays back to zero
local menuOpen = false -- free cursor, no look input
local overridden = false -- another controller (customizer, main menu) drives the camera
-- a close look at something on the body (the watch on the wrist): where to look from, eased in and out
local inspectTarget: (() -> CFrame?)? = nil
local inspectLast: CFrame? = nil

local function newSpring(initial: number, tuning: { frequency: number, damping: number })
	return Spring.new(initial, tuning.frequency, tuning.damping)
end

local shoulder = newSpring(if rightShoulder then 1 else -1, CameraConfig.SHOULDER_SPRING)
local aim = newSpring(0, CameraConfig.AIM_SPRING)
local lean = newSpring(0, CameraConfig.LEAN_SPRING)
local height = newSpring(0, CameraConfig.HEIGHT_SPRING)
local fov = newSpring(ProfileController.settings().fieldOfView, CameraConfig.FOV_SPRING)
local inspect = Spring.new(0, 9, 1)
local recoil =
	Spring.vector(Vector3.zero, CameraConfig.RECOIL_SPRING.frequency, CameraConfig.RECOIL_SPRING.damping)

local castParams = RaycastParams.new()
castParams.FilterType = Enum.RaycastFilterType.Exclude
castParams.CollisionGroup = GlassConfig.BULLETS -- the camera isn't pushed in by glass
castParams.RespectCanCollide = true -- foliage and decals (CanCollide off) never block the camera

local CameraController = {
	priority = 20,
	-- Aim alpha past which the view is first person and the character is hidden.
	FIRST_PERSON_THRESHOLD = 0.85,
}

local function isAiming(): boolean
	return aimRequested and aimEnabled
end

function CameraController.isAiming(): boolean
	return isAiming()
end

-- 0 = shoulder view, 1 = fully aimed down sights (spring-smoothed).
function CameraController.getAimAlpha(): number
	return math.clamp(aim.position, 0, 1)
end

function CameraController.isRightShoulder(): boolean
	return rightShoulder
end

function CameraController.isLeaning(): boolean
	return leanLeft ~= leanRight
end

-- Horizontal look angle; MovementController faces the character along it while aiming.
function CameraController.getYaw(): number
	return yaw
end

-- Look pitch in radians including recoil (+ = up), for the upper-body pose.
function CameraController.getPitch(): number
	return pitch + recoil.position.X
end

-- Smoothed lean, -1 (left) .. 1 (right).
function CameraController.getLean(): number
	return lean.position
end

-- Where shots start: the eye at stance height, shifted by lean. Updated every frame.
function CameraController.getEyePosition(): Vector3
	return eyePosition
end

-- Eye height offset for the current stance (driven by MovementController).
function CameraController.setStanceHeight(offset: number)
	height.target = offset
end

function CameraController.setSprinting(on: boolean)
	sprinting = on
end

-- WeaponController enables aiming while a weapon is held; `fovScale` is the sight's zoom.
function CameraController.setAimEnabled(enabled: boolean, fovScale: number?)
	aimEnabled = enabled
	aimFovScale = fovScale or CameraConfig.AIM_FOV_SCALE
	if not enabled then
		aimRequested = false
	end
end

-- Weapon kick in radians. Part of it moves the aim for good; the rest springs back.
-- Hands the camera to another controller (customizer, main menu) until released.
function CameraController.setOverride(active: boolean)
	overridden = active
	if active then
		UserInputService.MouseBehavior = Enum.MouseBehavior.Default
		UserInputService.MouseIconEnabled = true
	end
end

-- Eases the view in to a close look from the CFrame `target` gives each frame (nil eases back out).
-- The body keeps moving and turning under it.
function CameraController.setInspect(target: (() -> CFrame?)?)
	inspectTarget = target
end

-- While a menu is open the cursor is free and mouse movement doesn't turn the camera.
function CameraController.setMenuOpen(open: boolean)
	menuOpen = open
	if open then
		aimRequested = false
	end
end

function CameraController.recoil(pitchKick: number, yawKick: number, keep: number?)
	local permanent = keep or CameraConfig.RECOIL_PERMANENT
	pitch = math.clamp(pitch + pitchKick * permanent, CameraConfig.PITCH_MIN, CameraConfig.PITCH_MAX)
	yaw += yawKick * permanent
	recoilTarget += Vector3.new(pitchKick, yawKick, 0) * (1 - permanent)
end

-- Adds shake trauma in [0, 1]; it stacks and decays on its own (explosions, heavy hits).
function CameraController.shake(amount: number)
	trauma = math.clamp(trauma + amount, 0, 1)
end

-- A melee hit's jolt along the swing (MeleeFeel.nudge), on the picture only: the aim doesn't move.
function CameraController.nudge(degrees: Vector2)
	nudged = degrees
	nudgedAt = os.clock()
end

-- Look input from somewhere other than the mouse or a stick (a touch swipe), in
-- radians at sensitivity 1; applied on the next frame.
function CameraController.addLook(radians: Vector2)
	pendingLook += radians
end

-- In first person your own head, and everything worn on it, is hidden from you.
local headParts: { BasePart } = {}
local headScanAt = 0
local function hideHead(character: Model, now: number)
	if now - headScanAt > 0.25 then
		headScanAt = now
		table.clear(headParts)
		local head = character:FindFirstChild("Head")
		if head == nil or not head:IsA("BasePart") then
			return
		end
		local onHead: { [Instance]: boolean } = { [head] = true }
		for _, descendant in character:GetDescendants() do
			if descendant:IsA("JointInstance") or descendant:IsA("WeldConstraint") then
				local joint = descendant :: any
				local a, b = joint.Part0, joint.Part1
				if a == head and b then
					onHead[b] = true
				elseif b == head and a then
					onHead[a] = true
				end
			end
		end
		for _, descendant in character:GetDescendants() do
			if descendant:IsA("BasePart") then
				local holder = descendant:FindFirstAncestorWhichIsA("Accessory") or descendant.Parent
				local worn = onHead[descendant] or descendant:IsDescendantOf(head)
				if not worn and holder and holder ~= character then
					for _, sibling in holder:GetDescendants() do
						if onHead[sibling] then
							worn = true
							break
						end
					end
				end
				if worn then
					table.insert(headParts, descendant)
				end
			end
		end
	end
	for _, part in headParts do
		part.LocalTransparencyModifier = 1
	end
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
		* (if isAiming() then settings.aimSensitivity else 1)
		* (fov.position / settings.fieldOfView) -- keep angular speed consistent when zoomed

	-- a touch drag can also move the emulated mouse (Studio's device simulator): count it once
	if UserInputService:GetLastInputType() ~= Enum.UserInputType.Touch then
		local mouse = UserInputService:GetMouseDelta()
		yaw -= mouse.X * CameraConfig.MOUSE_RADIANS_PER_PIXEL * sensitivity
		pitch -= mouse.Y * CameraConfig.MOUSE_RADIANS_PER_PIXEL * sensitivity
	end
	yaw -= pendingLook.X * sensitivity
	pitch -= pendingLook.Y * sensitivity
	pendingLook = Vector2.zero

	if gamepadLook.Magnitude > CameraConfig.GAMEPAD_DEADZONE then
		local step = CameraConfig.GAMEPAD_RADIANS_PER_SECOND * sensitivity * dt
		yaw -= gamepadLook.X * step
		pitch += gamepadLook.Y * step
	end

	pitch = math.clamp(pitch, CameraConfig.PITCH_MIN, CameraConfig.PITCH_MAX)
end

local function nudgeRotation(): CFrame
	local left = nudged * MeleeFeel.nudgeLeft(os.clock() - nudgedAt)
	return CFrame.Angles(math.rad(left.Y), math.rad(-left.X), 0)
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
	if camera == nil or character == nil or root == nil or overridden then
		return
	end

	if camera.CameraType ~= Enum.CameraType.Scriptable then
		camera.CameraType = Enum.CameraType.Scriptable
	end
	UserInputService.MouseBehavior = if menuOpen
		then Enum.MouseBehavior.Default
		else Enum.MouseBehavior.LockCenter
	UserInputService.MouseIconEnabled = menuOpen

	local settings = ProfileController.settings()
	if not menuOpen then
		readLookInput(dt, settings)
	end

	local humanoid = character:FindFirstChildOfClass("Humanoid")
	local dead = humanoid ~= nil and humanoid.Health <= 0
	if dead then
		aimRequested = false
	end

	local aiming = isAiming()
	shoulder.target = if rightShoulder then 1 else -1
	aim.target = if aiming then 1 else 0
	lean.target = (if leanRight then 1 else 0) - (if leanLeft then 1 else 0)
	fov.target = if aiming
		then settings.fieldOfView * aimFovScale
		elseif sprinting then settings.fieldOfView + CameraConfig.SPRINT_FOV_BONUS
		else settings.fieldOfView
	recoilTarget *= math.exp(-CameraConfig.RECOIL_RECOVERY * dt)
	recoil.target = recoilTarget
	shoulder:step(dt)
	aim:step(dt)
	lean:step(dt)
	height:step(dt)
	fov:step(dt)
	recoil:step(dt)

	castParams.FilterDescendantsInstances = { character, camera }

	local viewPitch = pitch + recoil.position.X
	local rotation = CFrame.fromEulerAnglesYXZ(viewPitch, yaw + recoil.position.Y, 0)
	local eye = root.Position + Vector3.yAxis * (CameraConfig.FOCUS_HEIGHT + height.position)
	if CameraConfig.FIRST_PERSON then
		eye += CFrame.Angles(0, yaw, 0).LookVector * CameraConfig.EYE_FORWARD
	end
	-- Peek sideways from the eye first, so leaning never pushes the view through a wall.
	local pivot = sweep(eye, eye + rotation.RightVector * lean.position * CameraConfig.LEAN_OFFSET)
	eyePosition = pivot

	local thirdPerson = if CameraConfig.FIRST_PERSON then 0 else 1 - aim.position
	local offset = CameraConfig.SHOULDER_OFFSET
	local localOffset = Vector3.new(offset.X * shoulder.position, offset.Y, offset.Z) * thirdPerson
	local position = sweep(pivot, pivot + rotation:VectorToWorldSpace(localOffset))

	camera.CFrame = CFrame.new(position)
		* rotation
		* CFrame.Angles(0, 0, -lean.position * CameraConfig.LEAN_ROLL)
		* nudgeRotation()
		* shakeRotation(dt)
	camera.Focus = CFrame.new(eye)
	camera.FieldOfView = fov.position

	local wanted = if inspectTarget and not dead then inspectTarget() else nil
	inspectLast = wanted or inspectLast
	inspect.target = if wanted then 1 else 0
	local closeLook = math.clamp(inspect:step(dt), 0, 1)
	if closeLook > 0.001 and inspectLast then
		local t = closeLook * closeLook * (3 - 2 * closeLook)
		camera.CFrame = camera.CFrame:Lerp(inspectLast, t)
		camera.FieldOfView = fov.position + (60 - fov.position) * t
	end

	local shouldHide = aim.position > CameraController.FIRST_PERSON_THRESHOLD
	if shouldHide ~= characterHidden then
		setCharacterHidden(character, shouldHide)
	end
	if CameraConfig.FIRST_PERSON and not shouldHide then
		hideHead(character, os.clock())
	end
end

local function onCharacterAdded(character: Model)
	local root = character:WaitForChild("HumanoidRootPart") :: BasePart
	local look = root.CFrame.LookVector
	yaw = math.atan2(-look.X, -look.Z)
	pitch = 0
	aimRequested = false
	characterHidden = false
	recoilTarget = Vector3.zero
	recoil:reset(Vector3.zero)
	height:reset(0)
	aim:reset(0)

	-- Parts added while in first person (e.g. an equipped tool) must be hidden too.
	character.DescendantAdded:Connect(function(descendant: Instance)
		if characterHidden and descendant:IsA("BasePart") then
			descendant.LocalTransparencyModifier = 1
		end
	end)
end

function CameraController.init()
	InputController.on("Aim", function(pressed: boolean): boolean?
		if ProfileController.settings().toggleAim then
			if pressed then
				aimRequested = not aimRequested and aimEnabled
			end
		else
			aimRequested = pressed and aimEnabled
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
	RunService:BindToRenderStep("AG_Camera", Enum.RenderPriority.Camera.Value + 1, function(dt: number)
		debug.profilebegin("AG_Camera")
		update(dt)
		debug.profileend()
	end)
end

return CameraController
