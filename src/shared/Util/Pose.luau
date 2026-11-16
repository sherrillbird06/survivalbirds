--!strict
-- Procedural pose layer for R15 rigs: a gait driven by the rig's real speed and
-- direction, crouch, prone, aim pitch, lean, hit reactions and weapon holds, layered on
-- top of whatever the Animator plays. It stands in for authored animations.
--
-- With a known weapon in hand (Config/WeaponHolds) the weapon's place is decided
-- first, then both arms are solved to reach it, so the hands stay on the gun through
-- aiming, sprinting, firing and reloading. The rig's own measurements are read from
-- its joints, so this works on any body.
--
-- Offsets are multiplied into each joint's Transform after the Animator runs
-- (apply) and divided back out before it runs next frame (remove), so they
-- never accumulate whether or not an animation drives the joint. Joints may be
-- Motor6D (classic rigs) or AnimationConstraint (Roblox's upgraded avatar
-- joints); both expose Transform the same way.

local Spring = require(script.Parent.Spring)
local Movement = require(script.Parent.Parent.Config.Movement)
local WeaponHolds = require(script.Parent.Parent.Config.WeaponHolds)
local Weapons = require(script.Parent.Parent.Config.Weapons)

export type Input = {
	stance: string, -- "Stand" | "Crouch" | "Prone"
	pitch: number, -- radians, + looks up
	lean: number, -- -1 (left) .. 1 (right)
	armed: boolean,
	aiming: boolean?,
	sprinting: boolean?,
	reload: number?, -- 0..1 through a reload, nil when not reloading
	guard: boolean?, -- forearms up in front of the face (GuardService)
}

export type Poser = {
	remove: (self: Poser) -> (),
	apply: (self: Poser, dt: number, input: Input) -> (),
	-- A round hit this rig: `direction` is the shot's travel direction in world space.
	hit: (self: Poser, direction: Vector3, power: number) -> (),
	-- The weapon in hand fired.
	fired: (self: Poser) -> (),
}

local JOINT_NAMES = {
	"Root",
	"Waist",
	"Neck",
	"LeftShoulder",
	"RightShoulder",
	"LeftElbow",
	"RightElbow",
	"LeftWrist",
	"RightWrist",
	"LeftHip",
	"RightHip",
	"LeftKnee",
	"RightKnee",
	"LeftAnkle",
	"RightAnkle",
}

-- The shared surface of Motor6D and AnimationConstraint that the pose layer touches.
type Joint = { Transform: CFrame }
-- A leg's measurements: thigh and shin length, the sole's depth under the ankle and half
-- the foot's length.
type Leg = { thigh: number, shin: number, depth: number, half: number }

local MAX_PITCH = math.rad(70)
local FLINCH_DEGREES = 34
local GAIT = Movement.GAIT
local rad = math.rad

local function pitchX(degrees: number): CFrame
	return CFrame.Angles(rad(degrees), 0, 0)
end

-- Catmull-Rom through four values, for a smooth path between key poses.
local function smooth(a: number, b: number, c: number, d: number, t: number): number
	local t2, t3 = t * t, t * t * t
	return 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t2 + (3 * b - a - 3 * c + d) * t3)
end

