-- Edit mode, in a baked surface place: the coverage audit
-- (docs/superpowers/specs/2026-12-09-environment-overhaul-design.md §8; plan
-- docs/superpowers/plans/2026-12-09-roads-m0-m1.md, Task 2).
--
-- Cuts the area into Coverage.CELL squares of Coverage.SUB subcells. Every visible part under
-- workspace.Map that isn't ground (Coverage.ignored, by its own name or its model's) and stands
-- over 0.5 studs tall marks the subcells whose centre its footprint holds (Coverage.centres; an
-- upright part by its own turned footprint), as a ray from above would see it, except that a
-- model's parts count one by one, so debris that rays can't hit still counts. Water comes from 64
-- terrain-only rays a cell.
--
-- Set _G.AuditDistricts = { "Reservoir", ... } to grade those districts against Coverage.TARGET;
-- unset, the run is a baseline. Returns the grid (rows north to south), the area's score over its
-- playable cells, a score per district, and PASS / FAIL / baseline, and posts the same text to the
-- local receiver as audit-<Area>.txt. A big area takes a minute or two: run it in task.spawn and
-- read the receiver's file, so the call that starts it doesn't time out.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Areas = require(ReplicatedStorage.Shared.Config.Areas)
local Config = require(ReplicatedStorage.Shared.Config.Coverage)
local Coverage = require(ReplicatedStorage.Shared.Util.Coverage)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local DressingConfig = require(ReplicatedStorage.Shared.Config.Dressing)
local Dressing = require(ReplicatedStorage.Shared.Util.Dressing)

local area = Map.AREA
local rect = Areas.LIST[area] and Areas.LIST[area].rect
local map = workspace:FindFirstChild("Map")
if not rect or not map then
	return `no rect or no Map for area {area}`
end

local CELL, SUB = Config.CELL, Config.SUB
local PER = CELL // SUB -- subcells a cell side
local cols = math.ceil((rect.x1 - rect.x0) / CELL)
local rows = math.ceil((rect.z1 - rect.z0) / CELL)
local subCols, subRows = cols * PER, rows * PER
local covered: { [number]: true } = {}

-- the name a part goes by: its own, or its nearest model's when that's ground
local function ground(name: string, modelName: string?): boolean
	return Coverage.ignored(name) or (modelName ~= nil and Coverage.ignored(modelName))
end

