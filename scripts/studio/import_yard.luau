-- Studio command bar, after inserting the uploaded Yard_Kit model (assets/export/Yard_Kit.fbx,
-- an Open Cloud Model upload) into the workspace as YardKit: unlinks it, puts it back at true size
-- (the upload comes in scaled up and turned), makes one Model per prop in
-- ReplicatedStorage.Assets.Yard pivoted on its foot, names each part after its look and dresses
-- it, and gives the big pieces box collision. Then Save to File as assets/roblox/Yard.rbxm.

local M = Enum.Material
local function rgb(r: number, g: number, b: number): Color3
	return Color3.fromRGB(r, g, b)
end
local LOOK: { [string]: { Enum.Material | Color3 | number } } = {
	Plank = { M.WoodPlanks, rgb(122, 110, 94) },
	Felt = { M.RoofShingles, rgb(56, 56, 58) },
	Wood = { M.Wood, rgb(104, 88, 70) },
	Concrete = { M.Concrete, rgb(150, 146, 138) },
	Paving = { M.Concrete, rgb(132, 128, 120) },
	Steel = { M.Metal, rgb(150, 152, 150) },
	Rust = { M.CorrodedMetal, rgb(138, 108, 86) },
	Rope = { M.SmoothPlastic, rgb(176, 168, 150) },
	ClothA = { M.SmoothPlastic, rgb(196, 190, 174) },
	ClothB = { M.SmoothPlastic, rgb(118, 128, 142) },
	ClothC = { M.SmoothPlastic, rgb(156, 112, 98) },
	Rubber = { M.SmoothPlastic, rgb(40, 40, 42) },
	PoolWall = { M.SmoothPlastic, rgb(112, 128, 138) },
	PoolWater = { M.SmoothPlastic, rgb(58, 68, 48), 0.2 },
	HedgeCore = { M.Grass, rgb(50, 62, 38) },
	BikePaint = { M.SmoothPlastic, rgb(150, 62, 52) },
	BinBody = { M.SmoothPlastic, rgb(62, 64, 62) },
	Dark = { M.Metal, rgb(24, 24, 26) },
	SignRed = { M.SmoothPlastic, rgb(148, 42, 38) },
	SignWhite = { M.SmoothPlastic, rgb(204, 202, 194) },
	Puddle = { M.SmoothPlastic, rgb(40, 44, 48), 0.35 },
	Paper = { M.SmoothPlastic, rgb(206, 200, 184) },
}
local GLASS = { "rbxassetid://122533582860458", "rbxassetid://112250663497589" }
local LEAF = "rbxassetid://131169273132381"
local SOLID = {
	YardShed = true,
	YardHedge = true,
	YardPool = true,
	YardKennel = true,
	YardBin = true,
	CrowdBarrier = true,
}
local NO_SHADOW = { Puddle = true, Paper = true }

local kit = workspace:FindFirstChild("YardKit") :: Model
assert(kit, "insert the uploaded Yard_Kit model as workspace.YardKit first")
for _, d in kit:GetDescendants() do
	if d:IsA("PackageLink") then
		d:Destroy()
	end
end
local marker, any
for _, part in kit:GetDescendants() do
	if part:IsA("MeshPart") then
		any = any or part
		if part.Name:find("Origin") then
			marker = part
		end
	end
end
kit.WorldPivot = CFrame.new(marker.Position)
kit:ScaleTo(kit:GetScale() * 0.2 / marker.Size.X)
kit:PivotTo(CFrame.new(marker.Position) * any.CFrame.Rotation:Inverse())
kit.WorldPivot = CFrame.new(marker.Position)
kit:PivotTo(CFrame.identity)

local assets = game.ReplicatedStorage:FindFirstChild("Assets") or Instance.new("Folder")
assets.Name = "Assets"
assets.Parent = game.ReplicatedStorage
local old = assets:FindFirstChild("Yard")
if old then
	old:Destroy()
end
local folder = Instance.new("Folder")
folder.Name = "Yard"
local models, missing = {}, {}
for _, part in kit:GetDescendants() do
	if not part:IsA("MeshPart") or part.Name:find("Origin") then
		continue
	end
	local prop, piece = part.Name:match("^(%a+)%d*_(%w+)$")
	if not prop then
		table.insert(missing, part.Name)
		continue
	end
	for _, c in part:GetChildren() do
		c:Destroy()
	end
	part.TextureID = ""
	part.Anchored = true
	part.CanTouch = false
	part.Color = Color3.new(1, 1, 1)
	part.CastShadow = not NO_SHADOW[piece]
	local look = LOOK[piece]
	if look then
		part.Material = look[1] :: Enum.Material
		part.Color = look[2] :: Color3
		part.Reflectance = (look[3] :: number?) or 0
	elseif piece == "Glass" or piece == "IvyLeaf" then
		local s = Instance.new("SurfaceAppearance")
		s.ColorMap = if piece == "Glass" then GLASS[1] else LEAF
		if piece == "Glass" then
			s.RoughnessMap = GLASS[2]
			s.AlphaMode = Enum.AlphaMode.Transparency
			part.Transparency = 0.02
		end
		s.Parent = part
	else
		table.insert(missing, part.Name)
	end
	local solid = SOLID[prop] == true and piece ~= "IvyLeaf"
	part.CanCollide = solid
	part.CanQuery = solid
	pcall(function()
		part.CollisionFidelity = Enum.CollisionFidelity.Box
	end)
	local model = models[prop]
	if not model then
		model = Instance.new("Model")
		model.Name = prop
		model.WorldPivot = CFrame.identity
		model.Parent = folder
		models[prop] = model
	end
	part.Name = piece
	part.Parent = model
end
kit:Destroy()
folder.Parent = assets
game:GetService("Selection"):Set({ folder })
return #folder:GetChildren() .. " props; unmapped: " .. table.concat(missing, ", ")
