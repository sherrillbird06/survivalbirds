--!strict
-- Where a hinged thing (a gate leaf, a door) sits as it swings: its pivot turned about a hinge
-- point by an eased share of its full turn. Pure: MoverController plays it on clients.

local Mover = {}

-- Ease in and out (smoothstep): a hand-pushed leaf starts and settles, never snaps.
function Mover.ease(alpha: number): number
	local a = math.clamp(alpha, 0, 1)
	return a * a * (3 - 2 * a)
end

-- The pivot of a thing built at `base`, turned `degrees` about the vertical axis through `hinge`
-- (in its own space).
function Mover.turned(base: CFrame, hinge: Vector3, degrees: number): CFrame
	local pin = base * CFrame.new(hinge)
	return pin * CFrame.Angles(0, math.rad(degrees), 0) * CFrame.new(-hinge)
end

-- The turn, in degrees, `alpha` of the way from `from` to `to`, eased.
function Mover.between(from: number, to: number, alpha: number): number
	return from + (to - from) * Mover.ease(alpha)
end

-- Where to stand to take a handle with the right hand: `stand` (squarely out from the handle)
-- moved `side` studs to the left, and the point to face, straight ahead, so the handle comes to the
-- right hand where the door clips grip (Config/Interact GATE.handSide).
function Mover.handStand(stand: Vector3, handle: Vector3, side: number): (Vector3, Vector3)
	local flat = Vector3.new(handle.X - stand.X, 0, handle.Z - stand.Z)
	local facing = if flat.Magnitude > 1e-6 then flat.Unit else -Vector3.zAxis
	local right = facing:Cross(Vector3.yAxis)
	local placed = stand - right * side
	return placed, placed + facing * flat.Magnitude
end

-- Whether a hand at `body` pushes the leaf (its handle goes from `now` to `after`, further away
-- along the ground) or pulls it to (nearer).
function Mover.pushes(body: Vector3, now: Vector3, after: Vector3): boolean
	local function across(point: Vector3): number
		return Vector3.new(point.X - body.X, 0, point.Z - body.Z).Magnitude
	end
	return across(after) > across(now)
end

return table.freeze(Mover)
