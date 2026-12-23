-- Studio step (Edit DataModel), once the owner has imported the zone kit (assets/export/Zone_Kit):
-- the images in the Asset Manager under their file names, and the eight halt FBX files with the 3D
-- Importer at 1 stud a unit. Makes the 24 ground MaterialVariants, gives every kit piece its shared
-- skin, checks each piece's size, moves the kit to ServerStorage.ZoneKit and sets the terrain slots.
-- Safe to run again: a piece imported since replaces the one in the kit. It leaves the water alone.
-- Asset Manager names belong to one experience: IDS wins over them, so fill it in for any other. A
-- local test place, which build_zone_plot.luau asks for, belongs to none: there IDS is a must.
-- To reach a release, the result has to go in the repo: save ServerStorage.ZoneKit as
-- assets/roblox/ZoneKit.rbxm and give the variants to default.project.json with their image ids.

local IDS: { [string]: number } = {}

local ContentProvider = game:GetService("ContentProvider")
local MaterialService = game:GetService("MaterialService")
local ServerStorage = game:GetService("ServerStorage")
local Shared = game:GetService("ReplicatedStorage").Shared
local Grounds = require(Shared.Config.TerrainPalette)
local Kit = require(Shared.Config.ZoneKit)
local Palette = require(Shared.Util.TerrainPalette)
local ZoneKit = require(Shared.Util.ZoneKit)
require(game:GetService("ServerScriptService").Server.Util.CollisionGroups) -- so "Railing" exists when a piece is given it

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

-- Only what the importer put down: never a piece already placed in a plot, a zone or a baked map.
local function imported(name: string): MeshPart?
	for _, child in workspace:GetChildren() do
		if child.Name == "Map" or child.Name == "ZonePlot" or child:IsA("Terrain") then
			continue
		end
		local parts = child:GetDescendants()
		table.insert(parts, child)
		for _, part in parts do
			if part.Name == name and part:IsA("MeshPart") and not part:GetAttribute("ZoneKit") then
				return part
			end
		end
	end
	return nil
end

local kit = ServerStorage:FindFirstChild("ZoneKit") or Instance.new("Folder")
assert(not kit:GetAttribute("Staged"), "this is the staged test place: import the files somewhere else")

local byName = {}
for _, ground in Grounds.GROUNDS do
	byName[ground.name] = ground
end
for _, entry in Palette.plan() do
	local ground = byName[entry.name]
	local variant = MaterialService:FindFirstChild(entry.variant) or Instance.new("MaterialVariant")
	variant.Name = entry.variant
	variant.BaseMaterial = entry.base
	variant.StudsPerTile = Grounds.STUDS_PER_TILE
	variant.MaterialPattern = if ground.regular
		then Enum.MaterialPattern.Regular
		else Enum.MaterialPattern.Organic
	variant.ColorMapContent = image(Palette.mapName(entry.name, "Color", entry.wet))
	variant.NormalMapContent = image(Palette.mapName(entry.name, "Normal", entry.wet))
	variant.RoughnessMapContent = image(Palette.mapName(entry.name, "Roughness", entry.wet))
	variant.Parent = MaterialService
end

kit.Name = "ZoneKit"
kit.Parent = ServerStorage
local problems = {}
for _, old in kit:GetChildren() do
	if not Kit.PIECES[old.Name] then
		old:Destroy() -- a piece the kit no longer has
	end
end
for name, piece in Kit.PIECES do
	local old, new = kit:FindFirstChild(name), imported(name)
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
	skin.AlphaMode = Enum.AlphaMode.Overlay
	skin.Parent = part
	part.Material = Enum.Material.SmoothPlastic
	part.Color = Color3.new(1, 1, 1)
	part.CollisionFidelity = ZoneKit.fidelity(name)
	part.RenderFidelity = Enum.RenderFidelity.Automatic
	ZoneKit.dress(part, image("Halt_Glow"))
	part:SetAttribute("ZoneKit", true) -- a placed copy carries this, so a later run leaves it alone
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
local missing = Palette.apply(workspace.Terrain, MaterialService)
return `{#kit:GetChildren()} pieces, {#Palette.plan() - #missing} of {#Palette.plan()} terrain slots set\n`
	.. table.concat(problems, "\n")
