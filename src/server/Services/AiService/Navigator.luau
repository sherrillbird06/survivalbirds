--!strict
-- Walks an NPC humanoid to a goal along PathfindingService paths. Paths are
-- cached briefly per (start cell, goal cell) since squads path to the same
-- places; short unobstructed moves skip pathfinding. A new move cancels the
-- previous one. Stuck agents jump once, then give up so the brain can re-plan.

local PathfindingService = game:GetService("PathfindingService")

export type Mover = {
	humanoid: Humanoid,
	root: BasePart,
	token: number,
	goal: Vector3?,
}

local CELL = 4
local CACHE_SECONDS = 8
local ARRIVE_DISTANCE = 2
local STUCK_SECONDS = 2.5
local DIRECT_DISTANCE = 10

local AGENT_PARAMS = {
	AgentRadius = 1.6,
	AgentHeight = 5,
	AgentCanJump = true,
	WaypointSpacing = 6,
}

local cache: { [string]: { waypoints: { PathWaypoint }, at: number } } = {}

local Navigator = {}

function Navigator.new(humanoid: Humanoid, root: BasePart): Mover
	return { humanoid = humanoid, root = root, token = 0, goal = nil }
end

local function cellKey(position: Vector3): string
	return `{math.floor(position.X / CELL)},{math.floor(position.Y / CELL)},{math.floor(position.Z / CELL)}`
end

local function findPath(from: Vector3, to: Vector3): { PathWaypoint }?
	local key = cellKey(from) .. ">" .. cellKey(to)
	local cached = cache[key]
	local now = os.clock()
	if cached and now - cached.at < CACHE_SECONDS then
		return cached.waypoints
	end
	-- One Path per request: ComputeAsync yields, and agents path concurrently.
	local path = PathfindingService:CreatePath(AGENT_PARAMS)
	local ok = pcall(function()
		path:ComputeAsync(from, to)
	end)
	if not ok or path.Status ~= Enum.PathStatus.Success then
		return nil
	end
	local waypoints = path:GetWaypoints()
	cache[key] = { waypoints = waypoints, at = now }
	return waypoints
end

-- Walks one leg; returns false if the move was cancelled or got stuck.
local function walkTo(mover: Mover, token: number, target: Vector3): boolean
	mover.humanoid:MoveTo(target)
	local startedAt = os.clock()
	local jumped = false
	while mover.token == token do
		local offset = mover.root.Position - target
		if Vector3.new(offset.X, 0, offset.Z).Magnitude < ARRIVE_DISTANCE then
			return true
		end
		local elapsed = os.clock() - startedAt
		if elapsed > STUCK_SECONDS and not jumped then
			jumped = true
			mover.humanoid.Jump = true
			mover.humanoid:MoveTo(target)
		elseif elapsed > STUCK_SECONDS * 2 then
			return false
		end
		task.wait(0.1)
	end
	return false
end

-- Starts moving toward `goal`; `onDone(reached)` runs unless a newer move or stop() replaces it.
function Navigator.moveTo(mover: Mover, goal: Vector3, onDone: ((reached: boolean) -> ())?)
	mover.token += 1
	local token = mover.token
	mover.goal = goal
	task.spawn(function()
		local from = mover.root.Position
		local reached: boolean
		if (goal - from).Magnitude <= DIRECT_DISTANCE then
			reached = walkTo(mover, token, goal)
		else
			local waypoints = findPath(from, goal)
			if mover.token ~= token then
				return
			end
			if waypoints == nil then
				reached = walkTo(mover, token, goal)
			else
				reached = true
				for index = 2, #waypoints do
					local waypoint = waypoints[index]
					if waypoint.Action == Enum.PathWaypointAction.Jump then
						mover.humanoid.Jump = true
					end
					if not walkTo(mover, token, waypoint.Position) then
						reached = false
						break
					end
				end
			end
		end
		if mover.token == token then
			mover.goal = nil
			if onDone then
				onDone(reached)
			end
		end
	end)
end

function Navigator.stop(mover: Mover)
	mover.token += 1
	mover.goal = nil
	mover.humanoid:MoveTo(mover.root.Position)
end

function Navigator.isMoving(mover: Mover): boolean
	return mover.goal ~= nil
end

return Navigator