local parts, marked = 0, 0
-- marks the subcells under one visible part (a map part or a client-drawn piece's record)
local function mark(name: string, modelName: string?, transparency: number, cf: CFrame, size: Vector3)
	if transparency >= 0.99 or size.Y <= 0.5 or ground(name, modelName) then
		return
	end
	parts += 1
	-- the XZ bounding box of the part as it's turned
	local half = size / 2
	local ex = math.abs(cf.XVector.X) * half.X
		+ math.abs(cf.YVector.X) * half.Y
		+ math.abs(cf.ZVector.X) * half.Z
	local ez = math.abs(cf.XVector.Z) * half.X
		+ math.abs(cf.YVector.Z) * half.Y
		+ math.abs(cf.ZVector.Z) * half.Z
	local p = cf.Position
	local a0, a1 = Coverage.centres(p.X - ex, p.X + ex, rect.x0, SUB)
	local b0, b1 = Coverage.centres(p.Z - ez, p.Z + ez, rect.z0, SUB)
	a0, a1 = math.max(a0, 0), math.min(a1, subCols - 1)
	b0, b1 = math.max(b0, 0), math.min(b1, subRows - 1)
	-- an upright part (yawed only) is tested against its own footprint, not its box
	local upright = cf.YVector.Y > 0.99
	for a = a0, a1 do
		for b = b0, b1 do
			local key = b * subCols + a
			if covered[key] then
				continue
			end
			if upright then
				local x, z = rect.x0 + (a + 0.5) * SUB, rect.z0 + (b + 0.5) * SUB
				local here = cf:PointToObjectSpace(Vector3.new(x, p.Y, z))
				if math.abs(here.X) > half.X or math.abs(here.Z) > half.Z then
					continue
				end
			end
			covered[key] = true
			marked += 1
		end
	end
end

for i, item in map:GetDescendants() do
	if i % 20000 == 0 then
		task.wait()
	end
	if item:IsA("BasePart") and item.Parent ~= map:FindFirstChild(DressingConfig.FOLDER) then
		local model = item:FindFirstAncestorWhichIsA("Model")
		local modelName = if model ~= nil and model ~= map then model.Name else nil
		mark(item.Name, modelName, item.Transparency, item.CFrame, item.Size)
	end
end

-- the pieces the clients draw (MapService/Capture): judged from their records and templates
local templates = ReplicatedStorage:FindFirstChild(DressingConfig.TEMPLATES)
local cellsFolder = map:FindFirstChild(DressingConfig.FOLDER)
if templates and cellsFolder then
	local byId: { [number]: BasePart } = {}
	for _, template in templates:GetChildren() do
		local id = template:GetAttribute("Id")
		if template:IsA("BasePart") and typeof(id) == "number" then
			byId[id] = template
		end
	end
	for i, anchor in cellsFolder:GetChildren() do
		if i % 200 == 0 then
			task.wait()
		end
		local chunks = {}
		for n = 1, #anchor:GetChildren() do
			local value = anchor:FindFirstChild(`R{n}`)
			if value and value:IsA("StringValue") then
				table.insert(chunks, value.Value)
			end
		end
		for _, record in Dressing.decode(table.concat(chunks)) do
			local template = byId[record.template]
			if template then
				local modelName = template:GetAttribute("Model")
				mark(
					template.Name,
					if typeof(modelName) == "string" and modelName ~= "" then modelName else nil,
					template.Transparency,
					record.cframe,
					record.size
				)
			end
		end
	end
end

-- water: terrain only, at each subcell's centre
local rays = RaycastParams.new()
rays.FilterType = Enum.RaycastFilterType.Include
rays.FilterDescendantsInstances = { workspace.Terrain }
rays.IgnoreWater = false

local grid: { string } = {}
local symbols: { string } = {}
local byDistrict: { [string]: { string } } = {}
for row = 0, rows - 1 do
	local line = table.create(cols)
	for col = 0, cols - 1 do
		local cover, water = 0, 0
		for a = col * PER, col * PER + PER - 1 do
			for b = row * PER, row * PER + PER - 1 do
				if covered[b * subCols + a] then
					cover += 1
				end
				local x, z = rect.x0 + (a + 0.5) * SUB, rect.z0 + (b + 0.5) * SUB
				local hit = workspace:Raycast(Vector3.new(x, 400, z), Vector3.new(0, -800, 0), rays)
				if hit and hit.Material == Enum.Material.Water then
					water += 1
				end
			end
		end
		local symbol = Coverage.symbol(cover, water, PER * PER)
		table.insert(line, symbol)
		local cx, cz = rect.x0 + (col + 0.5) * CELL, rect.z0 + (row + 0.5) * CELL
		if Coverage.playable(rect, cx, cz) then
			table.insert(symbols, symbol)
			local district = Map.districtAt(cx, cz)
			if district then
				byDistrict[district.id] = byDistrict[district.id] or {}
				table.insert(byDistrict[district.id], symbol)
			end
		end
	end
	table.insert(grid, table.concat(line))
	task.wait()
end

local function show(score): string
	return `empty {string.format("%.2f", score.empty)} sparse {string.format("%.2f", score.sparse)} over {score.cells}`
end
local out = {
	`area {area}: {cols} x {rows} cells of {CELL}, {parts} parts marked {marked} subcells`,
	table.concat(grid, "\n"),
	`area: {show(Coverage.score(symbols))}`,
}
local ids = {}
for id in byDistrict do
	table.insert(ids, id)
end
table.sort(ids)
for _, id in ids do
	table.insert(out, `{id}: {show(Coverage.score(byDistrict[id]))}`)
end
local graded = _G.AuditDistricts
if graded then
	local verdict = "PASS"
	for _, id in graded do
		local list = byDistrict[id]
		if not list or not Coverage.meets(Coverage.score(list), Config.TARGET) then
			verdict = "FAIL"
			table.insert(out, `FAIL {id}`)
		end
	end
	table.insert(out, verdict)
else
	table.insert(out, "baseline")
end
local summary = table.concat(out, "\n")

-- the receiver takes base64
local ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
local function base64(text: string): string
	local chunks = {}
	for i = 1, #text, 3 do
		local a, b, c = string.byte(text, i, i + 2)
		local n = a * 65536 + (b or 0) * 256 + (c or 0)
		for k = 3, 0, -1 do
			local index = math.floor(n / 64 ^ k) % 64
			table.insert(chunks, string.sub(ALPHABET, index + 1, index + 1))
		end
	end
	local pad = (3 - #text % 3) % 3
	local encoded = table.concat(chunks)
	return string.sub(encoded, 1, #encoded - pad) .. string.rep("=", pad)
end
pcall(function()
	game:GetService("HttpService")
		:PostAsync(`http://127.0.0.1:8766/audit-{area}.txt`, base64(summary), Enum.HttpContentType.TextPlain)
end)
return summary
