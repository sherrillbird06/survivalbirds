--!strict
-- Hand-keyed action animations (Util/Pose plays them; ActionController starts them), in the
-- Metro manner: every bit of upkeep is done with your hands where you can see it.
--
-- A clip is keys over time. Each key can place either hand (the wrist, in the upper torso's
-- space: x right, y up, -z forward, studs from the torso's centre; the shoulders are at about
-- (+-1, 0.56, 0) and the face's front at about (0, 1.45, -0.65)) with an elbow pole (which way
-- the elbow points), and turn the waist and neck (degrees: x pitch + up, y yaw + left, z roll).
-- Between keys the values run on a smooth curve through the keys around them, so a motion
-- anticipates, overshoots and settles if the keys say so. A channel left out of a key holds
-- nothing there: it's interpolated between the keys that do give it. The arms a clip names are
-- taken over (blended in and out); the rest of the body keeps doing what it was doing.

export type Key = {
	t: number, -- seconds
	left: Vector3?,
	right: Vector3?,
	leftPole: Vector3?,
	rightPole: Vector3?,
	waist: Vector3?,
	neck: Vector3?,
}

export type Clip = {
	duration: number,
	arms: { string }, -- "Left" and/or "Right"
	blendIn: number,
	blendOut: number,
	keys: { Key },
}

local V = Vector3.new

