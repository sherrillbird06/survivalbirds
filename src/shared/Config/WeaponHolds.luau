--!strict
-- How each weapon class is held, read by Util/Pose. `grip` is the weapon's Handle
-- in a frame at the chest facing the aim (studs; -Z forward, barrel along -Z).
-- `yaw` turns the shoulders in degrees, leading with the left. `support` is where
-- the left hand goes on the weapon, Handle-relative; nil leaves that arm free.

export type Stance = { grip: CFrame, yaw: number }
export type Hold = {
	hip: Stance,
	aim: Stance,
	sprint: Stance,
	support: Vector3?,
	sprintSupport: boolean, -- the left hand stays on the weapon while sprinting
	reloadTilt: CFrame, -- the weapon rolled and raised to reach the magazine
	magazine: Vector3, -- where the left hand reloads, Handle-relative
	kick: number, -- studs the weapon comes back on a shot
	kickPitch: number, -- degrees the muzzle climbs on a shot
	kickRecovery: number, -- spring speed back to the hold
}

local rad = math.rad

local Holds: { [string]: Hold } = {
	Rifle = {
		-- bladed: shoulders turned well round, so with the stock in the right shoulder pocket an
		-- avatar's short left arm still reaches the foregrip
		hip = { grip = CFrame.new(0.95, 0.24, -0.75), yaw = 55 },
		aim = { grip = CFrame.new(0.55, 0.42, -0.8), yaw = 55 },
		sprint = {
			-- carried low across the body, muzzle past the left shoulder and clear of the face
			grip = CFrame.new(0.3, -0.75, -0.8) * CFrame.Angles(rad(48), rad(40), rad(-10)),
			yaw = 25,
		},
		support = Vector3.new(0, 0.08, -1.12), -- on the foregrip
		sprintSupport = true,
		reloadTilt = CFrame.new(0.05, 0.1, 0.12) * CFrame.Angles(rad(24), rad(-12), rad(-24)),
		magazine = Vector3.new(0, -0.3, -0.62),
		kick = 0.2,
		kickPitch = 3.2,
		kickRecovery = 26,
	},
	Pistol = {
		-- out to the right of the body, where the shoulder camera can see it
		hip = { grip = CFrame.new(0.45, 0.12, -1.35), yaw = 14 },
		-- arm straight out past the right shoulder, so the slide and flash clear your own head
		aim = { grip = CFrame.new(1.1, 0.45, -1.8), yaw = -10 },
		sprint = {
			grip = CFrame.new(1.2, -1.3, -0.5) * CFrame.Angles(rad(-58), 0, 0),
			yaw = 0,
		},
		support = Vector3.new(-0.15, -0.7, 0.1), -- cupped under the grip, not over the slide
		sprintSupport = false,
		reloadTilt = CFrame.new(0, 0.15, 0.25) * CFrame.Angles(rad(38), 0, rad(-12)),
		magazine = Vector3.new(0, -0.3, 0.02),
		kick = 0.16,
		kickPitch = 7,
		kickRecovery = 20,
	},
	-- the Pipe Club in the right hand alone, out by the right hip, the head tipped up and forward,
	-- ready to swing; carried lower and swung back when sprinting
	Club = {
		hip = { grip = CFrame.new(0.95, -0.35, -0.85) * CFrame.Angles(rad(62), rad(-6), rad(-14)), yaw = 18 },
		aim = { grip = CFrame.new(0.95, -0.35, -0.85) * CFrame.Angles(rad(62), rad(-6), rad(-14)), yaw = 18 },
		sprint = {
			grip = CFrame.new(1.1, -1.05, -0.35) * CFrame.Angles(rad(20), rad(-4), rad(-10)),
			yaw = 0,
		},
		sprintSupport = false,
		reloadTilt = CFrame.identity,
		magazine = Vector3.zero,
		kick = 0,
		kickPitch = 0,
		kickRecovery = 20,
	},
}

return table.freeze(Holds)
