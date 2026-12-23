--!strict
-- Shows a zone's plants in full near the camera (Util/ZonePlants, scripts/studio/place_zone_plants.luau).
-- The place holds each plant as its plain far version; within the plant's distance (weeds 30 studs,
-- saplings 80, trees 250) this hides that part and stands a full copy in its spot. Moss, leaves and weed
-- strips have one version and are hidden past their distance, and weeds thin out with theirs. All of it is
-- local to this client. A place without the templates (every place, until a zone's plants are in it) does nothing.
--
-- Each frame checks some of the plants (all of them within a second) and stands or takes away at most
-- Config.SWAPS full copies, so arriving somewhere fills in over a moment instead of in one long frame.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config.ZonePlants)
local ZonePlants = require(ReplicatedStorage.Shared.Util.ZonePlants)

local ZonePlantsController = { priority = 94 }

type Plant = {
	part: BasePart, -- what the place holds
	piece: string,
	reach: number?, -- studs the full version shows within; nil if the piece has only the one
	limit: number?, -- studs it is drawn within at all
	foot: Vector3,
	size: Vector3,
	cframe: CFrame,
	level: ZonePlants.Level,
	full: MeshPart?,
}

local POOL_CAP = 64 -- spare full copies kept for each piece

local plants: { Plant } = {}
local at: { [BasePart]: number } = {} -- where each part's plant is in the list
local pools: { [string]: { MeshPart } } = {}
local unknown: { [string]: boolean } = {} -- pieces warned about
local cursor = 1
local templates: Instance
local folder: Folder

local function take(piece: string): MeshPart?
	local pool = pools[piece]
	if pool and #pool > 0 then
		return table.remove(pool)
	end
	local template = templates:FindFirstChild(piece)
	return if template and template:IsA("MeshPart") then template:Clone() else nil
end

local function give(plant: Plant)
	local full = plant.full
	if full == nil then
		return
	end
	plant.full = nil
	local pool = pools[plant.piece] or {}
	pools[plant.piece] = pool
	if #pool >= POOL_CAP then
		full:Destroy()
	else
		full.Parent = nil
		table.insert(pool, full)
	end
end

-- Draws the part the place holds, or hides it. Written every time: a part that streamed out can come back
-- as the same part, still hidden.
local function draw(plant: Plant, level: ZonePlants.Level)
	plant.part.LocalTransparencyModifier = if level == "held" then 0 else 1
	plant.level = level
end

local function show(plant: Plant, level: ZonePlants.Level)
	if level == "full" then
		local full = take(plant.piece)
		if full == nil then
			draw(plant, "held") -- no full version here: the plain one is better than a gap
			return
		end
		full.Size, full.CFrame = plant.size, plant.cframe
		full.Parent = folder
		plant.full = full
	else
		give(plant)
	end
	draw(plant, level)
end

-- Studs from the camera, measured across the ground so that a tall tree isn't further than its trunk.
local function distance(eye: Vector3, foot: Vector3): number
	return Vector3.new(foot.X - eye.X, 0, foot.Z - eye.Z).Magnitude
end

local function track(part: Instance)
	if not part:IsA("BasePart") or at[part] then
		return
	end
	local piece, foot, scale =
		part:GetAttribute("Piece"), part:GetAttribute("Foot"), part:GetAttribute("Scale")
	if typeof(piece) ~= "string" or typeof(foot) ~= "CFrame" or typeof(scale) ~= "number" then
		return
	end
	local _, reach = ZonePlants.far(piece, scale)
	local limit = ZonePlants.limit(piece, foot.Position, scale)
	if reach == nil and limit == nil then
		if not unknown[piece] then
			unknown[piece] = true
			warn(`ZonePlants: {piece} isn't in the kit; place the zone's plants again`)
		end
		return
	end
	local size, cframe = ZonePlants.fit({ piece = piece, frame = foot, scale = scale })
	local plant: Plant = {
		part = part,
		piece = piece,
		reach = reach,
		limit = limit,
		foot = foot.Position,
		size = size,
		cframe = cframe,
		level = "held",
		full = nil,
	}
	table.insert(plants, plant)
	at[part] = #plants
	-- far ones are hidden at once; the full copies come from `step`, a few a frame
	local camera = Workspace.CurrentCamera
	local away = if camera then distance(camera.CFrame.Position, plant.foot) else 0
	draw(plant, ZonePlants.level(away, nil, limit, "held"))
end

local function drop(part: Instance)
	local i = if part:IsA("BasePart") then at[part] else nil
	if i == nil then
		return
	end
	give(plants[i])
	draw(plants[i], "held")
	at[part :: BasePart] = nil
	local last = table.remove(plants) :: Plant
	if last.part ~= part then
		plants[i] = last
		at[last.part] = i
	end
end

local function step()
	local camera = Workspace.CurrentCamera
	if camera == nil or #plants == 0 then
		return
	end
	local eye = camera.CFrame.Position
	local swaps = 0
	for _ = 1, math.min(math.max(Config.STEP, #plants // 60), #plants) do
		if cursor > #plants then
			cursor = 1
		end
		local plant = plants[cursor]
		cursor += 1
		local before: ZonePlants.Level = plant.level
		local away = distance(eye, plant.foot)
		local level: ZonePlants.Level = ZonePlants.level(away, plant.reach, plant.limit, before)
		if level ~= before then
			show(plant, level)
			if level == "full" or before == "full" then
				swaps += 1
				if swaps >= Config.SWAPS then
					return
				end
			end
		end
	end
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
	RunService.Heartbeat:Connect(function()
		debug.profilebegin("AG_ZonePlants")
		step()
		debug.profileend()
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