-- One leg's 8 key poses round a whole cycle: carrying the body, then swinging through.
local function legKeys(near: { { number } }, far: { { number } }): { { number } }
	local keys = table.clone(near)
	table.move(far, 1, #far, #keys + 1, keys)
	return keys
end

-- Component `j` of a looping list of keys at `phase` (0..1).
local function sampleLoop(keys: { { number } }, phase: number, j: number): number
	local count = #keys
	local x = phase * count
	local i = math.floor(x)
	local function at(n: number): number
		return keys[n % count + 1][j]
	end
	return smooth(at(i - 1), at(i), at(i + 1), at(i + 2), x - i)
end

-- A value keyed through one step (4 keys), repeating every step.
local function sampleStep(values: { number }, phase: number): number
	local x = (phase * 8) % 4
	local i = math.floor(x)
	local function at(n: number): number
		return values[n % 4 + 1]
	end
	return smooth(at(i - 1), at(i), at(i + 1), at(i + 2), x - i)
end

-- How far a leg reaches below the hip to the lowest point of its foot, at a pose
-- (degrees from hanging straight down).
local function reachDown(leg: Leg, pose: { number }): number
	local shin = rad(pose[1] + pose[2])
	local sole = rad(pose[1] + pose[2] + pose[3])
	return leg.thigh * math.cos(rad(pose[1]))
		+ leg.shin * math.cos(shin)
		+ leg.depth * math.cos(sole)
		+ leg.half * math.abs(math.sin(sole))
end

local WALK_KEYS = legKeys(GAIT.walk.near, GAIT.walk.far)
local RUN_KEYS = legKeys(GAIT.run.near, GAIT.run.far)
-- how far apart the thighs are at a heel strike, for how far through its stride a body is
local WALK_SPAN = GAIT.walk.near[1][1] - GAIT.walk.far[1][1]
local RUN_SPAN = GAIT.run.near[1][1] - GAIT.run.far[1][1]

-- A joint's two frames: on its parent part and on its child part.
local function frames(joint: Instance): (CFrame, CFrame)
	if joint:IsA("Motor6D") then
		return joint.C0, joint.C1
	end
	local constraint = joint :: AnimationConstraint
	local a0, a1 = constraint.Attachment0, constraint.Attachment1
	return if a0 then a0.CFrame else CFrame.identity, if a1 then a1.CFrame else CFrame.identity
end

local function rotationOf(cframe: CFrame): CFrame
	return cframe.Rotation
end

-- A frame whose Y is `axis` and X is as close to `side` as it can be.
local function axisFrame(axis: Vector3, side: Vector3): CFrame
	local y = axis.Unit
	local x = side - y * side:Dot(y)
	x = if x.Magnitude > 1e-4 then x.Unit else (if math.abs(y.X) < 0.9 then Vector3.xAxis else Vector3.zAxis)
	x = (x - y * x:Dot(y)).Unit
	return CFrame.fromMatrix(Vector3.zero, x, y, x:Cross(y))
end

local Pose = {}

function Pose.new(rig: Model): Poser?
	local motors: { [string]: Joint } = {}
	local instances: { [string]: Instance } = {}
	for _, descendant in rig:GetDescendants() do
		local isJoint = descendant:IsA("Motor6D") or descendant:IsA("AnimationConstraint")
		if isJoint and table.find(JOINT_NAMES, descendant.Name) then
			motors[descendant.Name] = descendant :: any
			instances[descendant.Name] = descendant
		end
	end
	if not (motors["Root"] and motors["Waist"]) then
		return nil -- not an R15 rig
	end

	local crouch = Spring.new(0, 10, 1)
	local prone = Spring.new(0, 7, 1)
	local pitch = Spring.new(0, 14, 1)
	local lean = Spring.new(0, 10, 1)
	local armed = Spring.new(0, 10, 1)
	local aimed = Spring.new(0, 16, 1)
	local sprinted = Spring.new(0, 9, 1)
	local reloading = Spring.new(0, 12, 1)
	local guarded = Spring.new(0, 22, 1)
	local supportHand = Spring.new(1, 12, 1)
	local recoil = Spring.new(0, 26, 0.6)
	-- x: bent back (+) or forward (-) by the hit, y: twisted, z: leaning sideways
	local flinch = Spring.vector(Vector3.zero, 13, 0.5)
	-- a heavy hit buckles the knees for a moment
	local buckle = Spring.new(0, 9, 0.55)
	local gait = Spring.new(0, 8, 1)
	local hipTurn = Spring.new(0, 8, 1)
	local phase = 0
	local flinchNow = Vector3.zero
	local leanNow = 0
	local applied: { [Joint]: CFrame } = {}
	local heldTool: Tool? = nil

	-- Every offset this frame is recorded in full, so remove() takes all of it back out.
	local function set(name: string, offset: CFrame)
		local motor = motors[name]
		if motor then
			motor.Transform *= offset
			applied[motor] = (applied[motor] or CFrame.identity) * offset
		end
	end

	-- Replaces a joint's rotation, blended by `alpha` over what the Animator wrote.
	local function setAbsolute(name: string, rotation: CFrame, alpha: number)
		local motor = motors[name]
		if motor then
			local current = motor.Transform
			local wanted = current:Lerp(rotation, alpha)
			applied[motor] = (applied[motor] or CFrame.identity) * current:Inverse() * wanted
			motor.Transform = wanted
		end
	end

	-- Where a rig's part sits relative to its parent part, through one joint.
	local function chain(name: string): CFrame
		local joint = instances[name]
		local c0, c1 = frames(joint)
		return c0 * motors[name].Transform * c1:Inverse()
	end

	local function measureLeg(side: string): Leg?
		local hip: Instance? = instances[side .. "Hip"]
		local knee: Instance? = instances[side .. "Knee"]
		local ankle: Instance? = instances[side .. "Ankle"]
		local foot = rig:FindFirstChild(side .. "Foot")
		if hip == nil or knee == nil or ankle == nil or foot == nil or not foot:IsA("BasePart") then
			return nil
		end
		local _, hipOnThigh = frames(hip)
		local kneeOnThigh, kneeOnShin = frames(knee)
		local ankleOnShin, ankleOnFoot = frames(ankle)
		return {
			thigh = (kneeOnThigh.Position - hipOnThigh.Position).Magnitude,
			shin = (ankleOnShin.Position - kneeOnShin.Position).Magnitude,
			depth = ankleOnFoot.Position.Y + foot.Size.Y / 2,
			half = foot.Size.Z / 2,
		}
	end
	local rightLeg, leftLeg = measureLeg("Right"), measureLeg("Left")

	-- Two-bone reach, in the upper torso's space. Returns the upper and lower arm rotations.
	local function solveArm(side: string, wrist: Vector3, pole: Vector3): (CFrame?, CFrame?)
		local shoulderJoint: Instance? = instances[side .. "Shoulder"]
		local elbowJoint: Instance? = instances[side .. "Elbow"]
		local wristJoint: Instance? = instances[side .. "Wrist"]
		if shoulderJoint == nil or elbowJoint == nil or wristJoint == nil then
			return nil, nil
		end
		local s0, s1 = frames(shoulderJoint)
		local e0, e1 = frames(elbowJoint)
		local w0 = frames(wristJoint)
		local upperLocal = e0.Position - s1.Position
		local lowerLocal = w0.Position - e1.Position
		local a, b = upperLocal.Magnitude, lowerLocal.Magnitude
		local shoulder = s0.Position
		local toWrist = wrist - shoulder
		local length = toWrist.Magnitude
		if length < 1e-3 or a < 1e-3 or b < 1e-3 then
			return nil, nil
		end
		local direction = toWrist / length
		local d = math.clamp(length, math.abs(a - b) + 0.02, a + b - 0.02)
		local along = (a * a - b * b + d * d) / (2 * d)
		local height = math.sqrt(math.max(0, a * a - along * along))
		local bend = pole - direction * pole:Dot(direction)
		bend = if bend.Magnitude > 1e-3 then bend.Unit else -Vector3.yAxis
		local elbow = shoulder + direction * along + bend * height
		local reach = shoulder + direction * d
		local upperAxis = (elbow - shoulder).Unit
		local lowerAxis = (reach - elbow).Unit
		local hinge = upperAxis:Cross(lowerAxis)
		hinge = if hinge.Magnitude > 1e-3 then hinge.Unit else Vector3.xAxis
		local upper = axisFrame(upperAxis, hinge) * axisFrame(upperLocal, Vector3.xAxis):Inverse()
		local lower = axisFrame(lowerAxis, hinge) * axisFrame(lowerLocal, Vector3.xAxis):Inverse()
		return upper, lower
	end

	local function poseArm(side: string, upper: CFrame, lower: CFrame, hand: CFrame?, alpha: number)
		local s0, s1 = frames(instances[side .. "Shoulder"])
		local e0, e1 = frames(instances[side .. "Elbow"])
		local w0, w1 = frames(instances[side .. "Wrist"])
		setAbsolute(side .. "Shoulder", rotationOf(s0):Inverse() * upper * rotationOf(s1), alpha)
		setAbsolute(
			side .. "Elbow",
			rotationOf(e0):Inverse() * upper:Inverse() * lower * rotationOf(e1),
			alpha
		)
		local wristRotation = if hand then lower:Inverse() * hand else CFrame.identity
		setAbsolute(side .. "Wrist", rotationOf(w0):Inverse() * wristRotation * rotationOf(w1), alpha)
	end

	-- Puts the held weapon in its hold and both hands on it.
	local function holdWeapon(hold: WeaponHolds.Hold, tool: Tool, look: number, a: number, reload: number?)
		local root = rig:FindFirstChild("HumanoidRootPart")
		local hand = rig:FindFirstChild("RightHand")
		local gripAttachment = hand and hand:FindFirstChild("RightGripAttachment")
		if
			root == nil
			or not root:IsA("BasePart")
			or gripAttachment == nil
			or not gripAttachment:IsA("Attachment")
		then
			return
		end
		local upperTorso = root.CFrame * chain("Root") * chain("Waist")
		local s, m, r = sprinted.position, aimed.position, reloading.position

		local grip = hold.hip.grip:Lerp(hold.aim.grip, m):Lerp(hold.sprint.grip, s)
		grip = grip:Lerp(grip * hold.reloadTilt, r)
		local kick = recoil.position
		grip *= CFrame.new(0, 0, kick * hold.kick) * CFrame.Angles(rad(kick * hold.kickPitch), 0, 0)
		grip = CFrame.new(0, -0.8 * (1 - a), 0.25 * (1 - a)) * grip

		-- the weapon follows the aim up and down, pivoting at the chest
		local aimFrame = CFrame.new(upperTorso.Position)
			* root.CFrame.Rotation
			* CFrame.new(0, 0.5, 0)
			* CFrame.Angles(look * (1 - s), 0, 0)
			* CFrame.Angles(rad(flinchNow.X * 0.6), rad(flinchNow.Y * 0.9), rad(-14 * leanNow))
			* CFrame.new(0, -0.5, 0)
		local weapon = upperTorso:Inverse() * aimFrame * grip

		-- right hand: holds the Handle, by way of the Tool's grip
		local rightHand = weapon * tool.Grip * gripAttachment.CFrame:Inverse()
		local _, wristOnHand = frames(instances.RightWrist)
		local rightPole =
			upperTorso:VectorToObjectSpace(root.CFrame:VectorToWorldSpace(Vector3.new(0.65, -1, 0.3)))
		local upper, lower = solveArm("Right", rightHand:PointToWorldSpace(wristOnHand.Position), rightPole)
		if upper and lower then
			poseArm("Right", upper, lower, rightHand.Rotation, a)
		end

		-- left hand: on the support point, or at the magazine and the belt during a reload
		local support = hold.support
		local left = supportHand.position
		if support == nil then
			return
		end
		local target = weapon:PointToWorldSpace(support)
		if reload then
			local magazine = weapon:PointToWorldSpace(hold.magazine)
			local belt = Vector3.new(-1.05, -1.2, -0.25)
			local reach: Vector3
			if reload < 0.22 then
				reach = target:Lerp(magazine, reload / 0.22)
			elseif reload < 0.5 then
				reach = magazine:Lerp(belt, (reload - 0.22) / 0.28)
			elseif reload < 0.82 then
				reach = belt:Lerp(magazine, (reload - 0.5) / 0.32)
			else
				reach = magazine:Lerp(target, (reload - 0.82) / 0.18)
			end
			target = reach
		end
		local leftShoulder = frames(instances.LeftShoulder).Position
		local _, leftWristOnHand = frames(instances.LeftWrist)
		local handLength = leftWristOnHand.Position.Magnitude + 0.1
		local toTarget = target - leftShoulder
		local wrist = target
			- (if toTarget.Magnitude > 1e-3 then toTarget.Unit else Vector3.zero) * handLength
		local leftPole =
			upperTorso:VectorToObjectSpace(root.CFrame:VectorToWorldSpace(Vector3.new(-0.7, -1, 0.1)))
		upper, lower = solveArm("Left", wrist, leftPole)
		if upper and lower then
			poseArm("Left", upper, lower, nil, a * left)
		end
	end

	local poser = {}

	function poser.remove(_self: Poser)
		for motor, offset in applied do
			motor.Transform *= offset:Inverse()
		end
		table.clear(applied)
	end

	function poser.hit(_self: Poser, direction: Vector3, power: number)
		local root = rig:FindFirstChild("HumanoidRootPart")
		if root == nil or not root:IsA("BasePart") then
			return
		end
		local into = root.CFrame:VectorToObjectSpace(direction)
		local strength = (0.35 + power) * FLINCH_DEGREES * 22 -- velocity: the spring turns it into degrees
		-- shot from in front (into = +Z) bends the body back; from the side, it twists and tips away
		flinch.velocity += Vector3.new(into.Z, -into.X * 0.9, -into.X) * strength
		buckle.velocity += math.max(0, power - 0.25) * 9
	end

	function poser.fired(_self: Poser)
		recoil.velocity += 24
	end

	function poser.apply(_self: Poser, dt: number, input: Input)
		local tool = rig:FindFirstChildOfClass("Tool")
		local def = if tool then Weapons.get(tool.Name) else nil
		local hold = if def then WeaponHolds[def.class] else nil
		if tool ~= heldTool then
			heldTool = tool
			armed:reset(0) -- every weapon is drawn up from low
		end

		crouch.target = if input.stance == "Crouch" then 1 else 0
		prone.target = if input.stance == "Prone" then 1 else 0
		pitch.target = math.clamp(input.pitch, -MAX_PITCH, MAX_PITCH)
		lean.target = math.clamp(input.lean, -1, 1)
		armed.target = if input.armed then 1 else 0
		aimed.target = if input.aiming then 1 else 0
		sprinted.target = if input.sprinting and not input.aiming and not input.reload then 1 else 0
		reloading.target = if input.reload then 1 else 0
		guarded.target = if input.guard then 1 else 0
		recoil.target = 0
		if hold then
			recoil.frequency = hold.kickRecovery
			supportHand.target = if hold.sprintSupport or not input.sprinting then 1 else 0
		end

		local c = crouch:step(dt)
		local p = prone:step(dt)
		local look = pitch:step(dt) * (1 - p * 0.7)
		local l = lean:step(dt)
		local a = armed:step(dt)
		local m = aimed:step(dt)
		local s = sprinted:step(dt)
		reloading:step(dt)
		supportHand:step(dt)
		recoil:step(dt)
		local f = flinch:step(dt)
		local k = math.max(0, buckle:step(dt))
		flinchNow, leanNow = f, l

		-- The gait: how fast and which way the rig is really moving, from its own velocity.
		local root = rig:FindFirstChild("HumanoidRootPart")
		local humanoid = rig:FindFirstChildOfClass("Humanoid")
		local velocity = if root and root:IsA("BasePart")
			then root.CFrame:VectorToObjectSpace(root.AssemblyLinearVelocity)
			else Vector3.zero
		local speed = Vector2.new(velocity.X, velocity.Z).Magnitude
		local grounded = humanoid == nil or humanoid.FloorMaterial ~= Enum.Material.Air
		gait.target = if grounded and p < 0.5 then math.clamp((speed - 0.8) / 3, 0, 1) else 0
		local g = gait:step(dt)
		local run = math.clamp((speed - GAIT.walkSpeed) / (GAIT.runSpeed - GAIT.walkSpeed), 0, 1) * (1 - c)
		local function blend(walking: number, running: number): number
			return walking + (running - walking) * run
		end
		local stepScale = 1 - (1 - GAIT.crouchScale) * c
		local stride = blend(GAIT.stride, GAIT.runStride) * stepScale
		-- backing up plays the cycle in reverse; on a strafe the hips turn toward the way they go
		local heading = if speed > 0.5 then math.atan2(velocity.X, -velocity.Z) else 0
		local backward = math.abs(heading) > math.pi / 2 + 0.2
		local facing = math.deg(if backward then heading - math.sign(heading) * math.pi else heading)
		hipTurn.target = math.clamp(facing, -GAIT.maxTurn, GAIT.maxTurn) * g
		local turn = hipTurn:step(dt)
		local outward = math.sin(rad(math.clamp(facing - turn, -60, 60) * g))
		phase = (phase + dt * speed / (stride * 2) * (if backward then -1 else 1)) % 1

		local legPose: { [string]: { number } } = {}
		for index, side in { "Right", "Left" } do
			local at = (phase + (index - 1) * 0.5) % 1
			local pose = {}
			for j = 1, 3 do
				pose[j] = blend(sampleLoop(WALK_KEYS, at, j), sampleLoop(RUN_KEYS, at, j)) * stepScale
			end
			legPose[side] = pose
		end
		-- -1..1: the left leg ahead .. the right
		local wave =
			math.clamp((legPose.Right[1] - legPose.Left[1]) / (blend(WALK_SPAN, RUN_SPAN) * stepScale), -1, 1)
		-- the body rides as low as the lowest foot puts it; a run leaves the ground between steps
		local bodyY = 0
		if rightLeg and leftLeg then
			local lowest = math.max(reachDown(rightLeg, legPose.Right), reachDown(leftLeg, legPose.Left))
			bodyY = lowest - (rightLeg.thigh + rightLeg.shin + rightLeg.depth)
		end
		local airborne = sampleStep(GAIT.run.lift, phase) * stepScale - bodyY
		bodyY = (bodyY + run * (airborne + math.sqrt(airborne * airborne + 0.0025)) / 2) * g

		local shoulderYaw = 0
		if hold then
			shoulderYaw = hold.hip.yaw
			shoulderYaw += (hold.aim.yaw - shoulderYaw) * m
			shoulderYaw += (hold.sprint.yaw - shoulderYaw) * s
			shoulderYaw *= a
		end
		local ready = if hold then a * (1 - s) * (0.14 + 0.1 * m) else 0 -- knees soft with a weapon up
		-- knees soft with a weapon up, straightening out on the move
		local soft = ready * (1 - c) * (1 - 0.6 * g) + k * 0.45

		-- On the move the gait owns the body: whatever walk the Animator plays is let go.
		for _, name in { "Root", "Waist", "Neck" } do
			setAbsolute(name, CFrame.identity, g)
		end
		-- Root carries the whole body: crouch drops and leans in, prone lies flat, a lean
		-- shifts the hips out, a run leans forward. The hips turn toward a strafe and swing
		-- with the stride; the shoulders turn back against them.
		local runLean = blend(GAIT.walk.lean, GAIT.run.lean) * g * (1 - c)
		local forwardLean = runLean + s * a * 6 -- the legs are kept upright under it
		local twist = blend(GAIT.walk.twist, GAIT.run.twist) * wave * g
		local pelvis = twist * 0.5
		local shoulders = twist * 0.5 * (1 - 0.7 * a) -- a weapon up steadies the shoulders
		local lookBody = 0.2 + 0.35 * a -- with nothing to aim, the head does most of the looking
		set(
			"Root",
			CFrame.new(0.55 * l, -1.15 * c - 0.5 * soft - 2.3 * p + bodyY, 0)
				* CFrame.Angles(0, rad(pelvis - turn), 0)
				* pitchX(-16 * c - 5 * ready - 82 * p - forwardLean - 9 * k)
				* CFrame.Angles(0, 0, rad(-8 * l - f.Z * 0.3))
		)
		set(
			"Waist",
			CFrame.Angles(
				look * lookBody + rad(f.X - 5 * c),
				rad(-shoulderYaw + f.Y + turn - pelvis - shoulders),
				rad(-24 * l - f.Z * 0.8)
			)
		)
		-- the head stays nearer level than the body: through a lean, a run and a hit
		set(
			"Neck",
			CFrame.Angles(
				look * (1 - lookBody) + rad(60 * p + f.X * 0.9 + runLean * 0.6),
				rad(shoulderYaw * 0.9 + shoulders),
				rad(10 * l - f.Z * 0.6)
			)
		)

		-- Legs: the keyed cycle, half a cycle apart, swung out to the side as well when the
		-- way they go is wider than the hips turn.
		for _, side in { "Left", "Right" } do
			local pose = legPose[side]
			local hip = rad(pose[1])
			setAbsolute(side .. "Hip", CFrame.Angles(hip, 0, hip * outward), g)
			setAbsolute(side .. "Knee", pitchX(pose[2]), g)
			setAbsolute(side .. "Ankle", pitchX(pose[3]), g)
		end

		-- A crouch stands staggered, left foot forward, rather than squatting on its heels;
		-- on the move both legs take the same steps. A lean bends the knee on its side.
		local leanBend = math.max(0, l)
		for _, side in { "Left", "Right" } do
			local front = if side == "Left" then 1 - 0.5 * g else 0.5 * g
			local into = if side == "Right" then leanBend else math.max(0, -l)
			set(side .. "Hip", pitchX((48 + 40 * front) * c + 75 * soft + 14 * into + forwardLean))
			set(side .. "Knee", pitchX(-(122 - 26 * front) * c - 110 * soft - 22 * into))
			set(side .. "Ankle", pitchX((62 - 32 * front) * c + 48 * soft + 8 * into))
		end

		-- Arms with nothing in them swing with the opposite leg, bending more as the pace
		-- picks up.
		local freeArms = g * (1 - a) * (1 - p)
		if freeArms > 0.01 then
			local elbow = blend(GAIT.walk.elbow, GAIT.run.elbow)
			local swing = blend(GAIT.walk.arms, GAIT.run.arms)
			for _, side in { "Left", "Right" } do
				local forward = legPose[if side == "Left" then "Right" else "Left"][1] * swing
				local out = if side == "Left" then -1 else 1
				setAbsolute(side .. "Shoulder", CFrame.Angles(rad(forward), 0, rad(5 * out)), freeArms)
				setAbsolute(side .. "Elbow", pitchX(elbow + math.max(0, forward) * 0.5), freeArms)
			end
		end

		if hold and tool and a > 0.01 then
			holdWeapon(hold, tool, look, a, input.reload)
		else
			-- Prone reaches both arms forward.
			set("LeftShoulder", pitchX(150 * p))
			set("RightShoulder", pitchX(150 * p))
		end

		-- The guard: both forearms up in front of the face, crossed in a little, over whatever
		-- the arms were doing.
		local w = guarded:step(dt)
		if w > 0.01 then
			for _, side in { "Left", "Right" } do
				local inward = if side == "Right" then 1 else -1
				setAbsolute(side .. "Shoulder", CFrame.Angles(0, rad(26 * inward), 0) * pitchX(78), w)
				setAbsolute(side .. "Elbow", pitchX(96), w)
			end
		end
	end

	return poser :: any
end

return Pose
