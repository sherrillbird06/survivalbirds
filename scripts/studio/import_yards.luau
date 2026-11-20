-- Studio command bar, after inserting the uploaded Yards_Kit model (assets/export/Yards_Kit.fbx, an
-- Open Cloud Model upload) into the workspace as YardsKit: unlinks it, puts it back at true size
-- (the upload comes in scaled up and turned), makes one Model per piece in
-- ReplicatedStorage.Assets.Yards pivoted on its origin, names each part after its look and dresses
-- it. Nothing in the kit collides: Regions keeps its greybox as the colliders or adds them. Then
-- serialize to assets/roblox/Yards.rbxm.

local M = Enum.Material
local function rgb(r: number, g: number, b: number): Color3
	return Color3.fromRGB(r, g, b)
end
local LOOK: { [string]: { any } } = {
	Steel = { M.Metal, rgb(96, 98, 96) },
	Dark = { M.SmoothPlastic, rgb(22, 22, 24) },
	Wheel = { M.Metal, rgb(70, 66, 62) },
	Paint = { M.Metal, rgb(104, 62, 50) },
	Rust = { M.CorrodedMetal, rgb(132, 96, 72) },
	Roof = { M.Metal, rgb(86, 84, 80) },
	Tank = { M.Metal, rgb(78, 82, 84) },
	Grate = { M.DiamondPlate, rgb(100, 100, 96) },
	Deck = { M.WoodPlanks, rgb(98, 82, 64) },
	Ballast = { M.Pebble, rgb(92, 88, 82) },
	Sleeper = { M.Wood, rgb(66, 52, 40) },
	Rail = { M.Metal, rgb(108, 102, 96) },
	Clad = { M.Metal, rgb(108, 110, 104) },
	Concrete = { M.Concrete, rgb(118, 116, 108) },
	Timber = { M.Wood, rgb(92, 78, 62) },
	Lever = { M.SmoothPlastic, rgb(150, 44, 40) },
	Board = { M.SmoothPlastic, rgb(46, 60, 46) },
	CranePaint = { M.Metal, rgb(170, 130, 40) },
	Wire = { M.Metal, rgb(60, 60, 58) },
	Iron = { M.Metal, rgb(60, 62, 62) },
	Rubber = { M.SmoothPlastic, rgb(30, 30, 32) },
	Stain = { M.Concrete, rgb(70, 72, 66) },
}
local GLASS = { "rbxassetid://122533582860458", "rbxassetid://112250663497589" }

local kit = workspace:FindFirstChild("YardsKit") :: Model
assert(kit, "insert the uploaded Yards_Kit model as workspace.YardsKit first")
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
local old = assets:FindFirstChild("Yards")
if old then
	old:Destroy()
end
local folder = Instance.new("Folder")
folder.Name = "Yards"
local models, missing = {}, {}
for _, part in kit:GetDescendants() do
	if not part:IsA("MeshPart") or part.Name:find("Origin") then
		continue
	end
	local prop, piece = part.Name:match("^(%a+)%d*_(%a+)%d*$")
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
	part.CanCollide = false
	part.CanQuery = false
	part.CastShadow = piece ~= "Stain"
	part.Color = Color3.new(1, 1, 1)
	local look = LOOK[piece]
	if look then
		part.Material = look[1]
		part.Color = look[2]
	elseif piece == "Glazing" then
		local s = Instance.new("SurfaceAppearance")
		s.ColorMap = GLASS[1]
		s.RoughnessMap = GLASS[2]
		s.AlphaMode = Enum.AlphaMode.Transparency
		s.Parent = part
		part.Transparency = 0.02
	else
		table.insert(missing, part.Name)
	end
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
return #folder:GetChildren() .. " pieces; unmapped: " .. table.concat(missing, ", ")
