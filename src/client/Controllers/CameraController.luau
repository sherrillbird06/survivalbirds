--!strict
-- Over-the-shoulder camera (brief §3.1): spring-smoothed shoulder swap,
-- spherecast wall collision, lean/peek, stance eye height, sprint FOV kick,
-- aiming from behind the shoulder (or, down a scope, in first person), weapon recoil, and a trauma-based shake API.
-- A gun's weight (SHEET: GUNPLAY (TARKOV WEIGHT), Util/GunFeel): each gun aims in its own time,
-- turns no faster than its weight lets while aimed, its sights drift the way it swings and come back
-- (Config/Weapons drift; guns without it trail the mouse a little instead), it sways with the breath
-- (more as stamina runs out), and punches the picture on every round without moving the aim.
-- The camera is Scriptable, so Roblox's default camera scripts stay out of the way.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Types = require(Shared.Types)
local Weapons = require(Shared.Config.Weapons)
local GunFeel = require(Shared.Util.GunFeel)
local CameraConfig = require(Shared.Config.Camera)
local GlassConfig = require(Shared.Config.Glass)
local MeleeFeel = require(Shared.Util.MeleeFeel)
local Spring = require(Shared.Util.Spring)
local InputController = require(script.Parent.InputController)
local ProfileController = require(script.Parent.ProfileController)

local player = Players.LocalPlayer

local yaw = 0
local pitch = 0
-- where the player is steering the view; yaw and pitch follow it (at once, unless aiming a gun)
local wantedYaw = 0
local wantedPitch = 0
local handling: Weapons.Handling? = nil -- the gun in hand's weight, while one is held
local staminaShare = 1
local punchSide = 1 -- the punch's roll swaps sides every round
local aimCFrame = CFrame.identity -- the camera before the punch, shake and nudge: where shots go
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
local bodyFade = 0 -- how see-through your own body is on this screen, 1 hidden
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

-- 0 = the usual distance behind the shoulder, 1 = closed in behind a gun that is firing
local closed = newSpring(0, CameraConfig.CLOSE_SPRING)
local lastRoundAt = -math.huge
local SWEEP_SHORT = 0.97 -- stops short of a wall, since a cast can't see what it already touches
local closeBehind = CameraConfig.SHOULDER_OFFSET.Z -- studs behind, for the last gun that closes in
local shoulder = newSpring(if rightShoulder then 1 else -1, CameraConfig.SHOULDER_SPRING)
local aim = newSpring(0, CameraConfig.AIM_SPRING)
local sights = newSpring(0, CameraConfig.AIM_SPRING) -- the part of the aim that is first person
local lean = newSpring(0, CameraConfig.LEAN_SPRING)
local height = newSpring(0, CameraConfig.HEIGHT_SPRING)
local fov = newSpring(ProfileController.settings().fieldOfView, CameraConfig.FOV_SPRING)
local inspect = Spring.new(0, 9, 1)
local recoil =
	Spring.vector(Vector3.zero, CameraConfig.RECOIL_SPRING.frequency, CameraConfig.RECOIL_SPRING.damping)
-- the view punch: x = pitch, z = roll (radians); its field-of-view kick in degrees
local punch = Spring.vector(Vector3.zero, 30, 0.6)
local fovKick = Spring.new(0, 30, 0.6)
-- the sights' drift off centre from swinging the gun: x = yaw, y = pitch (radians)
local drift = Spring.vector(Vector3.zero, 14, 0.8)
local drifted = Vector2.zero -- as shown and shot by this frame

local castParams = RaycastParams.new()
castParams.FilterType = Enum.RaycastFilterType.Exclude
castParams.CollisionGroup = GlassConfig.BULLETS -- the camera isn't pushed in by glass
castParams.RespectCanCollide = true -- foliage and decals (CanCollide off) never block the camera

local CameraController = {
	priority = 20,
	-- Sights alpha past which the view is first person and the character is hidden.
	FIRST_PERSON_THRESHOLD = 0.85,
}

local function isAiming(): boolean
	return aimRequested and aimEnabled
end

function CameraController.isAiming(): boolean
	return isAiming()
end

-- 0 = not aiming, 1 = fully aimed, over the shoulder or down the sight (spring-smoothed).
function CameraController.getAimAlpha(): number
	return math.clamp(aim.position, 0, 1)
end

-- 0 = seen from behind the shoulder, 1 = down the sight in first person. A gun that aims over the
-- shoulder keeps it at 0.
function CameraController.getSightsAlpha(): number
	if handling and handling.overShoulder then
		return 0 -- even while the last gun's scope is still coming down
	end
	return math.clamp(sights.position, 0, 1)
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