local CLIPS: { [string]: Clip } = {
	-- Wipe the mask's glass (key B): the left hand comes up past the chin, the palm sweeps the
	-- glass from the left edge across to the right and back, then drops. The head tips down into
	-- the hand a little and turns with the sweep.
	WipeMask = {
		duration = 1.15,
		arms = { "Left" },
		blendIn = 0.12,
		blendOut = 0.2,
		keys = {
			{ t = 0, left = V(-0.9, -0.4, -0.5), leftPole = V(-1, -0.6, 0.4), neck = V(0, 0, 0) },
			{ t = 0.22, left = V(-0.15, 0.95, -0.95), leftPole = V(-0.8, -1, 0.2), neck = V(-4, 0, 0) },
			{ t = 0.36, left = V(-0.5, 1.3, -0.9), leftPole = V(-0.9, -0.8, 0.1), neck = V(-8, 6, -3) },
			{ t = 0.6, left = V(0.32, 1.32, -0.92), leftPole = V(-0.5, -1, 0), neck = V(-9, -8, 4) },
			{ t = 0.74, left = V(0.05, 1.22, -0.98), leftPole = V(-0.6, -1, 0.1), neck = V(-6, -3, 1) },
			{ t = 0.95, left = V(-0.6, 0.2, -0.8), leftPole = V(-1, -0.7, 0.3), neck = V(-2, 0, 0) },
			{ t = 1.15, left = V(-0.9, -0.4, -0.5), leftPole = V(-1, -0.6, 0.4), neck = V(0, 0, 0) },
		},
	},

	-- A fresh filter (when one goes in): the left hand steadies the mask at the jaw, the right
	-- twists the spent canister off and flicks it away, goes to the belt for a new one, brings
	-- it up and screws it on with two short twists. The head tips back and to the left to give
	-- the right hand room.
	FilterSwap = {
		duration = 2.3,
		arms = { "Left", "Right" },
		blendIn = 0.15,
		blendOut = 0.25,
		keys = {
			{
				t = 0,
				left = V(-0.9, -0.4, -0.5),
				right = V(0.9, -0.4, -0.5),
				leftPole = V(-1, -0.6, 0.4),
				rightPole = V(1, -0.6, 0.4),
				neck = V(0, 0, 0),
				waist = V(0, 0, 0),
			},
			{
				t = 0.25,
				left = V(-0.35, 1.05, -0.9),
				right = V(0.45, 1.0, -1.0),
				leftPole = V(-1, -0.8, 0),
				rightPole = V(1, -0.9, 0),
				neck = V(6, 8, 0),
				waist = V(2, 0, 0),
			},
			-- twist off
			{ t = 0.45, right = V(0.5, 1.02, -1.05), rightPole = V(1, -0.3, 0.2), neck = V(8, 12, -4) },
			{ t = 0.62, right = V(0.55, 1.0, -1.1), rightPole = V(1, -1, -0.3), neck = V(8, 12, -4) },
			-- flick it away
			{ t = 0.8, right = V(1.3, 0.6, -0.9), rightPole = V(1, -0.5, 0.3), neck = V(6, 4, 0) },
			-- to the belt for a new one
			{
				t = 1.05,
				right = V(0.75, -0.75, -0.35),
				rightPole = V(1, -0.2, 0.6),
				neck = V(-6, 0, 0),
				waist = V(-6, -4, 0),
			},
			{ t = 1.2, right = V(0.8, -0.8, -0.3), rightPole = V(1, -0.2, 0.6) },
			-- up and on
			{
				t = 1.5,
				right = V(0.5, 0.95, -1.05),
				rightPole = V(1, -0.9, 0),
				neck = V(8, 12, -4),
				waist = V(2, 0, 0),
			},
			{ t = 1.66, right = V(0.5, 1.02, -1.02), rightPole = V(1, -0.3, 0.2) },
			{ t = 1.8, right = V(0.48, 1.0, -1.02), rightPole = V(1, -1, -0.3) },
			{ t = 1.92, right = V(0.5, 1.02, -1.02), rightPole = V(1, -0.3, 0.2) },
			{
				t = 2.05,
				left = V(-0.35, 1.05, -0.9),
				leftPole = V(-1, -0.8, 0),
				right = V(0.6, 0.4, -0.9),
				rightPole = V(1, -0.8, 0.2),
				neck = V(2, 2, 0),
			},
			{
				t = 2.3,
				left = V(-0.9, -0.4, -0.5),
				right = V(0.9, -0.4, -0.5),
				leftPole = V(-1, -0.6, 0.4),
				rightPole = V(1, -0.6, 0.4),
				neck = V(0, 0, 0),
				waist = V(0, 0, 0),
			},
		},
	},

	-- A medkit: the right hand takes the injector off the chest rig, the body hunches and turns,
	-- it's jabbed into the left thigh and held a beat, then the hand comes away. The head looks
	-- down at it.
	Medkit = {
		duration = 1.7,
		arms = { "Right" },
		blendIn = 0.12,
		blendOut = 0.25,
		keys = {
			{
				t = 0,
				right = V(0.9, -0.4, -0.5),
				rightPole = V(1, -0.6, 0.4),
				neck = V(0, 0, 0),
				waist = V(0, 0, 0),
			},
			{
				t = 0.25,
				right = V(-0.25, 0.3, -0.75),
				rightPole = V(1, -0.8, 0.2),
				neck = V(-14, 6, 0),
				waist = V(-4, 6, 0),
			},
			{
				t = 0.5,
				right = V(-0.35, -0.75, -1.0),
				rightPole = V(1, 0.2, 0.3),
				neck = V(-30, 12, 0),
				waist = V(-16, 12, 0),
			},
			{
				t = 0.62,
				right = V(-0.42, -1.05, -0.9),
				rightPole = V(1, 0.3, 0.3),
				neck = V(-34, 12, 0),
				waist = V(-20, 14, 0),
			},
			{
				t = 1.05,
				right = V(-0.42, -1.07, -0.9),
				rightPole = V(1, 0.3, 0.3),
				neck = V(-34, 12, 0),
				waist = V(-20, 14, 0),
			},
			{
				t = 1.3,
				right = V(0.4, -0.4, -0.85),
				rightPole = V(1, -0.4, 0.3),
				neck = V(-10, 4, 0),
				waist = V(-6, 4, 0),
			},
			{
				t = 1.7,
				right = V(0.9, -0.4, -0.5),
				rightPole = V(1, -0.6, 0.4),
				neck = V(0, 0, 0),
				waist = V(0, 0, 0),
			},
		},
	},

	-- Checking the magazine (hold R): the left hand drops to the magazine, tips it up toward the
	-- eyes to look and weigh it, and goes back to the weapon.
	CheckMag = {
		duration = 0.95,
		arms = { "Left" },
		blendIn = 0.1,
		blendOut = 0.2,
		keys = {
			{ t = 0, left = V(0.1, 0.2, -1.1), leftPole = V(-1, -0.8, 0.2), neck = V(0, 0, 0) },
			{ t = 0.2, left = V(0.15, -0.05, -0.85), leftPole = V(-1, -0.6, 0.3), neck = V(-10, -4, 0) },
			{ t = 0.45, left = V(-0.05, 0.55, -1.05), leftPole = V(-1, -1, 0.1), neck = V(-14, 8, 4) },
			{ t = 0.62, left = V(-0.02, 0.6, -1.08), leftPole = V(-1, -1, 0.1), neck = V(-14, 10, 5) },
			{ t = 0.95, left = V(0.1, 0.2, -1.1), leftPole = V(-1, -0.8, 0.2), neck = V(0, 0, 0) },
		},
	},

	-- Reaching over the right shoulder for the rifle on your back, as it's drawn.
	DrawBack = {
		duration = 0.5,
		arms = { "Right" },
		blendIn = 0.06,
		blendOut = 0.22,
		keys = {
			{ t = 0, right = V(0.9, -0.4, -0.5), rightPole = V(1, -0.6, 0.4), waist = V(0, 0, 0) },
			{ t = 0.18, right = V(0.75, 1.15, 0.45), rightPole = V(1, 0.6, -0.4), waist = V(0, -10, 4) },
			{ t = 0.3, right = V(0.8, 1.05, 0.3), rightPole = V(1, 0.5, -0.4), waist = V(0, -12, 4) },
			{ t = 0.5, right = V(0.6, 0.6, -0.9), rightPole = V(1, -0.6, 0.2), waist = V(0, 0, 0) },
		},
	},

	-- Down to the holster on the right thigh for the pistol, as it's drawn.
	DrawHip = {
		duration = 0.42,
		arms = { "Right" },
		blendIn = 0.05,
		blendOut = 0.2,
		keys = {
			{ t = 0, right = V(0.9, -0.4, -0.5), rightPole = V(1, -0.6, 0.4), waist = V(0, 0, 0) },
			{ t = 0.15, right = V(1.05, -1.15, -0.05), rightPole = V(1, 0.1, 0.6), waist = V(-4, -4, 2) },
			{ t = 0.24, right = V(1.05, -1.1, -0.15), rightPole = V(1, 0.1, 0.6), waist = V(-4, -4, 2) },
			{ t = 0.42, right = V(0.5, 0.5, -1.0), rightPole = V(1, -0.6, 0.2), waist = V(0, 0, 0) },
		},
	},

	-- To the sheath on the left hip for the knife, across the body, as it's drawn.
	DrawSheath = {
		duration = 0.42,
		arms = { "Right" },
		blendIn = 0.05,
		blendOut = 0.2,
		keys = {
			{ t = 0, right = V(0.9, -0.4, -0.5), rightPole = V(1, -0.6, 0.4), waist = V(0, 0, 0) },
			{ t = 0.16, right = V(-0.75, -0.95, -0.55), rightPole = V(1, -0.4, 0.4), waist = V(-4, 14, 0) },
			{ t = 0.24, right = V(-0.7, -0.85, -0.6), rightPole = V(1, -0.4, 0.4), waist = V(-4, 14, 0) },
			{ t = 0.42, right = V(0.6, 0.2, -1.0), rightPole = V(1, -0.6, 0.2), waist = V(0, 0, 0) },
		},
	},
}

