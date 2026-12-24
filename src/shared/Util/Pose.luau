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
local GunFeel = require(script.Parent.GunFeel)
local Movement = require(script.Parent.Parent.Config.Movement)
local WeaponHolds = require(script.Parent.Parent.Config.WeaponHolds)
local Weapons = require(script.Parent.Parent.Config.Weapons)
local WeaponModel = require(script.Parent.WeaponModel)
local MeleeConfig = require(script.Parent.Parent.Config.Melee)
local Actions = require(script.Parent.Parent.Config.Actions)
local Clips = require(script.Parent.Parent.Config.Clips)

export type Input = {
	stance: string, -- "Stand" | "Crouch" | "Prone"
	pitch: number, -- radians, + looks up
	lean: number, -- -1 (left) .. 1 (right)
	armed: boolean,
	aiming: boolean?,
	drift: Vector2?, -- how far the gun has swung off the aim (radians: x yaw, y pitch), your own only
	sprinting: boolean?,
	reload: number?, -- 0..1 through a reload, nil when not reloading
	block: boolean?, -- blocking: the blade across the chest, or forearms up bare-handed
	swingKind: number?, -- a melee move under way: 1-4 the M1 combo, 5 the critical attack
	swingPhase: number?, -- 0..1 through it
	watch: boolean?, -- the left wrist raised to read the watch on it (WatchController)
	action: { id: string, t: number }?, -- a hand-keyed action under way (Config/Actions), t seconds in
	-- how much the authored clips playing (Config/Clips) own each region right now; the layer's own
	-- work there fades out by as much, and while a clip has the weapon arm the upper body takes the aim
	clip: Clips.Owned?,
}

export type Poser = {
	remove: (self: Poser) -> (),
	apply: (self: Poser, dt: number, input: Input) -> (),
	-- A round hit this rig: `direction` is the shot's travel direction in world space; `head` if it
	-- was a headshot, which snaps the head back as well.
	hit: (self: Poser, direction: Vector3, power: number, head: boolean?) -> (),
	-- The weapon in hand fired.
	fired: (self: Poser) -> (),
}

local DRAW_CUT = 0.06 -- seconds a draw takes to let go once a round is fired
local JOLT = 20 -- degrees the shoulders rock back per stud a gun kicks back
local SWING_TIP = 1.5 -- a gun swung sideways tips over, this many times its sideways drift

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
-- Reading the watch on the left wrist (WatchController), keyed like a hand animation, in the upper
-- torso's space (x right, y up, -z forward): `upper` is where the upper arm points, `fore` the
-- forearm. The arm swings forward, the forearm sweeps up and across the chest a touch too far and
-- settles; the wrist is turned all the way through so the watch's face looks at the eyes. Lowering
-- plays it back faster.
type WatchKey = { t: number, upper: Vector3, fore: Vector3 }
local WATCH_KEYS: { WatchKey } = {
	{ t = 0, upper = Vector3.new(0.05, -0.95, -0.3), fore = Vector3.new(0.1, -0.5, -0.86) },
	{ t = 0.16, upper = Vector3.new(0.22, -0.62, -0.75), fore = Vector3.new(0.42, 0.2, -0.88) },
	{ t = 0.3, upper = Vector3.new(0.38, -0.32, -0.87), fore = Vector3.new(0.86, 0.5, -0.28) },
	{ t = 0.44, upper = Vector3.new(0.35, -0.35, -0.87), fore = Vector3.new(0.8, 0.45, -0.4) },
}
local WATCH_HOLD = 0.44 -- seconds to get it up; then it's held there, breathing
local WATCH_LOWER_RATE = 1.7 -- lowering runs this many times faster
local FLINCH_DEGREES = 34
-- A headshot snaps the head back about 14 degrees. For an impulse into this spring (damping 0.5) the
-- peak is 0.546 / frequency of the kick, so the kick is the degrees times frequency / 0.546.
local NECK_SPRING = table.freeze({ frequency = 13, damping = 0.5 })
local NECK_KICK = 14 * NECK_SPRING.frequency / 0.546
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

