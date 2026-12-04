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
	-- the Pipe Club in both hands: right hand high on the tape, left below it by the butt, the
	-- head up past the right shoulder
	Club = {
		hip = { grip = CFrame.new(0.6, -0.15, -0.95) * CFrame.Angles(rad(58), rad(-12), rad(-8)), yaw = 30 },
		aim = { grip = CFrame.new(0.6, -0.15, -0.95) * CFrame.Angles(rad(58), rad(-12), rad(-8)), yaw = 30 },
		sprint = {
			grip = CFrame.new(0.5, -0.6, -0.7) * CFrame.Angles(rad(28), rad(30), rad(-20)),
			yaw = 20,
		},
		support = Vector3.new(0, 0, 0.315), -- by the butt: the model's Support (0.45) at its fitted size (x0.7)
		sprintSupport = true,
		reloadTilt = CFrame.identity,
		magazine = Vector3.zero,
		kick = 0,
		kickPitch = 0,
		kickRecovery = 20,
	},
}

return table.freeze(Holds)
