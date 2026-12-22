--!strict
-- Draws the map dressing the server no longer holds (Config/Dressing, MapService/Capture; the
-- one-map plan, job W0.2): plants, litter, kerb pieces and wall grime, from the records in each
-- cell's anchor. Anchors stream in and out with the map, followed by their tag. Each piece is a
-- copy of its template, set to its record's place, size, colour, tint and tiling, drawn while the
-- camera is within its record's radius and put back in a pool past it, so every player sees the
-- same pieces in the same places.
--
-- The work is spread over frames within Config.BUDGET_MS: cells are visited nearest first, a cell
-- the budget cuts short resumes where it stopped, and a finished cell is skipped until the camera
-- has moved. A place without templates (the Undercroft, areas not yet moved) does nothing.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config.Dressing)
local Dressing = require(ReplicatedStorage.Shared.Util.Dressing)

local DressingController = { priority = 93 }

type Cell = {
	anchor: BasePart,
	records: { Dressing.Record }?,
	failedAt: number?, -- when reading the records last failed (retried after RETRY)
	drawn: { [number]: BasePart },
	reach: number, -- the cell's largest radius plus its half diagonal and the hysteresis
	nextIndex: number, -- where an unfinished visit resumes
	lastAt: Vector3?, -- the camera at the last finished visit (nil: visit again)
}

local POOL_CAP = 64 -- spare pieces kept per template; more are destroyed
local RETRY = 2 -- seconds before a cell whose records didn't read is tried again
local RESORT = 64 -- studs the camera moves before cells are put back in nearest-first order
local STILL = Config.HYSTERESIS / 2 -- studs the camera may move before a finished cell is revisited
local CHECK_EVERY = 32 -- records between clock checks when nothing is drawn
local HALF_DIAGONAL = Config.CELL * math.sqrt(2) / 2

local prototypes: { [number]: BasePart } = {} -- each template without its bake attributes
local pools: { [number]: { BasePart } } = {}
local skins: { [BasePart]: { Texture } } = {} -- a drawn piece's textures, in record order
local cells: { [BasePart]: Cell } = {}
local order: { BasePart } = {} -- cells in visiting order
local cursor = 1
local sortedAt: Vector3? = nil
local cameraWas: Vector3? = nil -- the camera last frame
local catchUntil = 0 -- os.clock() until which the bigger CATCHUP budget applies
local folder: Folder

local function addTemplate(template: Instance)
	local id = template:GetAttribute("Id")
	if not template:IsA("BasePart") or typeof(id) ~= "number" or prototypes[id] then
		return
	end
	local prototype = template:Clone()
	prototype:SetAttribute("Id", nil)
	prototype:SetAttribute("Model", nil)
	prototypes[id] = prototype
	-- cells that missed this template draw it on their next visit
	for _, cell in cells do
		cell.lastAt = nil
	end
end

local function take(template: number): BasePart?
	local pool = pools[template]
	if pool and #pool > 0 then
		return table.remove(pool)
	end
	local prototype: BasePart? = prototypes[template]
	if prototype == nil then
		return nil
	end
	local part = prototype:Clone()
	local textures = Dressing.texturesOf(part)
	if #textures > 0 then
		skins[part] = textures
	end
	return part
end

local function give(template: number, part: BasePart)
	local pool = pools[template]
	if pool == nil then
		pool = {}
		pools[template] = pool
	end
	if #pool >= POOL_CAP then
		skins[part] = nil
		part:Destroy()
		return
	end
	part.Parent = nil
	table.insert(pool, part)
end

local function dress(part: BasePart, record: Dressing.Record)
	part.Size = record.size
	part.CFrame = record.cframe
	part.Color = record.color
	local tint = record.tint
	if tint then
		local look = part:FindFirstChildOfClass("SurfaceAppearance")
		if look then
			look.Color = tint
		end
	end
	local textures = skins[part]
	if textures and #record.tiles > 0 then
		for i, texture in textures do
			local o = (i - 1) * 4
			texture.StudsPerTileU = record.tiles[o + 1] or texture.StudsPerTileU
			texture.StudsPerTileV = record.tiles[o + 2] or texture.StudsPerTileV
			texture.OffsetStudsU = record.tiles[o + 3] or texture.OffsetStudsU
			texture.OffsetStudsV = record.tiles[o + 4] or texture.OffsetStudsV
		end
	end
	part.Parent = folder
end

-- The anchor's records, read once they are all there and check out; nil until then.
local function recordsOf(cell: Cell): { Dressing.Record }?
	if cell.records then
		return cell.records
	end
	if cell.failedAt and os.clock() - cell.failedAt < RETRY then
		return nil
	end
	local anchor = cell.anchor
	local chunkCount, expected = anchor:GetAttribute("Chunks"), anchor:GetAttribute("Records")
	if typeof(chunkCount) ~= "number" or typeof(expected) ~= "number" then
		cell.failedAt = os.clock()
		return nil
	end
	local chunks = table.create(chunkCount)
	for i = 1, chunkCount do
		local value = anchor:FindFirstChild(`R{i}`)
		if not (value and value:IsA("StringValue")) then
			cell.failedAt = os.clock()
			return nil
		end
		chunks[i] = value.Value
	end
	local ok, decoded = pcall(Dressing.decode, table.concat(chunks))
	if not ok or #decoded ~= expected then
		cell.failedAt = os.clock()
		return nil
	end
	local reach = 0
	for _, record in decoded do
		reach = math.max(reach, record.radius)
	end
	cell.records = decoded
	cell.reach = reach + HALF_DIAGONAL + Config.HYSTERESIS
	return decoded
