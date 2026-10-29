--!strict
-- Cover points for human AI (brief §5.2). A cover point is a part tagged
-- "CoverPoint" standing on the floor with its LookVector facing the cover.
-- Attributes: Low (crouch behind it, stand to shoot over) and PeekX/PeekZ (the
-- sidestep that exposes the shooter at a tall corner). Map authors can place
-- points by hand; points are also generated around every "CoverObject" part.

local CollectionService = game:GetService("CollectionService")
local Workspace = game:GetService("Workspace")

export type CoverPoint = {
	part: BasePart,
	position: Vector3, -- on the floor
	facing: Vector3, -- horizontal, toward the cover
	low: boolean,
	peek: Vector3, -- sidestep to shoot from (zero for low cover)
	occupant: Model?,
}

local POINT_TAG = "CoverPoint"
local OBJECT_TAG = "CoverObject"
local LOW_MIN_HEIGHT = 3.4 -- shorter objects hide nothing
local HIGH_MIN_HEIGHT = 5.5 -- taller objects can't be shot over
local STANDOFF = 1.7 -- distance from the cover face
local LOW_SPACING = 3.5
local PEEK_DISTANCE = 2.8
local CROUCH_HEAD = 3.1 -- crouched head height above the floor (matches Util/Pose)
local STAND_HEAD = 4.6
local MAX_CANDIDATES = 24

local CELL = 128 -- spatial grid for queries on large maps
local cells: { [Vector3]: { CoverPoint } } = {} -- keyed by cell index (vectors hash by value)
local byPart: { [BasePart]: CoverPoint } = {}

local function cellOf(position: Vector3): Vector3
	return Vector3.new(math.floor(position.X / CELL), 0, math.floor(position.Z / CELL))
end

local worldParams = RaycastParams.new()
worldParams.FilterType = Enum.RaycastFilterType.Exclude

local Cover = {}

-- Raycasts that ignore combatants (bodies are never cover). Set by AiService.
function Cover.setWorldFilter(exclude: { Instance })
	worldParams.FilterDescendantsInstances = exclude
end

local function register(instance: Instance)
	if not instance:IsA("BasePart") or byPart[instance] then
		return
	end
	local look = instance.CFrame.LookVector
	local facing = Vector3.new(look.X, 0, look.Z)
	if facing.Magnitude < 1e-3 then
		return
	end
	local peekX = instance:GetAttribute("PeekX")
	local peekZ = instance:GetAttribute("PeekZ")
	local point: CoverPoint = {
		part = instance,
		position = instance.Position - Vector3.yAxis * instance.Size.Y / 2,
		facing = facing.Unit,
		low = instance:GetAttribute("Low") == true,
		peek = if type(peekX) == "number" and type(peekZ) == "number"
			then Vector3.new(peekX, 0, peekZ)
			else Vector3.zero,
		occupant = nil,
	}
	byPart[instance] = point
	local key = cellOf(point.position)
	local cell = cells[key]
	if cell == nil then
		cell = {}
		cells[key] = cell
	end
	table.insert(cell, point)
end

local function unregister(instance: Instance)
	local point = if instance:IsA("BasePart") then byPart[instance] else nil
	if point then
		byPart[instance :: BasePart] = nil
		local cell = cells[cellOf(point.position)]
		local index = cell and table.find(cell, point)
		if cell and index then
			table.remove(cell, index)
		end
	end
end

local function makePoint(parent: Instance, floor: Vector3, facing: Vector3, low: boolean, peek: Vector3)
	local part = Instance.new("Part")
	part.Name = "CoverPoint"
	part.Size = Vector3.new(1, 0.2, 1)
	part.CFrame = CFrame.lookAlong(floor + Vector3.yAxis * 0.1, facing)
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.Transparency = 1
	part:SetAttribute("Low", low)
	if peek ~= Vector3.zero then
		part:SetAttribute("PeekX", peek.X)
		part:SetAttribute("PeekZ", peek.Z)
	end
	CollectionService:AddTag(part, POINT_TAG)
	part.Parent = parent
end

-- Places points around one cover object: along each face for low cover, at each
-- corner (with a peek sidestep) for tall cover. Points with no floor or no room are skipped.
function Cover.generateAround(object: BasePart, parent: Instance)
	local size = object.Size
	if size.Y < LOW_MIN_HEIGHT then
		return
	end
	local low = size.Y < HIGH_MIN_HEIGHT
	local frame = object.CFrame
	local faces = {
		{ normal = frame.RightVector, tangent = frame.LookVector, depth = size.X / 2, width = size.Z },
		{ normal = -frame.RightVector, tangent = frame.LookVector, depth = size.X / 2, width = size.Z },
		{ normal = frame.LookVector, tangent = frame.RightVector, depth = size.Z / 2, width = size.X },
		{ normal = -frame.LookVector, tangent = frame.RightVector, depth = size.Z / 2, width = size.X },
	}
	local floorY = object.Position.Y - size.Y / 2

	local function tryPoint(spot: Vector3, facing: Vector3, peek: Vector3)
		local floor =
			Workspace:Raycast(Vector3.new(spot.X, floorY + 2, spot.Z), -Vector3.yAxis * 5, worldParams)
		if floor == nil then
			return
		end
		local room = Workspace:GetPartBoundsInBox(
			CFrame.new(floor.Position + Vector3.yAxis * 2.8),
			Vector3.new(1.6, 4.4, 1.6)
		)
		for _, blocker in room do
			if blocker.CanCollide then
				return
			end
		end
		makePoint(parent, floor.Position, facing, low, peek)
	end

	for _, face in faces do
		local center = object.Position + face.normal * (face.depth + STANDOFF)
		if low then
			local count = math.max(1, math.floor(face.width / LOW_SPACING))
			for i = 1, count do
				local t = (i - (count + 1) / 2) * LOW_SPACING
				tryPoint(center + face.tangent * t, -face.normal, Vector3.zero)
			end
		else
			for _, side in { -1, 1 } do
				local corner = center + face.tangent * side * (face.width / 2 - 0.9)
				tryPoint(corner, -face.normal, face.tangent * side * PEEK_DISTANCE)
			end
		end
	end