-- WeaponController enables aiming while a weapon is held; `fovScale` is the sight's zoom and
-- `weight` the gun's handling (how fast it comes up, turns and sways).
function CameraController.setAimEnabled(enabled: boolean, fovScale: number?, weight: Weapons.Handling?)
	aimEnabled = enabled
	aimFovScale = fovScale or CameraConfig.AIM_FOV_SCALE
	handling = if enabled then weight else nil
	lastRoundAt = -math.huge
	local swing = handling and handling.drift
	if swing then
		drift.frequency, drift.damping = swing.frequency, swing.damping
	else
		drift:reset(Vector3.zero)
	end
	aim.frequency = if handling
		then GunFeel.adsFrequency(handling.adsTime)
		else CameraConfig.AIM_SPRING.frequency
	sights.frequency = aim.frequency
	if not enabled then
		aimRequested = false
	end
end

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

-- Weapon kick in radians. Part of it moves the aim for good; the rest springs back.
function CameraController.recoil(pitchKick: number, yawKick: number, keep: number?)
	local permanent = keep or CameraConfig.RECOIL_PERMANENT
	-- what stays moves where the player is steering too, so the aimed view's lag doesn't undo it
	local kept = math.clamp(pitch + pitchKick * permanent, CameraConfig.PITCH_MIN, CameraConfig.PITCH_MAX)
	wantedPitch += kept - pitch
	pitch = kept
	yaw += yawKick * permanent
	wantedYaw += yawKick * permanent
	recoilTarget += Vector3.new(pitchKick, yawKick, 0) * (1 - permanent)
end

-- The view punch for one round of `gun` (its Config/Weapons punch): the picture kicks up and rolls
-- (the roll swaps sides each round), the field of view kicks, and the round adds camera trauma.
-- None of it moves the aim, and all of it scales with the camera shake setting.
function CameraController.punch(gun: Weapons.Punch, scoped: boolean)
	if not isAiming() then
		lastRoundAt = os.clock()
	end
	local scale = ProfileController.settings().cameraShake
	if scale <= 0 then
		return
	end
	punchSide = -punchSide
	local up = if scoped then gun.scopedPitch or gun.pitch else gun.pitch
	local roll = if scoped then gun.scopedRoll or gun.roll else gun.roll
	punch.frequency, punch.damping = gun.frequency, gun.damping
	fovKick.frequency, fovKick.damping = gun.frequency, gun.damping
	local strike = GunFeel.impulseForPeak(scale, gun.frequency, gun.damping)
	punch.velocity += Vector3.new(math.rad(up), 0, math.rad(roll) * punchSide) * strike
	if not scoped then
		fovKick.velocity += gun.fov * strike
	end
	trauma = math.clamp(trauma + gun.trauma, 0, 1)
end