end

local function clear(cell: Cell)
	local records = cell.records
	for i, part in cell.drawn do
		if records then
			give(records[i].template, part)
		else
			skins[part] = nil
			part:Destroy()
		end
	end
	table.clear(cell.drawn)
	cell.nextIndex = 1
end

local function track(instance: Instance)
	if not instance:IsA("BasePart") or cells[instance] then
		return
	end
	cells[instance] = {
		anchor = instance,
		records = nil,
		failedAt = nil,
		drawn = {},
		reach = math.huge,
		nextIndex = 1,
		lastAt = nil,
	}
	table.insert(order, instance)
	sortedAt = nil
end

local function drop(instance: Instance)
	if not instance:IsA("BasePart") then
		return
	end
	local cell = cells[instance]
	if cell then
		clear(cell)
		cells[instance] = nil
		local i = table.find(order, instance)
		if i then
			table.remove(order, i)
			if i < cursor then
				cursor -= 1
			end
		end
	end
end

-- Brings one cell up to date for a camera at `at`. Returns false if the budget ran out part way;
-- the cell then resumes from where it stopped.
local function visit(cell: Cell, at: Vector3, deadline: number): boolean
	local lastAt = cell.lastAt
	if lastAt and cell.nextIndex == 1 and (at - lastAt).Magnitude < STILL then
		return true
	end
	local centre = cell.anchor.Position
	local flat = Vector3.new(centre.X - at.X, 0, centre.Z - at.Z).Magnitude
	if flat > cell.reach then
		if next(cell.drawn) then
			clear(cell)
		end
		cell.lastAt = at
		return true
	end
	local records = recordsOf(cell)
	if records == nil then
		return true -- not readable yet: tried again after RETRY
	end
	local complete = true
	local since = 0
	for i = cell.nextIndex, #records do
		since += 1
		if since >= CHECK_EVERY then
			since = 0
			if os.clock() > deadline then
				cell.nextIndex = i
				return false
			end
		end
		local record = records[i]
		local drawn: BasePart? = cell.drawn[i]
		local want = Dressing.wanted((record.cframe.Position - at).Magnitude, record.radius, drawn ~= nil)
		if want and not drawn then
			local part = take(record.template)
			if part then
				dress(part, record)
				cell.drawn[i] = part
				-- making parts is the costly step: check the clock after each one
				if os.clock() > deadline then
					cell.nextIndex = i + 1
					return false
				end
			else
				complete = false -- its template hasn't arrived
			end
		elseif drawn and not want then
			give(record.template, drawn)
			cell.drawn[i] = nil
		end
	end
	cell.nextIndex = 1
	cell.lastAt = if complete then at else nil
	return true
end

local distances: { [BasePart]: number } = {}

local function resort(at: Vector3)
	for _, anchor in order do
		local p = anchor.Position
		distances[anchor] = (p.X - at.X) ^ 2 + (p.Z - at.Z) ^ 2
	end
	table.sort(order, function(a: BasePart, b: BasePart): boolean
		return distances[a] < distances[b]
	end)
	table.clear(distances)
	cursor = 1
	sortedAt = at
end

local function step()
	local camera = Workspace.CurrentCamera
	if camera == nil or #order == 0 then
		return
	end
	local at = camera.CFrame.Position
	local now = os.clock()
	if cameraWas == nil or (at - cameraWas).Magnitude > Config.JUMP then
		catchUntil = now + Config.CATCHUP_SECONDS
	end
	cameraWas = at
	local budget = if now < catchUntil then Config.CATCHUP_MS else Config.BUDGET_MS
	local deadline = now + budget / 1000
	if sortedAt == nil or (at - sortedAt).Magnitude > RESORT then
		resort(at)
	end
	for _ = 1, #order do
		if cursor > #order then
			cursor = 1
		end
		local cell = cells[order[cursor]]
		if cell and not visit(cell, at, deadline) then
			return
		end
		cursor += 1
		if os.clock() > deadline then
			return
		end
	end
end

local function run(source: Instance)
	if not game:IsLoaded() then
		game.Loaded:Wait()
	end
	for _, template in source:GetChildren() do
		addTemplate(template)
	end
	source.ChildAdded:Connect(addTemplate)
	folder = Instance.new("Folder")
	folder.Name = Config.CLIENT_FOLDER
	folder.Parent = Workspace
	CollectionService:GetInstanceAddedSignal(Config.CELL_TAG):Connect(track)
	CollectionService:GetInstanceRemovedSignal(Config.CELL_TAG):Connect(drop)
	for _, anchor in CollectionService:GetTagged(Config.CELL_TAG) do
		track(anchor)
	end
	RunService.Heartbeat:Connect(function()
		debug.profilebegin("AG_Dressing")
		step()
		debug.profileend()
	end)
end

-- The controller lives for the whole session, so its connections are never disconnected.
function DressingController.start()
	local source = ReplicatedStorage:FindFirstChild(Config.TEMPLATES)
	if source then
		run(source)
		return
	end
	-- a place that builds its map live makes the templates last; a place without any never does
	local waiting: RBXScriptConnection
	waiting = ReplicatedStorage.ChildAdded:Connect(function(child: Instance)
		if child.Name == Config.TEMPLATES then
			waiting:Disconnect()
			run(child)
		end
	end)
end

return DressingController
