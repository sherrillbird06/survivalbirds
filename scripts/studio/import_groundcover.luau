-- Studio command-bar step after importing assets/export/Groundcover_Kit.fbx (scale 0.01, Upload to
-- Roblox on): makes ReplicatedStorage.Assets.Groundcover, one Model per plant pivoted on its root,
-- then selects the folder for Save to File as assets/roblox/Groundcover.rbxm. Every card is
-- alpha-cut and drawn from both sides; textures from assets/textures/build_groundcover_tex.py.

local function id(n: string): string
	return "rbxassetid://" .. n
end
local ALPHA = {
	Frond = id("77189544003200"),
	Blades = id("127922532284457"),
	Flowers = id("105616236265561"),
	Umbel = id("123660395297995"),
	Leaves = id("114894292522348"),
	Clover = id("75728778146637"),
}

local kit = workspace:FindFirstChild("Groundcover_Kit")
assert(kit, "import assets/export/Groundcover_Kit.fbx first")
local marker = kit:FindFirstChild("Origin_Marker", true) :: BasePart
local origin = marker.Position
local assets = game.ReplicatedStorage.Assets
local old = assets:FindFirstChild("Groundcover")
if old then
	old:Destroy()
end
local folder = Instance.new("Folder")
folder.Name = "Groundcover"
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
	part.CastShadow = false
	part.Color = Color3.new(1, 1, 1)
	part.Material = Enum.Material.Plastic
	if ALPHA[piece] then
		local look = Instance.new("SurfaceAppearance")
		look.ColorMap = ALPHA[piece]
		look.AlphaMode = Enum.AlphaMode.Transparency
		look.Parent = part
		pcall(function()
			part.DoubleSided = true
		end)
	elseif piece == "Stem" then
		part.Color = Color3.fromRGB(76, 100, 46)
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