Pose.NECK_SPRING = NECK_SPRING

-- The flinch's kick for a round that hit: `into` is the shot's direction in the root's space (+Z
-- from in front). Returns the body spring's velocity (x bent back, y twisted, z tipped) and the
-- neck's, in degrees per second: none unless it was a headshot.
function Pose.flinchKick(into: Vector3, power: number, head: boolean): (Vector3, number)
	local strength = (0.35 + power) * FLINCH_DEGREES * 22 -- velocity: the spring turns it into degrees
	-- shot from in front (into = +Z) bends the body back; from the side, it twists and tips away
	local body = Vector3.new(into.Z, -into.X * 0.9, -into.X) * strength
	-- the head goes back from a shot in front or to the side, forward from one behind
	return body, if not head then 0 elseif into.Z < -0.3 then -NECK_KICK else NECK_KICK
end

-- Where a melee move has the blade at `phase`: eased between its keys (Config/Melee).
local function sampleMove(keys: { MeleeConfig.Key }, phase: number): (Vector3, Vector3, number, number)
	local a, b = keys[1], keys[#keys]
	for i = 1, #keys - 1 do
		if phase >= keys[i].t and phase <= keys[i + 1].t then
			a, b = keys[i], keys[i + 1]
			break
		end
	end
	local span = b.t - a.t
	local t = if span > 0 then math.clamp((phase - a.t) / span, 0, 1) else 1
	t = t * t * (3 - 2 * t)
	return a.at:Lerp(b.at, t),
		a.turn:Lerp(b.turn, t),
		a.waist + (b.waist - a.waist) * t,
		a.lean + (b.lean - a.lean) * t
end

-- A weapon's move (Config/Melee): 1.. its M1 combo, 5 its critical.
local function movesFor(weaponId: string, kind: number?): { MeleeConfig.Key }?
	local set = MeleeConfig.setFor(weaponId)
	if kind == nil then
		return nil
	elseif kind == 5 then
		return set.crit.keys
	end
	local move = set.combo[kind]
	return if move then move.keys else nil
end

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
	local blocked = Spring.new(0, 22, 1)
	local blockedNow = 0
	local supportHand = Spring.new(1, 12, 1)
	local recoil = Spring.new(0, 26, 0.6)
	local tipped = Spring.new(0, 26, 0.6) -- how far the rounds have tipped the gun sideways, degrees
	local cycle: { joint: Joint, travel: Weapons.Cycle, at: number }? = nil -- the slide or bolt running
	-- x: bent back (+) or forward (-) by the hit, y: twisted, z: leaning sideways
	local flinch = Spring.vector(Vector3.zero, 13, 0.5)
	-- a headshot throws the head back (degrees)
	local neckSnap = Spring.new(0, NECK_SPRING.frequency, NECK_SPRING.damping)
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

	-- The lowest corner of either foot in the root part's space, as the joints place the legs now or,
	-- `atRest`, standing straight (where this rig's feet meet the ground). Nil on a rig without them.
	local feet = { rig:FindFirstChild("LeftFoot"), rig:FindFirstChild("RightFoot") }
	local function lowestFoot(atRest: boolean): number?
		local function link(name: string): CFrame?
			local joint: Instance? = instances[name]
			if joint == nil then
				return nil
			end
			local c0, c1 = frames(joint)
			return if atRest then c0 * c1:Inverse() else c0 * motors[name].Transform * c1:Inverse()
		end
		local pelvis = link("Root")
		if pelvis == nil then
			return nil
		end
		local low = math.huge
		for index, side in { "Left", "Right" } do
			local foot = feet[index]
			local hip, knee, ankle = link(side .. "Hip"), link(side .. "Knee"), link(side .. "Ankle")
			if not (foot and foot:IsA("BasePart") and hip and knee and ankle) then
				return nil
			end
			local at, half = pelvis * hip * knee * ankle, foot.Size / 2
			for _, x in { -half.X, half.X } do
				for _, y in { -half.Y, half.Y } do
					for _, z in { -half.Z, half.Z } do
						low = math.min(low, (at * Vector3.new(x, y, z)).Y)
					end
				end
			end
		end
		return low
	end

	-- The left arm's measurements for reading the watch, from the rig's own joints: where the shoulder
	-- is, the two bone lengths, the joint frames, and roughly where the eyes are.
	type WatchRig = {
		shoulder: Vector3,
		eye: Vector3,
		upperLength: number,
		lowerLength: number,
		s0: CFrame,
		s1: CFrame,
		e0: CFrame,
		e1: CFrame,
	}
	local watchRig: WatchRig? = nil
	do
		local shoulderJoint, elbowJoint = instances["LeftShoulder"], instances["LeftElbow"]
		local wristJoint, neckJoint = instances["LeftWrist"], instances["Neck"]
		if shoulderJoint and elbowJoint and wristJoint and neckJoint then
			local s0, s1 = frames(shoulderJoint)
			local e0, e1 = frames(elbowJoint)
			local w0 = frames(wristJoint)
			local n0 = frames(neckJoint)
			local head = rig:FindFirstChild("Head")
			local headHeight = if head and head:IsA("BasePart") then head.Size.Y else 1.2
			watchRig = {
				shoulder = s0.Position,
				eye = n0.Position + Vector3.new(0, headHeight * 0.55, -0.25),
				upperLength = (e0.Position - s1.Position).Magnitude,
				lowerLength = (w0.Position - e1.Position).Magnitude,
				s0 = s0.Rotation,
				s1 = s1.Rotation,
				e0 = e0.Rotation,
				e1 = e1.Rotation,
			}
		end
	end
	local watchPhase = 0 -- seconds into the raise, 0 = down
	local watchClock = 0
	local sinceFired = math.huge -- seconds since the last round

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
	local function holdWeapon(
		hold: WeaponHolds.Hold,
		tool: Tool,
		look: number,
		a: number,
		reload: number?,
		melee: boolean,
		input: Input,
		owned: Clips.Owned, -- how much of each region the clips playing have
		legYield: number -- how much of the pelvis and legs are the clip's this frame
	)
		local ownRight, ownLeft = 1 - owned.rightArm, 1 - owned.leftArm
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
		-- a clip keys its own kick; a gun kicks as hard as its own weight (Config/Weapons kick), a
		-- blade by its hold
		local kick = recoil.position * ownRight
		local gun = Weapons.get(tool.Name)
		local felt = gun and Weapons.feel(gun, WeaponModel.lookOf(rig, gun.id)).kick
		local back = if felt then felt.back else hold.kick
		local climb = if felt then felt.pitch else hold.kickPitch
		local tip = tipped.position * ownRight
		grip *= CFrame.new(0, 0, kick * back) * CFrame.Angles(rad(kick * climb), 0, rad(tip))
		grip = CFrame.new(0, -0.8 * (1 - a), 0.25 * (1 - a)) * grip

		-- the weapon follows the aim up and down, pivoting at the chest, and leads a swing of it
		local swung = input.drift or Vector2.zero
		local aimFrame = CFrame.new(upperTorso.Position)
			* root.CFrame.Rotation
			* CFrame.new(0, 0.5, 0)
			* CFrame.Angles(look * (1 - s) + swung.Y, swung.X, -swung.X * SWING_TIP)
			* CFrame.Angles(rad(flinchNow.X * 0.6), rad(flinchNow.Y * 0.9), rad(-14 * leanNow))
			* CFrame.new(0, -0.5, 0)
		local weapon = upperTorso:Inverse() * aimFrame * grip

		-- a melee move: the blade follows the move's keys and the arm reaches after it; the body
		-- twists and leans into the swing
		local keys = if melee then movesFor(tool.Name, input.swingKind) else nil
		local swingPhase = input.swingPhase
		if keys and swingPhase then
			local at, turn, waist, leanInto = sampleMove(keys, swingPhase)
			local keyed = CFrame.new(at)
				* weapon.Rotation
				* CFrame.Angles(rad(turn.X), 0, 0)
				* CFrame.Angles(0, rad(turn.Y), rad(turn.Z))
			local envelope = math.clamp(swingPhase / 0.1, 0, 1) * math.clamp((1 - swingPhase) / 0.18, 0, 1)
			weapon = weapon:Lerp(keyed, envelope)
			-- a clip with the body keys its own twist and lean
			set("Waist", CFrame.Angles(0, rad(waist * envelope * (1 - owned.waist)), 0))
			set("Root", pitchX(-leanInto * envelope * (1 - legYield)))
		end

		-- the block with a blade: flat across the chest at the collarbone, the point to the left, the
		-- other hand braced on the spine
		local g = blockedNow
		if melee and g > 0.01 then
			local across = CFrame.new(0.1, 0.5, -1.65) * weapon.Rotation * CFrame.Angles(0, rad(88), rad(-8))
			weapon = weapon:Lerp(across, g)
		end

		-- right hand: holds the Handle, by way of the Tool's grip
		local rightHand = weapon * tool.Grip * gripAttachment.CFrame:Inverse()
		local _, wristOnHand = frames(instances.RightWrist)
		local rightPole =
			upperTorso:VectorToObjectSpace(root.CFrame:VectorToWorldSpace(Vector3.new(0.65, -1, 0.3)))
		local upper, lower = solveArm("Right", rightHand:PointToWorldSpace(wristOnHand.Position), rightPole)
		if upper and lower then
			poseArm("Right", upper, lower, rightHand.Rotation, a * ownRight)
		end

		-- every melee weapon is held in one hand: the other comes up as a loose fist, or
		-- braces the blade's spine while blocking
		if melee then
			if g > 0.01 then
				local brace = weapon:PointToWorldSpace(Vector3.new(0, 0.12, -0.75))
				local bracePole =
					upperTorso:VectorToObjectSpace(root.CFrame:VectorToWorldSpace(Vector3.new(-0.7, -1, 0.1)))
				local up, low = solveArm("Left", brace, bracePole)
				if up and low then
					poseArm("Left", up, low, nil, a * g * ownLeft)
				end
				if g > 0.99 then
					return
				end
			end
			setAbsolute("LeftShoulder", CFrame.Angles(0, rad(-28), 0) * pitchX(52), a * (1 - g) * ownLeft)
			setAbsolute("LeftElbow", pitchX(92), a * (1 - g) * ownLeft)
			return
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
			poseArm("Left", upper, lower, nil, a * left * ownLeft)
		end
	end

	local poser = {}

	function poser.remove(_self: Poser)
		for motor, offset in applied do
			motor.Transform *= offset:Inverse()
		end
		table.clear(applied)
	end

	function poser.hit(_self: Poser, direction: Vector3, power: number, head: boolean?)
		local root = rig:FindFirstChild("HumanoidRootPart")
		if root == nil or not root:IsA("BasePart") then
			return
		end
		local body, neck = Pose.flinchKick(root.CFrame:VectorToObjectSpace(direction), power, head == true)
		flinch.velocity += body
		neckSnap.velocity += neck
		buckle.velocity += math.max(0, power - 0.25) * 9
	end

	function poser.fired(_self: Poser)
		local tool = rig:FindFirstChildOfClass("Tool")
		local gun = if tool then Weapons.get(tool.Name) else nil
		local felt = gun and Weapons.feel(gun, WeaponModel.lookOf(rig, gun.id)).kick
		if felt then
			-- the spring peaks at 1: the gun's kick in full, by its own spring
			recoil.frequency, recoil.damping = felt.frequency, felt.damping
			recoil.velocity += GunFeel.impulseForPeak(1, felt.frequency, felt.damping)
			local side = if math.random() < 0.5 then -1 else 1
			tipped.frequency, tipped.damping = felt.frequency, felt.damping
			tipped.velocity += side * GunFeel.impulseForPeak(felt.roll or 0, felt.frequency, felt.damping)
		else
			recoil.velocity += 24
		end
		local travel = gun and gun.cycle
		sinceFired = 0
		if tool and travel then
			for _, joint in tool:GetDescendants() do
				if joint:IsA("Motor6D") and joint.Name == travel.part then
					cycle = { joint = joint :: any, travel = travel, at = 0 }
					break
				end
			end
		end
	end

	function poser.apply(_self: Poser, dt: number, input: Input)
		local tool = rig:FindFirstChildOfClass("Tool")
		local def = if tool then Weapons.get(tool.Name) else nil
		local hold = if def then WeaponHolds[def.hold or def.class] else nil
		if tool ~= heldTool then
			heldTool = tool
			armed:reset(0) -- every weapon is drawn up from low
			tipped:reset(0)
			cycle = nil
		end

		crouch.target = if input.stance == "Crouch" then 1 else 0
		prone.target = if input.stance == "Prone" then 1 else 0
		pitch.target = math.clamp(input.pitch, -MAX_PITCH, MAX_PITCH)
		lean.target = math.clamp(input.lean, -1, 1)
		armed.target = if input.armed then 1 else 0
		aimed.target = if input.aiming then 1 else 0
		sprinted.target = if input.sprinting and not input.aiming and not input.reload then 1 else 0
		-- how much the authored clips playing own each region; a reload clip replaces the layer's tilt
		local owned = input.clip or Clips.NONE
		local ownRight, ownLeft = 1 - owned.rightArm, 1 - owned.leftArm
		reloading.target = if input.reload and ownRight > 0.5 then 1 else 0
		blocked.target = if input.block then 1 else 0
		blockedNow = math.clamp(blocked:step(dt), 0, 1)
		watchPhase = if input.watch
			then math.min(WATCH_HOLD, watchPhase + dt)
			else math.max(0, watchPhase - dt * WATCH_LOWER_RATE)
		watchClock += dt
		sinceFired += dt
		recoil.target = 0
		if hold then
			if not (def and def.kick) then
				recoil.frequency, recoil.damping = hold.kickRecovery, 0.6
			end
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
		tipped:step(dt)
		if cycle then
			cycle.at += dt
			local back = GunFeel.cycled(cycle.at, cycle.travel.open, cycle.travel.shut) * cycle.travel.back
			if back > 0 then
				local slid = CFrame.new(0, 0, back)
				cycle.joint.Transform *= slid
				applied[cycle.joint] = slid
			else
				cycle = nil
			end
		end
		local f = flinch:step(dt)
		local snapped = neckSnap:step(dt)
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
		-- The pelvis and legs are a gait loop's unless a stance clip (a swing) outranks it:
		-- then on the move the layer's own gait keeps them, as on a walk. A stance clip has them only
		-- standing still and upright: crouched or prone, the layer's crouch and prone stay, and what
		-- the clip keyed there (the standing stance it was authored from) is let go of.
		local upright = (1 - c) * (1 - p)
		local gaitYield = owned.gait * (1 - owned.stance)
		local legYield = math.max(gaitYield, owned.stance * (1 - g) * upright)
		local letGo = owned.stance * (1 - g) * (1 - upright) * (1 - legYield)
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

		-- On the move the gait owns the body: whatever walk the Animator plays is let go, but not a
		-- clip's keys where it owns the body.
		setAbsolute("Root", CFrame.identity, g * (1 - legYield) + letGo)
		setAbsolute("Waist", CFrame.identity, g * (1 - owned.waist))
		-- a clip that owns the gait (a gait loop, a roll, a slide, a vault, a mantle) keys its own head
		setAbsolute("Neck", CFrame.identity, g * (1 - gaitYield))
		-- Root carries the whole body: crouch drops and leans in, prone lies flat, a lean
		-- shifts the hips out, a run leans forward. The hips turn toward a strafe and swing
		-- with the stride; the shoulders turn back against them.
		local runLean = blend(GAIT.walk.lean, GAIT.run.lean) * g * (1 - c)
		local forwardLean = runLean + s * a * 6 -- the legs are kept upright under it
		local twist = blend(GAIT.walk.twist, GAIT.run.twist) * wave * g
		local pelvis = twist * 0.5
		local shoulders = twist * 0.5 * (1 - 0.7 * a) -- a weapon up steadies the shoulders
		-- with nothing to aim, the head does most of the looking; while a clip owns the arms the
		-- whole upper body carries the aim, so the gun in the clip's hands follows the crosshair
		-- a round shoves the shoulders back, as far as the gun kicks
		local felt = def and Weapons.feel(def, WeaponModel.lookOf(rig, def.id)).kick
		local jolt = if felt then recoil.position * felt.back * JOLT * a else 0
		local lookBody = 0.2 + 0.35 * a + 0.45 * a * owned.rightArm
		set(
			"Root",
			(CFrame.new(0.55 * l, -1.15 * c - 0.5 * soft - 2.3 * p + bodyY, 0) * CFrame.Angles(
				0,
				rad(pelvis - turn),
				0
			) * pitchX(-16 * c - 5 * ready - 82 * p - forwardLean - 9 * k) * CFrame.Angles(
				0,
				0,
				rad(-8 * l - f.Z * 0.3)
			)):Lerp(CFrame.identity, legYield)
		)
		-- a gait loop's hips turn toward a strafe as the layer's do, so its feet go the way the body
		-- goes (turned under its own lean)
		if gaitYield > 1e-3 and math.abs(turn) > 1e-3 then
			local hips = motors["Root"].Transform
			set("Root", hips:Inverse() * CFrame.Angles(0, rad(-turn * gaitYield), 0) * hips)
		end
		-- the aim stays on top of a clip that has the waist, so its cuts go where the player looks;
		-- the shoulders turn back from however far the hips are turned
		local hipsTurned = (1 - legYield) + gaitYield
		set(
			"Waist",
			CFrame.Angles(0, rad(turn * (hipsTurned - (1 - owned.waist))), 0)
				* CFrame.Angles(look * lookBody, 0, 0)
				* CFrame.Angles(
					rad(f.X - 5 * c + jolt),
					rad(-shoulderYaw + f.Y + turn - pelvis - shoulders),
					rad(-24 * l - f.Z * 0.8)
				):Lerp(CFrame.identity, owned.waist)
		)
		-- the head stays nearer level than the body: through a lean, a run and a hit. It turns back
		-- against the weapon's shoulder turn, unless a clip keys the head itself (a stance clip's
		-- own, standing still) or a gait loop has the shoulders (its waist has no such turn).
		local counter = (1 - owned.stance * (1 - g)) * (1 - gaitYield)
		set(
			"Neck",
			CFrame.Angles(
				look * (1 - lookBody) + rad(60 * p + f.X * 0.9 + runLean * 0.6 * (1 - gaitYield)),
				rad(shoulderYaw * 0.9 * counter + shoulders * (1 - owned.waist)),
				rad(10 * l - f.Z * 0.6)
			)
		)

		-- Legs: the keyed cycle, half a cycle apart, swung out to the side as well when the
		-- way they go is wider than the hips turn.
		for _, side in { "Left", "Right" } do
			local pose = legPose[side]
			local hip = rad(pose[1])
			if letGo > 1e-3 then
				setAbsolute(side .. "Hip", CFrame.identity, letGo)
				setAbsolute(side .. "Knee", CFrame.identity, letGo)
				setAbsolute(side .. "Ankle", CFrame.identity, letGo)
			end
			setAbsolute(side .. "Hip", CFrame.Angles(hip, 0, hip * outward), g * (1 - legYield))
			setAbsolute(side .. "Knee", pitchX(pose[2]), g * (1 - legYield))
			setAbsolute(side .. "Ankle", pitchX(pose[3]), g * (1 - legYield))
		end

		-- A crouch stands staggered, left foot forward, rather than squatting on its heels;
		-- on the move both legs take the same steps. A lean bends the knee on its side.
		local leanBend = math.max(0, l)
		for _, side in { "Left", "Right" } do
			local front = if side == "Left" then 1 - 0.5 * g else 0.5 * g
			local into = if side == "Right" then leanBend else math.max(0, -l)
			local layer = 1 - legYield
			set(side .. "Hip", pitchX(((48 + 40 * front) * c + 75 * soft + 14 * into + forwardLean) * layer))
			set(side .. "Knee", pitchX((-(122 - 26 * front) * c - 110 * soft - 22 * into) * layer))
			set(side .. "Ankle", pitchX(((62 - 32 * front) * c + 48 * soft + 8 * into) * layer))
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
				local alpha = freeArms * (if side == "Left" then ownLeft else ownRight)
				setAbsolute(side .. "Shoulder", CFrame.Angles(rad(forward), 0, rad(5 * out)), alpha)
				setAbsolute(side .. "Elbow", pitchX(elbow + math.max(0, forward) * 0.5), alpha)
			end
		end

		if hold and tool and a > 0.01 then
			holdWeapon(
				hold,
				tool,
				look,
				a,
				input.reload,
				def ~= nil and def.melee == true,
				input,
				owned,
				legYield
			)
		else
			-- Prone reaches both arms forward.
			set("LeftShoulder", pitchX(150 * p * ownLeft))
			set("RightShoulder", pitchX(150 * p * ownRight))
		end

		-- Blocking bare-handed: both forearms up in front of the face, over whatever the arms were
		-- doing (with a blade, holdWeapon puts it across the chest instead).
		local w = if def and def.melee and hold then 0 else blockedNow
		if w > 0.01 then
			for _, side in { "Left", "Right" } do
				local inward = if side == "Right" then 1 else -1
				local alpha = w * (if side == "Left" then ownLeft else ownRight)
				setAbsolute(side .. "Shoulder", CFrame.Angles(0, rad(26 * inward), 0) * pitchX(78), alpha)
				setAbsolute(side .. "Elbow", pitchX(96), alpha)
			end
		end

		-- Reading the watch: the left forearm comes up level across the chest, the face of the watch
		-- on the outside of the wrist turned up toward the eyes, over whatever the arm was doing.
		if watchPhase > 0 and watchRig then
			local r = watchRig
			local key1, key2 = WATCH_KEYS[1], WATCH_KEYS[#WATCH_KEYS]
			for i = 1, #WATCH_KEYS - 1 do
				if watchPhase <= WATCH_KEYS[i + 1].t then
					key1, key2 = WATCH_KEYS[i], WATCH_KEYS[i + 1]
					break
				end
			end
			local span = key2.t - key1.t
			local along = if span > 0 then math.clamp((watchPhase - key1.t) / span, 0, 1) else 1
			along = along * along * (3 - 2 * along)
			local upperDir = key1.upper:Lerp(key2.upper, along).Unit
			local foreDir = key1.fore:Lerp(key2.fore, along).Unit
			-- held up, it rises and falls a little with the breath
			local held = math.clamp((watchPhase - 0.3) / 0.14, 0, 1)
			local breath = math.sin(watchClock * 1.8) * 0.025 * held
			foreDir = (foreDir + Vector3.new(0, breath, breath * 0.6)).Unit
			-- the wrist turns so the face looks at the eyes, wherever the arm is on its way
			local wrist = r.shoulder + upperDir * r.upperLength + foreDir * r.lowerLength
			local face = r.eye - wrist
			face -= foreDir * face:Dot(foreDir)
			local upper = axisFrame(-upperDir, Vector3.xAxis)
			local lower = axisFrame(-foreDir, -face)
			local blendIn = math.clamp(watchPhase / 0.12, 0, 1)
			blendIn = blendIn * blendIn * (3 - 2 * blendIn) * ownLeft -- a watch clip keys its own
			setAbsolute("LeftShoulder", r.s0:Inverse() * upper * r.s1, blendIn)
			setAbsolute("LeftElbow", r.e0:Inverse() * upper:Inverse() * lower * r.e1, blendIn)
			setAbsolute("LeftWrist", pitchX(-14), blendIn) -- the hand cocked back off the face
			-- the head dips and turns to look at it
			set("Neck", CFrame.Angles(rad(-18 * held), rad(14 * held), 0)) -- a watch clip keys only the arm
		end

		-- A hand-keyed action (Config/Actions): its arms are taken over, solved to the keyed hand
		-- positions, and the waist and head turned as keyed, blended in and out at its ends.
		local acting = input.action
		local clip = if acting then Actions.get(acting.id) else nil
		if acting and clip and acting.t >= 0 and acting.t <= clip.duration then
			local t = acting.t
			local weight = math.clamp(math.min(t / clip.blendIn, (clip.duration - t) / clip.blendOut), 0, 1)
			weight = weight * weight * (3 - 2 * weight)
			-- a round fired mid-draw ends the draw: the hand goes to the gun, not back to the holster
			if string.sub(acting.id, 1, 4) == "Draw" and t >= sinceFired then
				weight *= math.max(0, 1 - sinceFired / DRAW_CUT)
			end
			local sample = Actions.sample(clip, t)
			for _, side in clip.arms do
				local target = if side == "Left" then sample.left else sample.right
				local pole = if side == "Left" then sample.leftPole else sample.rightPole
				if target then
					local bend = if pole and pole.Magnitude > 1e-3
						then pole.Unit
						else Vector3.new(if side == "Left" then -1 else 1, -1, 0).Unit
					local upper, lower = solveArm(side, target, bend)
					if upper and lower then
						poseArm(
							side,
							upper,
							lower,
							nil,
							weight * (if side == "Left" then ownLeft else ownRight)
						)
					end
				end
			end
			local waist, neck = sample.waist, sample.neck
			if waist then
				local turned = weight * (1 - owned.waist)
				set(
					"Waist",
					CFrame.Angles(rad(waist.X * turned), rad(waist.Y * turned), rad(waist.Z * turned))
				)
			end
			if neck then
				set("Neck", CFrame.Angles(rad(neck.X * weight), rad(neck.Y * weight), rad(neck.Z * weight)))
			end
		end

		-- A gait clip (Config/Clips: Walk, Run, CrouchWalk) is keyed on one rig's legs; players' legs are their
		-- own length. Its feet are stood where this rig's feet stand: never into the ground, and while
		-- crouched never above it either (standing, a foot off the ground is a run's flight between
		-- steps). Lifted straight up, whatever the pelvis's lean.
		if gaitYield > 1e-3 then
			local now, rest = lowestFoot(false), lowestFoot(true)
			if now and rest then
				local rise = rest - now
				if rise < 0 then
					rise *= c
				end
				rise *= gaitYield
				if math.abs(rise) > 1e-4 then
					local hips = motors["Root"].Transform
					set("Root", hips:Inverse() * CFrame.new(0, rise, 0) * hips)
				end
			end
		end

		-- Last, so nothing blended over the neck above takes it back out (a rig with no Neck skips it).
		if math.abs(snapped) > 1e-3 then
			set("Neck", CFrame.Angles(rad(snapped), 0, 0))
		end
	end

	return poser :: any
end

return Pose
