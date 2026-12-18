--!strict
-- Local player movement (brief §3.1): a small state machine for walk, sprint
-- (stamina), crouch, prone, slide, dive roll and vault/mantle. Character physics
-- are client-owned, so this runs locally; the server only receives the stance.
-- Timed moves (slide, roll, vault) are "actions": they own the character until
-- they finish or the character dies, then hand back to a resting state.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Signal = require(ReplicatedStorage.Packages.Signal)
local Trove = require(ReplicatedStorage.Packages.Trove)

local Shared = ReplicatedStorage.Shared
local Types = require(Shared.Types)
local Net = require(Shared.Net)
local MovementConfig = require(Shared.Config.Movement)
local GuardConfig = require(Shared.Config.Guard)
local CameraConfig = require(Shared.Config.Camera)
local CameraController = require(script.Parent.CameraController)
local InputController = require(script.Parent.InputController)
local ProfileController = require(script.Parent.ProfileController)

export type State = "Walk" | "Sprint" | "Crouch" | "Prone" | "Slide" | "Roll" | "Vault"

type Rig = {
	character: Model,
	humanoid: Humanoid,
	root: BasePart,
	rootAttachment: Attachment,
	facing: AlignOrientation,
}

local Stamina = MovementConfig.Stamina
local Vault = MovementConfig.Vault

local player = Players.LocalPlayer
local characterTrove = Trove.new()

local rig: Rig? = nil
local state: State = "Walk"
local stance: Types.Stance = "Stand"
local stamina = Stamina.MAX
local lastSpendAt = 0
local lastRollAt = -math.huge
local sprintBlockedUntil = 0
local aimFacingUntil = 0
local faceYaw, faceUntil = 0, 0
local endCurrentAction: (() -> ())? = nil

local castParams = RaycastParams.new()
castParams.FilterType = Enum.RaycastFilterType.Exclude
castParams.RespectCanCollide = true

local overlapParams = OverlapParams.new()
overlapParams.FilterType = Enum.RaycastFilterType.Exclude
overlapParams.RespectCanCollide = true

local MovementController = {
	priority = 30,
	-- a timed move starting: ("Vault" | "Mantle", seconds); ClipController plays its clip over it
	ActionStarted = Signal.new(),
}

function MovementController.getState(): State
	return state
end

function MovementController.getStance(): Types.Stance
	return stance
end

function MovementController.getStamina(): (number, number)
	return stamina, Stamina.MAX
end

local function isAction(s: State): boolean
	return s == "Slide" or s == "Roll" or s == "Vault"
end

local function stanceOf(s: State): Types.Stance
	if s == "Crouch" or s == "Slide" then
		return "Crouch"
	elseif s == "Prone" then
		return "Prone"
	end
	return "Stand"
end

local function spend(amount: number): boolean
	if stamina < amount then
		return false
	end
	stamina -= amount
	lastSpendAt = os.clock()
	return true
end

local function setState(nextState: State)
	if nextState == state then
		return
	end
	state = nextState
	CameraController.setSprinting(nextState == "Sprint")

	local nextStance: Types.Stance = stanceOf(nextState)
	if nextStance ~= stance then
		stance = nextStance
		CameraController.setStanceHeight(MovementConfig.STANCE_HEIGHT[stance])
		Net.SetStance:fireServer(stance)
	end
end

local function endAction()
	local finish = endCurrentAction
	endCurrentAction = nil
	if finish then
		finish()
	end
end

-- Runs a timed action: `step(alpha)` every frame with alpha 0 -> 1 over `duration`,
-- then `cleanup()` and a switch to `after`. Death or respawn also runs cleanup.
local function beginAction(
	action: State,
	duration: number,
	step: (alpha: number) -> (),
	cleanup: () -> (),
	after: State
)
	endAction()
	setState(action)
	local startedAt = os.clock()
	local connection: RBXScriptConnection
	local function profiledMovementHeartbeat()
		local alpha = math.min((os.clock() - startedAt) / duration, 1)
		step(alpha)
		if alpha >= 1 then
			endAction()
			setState(after)
		end
	end
	connection = RunService.Heartbeat:Connect(function()
		debug.profilebegin("AG_Movement_Heartbeat")
		profiledMovementHeartbeat()
		debug.profileend()
	end)
	endCurrentAction = function()
		connection:Disconnect()
		cleanup()
	end
