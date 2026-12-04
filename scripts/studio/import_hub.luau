-- Studio command bar, after inserting the uploaded Hub_Kit model (assets/export/Hub_Kit.fbx, an Open
-- Cloud Model upload) into the workspace as HubKit: unlinks it, puts it back at true size (the
-- upload comes in scaled up and turned), makes one Model per piece in ReplicatedStorage.Assets.Hub
-- pivoted on its origin, names each part after its look and dresses it. Nothing in the kit
-- collides: HubService's greybox stays as the Undercroft's colliders and Sites.haven adds Haven's.
-- Then serialize to assets/roblox/Hub.rbxm.

local M = Enum.Material
local function rgb(r: number, g: number, b: number): Color3
	return Color3.fromRGB(r, g, b)
end
-- { material, colour, transparency?, reflectance? }
local LOOK: { [string]: { any } } = {
	Vault = { M.Concrete, rgb(112, 110, 104) },
	Tile = { M.CeramicTiles, rgb(212, 202, 176) },
	Dado = { M.CeramicTiles, rgb(74, 64, 54) },
	Lining = { M.CeramicTiles, rgb(176, 170, 152) },
	Ochre = { M.Plastic, rgb(190, 138, 56) },
	Plinth = { M.Slate, rgb(46, 46, 48) },
	Tactile = { M.DiamondPlate, rgb(204, 166, 52) },
	Iron = { M.Metal, rgb(44, 52, 48) },
	Sash = { M.SmoothPlastic, rgb(176, 178, 166) },
	WindowLit = { M.Neon, rgb(150, 104, 56) },
	Valance = { M.Metal, rgb(58, 70, 62) },
	ClockFace = { M.SmoothPlastic, rgb(232, 230, 220) },
	HourHand = { M.SmoothPlastic, rgb(20, 20, 22) },
	MinuteHand = { M.SmoothPlastic, rgb(20, 20, 22) },
	PostBlue = { M.Metal, rgb(36, 56, 92) },
	ShadeGreen = { M.Metal, rgb(40, 68, 54) },
	ChainLink = { M.Metal, rgb(130, 132, 128) },
	Earth = { M.Ground, rgb(74, 62, 50) },
	Rubble = { M.Slate, rgb(96, 92, 86) },
	Livery = { M.CeramicTiles, rgb(110, 46, 40) },
	Plaster = { M.Plaster, rgb(150, 144, 130) },
	Enamel = { M.SmoothPlastic, rgb(34, 44, 70) },
	Trim = { M.Metal, rgb(120, 112, 90) },
	Grime = { M.Concrete, rgb(60, 56, 50), 0.55 },
	Cable = { M.SmoothPlastic, rgb(28, 28, 30) },
	Steel = { M.Metal, rgb(98, 102, 100) },
	PlatformTile = { M.CeramicTiles, rgb(150, 142, 128) },
	EdgeTile = { M.CeramicTiles, rgb(118, 112, 104) },
	SafetyLine = { M.SmoothPlastic, rgb(190, 160, 60) },
	EdgeFace = { M.CeramicTiles, rgb(90, 86, 80) },
	Ballast = { M.Pebble, rgb(92, 88, 82) },
	Sleeper = { M.Wood, rgb(70, 56, 44) },
	Rail = { M.Metal, rgb(110, 104, 98) },
	Tin = { M.CorrodedMetal, rgb(120, 112, 100) },
	TinBlue = { M.CorrodedMetal, rgb(84, 104, 120) },
	TinRed = { M.CorrodedMetal, rgb(140, 74, 60) },
	TinTop = { M.CorrodedMetal, rgb(130, 124, 112) },
	Rust = { M.CorrodedMetal, rgb(132, 92, 66) },
	Timber = { M.Wood, rgb(98, 80, 62) },
	Sandbag = { M.Fabric, rgb(138, 122, 94) },
	Board = { M.WoodPlanks, rgb(120, 100, 76) },
	Plank = { M.WoodPlanks, rgb(116, 96, 72) },
	Wood = { M.WoodPlanks, rgb(124, 100, 72) },
	WoodDark = { M.Wood, rgb(82, 66, 50) },
	Crate = { M.WoodPlanks, rgb(124, 100, 72) },
	Wire = { M.Metal, rgb(80, 80, 78) },
	StepTread = { M.Concrete, rgb(104, 100, 94) },
	Nosing = { M.Metal, rgb(130, 126, 110) },
	PaintWhite = { M.SmoothPlastic, rgb(206, 204, 194) },
	Dark = { M.SmoothPlastic, rgb(16, 16, 18) },
	FloorPlate = { M.DiamondPlate, rgb(90, 92, 90) },
	CarBody = { M.Metal, rgb(100, 112, 118) },
	CarStripe = { M.SmoothPlastic, rgb(150, 60, 44) },
	CarDoor = { M.Metal, rgb(90, 100, 106) },
	CarRoof = { M.CorrodedMetal, rgb(106, 100, 94) },
	Curtain = { M.Fabric, rgb(130, 70, 60) },
	Curtain2 = { M.Fabric, rgb(96, 104, 120) },
	Mattress = { M.Fabric, rgb(130, 120, 100) },
	Blanket = { M.Fabric, rgb(88, 96, 72) },
	Blanket2 = { M.Fabric, rgb(120, 80, 60) },
	Cloth = { M.Fabric, rgb(150, 140, 120) },
	Cloth2 = { M.Fabric, rgb(110, 120, 140) },
	Cloth3 = { M.Fabric, rgb(160, 110, 100) },
	Canvas = { M.Fabric, rgb(140, 128, 100) },
	Tarp = { M.Fabric, rgb(70, 96, 110) },
	Olive = { M.Metal, rgb(80, 88, 60) },
	White = { M.Metal, rgb(196, 196, 186) },
	Red = { M.SmoothPlastic, rgb(150, 44, 40) },
	Cardboard = { M.Cardboard, rgb(160, 130, 90) },
	Radio = { M.Metal, rgb(64, 70, 56) },
	Brass = { M.Metal, rgb(170, 140, 70) },
	Copper = { M.Metal, rgb(184, 110, 70) },
	Ledger = { M.Leather, rgb(90, 50, 36) },
	Hazard = { M.SmoothPlastic, rgb(200, 158, 40) },
	Locker = { M.Metal, rgb(84, 96, 90) },
	Stencil = { M.SmoothPlastic, rgb(214, 206, 176) },
	Mirror = { M.Glass, rgb(180, 190, 196), 0, 0.3 },
	Bottle = { M.Glass, rgb(90, 120, 90), 0.3 },
	Bottle2 = { M.Glass, rgb(140, 100, 60), 0.3 },
	Brick = { M.Brick, rgb(140, 80, 60) },
	Map = { M.SmoothPlastic, rgb(182, 172, 140) },
	Paper = { M.SmoothPlastic, rgb(206, 200, 184) },
	DrawA = { M.SmoothPlastic, rgb(220, 80, 60) },
	DrawB = { M.SmoothPlastic, rgb(70, 120, 200) },
	DrawC = { M.SmoothPlastic, rgb(240, 200, 60) },
	Ember = { M.Neon, rgb(255, 120, 40) },
	Lamp = { M.Neon, rgb(255, 214, 150) },
}
local GLASS = { "rbxassetid://122533582860458", "rbxassetid://112250663497589" }
-- the benchmark street's PBR sets (scripts/studio/import_benchmark.luau): { colour, normal, roughness }
local SETS: { [string]: { string } } = {
	BrickRed = { "135160936340803", "92400290323630", "77501743554354" },
	BrickBrown = { "136624948095390", "115492242129887", "85578680997916" },
	Stone = { "126679898283590", "70590114141890", "131595458569605" },
	Concrete = { "74604452018138", "98567479167935", "81892867619444" },
}
local GLASSY = { CarGlass = true, Glass = true }
local NO_SHADOW = {
	Glass = true,
	CarGlass = true,
	WindowLit = true,
	Grime = true,
	SafetyLine = true,
	Paper = true,
	PaintWhite = true,
	DrawA = true,
	DrawB = true,
	DrawC = true,
	Ember = true,
	Lamp = true,
}

local kit = workspace:FindFirstChild("HubKit") :: Model
assert(kit, "insert the uploaded Hub_Kit model as workspace.HubKit first")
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
local old = assets:FindFirstChild("Hub")
if old then
	old:Destroy()
end
local folder = Instance.new("Folder")
folder.Name = "Hub"
local models, missing = {}, {}
for _, part in kit:GetDescendants() do
	if not part:IsA("MeshPart") or part.Name:find("Origin") then
		continue
	end
	local prop, piece = part.Name:match("^(%a+)%d*_(%a+%d?)%d*$")
	if not prop then
		table.insert(missing, part.Name)
		continue
	end
	if LOOK[piece] == nil and SETS[piece] == nil and not GLASSY[piece] then
		piece = piece:gsub("%d+$", "")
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
		part.Transparency = look[3] or 0
		part.Reflectance = look[4] or 0
	elseif SETS[piece] then
		local set = SETS[piece]
		part.Material = M.Plastic
		local s = Instance.new("SurfaceAppearance")
		s.ColorMap = "rbxassetid://" .. set[1]
		s.NormalMap = "rbxassetid://" .. set[2]
		s.RoughnessMap = "rbxassetid://" .. set[3]
		s.Parent = part
	elseif GLASSY[piece] then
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
