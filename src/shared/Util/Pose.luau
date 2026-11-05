--!strict
-- Procedural pose layer for R15 rigs: crouch, prone, aim pitch, lean, hit flinches
-- and weapon holds, layered on top of whatever the Animator plays. It stands in for
-- authored stance animations and keeps supplying aim pitch and lean alongside them.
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

local MAX_PITCH = math.rad(70)
local FLINCH_DEGREES = 26
local rad = math.rad

local function pitchX(degrees: number): CFrame
	return CFrame.Angles(rad(degrees), 0, 0)
end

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
	local supportHand = Spring.new(1, 12, 1)
	local recoil = Spring.new(0, 26, 0.6)
	-- x: bent back (+) or forward (-) by the hit, y: twisted, z: leaning sideways
	local flinch = Spring.vector(Vector3.zero, 11, 0.42)
	local applied: { [Joint]: CFrame } = {}
	local heldTool: Tool? = nil

	local function set(name: string, offset: CFrame)
		local motor = motors[name]
		if motor then
			motor.Transform *= offset
			applied[motor] = offset
		end
	end

	-- Replaces a joint's rotation, blended by `alpha` over what the Animator wrote.
	local function setAbsolute(name: string, rotation: CFrame, alpha: number)
		local motor = motors[name]
		if motor then
			local current = motor.Transform
			local wanted = current:Lerp(rotation, alpha)
			applied[motor] = current:Inverse() * wanted
			motor.Transform = wanted
		end
	end

	-- Where a rig's part sits relative to its parent part, through one joint.
	local function chain(name: string): CFrame
		local joint = instances[name]
		local c0, c1 = frames(joint)
		return c0 * motors[name].Transform * c1:Inverse()
	end

	-- Two-bone reach, in the upper torso's space. Returns the upper and lower arm rotations.
	local function solveArm(side: string, wrist: Vector3, pole: Vector3): (CFrame?, CFrame?)
		local shoulderJoint = instances[side .. "Shoulder"]
		local elbowJoint = instances[side .. "Elbow"]
		local wristJoint = instances[side .. "Wrist"]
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
			local phase: Vector3
			if reload < 0.22 then
				phase = target:Lerp(magazine, reload / 0.22)
			elseif reload < 0.5 then
				phase = magazine:Lerp(belt, (reload - 0.22) / 0.28)
			elseif reload < 0.82 then
				phase = belt:Lerp(magazine, (reload - 0.5) / 0.32)
			else
				phase = magazine:Lerp(target, (reload - 0.82) / 0.18)
			end
			target = phase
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
		local strength = power * FLINCH_DEGREES * 22 -- velocity: the spring turns it into degrees
		-- shot from in front (into = +Z) bends the body back
		flinch.velocity += Vector3.new(into.Z, -into.X * 0.8, -into.X) * strength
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

		local shoulderYaw = 0
		if hold then
			shoulderYaw = hold.hip.yaw
			shoulderYaw += (hold.aim.yaw - shoulderYaw) * m
			shoulderYaw += (hold.sprint.yaw - shoulderYaw) * s
			shoulderYaw *= a
		end
		local ready = if hold then a * (1 - s) * (0.14 + 0.1 * m) else 0 -- knees soft with a weapon up
		local lowered = c + ready * (1 - c)

		-- Root carries the whole body: crouch drops and tips forward, prone lies flat.
		set(
			"Root",
			CFrame.new(0, -1.15 * lowered - 2.3 * p, 0)
				* pitchX(-12 * c - 5 * ready - 82 * p - s * a * 6)
				* CFrame.Angles(0, 0, rad(-6 * l - f.Z * 0.25))
		)
		set(
			"Waist",
			CFrame.Angles(look * 0.55 + rad(f.X), rad(-shoulderYaw + f.Y), rad(-18 * l - f.Z * 0.75))
		)
		set(
			"Neck",
			CFrame.Angles(look * 0.45 + rad(60 * p + f.X * 0.6), rad(shoulderYaw * 0.9), rad(-f.Z * 0.5))
		)

		-- Legs fold so the feet stay roughly planted while the hips drop.
		local hip = pitchX(75 * lowered)
		set("LeftHip", hip)
		set("RightHip", hip)
		local knee = pitchX(-110 * lowered)
		set("LeftKnee", knee)
		set("RightKnee", knee)
		local ankle = pitchX(48 * lowered)
		set("LeftAnkle", ankle)
		set("RightAnkle", ankle)

		if hold and tool and a > 0.01 then
			holdWeapon(hold, tool, look, a, input.reload)
		else
			-- Prone reaches both arms forward.
			set("LeftShoulder", pitchX(150 * p))
			set("RightShoulder", pitchX(150 * p))
		end
	end

	return poser :: any
end

return Pose