end

local function flat(vector: Vector3): Vector3?
	local horizontal = Vector3.new(vector.X, 0, vector.Z)
	return if horizontal.Magnitude > 1e-3 then horizontal.Unit else nil
end

-- Slide and roll: drive the root across the ground plane at a speed that eases from `from` to `to`.
local function burst(
	r: Rig,
	action: State,
	direction: Vector3,
	from: number,
	to: number,
	duration: number,
	after: State
)
	local velocity = Instance.new("LinearVelocity")
	velocity.Attachment0 = r.rootAttachment
	velocity.RelativeTo = Enum.ActuatorRelativeTo.World
	velocity.VelocityConstraintMode = Enum.VelocityConstraintMode.Plane
	velocity.PrimaryTangentAxis = Vector3.xAxis
	velocity.SecondaryTangentAxis = Vector3.zAxis
	velocity.MaxForce = MovementConfig.BURST_FORCE
	velocity.Parent = r.root

	r.humanoid.AutoRotate = false
	r.facing.CFrame = CFrame.lookAlong(Vector3.zero, direction)
	r.facing.Enabled = true

	beginAction(action, duration, function(alpha: number)
		local speed = from + (to - from) * alpha
		velocity.PlaneVelocity = Vector2.new(direction.X, direction.Z) * speed
	end, function()
		velocity:Destroy()
	end, after)
end

local function trySlide(r: Rig): boolean
	local direction = flat(r.root.AssemblyLinearVelocity)
	local speed = Vector3.new(r.root.AssemblyLinearVelocity.X, 0, r.root.AssemblyLinearVelocity.Z).Magnitude
	if
		direction == nil
		or speed < MovementConfig.Slide.MIN_SPEED
		or r.humanoid.FloorMaterial == Enum.Material.Air
		or not spend(Stamina.SLIDE_COST)
	then
		return false
	end
	local Slide = MovementConfig.Slide
	burst(r, "Slide", direction, Slide.SPEED, Slide.END_SPEED, Slide.DURATION, "Crouch")
	MovementController.ActionStarted:Fire("Slide", Slide.DURATION) -- its clip (ClipController)
	return true
end

local function tryRoll(r: Rig): boolean
	local now = os.clock()
	if
		isAction(state)
		or state == "Prone"
		or now - lastRollAt < MovementConfig.Roll.COOLDOWN
		or r.humanoid.FloorMaterial == Enum.Material.Air
	then
		return false
	end
	local camera = Workspace.CurrentCamera
	local direction = flat(r.humanoid.MoveDirection) or (camera and flat(camera.CFrame.LookVector))
	if direction == nil or not spend(Stamina.ROLL_COST) then
		return false
	end
	lastRollAt = now
	Net.Dodge:fireServer(true) -- the roll is the dodge: hand-to-hand hits pass through for a moment
	local Roll = MovementConfig.Roll
	burst(
		r,
		"Roll",
		direction,
		Roll.SPEED,
		Roll.SPEED * 0.5,
		Roll.DURATION,
		if stance == "Crouch" then "Crouch" else "Walk"
	)
	MovementController.ActionStarted:Fire("Roll", Roll.DURATION) -- its clip (ClipController)
	return true
end

local function hasClearance(feet: Vector3): boolean
	local center = feet + Vector3.yAxis * (Vault.CLEARANCE.Y / 2 + 0.25)
	return #Workspace:GetPartBoundsInBox(CFrame.new(center), Vault.CLEARANCE, overlapParams) == 0
end

