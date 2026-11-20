-- Studio command bar, after inserting the uploaded Landmark_Kit model (assets/export/Landmark_Kit.fbx,
-- an Open Cloud Model upload) into the workspace as LandmarkKit: unlinks it, puts it back at true
-- size (the upload comes in scaled up and turned), makes one Model per piece in
-- ReplicatedStorage.Assets.Landmarks pivoted on its origin, names each part after its look and
-- dresses it. Nothing in the kit collides: each piece skins a greybox part that stays as its
-- invisible collider (MapService/Landmarks, Regions, Sites). Then serialize to
-- assets/roblox/Landmarks.rbxm.

local M = Enum.Material
local function rgb(r: number, g: number, b: number): Color3
	return Color3.fromRGB(r, g, b)
end
local LOOK: { [string]: { Enum.Material | Color3 | number } } = {
	Concrete = { M.Concrete, rgb(146, 142, 134) },
	Slab = { M.Concrete, rgb(124, 120, 114) },
	Joint = { M.Concrete, rgb(92, 90, 86) },
	Stain = { M.Concrete, rgb(78, 80, 74) },
	Dark = { M.Metal, rgb(22, 22, 24) },
	Steel = { M.Metal, rgb(112, 114, 114) },
	Grate = { M.DiamondPlate, rgb(104, 104, 100) },
	Rebar = { M.CorrodedMetal, rgb(112, 82, 62) },
	Rust = { M.CorrodedMetal, rgb(136, 104, 82) },
	Tank = { M.Metal, rgb(170, 166, 154) },
	Tin = { M.CorrodedMetal, rgb(118, 104, 90) },
	Seat = { M.SmoothPlastic, rgb(116, 52, 46) },
	Timber = { M.Wood, rgb(96, 82, 66) },
	Sandbag = { M.Fabric, rgb(138, 122, 94) },
	Lamp = { M.SmoothPlastic, rgb(196, 192, 168) },
	LampDead = { M.SmoothPlastic, rgb(66, 68, 66) },
}
local GLASS = { "rbxassetid://122533582860458", "rbxassetid://112250663497589" }

local kit = workspace:FindFirstChild("LandmarkKit") :: Model
assert(kit, "insert the uploaded Landmark_Kit model as workspace.LandmarkKit first")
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
local old = assets:FindFirstChild("Landmarks")
if old then
	old:Destroy()
end
local folder = Instance.new("Folder")
folder.Name = "Landmarks"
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
	part.Color = Color3.new(1, 1, 1)
	local look = LOOK[piece]
	if look then
		part.Material = look[1] :: Enum.Material
		part.Color = look[2] :: Color3
	elseif piece == "Glass" then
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
