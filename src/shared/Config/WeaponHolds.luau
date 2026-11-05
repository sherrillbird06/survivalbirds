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
		hip = { grip = CFrame.new(0.62, 0.2, -0.95) * CFrame.Angles(rad(-2), rad(-4), 0), yaw = 40 },
		aim = { grip = CFrame.new(0.3, 0.3, -1.08), yaw = 30 },
		sprint = {
			-- carried across the chest, muzzle up past the left shoulder: stays in view from behind
			grip = CFrame.new(0.42, -0.42, -0.72) * CFrame.Angles(rad(58), rad(28), rad(-6)),
			yaw = 22,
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
		hip = { grip = CFrame.new(0.12, -0.08, -1.42), yaw = 6 },
		aim = { grip = CFrame.new(0.1, 0.34, -1.6), yaw = 4 },
		sprint = {
			grip = CFrame.new(1.2, -1.3, -0.5) * CFrame.Angles(rad(-58), 0, 0),
			yaw = 0,
		},
		support = Vector3.new(-0.08, -0.12, 0.1),
		sprintSupport = false,
		reloadTilt = CFrame.new(0, 0.15, 0.25) * CFrame.Angles(rad(38), 0, rad(-12)),
		magazine = Vector3.new(0, -0.3, 0.02),
		kick = 0.16,
		kickPitch = 7,
		kickRecovery = 20,
	},
}

return table.freeze(Holds)