-- Point along a polyline at `alpha` (0..1) of its total length.
local function alongPath(points: { Vector3 }, alpha: number): Vector3
	local total = 0
	for i = 2, #points do
		total += (points[i] - points[i - 1]).Magnitude
	end
	local remaining = total * alpha
	for i = 2, #points do
		local segment = (points[i] - points[i - 1]).Magnitude
		if remaining <= segment and segment > 0 then
			return points[i - 1]:Lerp(points[i], remaining / segment)
		end
		remaining -= segment
	end
	return points[#points]
end

-- Looks for a ledge ahead. Low, thin obstacles are vaulted over; anything else
-- up to MANTLE_MAX_HEIGHT is mantled onto. Returns true if a move started.
local function tryVault(r: Rig): boolean
	if isAction(state) or state == "Prone" then
		return false
	end
	local root = r.root
	local forward = flat(root.CFrame.LookVector)
	if forward == nil then
		return false
	end
	castParams.FilterDescendantsInstances = { r.character }
	overlapParams.FilterDescendantsInstances = { r.character }

	local rootHeight = r.humanoid.HipHeight + root.Size.Y / 2
	local feet = root.Position - Vector3.yAxis * rootHeight

	-- 1. A wall ahead at knee height.
	local wall =
		Workspace:Raycast(feet + Vector3.yAxis * Vault.MIN_HEIGHT * 0.75, forward * Vault.REACH, castParams)
	if wall == nil or math.abs(wall.Normal.Y) > 0.5 then
		return false
	end
	-- the climb squares up to the face it meets (its clip plants the hands across it)
	forward = flat(-wall.Normal) or forward

	-- 2. Its top, probed just past the face. A probe that starts inside a taller
	-- wall misses it and hits the floor, which fails the height check below.
	local probe = wall.Position + forward * 0.6
	local probeTop = Vector3.new(probe.X, feet.Y + Vault.MANTLE_MAX_HEIGHT + 0.5, probe.Z)
	local top = Workspace:Raycast(probeTop, -Vector3.yAxis * (Vault.MANTLE_MAX_HEIGHT + 0.5), castParams)
	if top == nil or top.Normal.Y < 0.7 then
		return false
	end
	local height = top.Position.Y - feet.Y
	if height < Vault.MIN_HEIGHT or height > Vault.MANTLE_MAX_HEIGHT then
		return false
	end
	if Workspace:Raycast(root.Position, Vector3.yAxis * (height + 0.5), castParams) then
		return false -- no headroom to climb here
	end

	-- 3. Vault over if it's low and the ground drops away within MAX_THICKNESS; otherwise mantle.
	local vaultLanding: Vector3? = nil
	local overTop = top.Position.Y + rootHeight + 0.25
	if height <= Vault.VAULT_MAX_HEIGHT then
		local far = wall.Position + forward * (Vault.MAX_THICKNESS + 1)
		local ground = Workspace:Raycast(
			Vector3.new(far.X, top.Position.Y + 0.5, far.Z),
			-Vector3.yAxis * (height + 4),
			castParams
		)
		if
			ground
			and ground.Normal.Y >= 0.7
			and ground.Position.Y < top.Position.Y - 1
			and hasClearance(ground.Position)
		then
			vaultLanding = ground.Position
		end
	end
	local vaulting = vaultLanding ~= nil
	local landing = vaultLanding or top.Position + forward
	if not vaulting and not hasClearance(landing) then
		return false
	end

	if not spend(Stamina.VAULT_COST) then
		return false
	end

	local start = root.Position
	local path: { Vector3 }
	if vaulting then
		local mid = (wall.Position + landing) / 2
		path = {
			start,
			Vector3.new(start.X, overTop, start.Z),
			Vector3.new(mid.X, overTop, mid.Z),
			landing + Vector3.yAxis * rootHeight,
		}
	else
		-- the rise starts MANTLE_AHEAD from the face, wherever the press was (the clip's hands meet the
		-- top only there): from farther off it closes in, from closer it eases back a little
		local gap = (wall.Position - start):Dot(forward)
		local rise = start + forward * (gap - Vault.MANTLE_AHEAD)
		path = { start, Vector3.new(rise.X, overTop, rise.Z), landing + Vector3.yAxis * rootHeight }
	end

	local align = Instance.new("AlignPosition")
	align.Mode = Enum.PositionAlignmentMode.OneAttachment
	align.Attachment0 = r.rootAttachment
	align.RigidityEnabled = true
	align.Position = start
	align.Parent = root

	r.humanoid.AutoRotate = false
	r.facing.CFrame = CFrame.lookAlong(Vector3.zero, forward)
	r.facing.Enabled = true
	-- held upright outright: the limbs brushing the edge on the climb tipped the body 70 degrees
	-- against the soft turn
	r.facing.RigidityEnabled = true
	r.humanoid:ChangeState(Enum.HumanoidStateType.Physics)

	local humanoid = r.humanoid
	local facing = r.facing
	local seconds = if vaulting then Vault.VAULT_TIME else Vault.MANTLE_TIME
	beginAction("Vault", seconds, function(alpha: number)
		local eased = 1 - (1 - alpha) ^ 2
		align.Position = alongPath(path, eased)
	end, function()
		align:Destroy()
		facing.RigidityEnabled = false
		if humanoid.Health > 0 then
			humanoid:ChangeState(Enum.HumanoidStateType.Freefall)
		end
	end, "Walk")
	MovementController.ActionStarted:Fire(if vaulting then "Vault" else "Mantle", seconds)
	return true
end

local function update(dt: number)
	local r = rig
	if r == nil then
		return
	end
	local humanoid = r.humanoid
	local moving = humanoid.MoveDirection.Magnitude > 0.1
	local aiming = CameraController.isAiming()
	local now = os.clock()

	if
		state == "Walk"
		and InputController.isHeld("Sprint")
		and moving
		and not aiming
		and now >= sprintBlockedUntil
	then
		if stamina >= Stamina.MIN_TO_SPRINT then
			setState("Sprint")
		end
	elseif
		state == "Sprint" and (not InputController.isHeld("Sprint") or not moving or aiming or stamina <= 0)
	then
		setState("Walk")
	end

	if state == "Sprint" then
		stamina = math.max(0, stamina - Stamina.SPRINT_DRAIN * dt)
		lastSpendAt = os.clock()
	elseif os.clock() - lastSpendAt >= Stamina.REGEN_DELAY then
		stamina = math.min(Stamina.MAX, stamina + Stamina.REGEN * dt)
	end

	if isAction(state) then
		return -- the action owns speed and facing until it ends
	end

	local speed = MovementConfig.SPEED[state]
	speed = if aiming then speed * MovementConfig.AIM_SPEED_MULTIPLIER else speed
	-- a raised guard walks; a parried or broken guard staggers (GuardService)
	local body = humanoid.Parent
	local guarding = body ~= nil and body:GetAttribute("Blocking") == true
	local stunnedUntil = if body then body:GetAttribute("StunnedUntil") else nil
	if guarding then
		speed = math.min(speed, GuardConfig.BLOCK_SPEED)
	end
	if type(stunnedUntil) == "number" and Workspace:GetServerTimeNow() < stunnedUntil then
		speed = math.min(speed, GuardConfig.STUN_SPEED)
	end
	humanoid.WalkSpeed = speed

	-- Strafe (face the camera) while aiming, leaning, guarding or just after firing; otherwise
	-- turn toward movement.
	local strafe = CameraConfig.FIRST_PERSON
		or aiming
		or guarding
		or CameraController.isLeaning()
		or now < aimFacingUntil
	local held = now < faceUntil
	humanoid.AutoRotate = not strafe and not held
	r.facing.Enabled = strafe or held
	if held then
		r.facing.CFrame = CFrame.Angles(0, faceYaw, 0) -- an interaction turns to what it handles
	elseif strafe then
		r.facing.CFrame = CFrame.Angles(0, CameraController.getYaw(), 0)
	end
end

local function onCharacterAdded(character: Model)
	characterTrove:Clean()
	rig = nil

	local humanoid = character:WaitForChild("Humanoid") :: Humanoid
	local root = character:WaitForChild("HumanoidRootPart") :: BasePart
	local rootAttachment = root:WaitForChild("RootAttachment") :: Attachment

	local facing = characterTrove:Add(Instance.new("AlignOrientation"))
	facing.Name = "AG_Facing"
	facing.Mode = Enum.OrientationAlignmentMode.OneAttachment
	facing.Attachment0 = rootAttachment
	facing.Responsiveness = 35
	facing.MaxTorque = math.huge
	facing.Enabled = false
	facing.Parent = root

	state = "Walk"
	stance = "Stand"
	stamina = Stamina.MAX
	CameraController.setSprinting(false)
	CameraController.setStanceHeight(MovementConfig.STANCE_HEIGHT.Stand)

	rig = {
		character = character,
		humanoid = humanoid,
		root = root,
		rootAttachment = rootAttachment,
		facing = facing,
	}

	characterTrove:Add(endAction)
	characterTrove:Add(humanoid.Died:Connect(function()
		endAction()
		rig = nil
	end))
end

-- Drops out of sprint now and blocks it for `seconds` (firing, for example).
function MovementController.suppressSprint(seconds: number)
	sprintBlockedUntil = math.max(sprintBlockedUntil, os.clock() + seconds)
	if state == "Sprint" then
		setState("Walk")
	end
end

-- Faces the character along the camera for `seconds`, so hip fire turns the body toward the shot.
function MovementController.holdAimFacing(seconds: number)
	aimFacingUntil = math.max(aimFacingUntil, os.clock() + seconds)
end

-- Turns the character to face along `direction` (flattened) for `seconds`: an interaction faces
-- the door, drawer or item it handles (InteractController). Zero seconds lets go.
function MovementController.holdFacing(direction: Vector3, seconds: number)
	local flatDirection = Vector3.new(direction.X, 0, direction.Z)
	if flatDirection.Magnitude < 1e-3 then
		return
	end
	faceYaw = math.atan2(-flatDirection.X, -flatDirection.Z)
	faceUntil = os.clock() + seconds
end

function MovementController.init()
	InputController.on("Sprint", function(pressed: boolean): boolean?
		if pressed and (state == "Crouch" or state == "Prone") then
			setState("Walk") -- sprinting stands you up; update() promotes to Sprint
		end
		return true
	end)

	InputController.on("Crouch", function(pressed: boolean): boolean?
		local r = rig
		if r == nil or state == "Roll" or state == "Vault" then
			return true
		end
		local toggle = ProfileController.settings().toggleCrouch
		if pressed then
			if state == "Sprint" then
				if not trySlide(r) then
					setState("Crouch")
				end
			elseif toggle then
				setState(if state == "Crouch" then "Walk" else "Crouch")
			elseif state == "Walk" or state == "Prone" then
				setState("Crouch")
			end
		elseif not toggle and state == "Crouch" then
			setState("Walk")
		end
		return true
	end)

	InputController.on("Prone", function(pressed: boolean): boolean?
		if pressed and rig and not isAction(state) then
			setState(if state == "Prone" then "Walk" else "Prone")
		end
		return true
	end)

	InputController.on("Roll", function(pressed: boolean): boolean?
		local r = rig
		if pressed and r then
			tryRoll(r)
		end
		return true
	end)

	-- Jump stands up from crouch/prone, jumps out of a slide, or vaults; otherwise passes through.
	InputController.on("Jump", function(pressed: boolean): boolean?
		local r = rig
		if not pressed or r == nil then
			return nil
		end
		if state == "Crouch" or state == "Prone" then
			setState("Walk")
			return true
		elseif state == "Slide" then
			endAction()
			setState("Walk")
			return nil
		elseif state == "Roll" or state == "Vault" then
			return true
		end
		return if tryVault(r) then true else nil
	end)
end

function MovementController.start()
	player.CharacterAdded:Connect(onCharacterAdded)
	if player.Character then
		task.spawn(onCharacterAdded, player.Character)
	end
	RunService.Heartbeat:Connect(function(dt: number)
		debug.profilebegin("AG_Movement_Heartbeat2")
		update(dt)
		debug.profileend()
	end)
end

return MovementController
