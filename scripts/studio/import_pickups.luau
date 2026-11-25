-- Studio command bar, after inserting the uploaded Pickups_Kit model (assets/export/Pickups_Kit.fbx, an
-- Open Cloud Model upload, asset 71045137017050) into the workspace as PickupsKit: unlinks it, puts it
-- back at true size (the upload comes in scaled up and turned), makes one Model per item in
-- ReplicatedStorage.Assets.Pickups pivoted on its origin (resting on y = 0), names each part after
-- its look and dresses it. Nothing in the kit collides or casts a shadow worth keeping off. Then
-- serialize to assets/roblox/Pickups.rbxm.

local M = Enum.Material
local function rgb(r: number, g: number, b: number): Color3
	return Color3.fromRGB(r, g, b)
end
-- look = { material, colour, transparency?, reflectance? }. Soft goods are SmoothPlastic: at pickup
-- size Roblox's Fabric, Leather and Cardboard textures read as coarse knitting.
local LOOK: { [string]: { any } } = {
	Olive = { M.Metal, rgb(88, 92, 64) },
	OliveDark = { M.Metal, rgb(58, 62, 44) },
	Steel = { M.Metal, rgb(118, 120, 122) },
	Dark = { M.SmoothPlastic, rgb(30, 30, 32) },
	Brass = { M.Metal, rgb(172, 132, 66) },
	Copper = { M.Metal, rgb(164, 96, 58) },
	Gold = { M.Metal, rgb(200, 162, 78), 0, 0.1 },
	Silver = { M.Metal, rgb(176, 178, 182), 0, 0.1 },
	Tin = { M.SmoothPlastic, rgb(196, 194, 184), 0, 0.04 },
	Red = { M.SmoothPlastic, rgb(150, 40, 36) },
	Yellow = { M.SmoothPlastic, rgb(204, 166, 44) },
	Blue = { M.SmoothPlastic, rgb(52, 84, 136) },
	Cardboard = { M.SmoothPlastic, rgb(152, 122, 86) },
	Paper = { M.Plastic, rgb(212, 202, 178) },
	Canvas = { M.SmoothPlastic, rgb(112, 102, 78) },
	Cloth = { M.SmoothPlastic, rgb(74, 86, 100) },
	Rag = { M.SmoothPlastic, rgb(138, 126, 104) },
	Webbing = { M.SmoothPlastic, rgb(70, 72, 56) },
	Leather = { M.SmoothPlastic, rgb(92, 62, 40) },
	Rubber = { M.SmoothPlastic, rgb(32, 32, 34) },
	Wood = { M.Wood, rgb(124, 96, 64) },
	Rust = { M.CorrodedMetal, rgb(124, 72, 44) },
	GlassBrown = { M.Glass, rgb(96, 58, 30), 0.2 },
	GlassClear = { M.Glass, rgb(186, 204, 204), 0.45 },
	Cork = { M.SmoothPlastic, rgb(152, 112, 72) },
	Board = { M.SmoothPlastic, rgb(40, 92, 54) },
	Flesh = { M.SmoothPlastic, rgb(146, 120, 126), 0, 0.08 },
	Vein = { M.SmoothPlastic, rgb(92, 70, 92) },
	Membrane = { M.SmoothPlastic, rgb(112, 150, 150), 0.45, 0.1 },
	Glow = { M.Neon, rgb(40, 116, 106) },
	Chitin = { M.SmoothPlastic, rgb(60, 48, 40), 0, 0.08 },
	Ridge = { M.SmoothPlastic, rgb(112, 88, 62) },
	Bone = { M.SmoothPlastic, rgb(216, 206, 182) },
	Horn = { M.SmoothPlastic, rgb(52, 44, 38), 0, 0.05 },
	Tip = { M.SmoothPlastic, rgb(156, 146, 124) },
	Card = { M.SmoothPlastic, rgb(84, 92, 86) },
	Stamp = { M.SmoothPlastic, rgb(232, 222, 192) },
}

local kit = workspace:FindFirstChild("PickupsKit") :: Model
assert(kit, "insert the uploaded Pickups_Kit model as workspace.PickupsKit first")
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
local old = assets:FindFirstChild("Pickups")
if old then
	old:Destroy()
end
local folder = Instance.new("Folder")
folder.Name = "Pickups"
local models, missing = {}, {}
for _, part in kit:GetDescendants() do
	if not part:IsA("MeshPart") or part.Name:find("Origin") then
		continue
	end
	local clean = part.Name:gsub("%.%d+$", "") -- Blender's ".001" on a reused name
	local prop, piece = clean:match("^(%a+)%d*_(%a+)%d*$")
	local look = piece and LOOK[piece]
	if not look then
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
	part.CastShadow = true
	part.Material = look[1]
	part.Color = look[2]
	part.Transparency = look[3] or 0
	part.Reflectance = look[4] or 0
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
-- no PrimaryPart: a mesh part carries the upload's turn, and pivoting on it would tip the item over
kit:Destroy()
folder.Parent = assets
return #folder:GetChildren() .. " pickups; unmapped: " .. table.concat(missing, ", ")
