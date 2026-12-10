-- Studio command-bar step after importing assets/export/Road_Kit.fbx (scale 0.01, Upload to Roblox
-- on): turns the imported model into ReplicatedStorage.Assets.RoadKit, one Model per piece pivoted
-- on its origin (Config/RoadKitLayout has each one's footprint and hole), each mesh's look from its
-- <Piece>_<Mat> name, then selects the folder for assets/roblox/RoadKit.rbxm.
--
-- Asphalt-family meshes take the road's own MaterialVariants (MeshParts tile them by studs, like
-- Parts), so a pothole's rim matches the bed it's cut into: a piece's `Bed` mesh is re-surfaced with
-- the bed's Material, MaterialVariant and Color where it's laid. Nothing here collides; the dresser
-- lays colliders.

local M = Enum.Material
local function rgb(r: number, g: number, b: number): Color3
	return Color3.fromRGB(r, g, b)
end
local function id(n: string): string
	return "rbxassetid://" .. n
end
local function mat(name: string, fallback: Enum.Material): Enum.Material
	local ok, found = pcall(function()
		return (Enum.Material :: any)[name]
	end)
	return if ok and found then found else fallback
end

-- SurfaceAppearance sets: { color, normal?, rough?, tint? }
local SETS = {
	Stone = { id("126679898283590"), id("70590114141890"), id("131595458569605") },
	Concrete = { id("74604452018138"), id("98567479167935"), id("81892867619444") },
	Bark = { id("70597295114722"), id("103058714714463") },
	Iron = { id("79728466358360"), id("125983343998494"), id("140419001046457"), rgb(110, 100, 92) },
	-- The sidewalk's slab maps (MaterialService.AG_Sidewalk); the mesh's UVs sit in one slab.
	Walk = { id("72687960637099"), id("127099588541888"), id("76910719606288"), rgb(235, 232, 224) },
}
-- The road's MaterialVariants: { material, variant, colour }
local VARIANT = {
	Bed = { M.Asphalt, "AG_RoadWorn", rgb(255, 255, 255) },
	Patch = { M.Asphalt, "AG_RoadSound", rgb(150, 150, 150) },
	-- broken-back asphalt and loose fragments: the worn surface, darker (Failing read pale on chips)
	Edge = { M.Asphalt, "AG_RoadWorn", rgb(105, 102, 98) },
	Gravel = { M.Pebble, "AG_RoadGravel", rgb(128, 124, 118) },
	Subbase = { M.Ground, "AG_RoadDirt", rgb(255, 255, 255) },
	Soil = { M.Ground, "AG_RoadDirt", rgb(170, 150, 130) },
	Litter = { M.Mud, "AG_ForestFloor", rgb(255, 255, 255) },
	Grit = { M.Pebble, "AG_RoadGravel", rgb(104, 100, 94) },
}
-- Soft stains (assets/textures/build_road_tex.py)
local ALPHA = {
	Oil = id("98893772578542"),
	Skid = id("87736948364906"),
}
local PLAIN = {
	Tar = { mat("Rubber", M.SmoothPlastic), rgb(23, 22, 21) },
	Void = { M.SmoothPlastic, rgb(6, 6, 6) },
}

local kit = workspace:FindFirstChild("Road_Kit")
assert(kit, "import assets/export/Road_Kit.fbx first")
local marker = kit:FindFirstChild("Origin_Marker", true) :: BasePart
local origin = marker.Position
local assets = game.ReplicatedStorage.Assets
local old = assets:FindFirstChild("RoadKit")
if old then
	old:Destroy()
end
local folder = Instance.new("Folder")
folder.Name = "RoadKit"
local models = {}
local missing = {}
for _, part in kit:GetDescendants() do
	if not part:IsA("MeshPart") or part == marker then
		continue
	end
	local asset, piece = part.Name:match("^(%w+)_(%w+)$")
	if not asset then
		table.insert(missing, part.Name)
		continue
	end
	local model = models[asset]
	if not model then
		model = Instance.new("Model")
		model.Name = asset
		model.WorldPivot = CFrame.new(origin)
		model.Parent = folder
		models[asset] = model
	end
	for _, child in part:GetChildren() do
		child:Destroy()
	end
	part.TextureID = ""
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.Color = Color3.new(1, 1, 1)
	part.Material = M.Plastic
	part.MaterialVariant = ""
	pcall(function()
		part.CollisionFidelity = Enum.CollisionFidelity.Box
	end)
	local set = SETS[piece]
	if set then
		local look = Instance.new("SurfaceAppearance")
		look.ColorMap = set[1]
		if set[2] then
			look.NormalMap = set[2]
		end
		if set[3] then
			look.RoughnessMap = set[3]
		end
		if set[4] then
			look.Color = set[4]
		end
		look.Parent = part
	elseif VARIANT[piece] then
		part.Material = VARIANT[piece][1]
		part.MaterialVariant = VARIANT[piece][2]
		part.Color = VARIANT[piece][3]
	elseif ALPHA[piece] then
		local look = Instance.new("SurfaceAppearance")
		look.ColorMap = ALPHA[piece]
		look.AlphaMode = Enum.AlphaMode.Transparency
		look.Parent = part
		-- Above 0 the alpha blends instead of cutting at 0.5; 0.45 keeps a stain a stain, not paint.
		part.Transparency = 0.45
		part.CastShadow = false
	elseif PLAIN[piece] then
		part.Material = PLAIN[piece][1]
		part.Color = PLAIN[piece][2]
		if piece == "Void" then
			part.CastShadow = false
		end
	elseif piece == "Puddle" then
		part.Material = M.SmoothPlastic
		part.Color = rgb(34, 33, 30)
		part.Reflectance = 0.13
		part.CastShadow = false
	else
		table.insert(missing, part.Name)
	end
	part.Name = piece
	part.Parent = model
end
for _, model in models do
	model:PivotTo(CFrame.identity)
end
folder.Parent = assets
kit:Destroy()
game:GetService("Selection"):Set({ folder })
return #folder:GetChildren() .. " models; unmapped: " .. table.concat(missing, ", ")
