-- Studio command-bar step after importing assets/export/Town_Kit.fbx (scale 0.01, Upload to
-- Roblox on): makes ReplicatedStorage.Assets.Town, one Model per house (and per fence piece)
-- pivoted on its origin, each mesh's look from its <Asset>_<Mat> name: built-in materials for the
-- walls, trim, roofs, floors, rooms and furniture; the benchmark's glass, cloth and boards; alpha
-- ivy, grass and grime outside; decay on the inside walls, clutter on the floors and pictures.
-- Then selects the folder for Save to File as assets/roblox/Town.rbxm.

local M = Enum.Material
local function rgb(r: number, g: number, b: number): Color3
	return Color3.fromRGB(r, g, b)
end
local function id(n: string): string
	return "rbxassetid://" .. n
end

-- { built-in material, colour }: the engine's own PBR materials read cleanest on these meshes; the
-- generated variants smeared and went glossy. Grime comes from the house's own alpha layer.
local VARIANT = {
	Render = { M.Plaster, rgb(214, 210, 200) },
	Clapboard = { M.WoodPlanks, rgb(176, 182, 172) },
	Trim = { M.Wood, rgb(196, 190, 176) },
	Door = { M.Wood, rgb(84, 64, 50) },
	Shingles = { M.RoofShingles, rgb(84, 82, 80) },
	Concrete = { M.Concrete, rgb(140, 136, 128) },
	-- inside
	WallA = { M.Plaster, rgb(126, 128, 112) },
	WallB = { M.Plaster, rgb(146, 132, 120) },
	Ceiling = { M.Plaster, rgb(182, 178, 168) },
	Floor = { M.WoodPlanks, rgb(112, 88, 66) },
	Stair = { M.WoodPlanks, rgb(92, 70, 52) },
	Furn = { M.Wood, rgb(88, 64, 46) },
	FurnLight = { M.Wood, rgb(146, 120, 90) },
	Fabric = { M.Leather, rgb(150, 128, 104) },
	FabricB = { M.Leather, rgb(118, 130, 134) },
	Mattress = { M.Fabric, rgb(166, 156, 136) },
	Blanket = { M.Fabric, rgb(112, 96, 110) },
	Carpet = { M.Carpet, rgb(112, 66, 56) },
	Box = { M.Cardboard, rgb(156, 124, 88) },
	Tape = { M.SmoothPlastic, rgb(178, 152, 112) },
	Paper = { M.SmoothPlastic, rgb(206, 200, 184) },
	Cabinet = { M.Wood, rgb(138, 148, 126) },
	Worktop = { M.Marble, rgb(176, 172, 162) },
	Steel = { M.Metal, rgb(150, 152, 150) },
	Appliance = { M.SmoothPlastic, rgb(196, 192, 180) },
	Ceramic = { M.SmoothPlastic, rgb(214, 210, 200) },
	BookA = { M.Fabric, rgb(112, 44, 38) },
	BookB = { M.Fabric, rgb(42, 60, 86) },
	BookC = { M.Fabric, rgb(88, 92, 54) },
	Screen = { M.Glass, rgb(22, 26, 26) },
	Beam = { M.Wood, rgb(74, 60, 46) },
	Radiator = { M.Metal, rgb(190, 186, 176) },
	Hearth = { M.Slate, rgb(70, 68, 64) },
	Mantel = { M.Marble, rgb(196, 190, 178) },
	Shade = { M.Fabric, rgb(176, 160, 120) },
	-- fences
	Picket = { M.Wood, rgb(200, 196, 184) },
	Post = { M.Wood, rgb(120, 112, 100) },
	Board = { M.WoodPlanks, rgb(126, 116, 100) },
}
-- { color, normal?, rough?, alpha?, double-sided? }
local SURFACE = {
	Glass = { id("122533582860458"), nil, id("112250663497589"), true, false },
	Cloth = { id("75042980515911"), nil, nil, false, true },
	PaintWhite = { id("119485372753408"), nil, id("87173788226010"), false, false },
	Detail = { id("93673836366026"), nil, nil, false, false },
	Ivy = { id("75284421028372"), nil, nil, true, true },
	Grime = { id("125254622899159"), nil, nil, true, false },
	Decay = { id("76801139277842"), nil, nil, true, false },
	Clutter = { id("106221556220002"), nil, nil, true, false },
	Picture = { id("108564350217553"), nil, nil, false, false },
	Blades = { id("127922532284457"), nil, nil, true, true },
}
local PLAIN = {
	Gutter = { M.Metal, rgb(52, 52, 50) },
	Room = { M.SmoothPlastic, rgb(24, 24, 26) },
	Dark = { M.Metal, rgb(24, 24, 26) },
	Vine = { M.Wood, rgb(70, 56, 42) },
}
local NO_SHADOW = { Glass = true, Grime = true, Decay = true, Clutter = true, Picture = true }

local kit = workspace:FindFirstChild("Town_Kit")
assert(kit, "import assets/export/Town_Kit.fbx first")
local marker = kit:FindFirstChild("Origin_Marker", true) :: BasePart
local origin = marker.Position
local assets = game.ReplicatedStorage.Assets
local old = assets:FindFirstChild("Town")
if old then
	old:Destroy()
end
local folder = Instance.new("Folder")
folder.Name = "Town"
local models = {}
local missing = {}
for _, part in kit:GetDescendants() do
	if not part:IsA("MeshPart") or part == marker then
		continue
	end
	local asset, piece = part.Name:match("^(%a+)%d*_(%w+)$")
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
	local variant, surface, plain = VARIANT[piece], SURFACE[piece], PLAIN[piece]
	if variant then
		part.Material = variant[1]
		part.Color = variant[2]
	elseif surface then
		local look = Instance.new("SurfaceAppearance")
		look.ColorMap = surface[1]
		if surface[2] then
			look.NormalMap = surface[2]
		end
		if surface[3] then
			look.RoughnessMap = surface[3]
		end
		if surface[4] then
			look.AlphaMode = Enum.AlphaMode.Transparency
		end
		look.Parent = part
		if surface[5] then
			pcall(function()
				part.DoubleSided = true
			end)
		end
		part.CastShadow = not NO_SHADOW[piece]
	elseif plain then
		part.Material = plain[1]
		part.Color = plain[2]
		part.CastShadow = piece ~= "Room"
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
