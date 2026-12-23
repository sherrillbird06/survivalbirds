--!strict
-- Hands an area's plants, litter, road dressing and wall grime to the clients (Config/Dressing; the
-- one-map plan, job W0.2). Runs at the end of a build, once the area is cropped. Every piece that
-- qualifies (Capture.qualifies) becomes a record in the anchor of its CELL and is removed from the
-- map; one copy of each kind of piece is kept in ReplicatedStorage as its template. Models and
-- folders left empty by it go too. DressingController redraws the records on each client, so the
-- server keeps a few thousand anchors where it held hundreds of thousands of parts.
--
-- A kind of piece is everything about it but where it stands, its size, its colour, its
-- SurfaceAppearance tint and its textures' tiling (those go in each record): its class, name,
-- mesh, material, look and children. The nearest model's name is kept on the template
-- ("Model" attribute) for the coverage audit, which judges a part by its model's name.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.Dressing)
local HouseInteriors = require(ReplicatedStorage.Shared.Config.HouseInteriors)
local Dressing = require(ReplicatedStorage.Shared.Util.Dressing)

local Capture = {}

Capture.TEMPLATES = Config.TEMPLATES

local function untouched(instance: Instance): boolean
	return #instance:GetTags() == 0 and next(instance:GetAttributes()) == nil
end

-- The nearest Model between `part` and `map` (not `map`), or nil.
local function nearestModel(part: Instance, map: Instance): Model?
	local at = part.Parent
	while at and at ~= map do
		if at:IsA("Model") then
			return at
		end
		at = at.Parent
	end
	return nil
end

-- A Suburbs house carries InteriorController's tag and its Kind; nothing else may be on it.
local function plainHouse(instance: Instance): boolean
	if not (instance:IsA("Model") and instance.Name == "House" and instance:HasTag(HouseInteriors.TAG)) then
		return false
	end
	for _, tag in instance:GetTags() do
		if tag ~= HouseInteriors.TAG then
			return false
		end
	end
	for name in instance:GetAttributes() do
		if name ~= "Kind" then
			return false
		end
	end
	return true
end

-- The plain house `part` sits in, if any.
local function houseOf(part: Instance, map: Instance): Model?
	local at = part.Parent
	while at and at ~= map do
		if plainHouse(at) then
			return at :: Model
		end
		at = at.Parent
	end
	return nil
end

-- Whether `part` under `map` can be drawn by the clients instead: never touched by the game, with
-- nothing but surface children, nothing tagged or marked between it and the map, and either on the
-- lists or inside a plain house (job W0.3: a house's walls, roof, rooms, furniture and yard props
-- are all looks; what stops players and bullets is its colliders, which stay).
function Capture.qualifies(part: BasePart, map: Instance): boolean
	if
		part.CanCollide
		or part.CanQuery
		or part.CanTouch
		or not part.Anchored
		or Config.KEEP[part.Name]
		or not untouched(part)
	then
		return false
	end
	local model = nearestModel(part, map)
	if not (Config.PARTS[part.Name] or (model and Config.MODELS[model.Name]) or houseOf(part, map)) then
		return false
	end
	for _, child in part:GetChildren() do
		if not Config.SKIN[child.ClassName] or #child:GetChildren() > 0 then
			return false
		end
	end
	local at = part.Parent
	while at and at ~= map do
		if Config.KEEP_UNDER[at.Name] then
			return false
		end
		-- a plain house never moves, so its plants and grime can go; anything else tagged or marked
		-- might be found or moved
		if not untouched(at) and not plainHouse(at) then
			return false
		end
		at = at.Parent
	end
	return at == map
end

