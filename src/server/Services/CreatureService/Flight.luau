--!strict
-- Steers a creature that flies or swims (the Skyharrow, the Siltmaw): an
-- AlignPosition and an AlignOrientation on its root pull it toward a goal
-- point that moves at a set speed, so it travels smoothly (server-owned
-- physics, interpolated on clients) with no walking, pathfinding or gravity.
-- Its Humanoid only keeps health; it's held in PlatformStand.

export type Flyer = {
	root: BasePart,
	align: AlignPosition,
	turn: AlignOrientation,
	point: Vector3, -- where the body is being pulled to
	facing: Vector3, -- flat heading
	bank: number, -- radians of roll into a turn
}

local MAX_BANK = math.rad(35)

local Flight = {}

function Flight.new(root: BasePart, humanoid: Humanoid): Flyer
	humanoid.PlatformStand = true
	humanoid.AutoRotate = false
	root.CanCollide = false
	local attachment = Instance.new("Attachment")
	attachment.Name = "FlightAttachment"
	attachment.Parent = root
	local align = Instance.new("AlignPosition")
	align.Mode = Enum.PositionAlignmentMode.OneAttachment
	align.Attachment0 = attachment
	align.MaxForce = math.huge
	align.Responsiveness = 25
	align.Position = root.Position
	align.Parent = root
	local turn = Instance.new("AlignOrientation")
	turn.Mode = Enum.OrientationAlignmentMode.OneAttachment
	turn.Attachment0 = attachment
	turn.MaxTorque = math.huge
	turn.Responsiveness = 10
	turn.CFrame = root.CFrame.Rotation
	turn.Parent = root
	local look = root.CFrame.LookVector
	return {
		root = root,
		align = align,
		turn = turn,
		point = root.Position,
		facing = Vector3.new(look.X, 0, look.Z).Unit,
		bank = 0,
	}
end

-- Moves the pull point up to speed * dt toward `goal` and turns the body the way it's
-- heading (or toward `face`), pitching with the climb and banking into turns.
function Flight.step(flyer: Flyer, goal: Vector3, speed: number, dt: number, face: Vector3?)
	local offset = goal - flyer.point
	local distance = offset.Magnitude
	if distance > 1e-3 then
		flyer.point += offset.Unit * math.min(distance, speed * dt)
	end
	flyer.align.Position = flyer.point

	local heading = face or (if distance > 0.5 then offset.Unit else nil)
	local pitch = 0
	if heading then
		local horizontal = Vector3.new(heading.X, 0, heading.Z)
		if horizontal.Magnitude > 1e-3 then
			local facing = horizontal.Unit
			local turning = flyer.facing:Cross(facing).Y / math.max(dt, 1e-3) -- radians per second, signed
			local target = math.clamp(-turning * 0.35, -MAX_BANK, MAX_BANK)
			flyer.bank += (target - flyer.bank) * math.min(1, dt * 3)
			flyer.facing = facing
		end
		pitch = math.asin(math.clamp(heading.Unit.Y, -1, 1)) * 0.5
	end
	flyer.turn.CFrame = CFrame.lookAlong(Vector3.zero, flyer.facing) * CFrame.Angles(pitch, 0, flyer.bank)
end

-- Jumps straight to `position` (spawning, burying out of sight).
function Flight.place(flyer: Flyer, position: Vector3)
	flyer.point = position
	flyer.align.Position = position
	flyer.root.CFrame = CFrame.lookAlong(position, flyer.facing)
end

-- Lets go: the body falls under gravity (death).
function Flight.release(flyer: Flyer)
	flyer.align:Destroy()
	flyer.turn:Destroy()
	flyer.root.CanCollide = true
end

return Flight