end

function Cover.start(generatedParent: Instance)
	CollectionService:GetInstanceAddedSignal(POINT_TAG):Connect(register)
	CollectionService:GetInstanceRemovedSignal(POINT_TAG):Connect(unregister)
	for _, instance in CollectionService:GetTagged(POINT_TAG) do
		register(instance)
	end

	local function generate(instance: Instance)
		if instance:IsA("BasePart") then
			Cover.generateAround(instance, generatedParent)
		end
	end
	CollectionService:GetInstanceAddedSignal(OBJECT_TAG):Connect(generate)
	for _, instance in CollectionService:GetTagged(OBJECT_TAG) do
		generate(instance)
	end
end

local function clear(from: Vector3, to: Vector3): boolean
	local offset = to - from
	return Workspace:Raycast(from, offset.Unit * math.max(0, offset.Magnitude - 0.3), worldParams) == nil
end

function Cover.hidePosition(point: CoverPoint): Vector3
	return point.position + Vector3.yAxis * (if point.low then CROUCH_HEAD else STAND_HEAD)
end

-- Where the NPC stands (and its eye height) to shoot from this point.
function Cover.peekPosition(point: CoverPoint): Vector3
	return point.position + point.peek
end

function Cover.peekEye(point: CoverPoint): Vector3
	return Cover.peekPosition(point) + Vector3.yAxis * STAND_HEAD
end

-- True when the cover blocks every line from `threatEye` to someone hiding at the point.
function Cover.protects(point: CoverPoint, threatEye: Vector3): boolean
	local hide = Cover.hidePosition(point)
	local toThreat = threatEye - point.position
	local flat = Vector3.new(toThreat.X, 0, toThreat.Z)
	if flat.Magnitude < 4 or point.facing:Dot(flat.Unit) < 0.3 then
		return false -- the threat is beside or behind the cover
	end
	return not clear(threatEye, hide) and not clear(threatEye, hide - Vector3.yAxis * 1.4)
end

export type Query = {
	agent: Model,
	from: Vector3,
	threatEye: Vector3,
	maxDistance: number,
	preferredRange: number,
	flankSide: Vector3?, -- unit vector: prefer points on this side of the threat
	retreat: boolean?, -- prefer points far from the threat
	home: Vector3?,
	homeRadius: number?, -- stay within this distance of home
}

-- Best free, protecting cover for the query, or nil.
function Cover.find(query: Query): CoverPoint?
	local candidates: { { point: CoverPoint, distance: number } } = {}
	local low = cellOf(query.from - Vector3.new(query.maxDistance, 0, query.maxDistance))
	local high = cellOf(query.from + Vector3.new(query.maxDistance, 0, query.maxDistance))
	local nearby: { CoverPoint } = {}
	for cx = low.X, high.X do
		for cz = low.Z, high.Z do
			local cell = cells[Vector3.new(cx, 0, cz)]
			if cell then
				table.move(cell, 1, #cell, #nearby + 1, nearby)
			end
		end
	end
	for _, point in nearby do
		if point.occupant == nil or point.occupant == query.agent then
			local distance = (point.position - query.from).Magnitude
			local nearHome = query.home == nil
				or (point.position - query.home).Magnitude <= (query.homeRadius or math.huge)
			if distance <= query.maxDistance and nearHome then
				table.insert(candidates, { point = point, distance = distance })
			end
		end
	end
	table.sort(candidates, function(a, b)
		return a.distance < b.distance
	end)

	local best: CoverPoint? = nil
	local bestScore = -math.huge
	for index = 1, math.min(#candidates, MAX_CANDIDATES) do
		local entry = candidates[index]
		local point = entry.point
		if Cover.protects(point, query.threatEye) then
			local range = (point.position - query.threatEye).Magnitude
			local score = -entry.distance - math.abs(range - query.preferredRange) * 0.5
			if clear(Cover.peekEye(point), query.threatEye) then
				score += 15
			elseif not query.retreat then
				score -= 25
			end
			if query.flankSide then
				local offset = point.position - query.threatEye
				score += Vector3.new(offset.X, 0, offset.Z).Unit:Dot(query.flankSide) * 25
			end
			if query.retreat then
				score += range * 1.5
			end
			if score > bestScore then
				bestScore = score
				best = point
			end
		end
	end
	return best
end

function Cover.reserve(point: CoverPoint, agent: Model)
	point.occupant = agent
end

function Cover.release(point: CoverPoint?, agent: Model)
	if point and point.occupant == agent then
		point.occupant = nil
	end
end

return Cover
