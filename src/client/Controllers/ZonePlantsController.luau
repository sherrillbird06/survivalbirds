--!strict
-- Shows a zone's plants in full near the camera (Util/ZonePlants, scripts/studio/place_zone_plants.luau).
-- The place holds each plant as its plain far version; within the plant's distance (Config.FAR) this hides
-- that part and stands a full copy in its spot. Moss, leaves and weed strips have one version and are hidden
-- past their distance, and weeds and saplings thin out with theirs. All of it is local to this client. A
-- place without the templates (every place, until a zone's plants are in it) does nothing.
--
-- A zone's open ground is not in the place at all: where the templates name one (Config.MEADOW), this grows its
-- weeds a square at a time round the camera (Util/ZoneMeadow), a little each frame, the same for every player.
--
-- Each frame checks some of the plants (all of them within a second) and stands or takes away at most
-- Config.SWAPS full copies, so arriving somewhere fills in over a moment instead of in one long frame.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config.ZonePlants)
local ZoneMeadow = require(ReplicatedStorage.Shared.Util.ZoneMeadow)
local ZonePlants = require(ReplicatedStorage.Shared.Util.ZonePlants)

local ZonePlantsController = { priority = 94 }

type Plant = {
	part: BasePart?, -- what the place holds; for a grown one, its plain copy while that is drawn
	grown: boolean, -- by this client, on open ground
	stood: boolean, -- a grown one is planned at height 0 and finds its ground when drawn
	tries: number, -- times it looked while the sculpted ground there had not loaded
	piece: string,
	plain: string?, -- its far version
	scale: number,
	frame: CFrame, -- at its foot
	reach: number?, -- studs the full version shows within; nil if the piece has only the one
	limit: number?, -- studs it is drawn within at all
	level: ZonePlants.Level,
	full: MeshPart?,
	index: number, -- where it is in the list
}
type Square = { i: number, j: number, plants: { Plant }, grown: boolean }

local POOL_CAP = 64 -- spare copies kept for each piece
local TRIES = 60 -- looks for ground that has not loaded, about one a second
local MEADOWS: { [string]: () -> ZoneMeadow.Field } = {
	Suburbs = function()
		debug.profilebegin("ZonePlants.field")
		local field = require(ReplicatedStorage.Shared.Util.SuburbsMeadow).field()
		debug.profileend()
		return field
	end,
}

local plants: { Plant } = {}
local held: { [BasePart]: Plant } = {} -- by the part the place holds
local pools: { [string]: { MeshPart } } = {}
local unknown: { [string]: boolean } = {} -- pieces warned about
local cursor = 1
local templates: Instance
local folder: Folder

local meadow: ZoneMeadow.Field? = nil
local squares: { [number]: Square } = {} -- by `keyOf`: grown, or growing
local leaving: { Square } = {} -- left behind, their plants taken away a few a frame
local growing: { thread: thread, square: Square }? = nil
local wanted: { i: number, j: number, away: number }? = nil -- the nearest square that isn't there yet
local looked: Vector2? = nil -- where the camera was when that was worked out; nil to work it out again
local stopped = false -- growing failed: what stands stays
local deadline = 0 -- when this frame's share of growing is used up
local ground = RaycastParams.new()
ground.FilterType = Enum.RaycastFilterType.Include

local function take(piece: string): MeshPart?
	local pool = pools[piece]
	if pool and #pool > 0 then
		return table.remove(pool)
	end
	local template = templates:FindFirstChild(piece)
	if template and template:IsA("MeshPart") then
		return template:Clone()
	elseif not unknown[piece] then
		unknown[piece] = true
		warn(`ZonePlants: no template for {piece}; place the zone's plants again`)
	end
	return nil
end

local function give(piece: string, copy: BasePart)
	local pool = pools[piece] or {}
	pools[piece] = pool
	if #pool >= POOL_CAP then
		copy:Destroy()
	else
		copy.Parent = nil
		table.insert(pool, copy :: MeshPart)
	end
end

local function giveFull(plant: Plant)
	if plant.full then
		give(plant.piece, plant.full)
		plant.full = nil
	end
end

-- Puts a grown plant on its ground. Where the sculpted tile has not loaded it stands on the lie of the land for
-- now, and `step` calls this again.
local function settle(plant: Plant)
	if plant.stood or meadow == nil then
		return
	end
	local foot = plant.frame.Position
	local y, sculpted = ZoneMeadow.stand(meadow, ground, foot)
	plant.frame += Vector3.yAxis * (y - foot.Y)
	plant.tries += 1
	plant.stood = sculpted or plant.tries >= TRIES
end