local Actions = {}

Actions.CLIPS = CLIPS

function Actions.get(id: unknown): Clip?
	return if type(id) == "string" then CLIPS[id] else nil
end

-- Every channel's value at `t`: a smooth curve (Catmull-Rom) through the keys that give it.
function Actions.sample(
	clip: Clip,
	t: number
): {
	left: Vector3?,
	right: Vector3?,
	leftPole: Vector3?,
	rightPole: Vector3?,
	waist: Vector3?,
	neck: Vector3?,
}
	local out = {}
	for _, channel in { "left", "right", "leftPole", "rightPole", "waist", "neck" } do
		local times: { number } = {}
		local values: { Vector3 } = {}
		for _, key in clip.keys do
			local value = (key :: any)[channel]
			if value ~= nil then
				table.insert(times, key.t)
				table.insert(values, value)
			end
		end
		local n = #times
		if n == 1 then
			out[channel] = values[1]
		elseif n > 1 then
			local i = 1
			while i < n - 1 and t > times[i + 1] do
				i += 1
			end
			local t0, t1 = times[i], times[i + 1]
			local u = math.clamp((t - t0) / math.max(1e-3, t1 - t0), 0, 1)
			local p0 = values[math.max(1, i - 1)]
			local p1, p2 = values[i], values[i + 1]
			local p3 = values[math.min(n, i + 2)]
			local u2, u3 = u * u, u * u * u
			out[channel] = (
				p1 * 2
				+ (p2 - p0) * u
				+ (p0 * 2 - p1 * 5 + p2 * 4 - p3) * u2
				+ (p1 * 3 - p0 - p2 * 3 + p3) * u3
			) * 0.5
		end
	end
	return out :: any
end

return table.freeze(Actions)
