-- Studio command-bar step after importing assets/export/City_Dressing.fbx (scale 0.01, Upload to
-- Roblox on): makes ReplicatedStorage.Assets.CityDressing, one Model per piece pivoted on the
-- origin: alpha ivy and vines, galvanised steel barriers, the skybridge in the benchmark's
-- concrete, steel and glass. Save it as assets/roblox/CityDressing.rbxm.

local function id(n: string): string
	return "rbxassetid://" .. n
end
local SURFACE = {
	-- { color, normal?, rough?, alpha?, double-sided? }
	Ivy = { id("75284421028372"), nil, nil, true, true },
	Concrete = { id("74604452018138"), id("98567479167935"), id("81892867619444"), false, false },
	PaintDark = { id("81497962806014"), nil, id("101720573316304"), false, false },
	Glass = { id("122533582860458"), nil, id("112250663497589"), true, false },
}
local PLAIN = {
	Vine = { Enum.Material.Wood, Color3.fromRGB(70, 56, 42) },
	Steel = { Enum.Material.Metal, Color3.fromRGB(150, 152, 146) },
	Floor = { Enum.Material.Concrete, Color3.fromRGB(120, 116, 108) },
	Room = { Enum.Material.SmoothPlastic, Color3.fromRGB(26, 26, 28) },
}

local kit = workspace:FindFirstChild("City_Dressing")
assert(kit, "import assets/export/City_Dressing.fbx first")
local marker = kit:FindFirstChild("Origin_Marker", true) :: BasePart
local origin = marker.Position
local assets = game.ReplicatedStorage.Assets
local old = assets:FindFirstChild("CityDressing")
if old then
	old:Destroy()
end
local folder = Instance.new("Folder")
folder.Name = "CityDressing"
local models = {}
local missing = {}
for _, part in kit:GetDescendants() do
	if not part:IsA("MeshPart") or part == marker then
		continue
	end
	local asset, mat = part.Name:match("^(%a+)%d*_(%w+)$")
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
	part.Anchored = true
	part.TextureID = ""
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.Color = Color3.new(1, 1, 1)
	part.Material = Enum.Material.Plastic
	local surface, plain = SURFACE[mat], PLAIN[mat]
	if surface then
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
		part.CastShadow = mat ~= "Glass"
	elseif plain then
		part.Material = plain[1]
		part.Color = plain[2]
		part.CastShadow = mat ~= "Room"
	else
		table.insert(missing, part.Name)
	end
	part.Name = mat
	part.Parent = model
end
for _, model in models do
	model:PivotTo(CFrame.identity)
end
folder.Parent = assets
kit:Destroy()
game:GetService("Selection"):Set({ folder })
return #folder:GetChildren() .. " pieces; unmapped: " .. table.concat(missing, ", ")
