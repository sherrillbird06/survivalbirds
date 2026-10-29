--!strict
-- Procedural pose layer for R15 rigs: crouch, prone, aim pitch, lean and a
-- two-handed weapon hold, layered on top of whatever the Animator plays.
-- It stands in for authored stance animations until those are uploaded, and
-- keeps supplying aim pitch and lean afterwards.
--
-- Offsets are multiplied into each joint's Transform after the Animator runs
-- (apply) and divided back out before it runs next frame (remove), so they
-- never accumulate whether or not an animation drives the joint. Joints may be
-- Motor6D (classic rigs) or AnimationConstraint (Roblox's upgraded avatar
-- joints); both expose Transform the same way.

local Spring = require(script.Parent.Spring)

export type Input = {
	stance: string, -- "Stand" | "Crouch" | "Prone"
	pitch: number, -- radians, + looks up
	lean: number, -- -1 (left) .. 1 (right)
	armed: boolean,
}

export type Poser = {
	remove: (self: Poser) -> (),
	apply: (self: Poser, dt: number, input: Input) -> (),
}

local JOINT_NAMES = {
	"Root",
	"Waist",
	"Neck",
	"LeftShoulder",
	"RightShoulder",
	"LeftElbow",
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
local rad = math.rad

local function pitchX(degrees: number): CFrame
	return CFrame.Angles(rad(degrees), 0, 0)
end

local Pose = {}

function Pose.new(rig: Model): Poser?
	local motors: { [string]: Joint } = {}
	for _, descendant in rig:GetDescendants() do
		local isJoint = descendant:IsA("Motor6D") or descendant:IsA("AnimationConstraint")
		if isJoint and table.find(JOINT_NAMES, descendant.Name) then
			motors[descendant.Name] = descendant :: any
		end
	end
	if not (motors["Root"] and motors["Waist"]) then
		return nil -- not an R15 rig
	end

	local crouch = Spring.new(0, 10, 1)
	local prone = Spring.new(0, 7, 1)
	local pitch = Spring.new(0, 14, 1)
	local lean = Spring.new(0, 10, 1)
	local armed = Spring.new(0, 12, 1)
	local applied: { [Joint]: CFrame } = {}

	local function set(name: string, offset: CFrame)
		local motor = motors[name]
		if motor then
			motor.Transform *= offset
			applied[motor] = offset
		end
	end

	local poser = {}

	function poser.remove(_self: Poser)
		for motor, offset in applied do
			motor.Transform *= offset:Inverse()
		end
		table.clear(applied)
	end

	function poser.apply(_self: Poser, dt: number, input: Input)
		crouch.target = if input.stance == "Crouch" then 1 else 0
		prone.target = if input.stance == "Prone" then 1 else 0
		pitch.target = math.clamp(input.pitch, -MAX_PITCH, MAX_PITCH)
		lean.target = math.clamp(input.lean, -1, 1)
		armed.target = if input.armed then 1 else 0
		local c = crouch:step(dt)
		local p = prone:step(dt)
		local look = pitch:step(dt) * (1 - p * 0.7)
		local l = lean:step(dt)
		local a = armed:step(dt)

		-- Root carries the whole body: crouch drops and tips forward, prone lies flat.
		set(
			"Root",
			CFrame.new(0, -1.15 * c - 2.3 * p, 0)
				* pitchX(-12 * c - 82 * p)
				* CFrame.Angles(0, 0, rad(-6 * l))
		)
		set("Waist", CFrame.Angles(look * 0.55, 0, rad(-18 * l)))
		set("Neck", CFrame.Angles(look * 0.45 + rad(60 * p), 0, 0))

		-- Legs fold so the feet stay roughly planted while the hips drop.
		local hip = pitchX(75 * c)
		set("LeftHip", hip)
		set("RightHip", hip)
		local knee = pitchX(-110 * c)
		set("LeftKnee", knee)
		set("RightKnee", knee)
		local ankle = pitchX(48 * c)
		set("LeftAnkle", ankle)
		set("RightAnkle", ankle)

		-- Prone reaches both arms forward; holding a weapon brings the left hand to the handguard.
		set("LeftShoulder", CFrame.Angles(0, rad(-35 * a), 0) * pitchX(85 * a + 150 * p * (1 - a)))
		set("RightShoulder", pitchX(150 * p * (1 - a)))
		set("LeftElbow", pitchX(25 * a))
	end

	return poser :: any
end

return Pose