-- How rested the player is, 0..1 (MovementController's stamina): the breath sway grows as it falls.
function CameraController.setStaminaShare(share: number)
	staminaShare = math.clamp(share, 0, 1)
end

-- How far the sights have drifted from the middle of the view (radians: x yaw, y pitch), for the gun
-- drawn in front of the camera.
function CameraController.getDrift(): Vector2
	return drifted
end

-- Where the sights point, before the punch, shake and nudge: the line shots are aimed along.
function CameraController.getAimCFrame(): CFrame
	return aimCFrame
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

-- A body only faded keeps its gun solid.
local function fadePart(part: BasePart)
	local held = bodyFade < 1 and part:FindFirstAncestorOfClass("Tool") ~= nil
	part.LocalTransparencyModifier = if held then 0 else bodyFade
end

local function setBodyFade(character: Model, fade: number)
	bodyFade = fade
	for _, descendant in character:GetDescendants() do
		if descendant:IsA("BasePart") then
			fadePart(descendant)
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
		wantedYaw -= mouse.X * CameraConfig.MOUSE_RADIANS_PER_PIXEL * sensitivity
		wantedPitch -= mouse.Y * CameraConfig.MOUSE_RADIANS_PER_PIXEL * sensitivity
	end
	wantedYaw -= pendingLook.X * sensitivity
	wantedPitch -= pendingLook.Y * sensitivity
	pendingLook = Vector2.zero

	if gamepadLook.Magnitude > CameraConfig.GAMEPAD_DEADZONE then
		local step = CameraConfig.GAMEPAD_RADIANS_PER_SECOND * sensitivity * dt
		wantedYaw -= gamepadLook.X * step
		wantedPitch += gamepadLook.Y * step
	end

	wantedPitch = math.clamp(wantedPitch, CameraConfig.PITCH_MIN, CameraConfig.PITCH_MAX)
end

-- The view follows where the player steers it: at once with nothing aimed, and while aiming a gun
-- turning no faster than its weight lets. A gun with drift moves with the hand and swings its sights
-- off centre; one without trails a little.
local function followLook(dt: number)
	local alpha = math.clamp(aim.position, 0, 1)
	local weight = handling
	local before = Vector2.new(yaw, pitch)
	if weight == nil or alpha <= 0 then
		yaw, pitch = wantedYaw, wantedPitch
	else
		local cap = math.rad(weight.turnRate) / alpha
		local lag = weight.turnLag * alpha
		local look = GunFeel.followAim(before, Vector2.new(wantedYaw, wantedPitch), dt, lag, cap)
		yaw, pitch = look.X, look.Y
		if weight.drift then
			local held =
				GunFeel.holdBack(look, Vector2.new(wantedYaw, wantedPitch), cap, CameraConfig.TURN_HOLD)
			wantedYaw, wantedPitch = held.X, held.Y
		end
	end
	local swing = weight and weight.drift
	if swing then
		GunFeel.stepDrift(drift, Vector2.new(yaw, pitch) - before, swing.gain, dt)
		drifted = GunFeel.shown(drift.position, math.rad(swing.most)) * alpha
	else
		drifted = Vector2.zero
	end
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
	local strength = trauma * trauma * CameraConfig.SHAKE_MAX_ANGLE * ProfileController.settings().cameraShake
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
	followLook(dt)

	local humanoid = character:FindFirstChildOfClass("Humanoid")
	local dead = humanoid ~= nil and humanoid.Health <= 0
	if dead then
		aimRequested = false
	end

	local aiming = isAiming()
	shoulder.target = if rightShoulder then 1 else -1
	local overShoulder = handling ~= nil and handling.overShoulder == true
	aim.target = if aiming then 1 else 0
	sights.target = if aiming and not overShoulder then 1 else 0
	lean.target = (if leanRight then 1 else 0) - (if leanLeft then 1 else 0)
	local close = if handling and not aiming and not sprinting then handling.close else nil
	local closing = close ~= nil and os.clock() - lastRoundAt < CameraConfig.CLOSE_HOLD
	closed.target = if closing then 1 else 0
	closed:step(dt)
	fov.target = if aiming
		then settings.fieldOfView * aimFovScale
		elseif closing then settings.fieldOfView * CameraConfig.CLOSE_FOV
		elseif sprinting then settings.fieldOfView + CameraConfig.SPRINT_FOV_BONUS
		else settings.fieldOfView
	shoulder:step(dt)
	aim:step(dt)
	sights:step(dt)
	lean:step(dt)
	height:step(dt)
	fov:step(dt)
	recoilTarget = GunFeel.stepRecoil(recoil, recoilTarget, CameraConfig.RECOIL_RECOVERY, dt)
	local punched = punch:step(dt)
	local kickedFov = fovKick:step(dt)

	castParams.FilterDescendantsInstances = { character, camera }

	-- the breath sway moves the aim itself, as a real one does: shots go where it points
	local sway = Vector2.zero
	local weight = handling
	if weight and aim.position > 0.01 then
		sway = GunFeel.breath(os.clock(), staminaShare, weight.breath) * math.clamp(aim.position, 0, 1)
	end
	local viewPitch = pitch + recoil.position.X + math.rad(sway.Y)
	local rotation = CFrame.fromEulerAnglesYXZ(viewPitch, yaw + recoil.position.Y - math.rad(sway.X), 0)
	local eye = root.Position + Vector3.yAxis * (CameraConfig.FOCUS_HEIGHT + height.position)
	if CameraConfig.FIRST_PERSON then
		eye += CFrame.Angles(0, yaw, 0).LookVector * CameraConfig.EYE_FORWARD
	end
	-- Peek sideways from the eye first, so leaning never pushes the view through a wall.
	local pivot = sweep(eye, eye + rotation.RightVector * lean.position * CameraConfig.LEAN_OFFSET)
	eyePosition = pivot

	local thirdPerson = if CameraConfig.FIRST_PERSON then 0 else 1 - sights.position
	local offset = CameraConfig.SHOULDER_OFFSET
	if close then
		closeBehind = close
	end
	local behind = offset.Z + (closeBehind - offset.Z) * closed.position
	local aimed = Vector3.new(offset.X, offset.Y, behind)
		:Lerp(CameraConfig.AIM_OFFSET, math.clamp(aim.position - sights.position, 0, 1))
	-- out to the shoulder first, then straight back along the aim: a wall behind only shortens the
	-- second step, so closing in never moves the shot sideways
	local out =
		rotation:VectorToWorldSpace(Vector3.new(aimed.X * shoulder.position, aimed.Y, 0) * thirdPerson)
	local side = sweep(pivot, pivot + out)
	if (side - pivot).Magnitude < out.Magnitude - 1e-3 then
		side = pivot + (side - pivot) * SWEEP_SHORT
	end
	local position = sweep(side, side - rotation.LookVector * aimed.Z * thirdPerson)

	local view = CFrame.new(position)
		* rotation
		* CFrame.Angles(0, 0, -lean.position * CameraConfig.LEAN_ROLL)
	aimCFrame = view * CFrame.Angles(drifted.Y, drifted.X, 0)
	local cone, rollMax = CameraConfig.PUNCH_CONE, CameraConfig.PUNCH_ROLL_MAX
	camera.CFrame = view
		* CFrame.Angles(math.clamp(punched.X, -cone, cone), 0, math.clamp(punched.Z, -rollMax, rollMax))
		* nudgeRotation()
		* shakeRotation(dt)
	camera.Focus = CFrame.new(eye)
	camera.FieldOfView = fov.position + kickedFov

	local wanted = if inspectTarget and not dead then inspectTarget() else nil
	inspectLast = wanted or inspectLast
	inspect.target = if wanted then 1 else 0
	local closeLook = math.clamp(inspect:step(dt), 0, 1)
	if closeLook > 0.001 and inspectLast then
		local t = closeLook * closeLook * (3 - 2 * closeLook)
		camera.CFrame = camera.CFrame:Lerp(inspectLast, t)
		camera.FieldOfView = fov.position + (60 - fov.position) * t
	end

	local wantedFade = 0
	local head = character:FindFirstChild("Head")
	if sights.position > CameraController.FIRST_PERSON_THRESHOLD then
		wantedFade = 1
	elseif not CameraConfig.FIRST_PERSON and closeLook <= 0.001 and head and head:IsA("BasePart") then
		wantedFade = GunFeel.bodyFade(head.Position - position, rotation.LookVector, bodyFade == 1)
	end
	if wantedFade ~= bodyFade then
		-- gone at once when the camera is about to pass through it, otherwise eased
		local step = CameraConfig.BODY_FADE_RATE * dt
		local eased = bodyFade + math.clamp(wantedFade - bodyFade, -step, step)
		setBodyFade(character, if wantedFade == 1 then 1 else eased)
	end
	if CameraConfig.FIRST_PERSON and wantedFade < 1 then
		hideHead(character, os.clock())
	end
end

local function onCharacterAdded(character: Model)
	local root = character:WaitForChild("HumanoidRootPart") :: BasePart
	local look = root.CFrame.LookVector
	yaw = math.atan2(-look.X, -look.Z)
	pitch = 0
	wantedYaw, wantedPitch = yaw, pitch
	aimRequested = false
	bodyFade = 0
	recoilTarget = Vector3.zero
	recoil:reset(Vector3.zero)
	punch:reset(Vector3.zero)
	fovKick:reset(0)
	drift:reset(Vector3.zero)
	height:reset(0)
	aim:reset(0)
	sights:reset(0)
	closed:reset(0)
	lastRoundAt = -math.huge

	-- Parts added while in first person (e.g. an equipped tool) must be hidden too.
	character.DescendantAdded:Connect(function(descendant: Instance)
		if bodyFade > 0 and descendant:IsA("BasePart") then
			fadePart(descendant)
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

-- Studio only, for the recoil captures: set the player's "QaLook" attribute to a point and the view
-- turns straight to it from the eye, with the recoil spring at rest.
local function qaLook()
	local at = player:GetAttribute("QaLook")
	if typeof(at) ~= "Vector3" then
		return
	end
	local to = at - eyePosition
	wantedYaw = math.atan2(-to.X, -to.Z)
	wantedPitch = math.atan2(to.Y, Vector2.new(to.X, to.Z).Magnitude)
	yaw, pitch = wantedYaw, wantedPitch
	recoilTarget = Vector3.zero
	recoil:reset(Vector3.zero)
	drift:reset(Vector3.zero)
end

function CameraController.start()
	if RunService:IsStudio() then
		player:GetAttributeChangedSignal("QaLook"):Connect(qaLook)
	end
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
