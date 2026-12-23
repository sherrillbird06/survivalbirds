-- Studio command-bar step after importing assets/export/Flora_Kit.fbx (scale 0.01, Upload to
-- Roblox on): turns the imported model into ReplicatedStorage.Assets.Flora, one Model per plant
-- pivoted on its root, then selects the folder for Save to File as assets/roblox/Flora.rbxm.
-- Leaves and blades are one-sided geometry drawn from both sides (DoubleSided); nothing uses alpha.

local M = Enum.Material
local function rgb(r: number, g: number, b: number): Color3
	return Color3.fromRGB(r, g, b)
end
local function id(n: string): string
	return "rbxassetid://" .. n
end

local LEAF = { id("110429257931626"), id("78597099623925") }
local BLADE = { id("121195546538598") }
local BARK = { id("70597295114722"), id("103058714714463") }
-- { maps, tint, double-sided }
local SETS = {
	Blade = { BLADE, rgb(255, 255, 255), true },
	BladeDry = { BLADE, rgb(214, 196, 140), true },
	Leaf = { LEAF, rgb(214, 218, 196), true },
	LeafDark = { LEAF, rgb(150, 160, 136), true },
	Bark = { BARK, nil, false },
}
local PLAIN = {
	Stem = { M.Plastic, rgb(86, 104, 52) },
	StemRed = { M.Plastic, rgb(112, 64, 44) },
	Twig = { M.Wood, rgb(78, 64, 50) },
	Seed = { M.Plastic, rgb(178, 162, 108) },
	SeedRust = { M.Plastic, rgb(132, 66, 36) },
	Bulb = { M.Plastic, rgb(86, 106, 54) },
	Bloom = { M.Plastic, rgb(128, 72, 140) },
	BloomWhite = { M.Plastic, rgb(228, 226, 214) },
	Spine = { M.Plastic, rgb(196, 192, 166) },
	Cattail = { M.Plastic, rgb(84, 58, 38) },
}
local SHADOWS = {
	BushA = true,
	BushB = true,
	BushLow = true,
	Sapling = true,
	Reeds = true,
	Parsley = true,
	Nettle = true,
}

local kit = workspace:FindFirstChild("Flora_Kit")
assert(kit, "import assets/export/Flora_Kit.fbx first")
local marker = kit:FindFirstChild("Origin_Marker", true) :: BasePart
local origin = marker.Position
local assets = game.ReplicatedStorage.Assets
local old = assets:FindFirstChild("Flora")
if old then
	old:Destroy()
end
local folder = Instance.new("Folder")
folder.Name = "Flora"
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
	part.CastShadow = SHADOWS[asset] == true
	local set = SETS[piece]
	if set then
		local look = Instance.new("SurfaceAppearance")
		look.ColorMap = set[1][1]
		if set[1][2] then
			look.NormalMap = set[1][2]
		end
		if set[2] then
			look.Color = set[2]
		end
		look.Parent = part
		if set[3] then
			pcall(function()
				part.DoubleSided = true
			end)
		end
	elseif PLAIN[piece] then
		part.Material = PLAIN[piece][1]
		part.Color = PLAIN[piece][2]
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
return #folder:GetChildren() .. " plants; unmapped: " .. table.concat(missing, ", ")
