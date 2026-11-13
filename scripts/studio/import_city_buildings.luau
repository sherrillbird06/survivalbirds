-- Studio command-bar step after importing assets/export/City_Buildings.fbx (scale 0.01, Upload
-- to Roblox on): makes ReplicatedStorage.Assets.CityBuildings, one Model per building pivoted on
-- its footprint's centre at the ground, each mesh's look from its <Asset>_<Mat> name with the
-- benchmark street's own PBR sets (import_benchmark.luau). Save it as assets/roblox/CityBuildings.rbxm.

local function pbr(color: string, normal: string?, rough: string?)
	return {
		color = "rbxassetid://" .. color,
		normal = normal and ("rbxassetid://" .. normal),
		rough = rough and ("rbxassetid://" .. rough),
	}
end

local SETS = {
	BrickRed = pbr("135160936340803", "92400290323630", "77501743554354"),
	BrickBrown = pbr("136624948095390", "115492242129887", "85578680997916"),
	Stone = pbr("126679898283590", "70590114141890", "131595458569605"),
	Concrete = pbr("74604452018138", "98567479167935", "81892867619444"),
	Paver = pbr("112183322743815", "100400269294700", "138909204829199"),
	Cloth = pbr("75042980515911"),
	PaintWhite = pbr("119485372753408", nil, "87173788226010"),
	PaintDark = pbr("81497962806014", nil, "101720573316304"),
	Detail = pbr("93673836366026"),
	Sign = pbr("118185959338778"),
}
local ALPHA = {
	Glass = pbr("122533582860458", nil, "112250663497589"),
}
local PLAIN = {
	Room = { Enum.Material.SmoothPlastic, Color3.fromRGB(26, 26, 28) },
	Dark = { Enum.Material.Metal, Color3.fromRGB(24, 24, 26) },
}

local kit = workspace:FindFirstChild("City_Buildings")
assert(kit, "import assets/export/City_Buildings.fbx first")
local marker = kit:FindFirstChild("Origin_Marker", true) :: BasePart
local origin = marker.Position
local assets = game.ReplicatedStorage.Assets
local old = assets:FindFirstChild("CityBuildings")
if old then
	old:Destroy()
end
local folder = Instance.new("Folder")
folder.Name = "CityBuildings"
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
	local chosen = SETS[mat] or ALPHA[mat]
	if chosen then
		local look = Instance.new("SurfaceAppearance")
		look.ColorMap = chosen.color
		if chosen.normal then
			look.NormalMap = chosen.normal
		end
		if chosen.rough then
			look.RoughnessMap = chosen.rough
		end
		if ALPHA[mat] then
			look.AlphaMode = Enum.AlphaMode.Transparency
			part.CastShadow = false
		end
		look.Parent = part
	elseif PLAIN[mat] then
		part.Material = PLAIN[mat][1]
		part.Color = PLAIN[mat][2]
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
return #folder:GetChildren() .. " buildings; unmapped: " .. table.concat(missing, ", ")
