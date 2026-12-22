-- Studio step (Edit DataModel): makes the zone kit from the data in ServerStorage.ZoneStage, so it can
-- be judged before the owner imports anything. Build the place that carries the data first:
--   blender -b --factory-startup --python assets/blender/scripts/stage_zone_kit.py -- build/o0
--   rojo build build/o0/stage.project.json -o build/o0_plot.rbxl
-- Makes the palette's MaterialVariants and ServerStorage.ZoneKit, both held in memory only: they are
-- gone when the place closes. After a real import use setup_zone_kit.luau instead.

local AssetService = game:GetService("AssetService")
local EncodingService = game:GetService("EncodingService")
local HttpService = game:GetService("HttpService")
local MaterialService = game:GetService("MaterialService")
local ServerStorage = game:GetService("ServerStorage")
local Shared = game:GetService("ReplicatedStorage").Shared
local Config = require(Shared.Config.TerrainPalette)
local Palette = require(Shared.Util.TerrainPalette)
local ZoneKit = require(Shared.Util.ZoneKit)
require(game:GetService("ServerScriptService").Server.Util.CollisionGroups) -- so "Railing" exists when a piece is given it
local STAGE = ServerStorage.ZoneStage

local function unpack(folder: Instance): buffer
	local chunks = folder:GetChildren()
	table.sort(chunks, function(a, b)
		return a.Name < b.Name
	end)
	local text = table.create(#chunks)
	for i, chunk in chunks do
		text[i] = (chunk :: StringValue).Value
	end
	local packed = EncodingService:Base64Decode(buffer.fromstring(table.concat(text)))
	return EncodingService:DecompressBuffer(packed, Enum.CompressionAlgorithm.Zstd)
end

local images, averages = {}, {}
local function image(name: string, size: number): Content
	if not images[name] then
		local pixels = unpack(STAGE.Maps[name])
		local made = AssetService:CreateEditableImage({ Size = Vector2.new(size, size) })
		made:WritePixelsBuffer(Vector2.zero, Vector2.new(size, size), pixels)
		local r, g, b, n = 0, 0, 0, 0
		for at = 0, buffer.len(pixels) - 4, 4 * 97 do
			r += buffer.readu8(pixels, at)
			g += buffer.readu8(pixels, at + 1)
			b += buffer.readu8(pixels, at + 2)
			n += 1
		end
		averages[name] = Color3.fromRGB(r / n, g / n, b / n)
		images[name] = Content.fromObject(made)
	end
	return images[name]
end

local kit = ServerStorage:FindFirstChild("ZoneKit") or Instance.new("Folder")
kit.Name = "ZoneKit"
kit:SetAttribute("Staged", true) -- build_zone_plot lays preview tiles: terrain ignores maps held in memory
kit:ClearAllChildren()
kit.Parent = ServerStorage
local grounds = Instance.new("Folder")
grounds.Name = "Grounds"
grounds.Parent = kit

for _, entry in Palette.plan() do
	local old = MaterialService:FindFirstChild(entry.variant)
	if old then
		old:Destroy()
	end
	local ground
	for _, candidate in Config.GROUNDS do
		if candidate.name == entry.name then
			ground = candidate
		end
	end
	local base = "Ground_" .. entry.name .. "_"
	local variant = Instance.new("MaterialVariant")
	variant.Name = entry.variant
	variant.BaseMaterial = entry.base
	variant.StudsPerTile = Config.STUDS_PER_TILE
	variant.MaterialPattern = if ground.regular
		then Enum.MaterialPattern.Regular
		else Enum.MaterialPattern.Organic
	variant.ColorMapContent = image(base .. "Color", 512)
	variant.NormalMapContent =
		image(base .. (if entry.wet and ground.puddles then "WetNormal" else "Normal"), 512)
	variant.RoughnessMapContent = image(base .. (if entry.wet then "WetRoughness" else "Roughness"), 512)
	variant.Parent = MaterialService
	-- the same maps as a skin, for the plot's preview tiles
	local skin = Instance.new("SurfaceAppearance")
	skin.Name = entry.variant
	skin.ColorMapContent = variant.ColorMapContent
	skin.NormalMapContent = variant.NormalMapContent
	skin.RoughnessMapContent = variant.RoughnessMapContent
	skin.Color = entry.tint
	local average = averages[base .. "Color"]
	skin:SetAttribute(
		"Average",
		Color3.new(average.R * entry.tint.R, average.G * entry.tint.G, average.B * entry.tint.B)
	)
	skin.Parent = grounds
end

local dropped = 0
for _, source in STAGE.Meshes:GetChildren() do
	local name = source.Name
	local data = HttpService:JSONDecode(buffer.tostring(unpack(source)))
	local mesh = AssetService:CreateEditableMesh({})
	local verts, uvs, normals = {}, {}, {}
	-- an import centres a mesh on its part; one made here keeps its own origin, so centre it first
	local points = {}
	local low, high = Vector3.one * math.huge, Vector3.one * -math.huge
	for i = 1, #data.v, 3 do
		local point = Vector3.new(data.v[i], data.v[i + 1], data.v[i + 2])
		low, high = low:Min(point), high:Max(point)
		table.insert(points, point)
	end
	for _, point in points do
		table.insert(verts, mesh:AddVertex(point - (low + high) / 2))
	end
	for i = 1, #data.uv, 2 do
		table.insert(uvs, mesh:AddUV(Vector2.new(data.uv[i], 1 - data.uv[i + 1])))
	end
	for i = 1, #data.n, 3 do
		table.insert(normals, mesh:AddNormal(Vector3.new(data.n[i], data.n[i + 1], data.n[i + 2])))
	end
	for i = 1, #data.t, 3 do
		local a, b, c = data.t[i] + 1, data.t[i + 1] + 1, data.t[i + 2] + 1
		local ok, face = pcall(mesh.AddTriangle, mesh, verts[a], verts[b], verts[c])
		if ok then
			mesh:SetFaceUVs(face, { uvs[data.tu[i] + 1], uvs[data.tu[i + 1] + 1], uvs[data.tu[i + 2] + 1] })
			mesh:SetFaceNormals(
				face,
				{ normals[data.tn[i] + 1], normals[data.tn[i + 1] + 1], normals[data.tn[i + 2] + 1] }
			)
		else
			dropped += 1
		end
	end
	local fixed = AssetService:CreateEditableMeshAsync(Content.fromObject(mesh), { FixedSize = true })
	local part = AssetService:CreateMeshPartAsync(Content.fromObject(fixed), {
		CollisionFidelity = ZoneKit.fidelity(name),
	})
	mesh:Destroy()
	part.Name = name
	part.Material = Enum.Material.SmoothPlastic
	part.Color = Color3.new(1, 1, 1)
	local leafy = data.sheet == "Weeds" or data.sheet == "Trees"
	part.DoubleSided = leafy
	local skin = Instance.new("SurfaceAppearance")
	skin.ColorMapContent = image(data.sheet .. "_Color", 1024)
	skin.NormalMapContent = image(data.sheet .. "_Normal", 1024)
	skin.RoughnessMapContent = image(data.sheet .. "_Roughness", 1024)
	skin.AlphaMode = if leafy then Enum.AlphaMode.Transparency else Enum.AlphaMode.Overlay
	skin.Parent = part
	ZoneKit.dress(part, image("Halt_Glow", 128))
	part.Parent = kit
	task.wait()
end
return `{#kit:GetChildren() - 1} pieces, {#Palette.plan()} variants, {dropped} triangles dropped`