local function stand(plant: Plant, name: string): MeshPart?
	local copy = take(name)
	if copy == nil then
		return nil
	end
	settle(plant)
	copy.Size, copy.CFrame = ZonePlants.fit({ piece = name, frame = plant.frame, scale = plant.scale })
	copy.Parent = folder
	return copy
end

-- Draws the plain part, or hides it. One the place holds is written every time: a part that streamed out can
-- come back as the same part, still hidden.
local function draw(plant: Plant, level: ZonePlants.Level)
	local part = plant.part
	if not plant.grown then
		(part :: BasePart).LocalTransparencyModifier = if level == "held" then 0 else 1
	elseif level == "held" and part == nil and plant.plain then
		plant.part = stand(plant, plant.plain)
	elseif level ~= "held" and part and plant.plain then
		give(plant.plain, part)
		plant.part = nil
	end
	plant.level = level
end

local function show(plant: Plant, level: ZonePlants.Level)
	if level == "full" then
		local full = stand(plant, plant.piece)
		if full == nil then
			draw(plant, "held") -- no full version here: the plain one is better than a gap
			return
		end
		plant.full = full
	else
		giveFull(plant)
	end
	draw(plant, level)
end

-- Studs from the camera, measured across the ground so that a tall tree isn't further than its trunk.
local function distance(eye: Vector3, foot: Vector3): number
	return Vector3.new(foot.X - eye.X, 0, foot.Z - eye.Z).Magnitude
end

local function add(piece: string, frame: CFrame, scale: number, part: BasePart?): Plant?
	local plain, reach = ZonePlants.far(piece, scale)
	local limit = ZonePlants.limit(piece, frame.Position, scale)
	if reach == nil and limit == nil then
		if not unknown[piece] then
			unknown[piece] = true
			warn(`ZonePlants: {piece} isn't in the kit; place the zone's plants again`)
		end
		return nil
	end
	local plant: Plant = {
		part = part,
		grown = part == nil,
		stood = part ~= nil,
		tries = 0,
		piece = piece,
		plain = plain,
		scale = scale,
		frame = frame,
		reach = reach,
		limit = limit,
		level = "none",
		full = nil,
		index = #plants + 1,
	}
	table.insert(plants, plant)
	return plant
end

local function remove(plant: Plant)
	giveFull(plant)
	local last = table.remove(plants) :: Plant
	if last ~= plant then
		plants[plant.index] = last
		last.index = plant.index
	end
end

local function track(part: Instance)
	if not part:IsA("BasePart") or held[part] then
		return
	end
	local piece, foot, scale =
		part:GetAttribute("Piece"), part:GetAttribute("Foot"), part:GetAttribute("Scale")
	if typeof(piece) ~= "string" or typeof(foot) ~= "CFrame" or typeof(scale) ~= "number" then
		return
	end
	local plant = add(piece, foot, scale, part)
	if plant == nil then
		return
	end
	held[part] = plant
	-- far ones are hidden at once; the full copies come from `step`, a few a frame
	local camera = Workspace.CurrentCamera
	local away = if camera then distance(camera.CFrame.Position, foot.Position) else 0
	draw(plant, ZonePlants.level(away, nil, plant.limit, "held"))
end

local function drop(part: Instance)
	local plant = if part:IsA("BasePart") then held[part] else nil
	if plant == nil then
		return
	end
	held[part :: BasePart] = nil
	remove(plant)
	draw(plant, "held")
end