-- The property as text; "-" if this class has no such property; nil if it exists but can't be read
-- here (a SurfaceAppearance's maps may need plugin access).
local function readable(instance: Instance, property: string): string?
	local ok, value = pcall(function(): any
		return (instance :: any)[property]
	end)
	if ok then
		return tostring(value)
	elseif string.find(tostring(value), "is not a valid member", 1, true) then
		return "-"
	end
	return nil
end

local PART_KEYS = {
	"ClassName",
	"Name",
	"MeshId",
	"TextureID",
	"Material",
	"MaterialVariant",
	"Transparency",
	"Reflectance",
	"CastShadow",
	"Shape",
	"DoubleSided",
	"RenderFidelity",
}
local CHILD_KEYS: { [string]: { string } } = {
	SurfaceAppearance = { "ColorMap", "NormalMap", "RoughnessMap", "MetalnessMap", "AlphaMode" },
	Texture = { "Texture", "Face", "Color3", "Transparency", "ZIndex" },
	Decal = { "Texture", "Face", "Color3", "Transparency", "ZIndex" },
}

-- Everything that makes two pieces the same kind (what a record doesn't carry), or nil when some
-- of it can't be read: the piece then stays on the server rather than risk the wrong look.
function Capture.signature(part: BasePart, modelName: string): string?
	local bits = { modelName }
	for _, key in PART_KEYS do
		local value = readable(part, key)
		if value == nil then
			return nil
		end
		table.insert(bits, value)
	end
	local children = {}
	for _, child in part:GetChildren() do
		local keys: { string } = CHILD_KEYS[child.ClassName] or {}
		local line = { child.ClassName, child.Name }
		for _, key in keys do
			local value = readable(child, key)
			if value == nil then
				return nil
			end
			table.insert(line, value)
		end
		table.insert(children, table.concat(line, ":"))
	end
	table.sort(children)
	table.insert(bits, table.concat(children, ";"))
	return table.concat(bits, "|")
end

local function surface(part: Instance): SurfaceAppearance?
	return part:FindFirstChildOfClass("SurfaceAppearance")
end

-- Whether a piece's radius comes from its whole model's size (so a tree's leaves go with its trunk
-- and a swing's seat with its frame): kit models, and models inside a house other than the house.
local function byModel(model: Model?, house: Model?): boolean
	return model ~= nil and (Config.MODELS[model.Name] ~= nil or (house ~= nil and model ~= house))
end

-- How far a piece is drawn. A house's own furniture meshes go at INTERIOR, as InteriorController
-- drew them; the rest of a house by the whole house's size, so it never comes apart with distance;
-- pieces of a kit or yard model by the model's size; anything else by its own.
function Capture.radius(part: BasePart, model: Model?, house: Model?): number
	if house and part.Parent == house then
		if HouseInteriors.NAMES[part.Name] then
			return Config.INTERIOR
		end
		return Dressing.radiusFor(house:GetExtentsSize())
	elseif model and byModel(model, house) then
		return Dressing.radiusFor(model:GetExtentsSize())
	end
	return Dressing.radiusFor(part.Size)
end

-- The record for `part` as template `template`, drawn within `radius`.
function Capture.record(part: BasePart, template: number, radius: number?): Dressing.Record
	local look = surface(part)
	local tiles = {}
	for _, texture in Dressing.texturesOf(part) do
		table.insert(tiles, texture.StudsPerTileU)
		table.insert(tiles, texture.StudsPerTileV)
		table.insert(tiles, texture.OffsetStudsU)
		table.insert(tiles, texture.OffsetStudsV)
	end
	return {
		template = template,
		cframe = part.CFrame,
		size = part.Size,
		color = part.Color,
		tint = if look then look.Color else nil,
		radius = radius or Dressing.radiusFor(part.Size),
		tiles = tiles,
	}
end

export type Report = {
	pieces: number,
	emptied: number,
	templates: number,
	cells: number,
	largest: number, -- records in the fullest cell
	unreadable: number, -- pieces left on the server because their look couldn't be read
}

-- Moves every qualifying piece under `map` into records. Replaces any earlier templates folder.
function Capture.run(map: Instance): Report
	local old = ReplicatedStorage:FindFirstChild(Config.TEMPLATES)
	if old then
		old:Destroy()
	end
	local templates = Instance.new("Folder")
	templates.Name = Config.TEMPLATES
	local ids: { [string]: number } = {}
	local radii: { [Model]: number } = {}
	local unreadable = 0
	local cells: { [string]: { records: { Dressing.Record }, cx: number, cz: number, y: number } } = {}
	local parents: { [Instance]: true } = {}
	local pieces: { BasePart } = {}

	for i, item in map:GetDescendants() do
		if i % 50000 == 0 then
			task.wait()
		end
		if item:IsA("BasePart") and Capture.qualifies(item, map) then
			table.insert(pieces, item)
		end
	end

	-- radii first, while every model is whole: a model's size is measured once, before any of its
	-- pieces are taken out
	local radiusOf: { [BasePart]: number } = {}
	for i, part in pieces do
		if i % 20000 == 0 then
			task.wait()
		end
		local model = nearestModel(part, map)
		local house = houseOf(part, map)
		local key: Model? = if house
				and part.Parent == house
				and not HouseInteriors.NAMES[part.Name]
			then house
			elseif model and byModel(model, house) then model
			else nil
		if key then
			local radius = radii[key]
			if radius == nil then
				radius = Capture.radius(part, model, house)
				radii[key] = radius
			end
			radiusOf[part] = radius
		else
			radiusOf[part] = Capture.radius(part, model, house)
		end
	end

	for i, part in pieces do
		if i % 20000 == 0 then
			task.wait()
		end
		local model = nearestModel(part, map)
		local modelName = if model then model.Name else ""
		local key = Capture.signature(part, modelName)
		if key == nil then
			unreadable += 1
			continue
		end
		local id = ids[key]
		if id == nil then
			id = #templates:GetChildren() + 1
			assert(id <= 65535, "[Capture] more than 65,535 kinds of piece")
			ids[key] = id
			local template = part:Clone()
			template.CFrame = CFrame.identity
			template:SetAttribute("Id", id)
			template:SetAttribute("Model", modelName)
			template.Parent = templates
		end
		local radius = radiusOf[part]
		local position = part.Position
		local cx, cz = Dressing.cellOf(position.X, position.Z)
		local name = Dressing.cellName(cx, cz)
		local cell = cells[name]
		if cell == nil then
			cell = { records = {}, cx = cx, cz = cz, y = 0 }
			cells[name] = cell
		end
		table.insert(cell.records, Capture.record(part, id, radius))
		cell.y += position.Y
		if part.Parent then
			parents[part.Parent] = true
		end
		part:Destroy()
	end

	local folder = Instance.new("Folder")
	folder.Name = Config.FOLDER
	local earlier = map:FindFirstChild(Config.FOLDER)
	if earlier then
		earlier:Destroy()
	end
	local count, largest = 0, 0
	local function anchorFor(
		name: string,
		cell: { cx: number, cz: number, y: number },
		records: { Dressing.Record }
	)
		local anchor = Instance.new("Part")
		anchor.Name = name
		anchor.Anchored = true
		anchor.CanCollide = false
		anchor.CanQuery = false
		anchor.CanTouch = false
		anchor.CastShadow = false
		anchor.Transparency = 1
		anchor.Size = Vector3.one
		local y = 0
		for _, record in records do
			y += record.cframe.Y
		end
		anchor.Position =
			Vector3.new((cell.cx + 0.5) * Config.CELL, y / #records, (cell.cz + 0.5) * Config.CELL)
		local text = Dressing.encode(records)
		largest = math.max(largest, #records)
		local part = 1
		for start = 1, #text, Config.CHUNK do
			local value = Instance.new("StringValue")
			value.Name = `R{part}`
			value.Value = string.sub(text, start, start + Config.CHUNK - 1)
			value.Parent = anchor
			part += 1
		end
		-- clients check these before trusting what they read
		anchor:SetAttribute("Records", #records)
		anchor:SetAttribute("Chunks", part - 1)
		anchor.Parent = folder
		CollectionService:AddTag(anchor, Config.CELL_TAG)
		count += 1
	end
	for name, cell in cells do
		-- the farthest-drawn pieces (house shells) first, so a client fills the view with them
		-- before the small things; then no anchor over MAX_RECORDS, so one never costs a client a
		-- long frame to read
		table.sort(cell.records, function(a: Dressing.Record, b: Dressing.Record): boolean
			return a.radius > b.radius
		end)
		local total = #cell.records
		for first = 1, total, Config.MAX_RECORDS do
			local last = math.min(first + Config.MAX_RECORDS - 1, total)
			local slice = table.move(cell.records, first, last, 1, table.create(last - first + 1))
			local k = (first - 1) // Config.MAX_RECORDS
			anchorFor(if k == 0 then name else `{name}#{k + 1}`, cell, slice)
		end
	end
	folder.Parent = map

	-- models and folders the pieces left empty, upward until something is left or the map's own
	-- top-level folders (districts, Fill) are reached
	local emptied = 0
	for parent in parents do
		local at: Instance? = parent
		while at and at.Parent ~= nil and at ~= map and at.Parent ~= map and #at:GetChildren() == 0 do
			local up = at.Parent
			at:Destroy()
			emptied += 1
			at = up
		end
	end

	templates:SetAttribute("Count", #templates:GetChildren())
	templates.Parent = ReplicatedStorage
	return {
		pieces = #pieces - unreadable,
		emptied = emptied,
		templates = #templates:GetChildren(),
		cells = count,
		largest = largest,
		unreadable = unreadable,
	}
end

return Capture
