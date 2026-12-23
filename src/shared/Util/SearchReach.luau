--!strict
-- Where a search's right hand goes on the searched face (InteractController's IK target): the
-- point the clip's own hand already reaches (Config/Interact SEARCH), so the IK only finishes the
-- reach. Pure: SearchReach.spec.

local Interact = require(script.Parent.Parent.Config.Interact)

local SearchReach = {}

-- Kept this far inside the face's top and bottom, and its sides.
local TOP_MARGIN = 0.1
local SIDE_MARGIN = 0.35

-- `face` is the searched face's frame (its LookVector out into the room), `size` its size, `feetY`
-- the height the body stands at, `bodyRight` the body's right. A reach with no `right` takes the
-- face's edge on the right hand's side (a tall door's handle).
function SearchReach.hand(
	face: CFrame,
	size: Vector3,
	feetY: number,
	bodyRight: Vector3,
	reach: Interact.SearchReach
): Vector3
	local half = math.max(size.Y / 2 - TOP_MARGIN, 0)
	local y = math.clamp(feetY + reach.up, face.Position.Y - half, face.Position.Y + half)
	local across = face.RightVector
	if across:Dot(bodyRight) < 0 then
		across = -across
	end
	local edge = math.max(size.X / 2 - SIDE_MARGIN, 0)
	local offset = if reach.right then math.min(reach.right, edge) else edge
	return Vector3.new(face.Position.X, y, face.Position.Z) + across * offset - face.LookVector * reach.into
end

-- A dead player's pack: the right hand on the zip, which runs across the bag's top from the right
-- hand's side to the left as `progress` goes 0 to 1 (the clip's hand window), held at the ends.
function SearchReach.zip(anchor: Vector3, bodyRight: Vector3, progress: number): Vector3
	local across = Vector3.new(bodyRight.X, 0, bodyRight.Z)
	across = if across.Magnitude > 1e-6 then across.Unit else Vector3.xAxis
	local side = Interact.PACK.across * (1 - 2 * math.clamp(progress, 0, 1))
	return anchor + Vector3.yAxis * Interact.PACK.top + across * side
end

return table.freeze(SearchReach)