local function step()
	local camera = Workspace.CurrentCamera
	if camera == nil or #plants == 0 then
		return
	end
	local eye = camera.CFrame.Position
	local swaps, stop = 0, os.clock() + Config.SWAP_MS / 1000
	for _ = 1, math.min(math.max(Config.STEP, #plants // 60), #plants) do
		if cursor > #plants then
			cursor = 1
		end
		local plant = plants[cursor]
		cursor += 1
		local before: ZonePlants.Level = plant.level
		local away = distance(eye, plant.frame.Position)
		local level: ZonePlants.Level = ZonePlants.level(away, plant.reach, plant.limit, before)
		if level ~= before then
			show(plant, level)
			swaps += if level == "full" or before == "full" then 1 else 0
			if swaps >= Config.SWAPS or os.clock() > stop then
				return
			end
		elseif level ~= "none" and not plant.stood then
			settle(plant)
			local copy: BasePart? = if plant.full then plant.full else plant.part
			if copy then
				local name = if plant.full then plant.piece else plant.plain :: string
				local _, frame = ZonePlants.fit({ piece = name, frame = plant.frame, scale = plant.scale })
				copy.CFrame = frame
			end
			if os.clock() > stop then
				return
			end
		end
	end
end

local function rest()
	if os.clock() > deadline then
		coroutine.yield()
	end
end

local function keyOf(i: number, j: number): number
	return i * 65536 + j
end

-- Lets go of the squares left behind, and finds the nearest one that isn't there yet.
local function survey(field: ZoneMeadow.Field, spot: Vector2)
	for key, square in squares do
		if ZoneMeadow.away(field, square.i, square.j, spot) > ZoneMeadow.LOOK + ZoneMeadow.DROP then
			squares[key] = nil
			table.insert(leaving, square)
			if growing and growing.square == square then
				coroutine.close(growing.thread)
				growing = nil
			end
		end
	end
	wanted = nil
	for _, square in ZoneMeadow.round(field, spot) do
		if not squares[keyOf(square.i, square.j)] then
			wanted = square
			break
		end
	end
	looked = spot
end

-- Takes away the plants of squares left behind until the frame's share is used up.
local function clear()
	local stop = os.clock() + Config.MEADOW_MS / 1000
	while #leaving > 0 do
		local plant = table.remove(leaving[#leaving].plants)
		if plant == nil then
			table.remove(leaving)
		else
			remove(plant)
			draw(plant, "none")
		end
		if os.clock() > stop then
			return
		end
	end
end

local function grow(field: ZoneMeadow.Field, i: number, j: number)
	local square: Square = { i = i, j = j, plants = {}, grown = false }
	squares[keyOf(i, j)] = square
	growing = {
		square = square,
		thread = coroutine.create(function()
			for _, item in ZoneMeadow.plan(field, i, j, rest) do
				local plant = add(item.piece, item.frame, item.scale, nil)
				if plant then
					table.insert(square.plants, plant)
				end
				rest()
			end
			square.grown = true
		end),
	}
	looked = nil
end

-- One frame of keeping the squares round the camera grown.
local function tend(field: ZoneMeadow.Field)
	local camera = Workspace.CurrentCamera
	if camera == nil then
		return
	end
	local spot = Vector2.new(camera.CFrame.X, camera.CFrame.Z)
	if looked == nil or (looked - spot).Magnitude > 2 then
		survey(field, spot)
	end
	if #leaving > 0 then
		clear()
	end
	if stopped then
		return
	end
	if growing == nil then
		if wanted == nil then
			return
		end
		grow(field, wanted.i, wanted.j)
	end
	local now = growing :: { thread: thread, square: Square }
	local close = ZoneMeadow.away(field, now.square.i, now.square.j, spot) < Config.MEADOW_BARE
	deadline = os.clock() + (if close then Config.MEADOW_BARE_MS else Config.MEADOW_MS) / 1000
	local ok, problem = coroutine.resume(now.thread)
	if not ok then
		warn(`ZonePlants: the meadow stopped growing: {debug.traceback(now.thread, tostring(problem))}`)
		stopped = true
		squares[keyOf(now.square.i, now.square.j)] = nil
		table.insert(leaving, now.square)
		growing = nil
	elseif now.square.grown then
		growing = nil
	end
end

local function look()
	ground.FilterDescendantsInstances = CollectionService:GetTagged(Config.GROUND)
end

local function run(source: Instance)
	templates = source
	folder = Instance.new("Folder")
	folder.Name = "ZonePlantsNear"
	folder.Parent = Workspace
	CollectionService:GetInstanceAddedSignal(Config.TAG):Connect(track)
	CollectionService:GetInstanceRemovedSignal(Config.TAG):Connect(drop)
	for _, part in CollectionService:GetTagged(Config.TAG) do
		track(part)
	end
	local name = source:GetAttribute(Config.MEADOW)
	local field = if typeof(name) == "string" then MEADOWS[name] else nil
	if field then
		CollectionService:GetInstanceAddedSignal(Config.GROUND):Connect(look)
		look()
		local ok, found = pcall(field)
		if ok then
			meadow = found
		else
			warn(`ZonePlants: no meadow: {found}`)
		end
	end
	RunService.Heartbeat:Connect(function()
		debug.profilebegin("AG_ZonePlants")
		step()
		debug.profileend()
		if meadow then
			debug.profilebegin("AG_ZoneMeadow")
			tend(meadow)
			debug.profileend()
		end
	end)
end

-- The controller lives for the whole session, so its connections are never disconnected.
function ZonePlantsController.start()
	if not game:IsLoaded() then
		game.Loaded:Wait()
	end
	local source = ReplicatedStorage:FindFirstChild(Config.TEMPLATES)
	if source then
		run(source)
	end
end

return ZonePlantsController
