--!strict
-- Studio step (Edit DataModel) in the local place assets/blender/scripts/stage_plants.py makes: builds
-- the plants from the data in ServerStorage.PlantStage, so they can be judged and timed before the owner
-- imports anything. Nothing is uploaded: the meshes and maps live in memory and go when the place closes.
--     require(game.ServerStorage.StagePlants).meshes()          -- once
--     require(game.ServerStorage.StagePlants).row("Broadleaf")  -- a sheet's pieces, side by side
--     require(game.ServerStorage.StagePlants).plot(7)           -- a plot planted by cause
--     require(game.ServerStorage.StagePlants).light(10.5, "Clear") -- the game's own sky at that hour
--     require(game.ServerStorage.StagePlants).time("plot")      -- frame rate from three fixed views

local AssetService = game:GetService("AssetService")
local EncodingService = game:GetService("EncodingService")
local HttpService = game:GetService("HttpService")
local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local ServerStorage = game:GetService("ServerStorage")
local Stats = game:GetService("Stats")
local Pieces = require(ReplicatedStorage.Shared.Config.ZonePlantPieces)
local ZonePlants = require(ReplicatedStorage.Shared.Util.ZonePlants)

local MAP_SIZE = 1024
local GROUND = 2 -- top of the pad light() lays
local VIEWS = {
	{ name = "road", eye = Vector3.new(-60, GROUND + 5.1, -8), at = Vector3.new(20, GROUND + 4, -12) },
	{ name = "meadow", eye = Vector3.new(6, GROUND + 5.1, -84), at = Vector3.new(-10, GROUND + 4, 20) },
	{ name = "silt", eye = Vector3.new(-50, GROUND + 5.1, 84), at = Vector3.new(-74, GROUND + 5, 40) },
	{ name = "wall", eye = Vector3.new(16, GROUND + 5.1, 8), at = Vector3.new(-24, GROUND + 4, 24) },
	{ name = "above", eye = Vector3.new(80, 45, -95), at = Vector3.new(-10, 2, 0) },
}

type MeshData = {
	sheet: string,
	v: { number },
	uv: { number },
	n: { number },
	t: { number },
	tu: { number },
	tn: { number },
}

local StagePlants = {}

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

local function folderIn(parent: Instance, name: string): Folder
	local old = parent:FindFirstChild(name)
	if old then
		old:Destroy()
	end
	local folder = Instance.new("Folder")
	folder.Name = name
	folder.Parent = parent
	return folder
end

