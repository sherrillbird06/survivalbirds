-- Studio command-bar step after importing assets/export/Street_Kit.fbx (scale 0.01, Upload to
-- Roblox on): turns the imported model into ReplicatedStorage.Assets.StreetKit, one Model per
-- asset pivoted on its origin, each mesh's look from its <Asset>_<Mat> name, then selects the
-- folder for Save to File as assets/roblox/StreetKit.rbxm. Uses the benchmark street's PBR sets
-- (import_benchmark.luau) and the forest kit's (import_wild.luau), so the fill matches the city.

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

-- { color, normal?, rough?, tint? }
local SETS = {
	Concrete = { id("74604452018138"), id("98567479167935"), id("81892867619444") },
	Stone = { id("126679898283590"), id("70590114141890"), id("131595458569605") },
	Bark = { id("70597295114722"), id("103058714714463") },
	PaintDark = { id("81497962806014"), nil, id("101720573316304") },
	Detail = { id("93673836366026") },
	Plank = { id("126954650377061"), id("136210029812012"), id("77908881624151") },
	Picket = { id("126954650377061"), id("136210029812012"), id("77908881624151"), rgb(178, 170, 156) },
	Log = { id("120005836405984"), id("117247049060007"), id("90768985496826") },
	Rust = { id("79728466358360"), id("125983343998494"), id("140419001046457") },
	Char = { id("98376934880804"), id("137178256554592") },
	Tarp = { id("134000042768403"), id("118891075142722"), nil, rgb(118, 124, 96) },
	Canvas = { id("134000042768403"), id("118891075142722"), nil, rgb(64, 92, 124) },
	Sack = { id("134000042768403"), id("118891075142722"), nil, rgb(132, 124, 100) },
	Bedroll = { id("134000042768403"), id("118891075142722"), nil, rgb(74, 82, 58) },
	Upholstery = { id("75042980515911"), nil, nil, rgb(120, 86, 66) },
	Ticking = { id("75042980515911"), nil, nil, rgb(196, 188, 166) },
}
local ALPHA = {
	Foliage = id("136185084334591"),
	ChainLink = id("97028523472738"),
}
local PLAIN = {
	Dark = { M.Metal, rgb(24, 24, 26) },
	Interior = { M.Fabric, rgb(20, 19, 18) },
	Tyre = { mat("Rubber", M.SmoothPlastic), rgb(24, 24, 25) },
	Rim = { M.Metal, rgb(116, 112, 104) },
	Lens = { M.SmoothPlastic, rgb(30, 28, 26) },
	Signal = { M.Metal, rgb(138, 106, 32) },
	Hydrant = { M.Metal, rgb(142, 34, 28) },
	Chrome = { M.Metal, rgb(150, 152, 150) },
	Barb = { M.Metal, rgb(92, 90, 86) },
	Grip = { mat("Rubber", M.SmoothPlastic), rgb(30, 30, 32) },
	Bag = { M.Plastic, rgb(40, 42, 40) },
	Ash = { M.Sand, rgb(108, 106, 100) },
	Rope = { M.Fabric, rgb(96, 86, 66) },
	Cardboard = { mat("Cardboard", M.Fabric), rgb(166, 130, 88) },
	Tape = { M.SmoothPlastic, rgb(178, 152, 104) },
	Tuft = { M.Fabric, rgb(150, 144, 126) },
}
local SOLID = { -- meshes you can stand on; everything else uses the layout's colliders
}

local kit = workspace:FindFirstChild("Street_Kit")
assert(kit, "import assets/export/Street_Kit.fbx first")
local marker = kit:FindFirstChild("Origin_Marker", true) :: BasePart
local origin = marker.Position
local assets = game.ReplicatedStorage.Assets
local old = assets:FindFirstChild("StreetKit")
if old then
	old:Destroy()
end
local folder = Instance.new("Folder")
folder.Name = "StreetKit"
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
	part.CanCollide = SOLID[part.Name] == true
	part.CanQuery = false
	part.CanTouch = false
	part.Color = Color3.new(1, 1, 1)
	part.Material = M.Plastic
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
	elseif ALPHA[piece] then
		local look = Instance.new("SurfaceAppearance")
		look.ColorMap = ALPHA[piece]
		look.AlphaMode = Enum.AlphaMode.Transparency
		look.Parent = part
		part.CastShadow = false
		pcall(function()
			part.DoubleSided = true
		end)
	elseif PLAIN[piece] then
		part.Material = PLAIN[piece][1]
		part.Color = PLAIN[piece][2]
	elseif piece == "CarBody" then
		part.Material = M.Metal
		part.MaterialVariant = "AG_RustPaint"
		part.Color = rgb(96, 104, 112)
	elseif piece == "CarGlass" then
		part.Material = M.SmoothPlastic
		part.Color = rgb(120, 134, 138)
		part.Transparency = 0.6
		part.Reflectance = 0.3
		part.CastShadow = false
		part.CanQuery = true
		game:GetService("CollectionService"):AddTag(part, "GlassPane")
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
