-- Studio step (Edit DataModel), once the owner has imported the plant kit (assets/export/Zone_Kit/plants):
-- the 15 images in the Asset Manager under their file names, and the five FBX files with the 3D Importer
-- at 1 stud a unit. Gives every piece its sheet's shared skin, checks its size, and keeps the kit in
-- ServerStorage.ZonePlantKit. Safe to run again: a piece imported since replaces the one in the kit.
-- Asset Manager names belong to one experience: IDS wins over them, so fill it in for any other. A
-- local test place belongs to none: there IDS is a must.

local IDS: { [string]: number } = {}

local ContentProvider = game:GetService("ContentProvider")
local ServerStorage = game:GetService("ServerStorage")
local Shared = game:GetService("ReplicatedStorage").Shared
local Pieces = require(Shared.Config.ZonePlantPieces)
local ZonePlants = require(Shared.Util.ZonePlants)

assert(
	game.PlaceId ~= 0 or next(IDS),
	"a local place can't see the Asset Manager's names: fill in IDS (image name = its asset id) first"
)

local used: { [string]: string } = {} -- uri -> the map's name
local function image(name: string): Content
	local id = IDS[name]
	local uri = if id then `rbxassetid://{id}` else `rbxgameasset://Images/{name}`
	used[uri] = name
	return Content.fromUri(uri)
end

-- Only what the importer put down: never a plant already placed.
local arrived: { [string]: MeshPart } = {}
for _, child in workspace:GetChildren() do
	if
		child.Name == "Map"
		or child.Name == "ZonePlot"
		or child.Name == "ZonePlants"
		or child:IsA("Terrain")
	then
		continue
	end
	local parts = child:GetDescendants()
	table.insert(parts, child)
	for _, part in parts do
		if part:IsA("MeshPart") and Pieces[part.Name] then
			arrived[part.Name] = part
		end
	end
end

local kit = ServerStorage:FindFirstChild("ZonePlantKit") or Instance.new("Folder")
kit.Name = "ZonePlantKit"
kit.Parent = ServerStorage
local problems = {}
for name, piece in Pieces do
	local old, new = kit:FindFirstChild(name), arrived[name]
	if new and (new.Size - piece.size).Magnitude > 0.05 then
		table.insert(problems, `{name}: {new.Size}, should be {piece.size}; not taken`)
		new = nil -- the one already in the kit stays
	end
	if old and new then
		old:Destroy()
	end
	local part = new or old
	if not part then
		table.insert(problems, `{name}: not imported`)
		continue
	end
	part:ClearAllChildren()
	local skin = Instance.new("SurfaceAppearance")
	skin.ColorMapContent = image(piece.sheet .. "_Color")
	skin.NormalMapContent = image(piece.sheet .. "_Normal")
	skin.RoughnessMapContent = image(piece.sheet .. "_Roughness")
	skin.AlphaMode = Enum.AlphaMode.Transparency
	skin.Parent = part
	part.CollisionFidelity = Enum.CollisionFidelity.Box
	part.RenderFidelity = Enum.RenderFidelity.Performance
	ZonePlants.dress(part)
	part.Parent = kit
end
local uris = {}
for uri in used do
	table.insert(uris, uri)
end
ContentProvider:PreloadAsync(uris, function(uri, status)
	if status ~= Enum.AssetFetchStatus.Success then
		table.insert(problems, `{used[uri] or uri}: image did not load ({status.Name})`)
	end
end)
return `{#kit:GetChildren()} pieces\n` .. table.concat(problems, "\n")