local function build(data: MeshData): (MeshPart, number)
	local mesh = AssetService:CreateEditableMesh({})
	local points, low, high = {}, Vector3.one * math.huge, Vector3.one * -math.huge
	for i = 1, #data.v, 3 do
		local point = Vector3.new(data.v[i], data.v[i + 1], data.v[i + 2])
		low, high = low:Min(point), high:Max(point)
		table.insert(points, point)
	end
	-- an import centres a mesh on its part; one made here keeps its own origin, so centre it first
	local middle = (low + high) / 2
	local verts, uvs, normals, dropped = {}, {}, {}, 0
	for _, point in points do
		table.insert(verts, mesh:AddVertex(point - middle))
	end
	for i = 1, #data.uv, 2 do
		table.insert(uvs, mesh:AddUV(Vector2.new(data.uv[i], 1 - data.uv[i + 1])))
	end
	for i = 1, #data.n, 3 do
		table.insert(normals, mesh:AddNormal(Vector3.new(data.n[i], data.n[i + 1], data.n[i + 2])))
	end
	for i = 1, #data.t, 3 do
		local ok, face = pcall(
			mesh.AddTriangle,
			mesh,
			verts[data.t[i] + 1],
			verts[data.t[i + 1] + 1],
			verts[data.t[i + 2] + 1]
		)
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
		CollisionFidelity = Enum.CollisionFidelity.Box,
	})
	mesh:Destroy()
	part:SetAttribute("Middle", middle)
	part:SetAttribute("Triangles", #data.t // 3)
	return part, dropped
end

function StagePlants.meshes(): string
	local stage = ServerStorage:FindFirstChild("PlantStage")
	assert(stage, "this place has no PlantStage: build it with stage_plants.py")
	local skins: { [string]: SurfaceAppearance } = {}
	for _, sheet in { "Weeds", "Stalks", "Trees", "Broadleaf", "Cover" } do
		local function map(kind: string): Content
			local image = AssetService:CreateEditableImage({ Size = Vector2.new(MAP_SIZE, MAP_SIZE) })
			local pixels = unpack(stage.Maps[`{sheet}_{kind}`])
			image:WritePixelsBuffer(Vector2.zero, Vector2.new(MAP_SIZE, MAP_SIZE), pixels)
			return Content.fromObject(image)
		end
		local skin = Instance.new("SurfaceAppearance")
		skin.ColorMapContent = map("Color")
		skin.NormalMapContent = map("Normal")
		skin.RoughnessMapContent = map("Roughness")
		skin.AlphaMode = Enum.AlphaMode.Transparency
		skins[sheet] = skin
	end
	local kit, report = folderIn(ServerStorage, "ZonePlantKit"), {}
	for _, source in stage.Meshes:GetChildren() do
		local data = HttpService:JSONDecode(buffer.tostring(unpack(source))) :: MeshData
		local part, dropped = build(data)
		part.Name = source.Name
		ZonePlants.dress(part)
		skins[data.sheet]:Clone().Parent = part
		part.Parent = kit
		table.insert(report, `{part.Name} {part:GetAttribute("Triangles")} tris, {dropped} dropped`)
		task.wait()
	end
	return table.concat(report, "; ")
end

-- The ground the test plot is made of, as rectangles: the last one a spot is in wins. -> name, wet
local GROUNDS = { -- name, wet, x0, z0, x1, z1
	{ "DryMeadow", false, -90, -90, 90, 90 },
	{ "RuderalMeadow", false, -90, -66, 90, -14 },
	{ "Ballast", false, -90, -78, 90, -66 },
	{ "RuderalMeadow", false, -90, -90, 90, -78 },
	{ "OldAsphalt", false, -90, -14, 90, -2 },
	{ "ConcreteSlab", false, -90, -2, 90, 4 },
	{ "Trampled", false, -90, 4, 38, 16 },
	{ "CrushedBrick", false, -56, 14, 18, 44 },
	{ "ForestLitter", false, 40, 8, 90, 90 },
	{ "SiltBank", true, -90, 40, -58, 90 },
	{ "", false, -50, 24, 10, 36 }, -- the building
}
local PAINT = {
	RuderalMeadow = Enum.Material.LeafyGrass,
	DryMeadow = Enum.Material.Ground,
	Ballast = Enum.Material.Slate,
	OldAsphalt = Enum.Material.Asphalt,
	ConcreteSlab = Enum.Material.Concrete,
	Trampled = Enum.Material.Sandstone,
	CrushedBrick = Enum.Material.Brick,
	ForestLitter = Enum.Material.Mud,
	SiltBank = Enum.Material.Sand,
}
local TINTS = {
	LeafyGrass = Color3.fromRGB(140, 136, 93),
	Ground = Color3.fromRGB(122, 112, 84),
	Slate = Color3.fromRGB(84, 80, 75),
	Asphalt = Color3.fromRGB(72, 72, 71),
	Concrete = Color3.fromRGB(122, 119, 111),
	Sandstone = Color3.fromRGB(104, 94, 78),
	Brick = Color3.fromRGB(101, 78, 67),
	Mud = Color3.fromRGB(74, 63, 50),
	Sand = Color3.fromRGB(80, 74, 62),
}

local function groundAt(x: number, z: number): (string, boolean)
	local name, wet = "", false
	for _, g in GROUNDS do
		if x >= g[3] and x < g[5] and z >= g[4] and z < g[6] then
			name, wet = g[1], g[2]
		end
	end
	return name, wet
end

local function line(
	kind: string,
	x0: number,
	z0: number,
	x1: number,
	z1: number,
	side: number,
	y: number?,
	height: number?
)
	local up = GROUND + (y or 0)
	return {
		kind = kind,
		from = Vector3.new(x0, up, z0),
		to = Vector3.new(x1, up, z1),
		side = side,
		height = height,
	}
end

local function site(seed: number)
	local lines = {
		line("Kerb", -90, -14, 90, -14, 1),
		line("Kerb", -90, -2, 90, -2, 1),
		line("Drain", -90, -17, 90, -17, 1),
		line("Fence", -90, -60, 90, -60, -1),
		line("Wall", -50, 24, 10, 24, 1, 0, 10),
		line("Wall", -50, 36, 10, 36, -1, 0, 10),
		line("Roof", -50, 24.2, 10, 24.2, 1, 10),
	}
	for x = -88, 88, 8 do
		table.insert(lines, line("Joint", x, -2, x, 4, 1))
	end
	table.insert(lines, line("Joint", -90, 1, 90, 1, 1))
	return {
		seed = seed,
		low = Vector2.new(-90, -90),
		high = Vector2.new(90, 90),
		lines = lines,
		paths = {
			{ from = Vector2.new(24, 4), to = Vector2.new(30, 90), half = 2 },
			{ from = Vector2.new(24, -14), to = Vector2.new(4, -90), half = 1.5 },
		},
		ground = function(x: number, z: number)
			local name, wet = groundAt(x, z)
			return if name == "" then nil else { name = name, wet = wet, y = GROUND }
		end,
	}
end

-- Every piece side by side, near version behind its far one.
function StagePlants.row(sheet: string): string
	local stage, x = folderIn(workspace, "PlantRow"), 0
	local names = {}
	for name, piece in Pieces do
		if piece.sheet == sheet and not string.find(name, "_Far$") then
			table.insert(names, name)
		end
	end
	table.sort(names)
	for _, name in names do
		local wide = math.max(2, Pieces[name].size.X)
		x += wide / 2
		for i, version in { name, name .. "_Far" } do
			local source = ServerStorage.ZonePlantKit:FindFirstChild(version)
			if source then
				local part = source:Clone()
				part.Size, part.CFrame = ZonePlants.fit({
					piece = version,
					frame = CFrame.new(x, GROUND, 150 + i * 12),
					scale = 1,
				})
				part.Parent = stage
			end
		end
		x += wide / 2 + 1.5
	end
	return `{#stage:GetChildren()} pieces over {x} studs`
end

-- A 180 x 180 plot with one of everything that makes plants grow or not, planted by Util/ZonePlants.
function StagePlants.plot(seed: number): string
	local stage = folderIn(workspace, "PlantPlot")
	folderIn(workspace, "PlantPlotNear")
	local plan = ZonePlants.plan(site(seed))
	local triangles, counts = 0, {}
	for i, item in plan do
		ZonePlants.put(ServerStorage.ZonePlantKit, item).Parent = stage
		triangles += Pieces[item.piece].triangles
		local kind = string.match(item.piece, "^%a+") :: string
		counts[kind] = (counts[kind] or 0) + 1
		if i % 300 == 0 then
			task.wait()
		end
	end
	local out = {}
	for kind, count in counts do
		table.insert(out, `{count} {kind}`)
	end
	table.sort(out)
	return `{#plan} pieces ({table.concat(out, ", ")}), {triangles} triangles if all were full`
end

-- What ZonePlantsController would show from `eye`: full versions near it, far ones past them.
function StagePlants.lod(eye: Vector3): string
	local stage = workspace:FindFirstChild("PlantPlot")
	assert(stage, "run plot() first")
	local full, hidden = folderIn(workspace, "PlantPlotNear"), 0
	for _, part in stage:GetChildren() do
		local piece = part:GetAttribute("Piece") :: string
		local foot = part:GetAttribute("Foot") :: CFrame
		local away = ((foot.Position - eye) * Vector3.new(1, 0, 1)).Magnitude
		local scale = part:GetAttribute("Scale") :: number
		local _, reach = ZonePlants.far(piece, scale)
		local level = ZonePlants.level(away, reach, ZonePlants.limit(piece, foot.Position, scale), "held")
		local show = level == "held"
		if level == "full" then
			local near = ServerStorage.ZonePlantKit[piece]:Clone()
			near.Size, near.CFrame =
				ZonePlants.fit({ piece = piece, frame = foot, scale = part:GetAttribute("Scale") })
			near.Parent = full
		end
		(part :: MeshPart).Transparency = if show then 0 else 1
		hidden += if show then 0 else 1
	end
	return `{#full:GetChildren()} full, {#stage:GetChildren() - hidden} held as far versions or cover`
end

-- The light, air and grade SkyController writes at this hour and weather, over a plain earth pad.
function StagePlants.light(hour: number, weather: string): string
	local load: any = require -- StageLook is only in the test place, so its path has no type
	load((ServerStorage :: any).StageLook)
	local look = require(ReplicatedStorage.Shared.Util.Sky).compose(hour, weather, weather, 0, 0, 0)
	Lighting.ClockTime = hour
	Lighting.GlobalShadows = true
	Lighting.LightingStyle = Enum.LightingStyle.Realistic
	Lighting.Ambient = look.ambient
	Lighting.OutdoorAmbient = look.outdoorAmbient
	Lighting.ColorShift_Top = look.colorShiftTop
	Lighting.Brightness = look.brightness
	Lighting.ExposureCompensation = look.exposure
	Lighting.EnvironmentSpecularScale = look.specular
	Lighting.EnvironmentDiffuseScale = look.diffuse
	Lighting.FogColor = look.fogColor
	Lighting.FogStart = look.fogStart
	Lighting.FogEnd = look.fogEnd
	local grade = Lighting:FindFirstChild("WorldGrade") :: ColorCorrectionEffect
	grade.TintColor = look.gradeTint
	grade.Saturation = look.saturation
	grade.Contrast = look.contrast
	grade.Brightness = look.gradeBrightness
	local clouds = workspace.Terrain:FindFirstChildOfClass("Clouds") :: Clouds
	clouds.Cover = look.cloudCover
	clouds.Density = look.cloudDensity
	clouds.Color = look.cloudColor
	workspace.Terrain:FillBlock(CFrame.new(0, -6, 0), Vector3.new(700, 12, 700), Enum.Material.Ground)
	for name, tint in TINTS do
		workspace.Terrain:SetMaterialColor((Enum.Material :: any)[name], tint)
	end
	for _, g in GROUNDS do
		if g[1] ~= "" then
			local wide, deep = g[5] - g[3], g[6] - g[4]
			local middle = Vector3.new((g[3] + g[5]) / 2, -6, (g[4] + g[6]) / 2)
			workspace.Terrain:FillBlock(CFrame.new(middle), Vector3.new(wide, 12, deep), PAINT[g[1]])
		end
	end
	local built = folderIn(workspace, "PlantBuilt")
	for _, box in { { -20, 30, 60, 12, 10 }, { 0, -14.3, 180, 0.6, 0.5 }, { 0, -1.7, 180, 0.6, 0.5 } } do
		local part = Instance.new("Part") -- a stand-in for a building and two kerbs
		part.Size = Vector3.new(box[3], box[5], box[4])
		part.Position = Vector3.new(box[1], GROUND + box[5] / 2, box[2])
		part.Material, part.Color, part.Anchored = Enum.Material.Concrete, Color3.fromRGB(138, 133, 122), true
		part.Parent = built
	end
	return `{weather} at {hour}`
end

-- Frames a second and what was drawn, over three seconds from each view. The frame rate can't pass
-- the screen's own, so 60 means "60 or better".
function StagePlants.time(label: string, lod: boolean?): string
	local camera = workspace.CurrentCamera
	camera.CameraType = Enum.CameraType.Scriptable
	local out = { label }
	local held = workspace:FindFirstChild("PlantPlot")
	if held and not lod then -- undo an earlier lod()
		folderIn(workspace, "PlantPlotNear")
		for _, part in held:GetChildren() do
			(part :: MeshPart).Transparency = 0
		end
	end
	for _, view in VIEWS do
		camera.CFrame = CFrame.lookAt(view.eye, view.at)
		if lod then
			StagePlants.lod(view.eye)
		end
		task.wait(1.5)
		local cpu, gpu, frames, started = 0, 0, 0, os.clock()
		while os.clock() - started < 3 do
			RunService.Heartbeat:Wait()
			cpu += Stats.RenderCPUFrameTime
			gpu += Stats.RenderGPUFrameTime
			frames += 1
		end
		local rate = frames / (os.clock() - started)
		local drawn = `{Stats.SceneTriangleCount} tris, {Stats.SceneDrawcallCount} draws`
		table.insert(
			out,
			string.format(
				"%s: %.0f fps, cpu %.2f ms, gpu %.2f ms, %s",
				view.name,
				rate,
				cpu / frames * 1000,
				gpu / frames * 1000,
				drawn
			)
		)
	end
	camera.CameraType = Enum.CameraType.Fixed
	return table.concat(out, " | ")
end

return StagePlants
