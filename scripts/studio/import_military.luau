-- Studio command bar, after inserting the uploaded Military_Kit model (assets/export/Military_Kit.fbx,
-- an Open Cloud Model upload) into the workspace as MilitaryKit: unlinks it, puts it back at true
-- size (the upload comes in scaled up and turned), makes one Model per piece in
-- ReplicatedStorage.Assets.Military pivoted on its origin, names each part after its look and
-- dresses it. Nothing in the kit collides: the walk-in buildings' colliders come from
-- Config/MilitaryLayout (MapService/Buildings), the rest from the code that places them
-- (Landmarks.contestedWall, Sites.extractions, BunkerService). Then serialize to
-- assets/roblox/Military.rbxm.

local M = Enum.Material
local function rgb(r: number, g: number, b: number): Color3
	return Color3.fromRGB(r, g, b)
end
local LOOK: { [string]: { any } } = {
	Concrete = { M.Concrete, rgb(118, 116, 108) },
	Plaster = { M.Plaster, rgb(170, 166, 150) },
	Clad = { M.Metal, rgb(92, 96, 80) },
	Board = { M.WoodPlanks, rgb(142, 126, 100) },
	Floorboard = { M.WoodPlanks, rgb(104, 88, 68) },
	Tin = { M.CorrodedMetal, rgb(116, 108, 96) },
	Rust = { M.CorrodedMetal, rgb(132, 96, 72) },
	Trim = { M.Metal, rgb(70, 74, 62) },
	Steel = { M.Metal, rgb(98, 102, 100) },
	Dark = { M.Metal, rgb(20, 20, 22) },
	Mattress = { M.Fabric, rgb(108, 104, 84) },
	Blanket = { M.Fabric, rgb(76, 84, 62) },
	Locker = { M.Metal, rgb(84, 92, 70) },
	Olive = { M.Metal, rgb(80, 88, 60) },
	Grey = { M.Metal, rgb(104, 108, 106) },
	White = { M.Metal, rgb(196, 196, 186) },
	Red = { M.Metal, rgb(150, 44, 40) },
	Wood = { M.WoodPlanks, rgb(124, 100, 72) },
	WoodDark = { M.Wood, rgb(82, 66, 50) },
	Stain = { M.Concrete, rgb(78, 80, 74) },
	Grime = { M.Concrete, rgb(98, 92, 80) },
	Joint = { M.Concrete, rgb(60, 60, 58) },
	Sandbag = { M.Fabric, rgb(138, 122, 94) },
	Radio = { M.Metal, rgb(64, 70, 56) },
	Map = { M.SmoothPlastic, rgb(182, 172, 140) },
	Filing = { M.Metal, rgb(112, 116, 108) },
	Wire = { M.Metal, rgb(120, 122, 120) },
	Mesh = { M.Metal, rgb(84, 84, 78) },
	Liner = { M.Fabric, rgb(118, 104, 78) },
	Earth = { M.Ground, rgb(96, 86, 68) },
	Ash = { M.Sand, rgb(110, 106, 98) },
	Rebar = { M.CorrodedMetal, rgb(112, 82, 62) },
	Sign = { M.Metal, rgb(46, 60, 46) },
	Hazard = { M.SmoothPlastic, rgb(200, 158, 40) },
	PaintWhite = { M.SmoothPlastic, rgb(206, 204, 194) },
	FloorPaint = { M.Concrete, rgb(96, 100, 92) },
	Band = { M.SmoothPlastic, rgb(78, 84, 56) },
	Cable = { M.SmoothPlastic, rgb(30, 30, 32) },
	Rubber = { M.SmoothPlastic, rgb(34, 34, 36) },
	Stencil = { M.SmoothPlastic, rgb(214, 206, 176) },
	Paper = { M.SmoothPlastic, rgb(206, 200, 184) },
	Lamp = { M.Neon, rgb(255, 236, 196) },
	LampRed = { M.Neon, rgb(255, 60, 40) },
	LampDead = { M.SmoothPlastic, rgb(66, 68, 66) },
}
local GLASS = { "rbxassetid://122533582860458", "rbxassetid://112250663497589" }
local NO_SHADOW =
	{ Stain = true, Grime = true, Joint = true, Ash = true, Paper = true, Hazard = true, PaintWhite = true }

local kit = workspace:FindFirstChild("MilitaryKit") :: Model
assert(kit, "insert the uploaded Military_Kit model as workspace.MilitaryKit first")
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
local old = assets:FindFirstChild("Military")
if old then
	old:Destroy()
end
local folder = Instance.new("Folder")
folder.Name = "Military"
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
	part.CastShadow = not NO_SHADOW[piece]
	part.Color = Color3.new(1, 1, 1)
	local look = LOOK[piece]
	if look then
		part.Material = look[1]
		part.Color = look[2]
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
