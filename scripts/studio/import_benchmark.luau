-- Studio command-bar step after importing assets/export/Benchmark.fbx (scale 0.01,
-- Upload to Roblox on): turns the Benchmark model into ReplicatedStorage.Assets.Benchmark,
-- a Model pivoted on the crossing, with each mesh's material from its <Group>_<Mat> name,
-- then selects it for Save to File as assets/roblox/Benchmark.rbxm.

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
	Asphalt = pbr("96117432884708", "109252791050120", "89060192238178"),
	Bark = pbr("70597295114722", "103058714714463"),
	Cloth = pbr("75042980515911"),
	PaintWhite = pbr("119485372753408", nil, "87173788226010"),
	PaintDark = pbr("81497962806014", nil, "101720573316304"),
	Detail = pbr("93673836366026"),
	Sign = pbr("118185959338778"),
}
local ALPHA = {
	Glass = pbr("122533582860458", nil, "112250663497589"),
	RoadPaint = pbr("80155430804710"),
	Foliage = pbr("136185084334591"),
}
local PLAIN = {
	Room = { Enum.Material.SmoothPlastic, Color3.fromRGB(26, 26, 28) },
	Dark = { Enum.Material.Metal, Color3.fromRGB(24, 24, 26) },
	Interior = { Enum.Material.Fabric, Color3.fromRGB(20, 19, 18) },
	Tyre = { Enum.Material.Rubber, Color3.fromRGB(24, 24, 25) },
	Rim = { Enum.Material.Metal, Color3.fromRGB(116, 112, 104) },
	Lens = { Enum.Material.SmoothPlastic, Color3.fromRGB(30, 28, 26) },
	Signal = { Enum.Material.Metal, Color3.fromRGB(138, 106, 32) },
	Hydrant = { Enum.Material.Metal, Color3.fromRGB(142, 34, 28) },
}
local CAR_COLORS = {
	Car1 = Color3.fromRGB(46, 62, 92),
	Car2 = Color3.fromRGB(150, 138, 118),
	Car3 = Color3.fromRGB(176, 152, 66),
	Car4 = Color3.fromRGB(58, 74, 70),
	Car5 = Color3.fromRGB(110, 44, 38),
}

local kit = workspace.Benchmark
local marker = kit:FindFirstChild("Origin_Marker", true) :: BasePart
local origin = marker.Position
local assets = game.ReplicatedStorage.Assets
local old = assets:FindFirstChild("Benchmark")
if old then
	old:Destroy()
end
local model = Instance.new("Model")
model.Name = "Benchmark"
model.WorldPivot = CFrame.new(origin)
local missing = {}
for _, part in kit:GetDescendants() do
	if not part:IsA("MeshPart") or part == marker then
		continue
	end
	local group, mat = part.Name:match("^(.-)_(%w+)$")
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
	local set = SETS[mat]
	local alpha = ALPHA[mat]
	if set or alpha then
		local look = Instance.new("SurfaceAppearance")
		local chosen = set or alpha
		look.ColorMap = chosen.color
		if chosen.normal then
			look.NormalMap = chosen.normal
		end
		if chosen.rough then
			look.RoughnessMap = chosen.rough
		end
		if alpha then
			look.AlphaMode = Enum.AlphaMode.Transparency
			part.CastShadow = mat == "Foliage" and group:match("^Tree") ~= nil
			pcall(function()
				part.DoubleSided = mat == "Foliage"
			end)
		end
		look.Parent = part
	elseif PLAIN[mat] then
		part.Material = PLAIN[mat][1]
		part.Color = PLAIN[mat][2]
		part.CastShadow = mat ~= "Room"
	elseif mat == "CarBody" then
		part.Material = Enum.Material.Metal
		part.MaterialVariant = "AG_RustPaint"
		part.Color = CAR_COLORS[group] or Color3.fromRGB(120, 120, 120)
	elseif mat == "CarGlass" then
		part.Material = Enum.Material.SmoothPlastic
		part.Color = Color3.fromRGB(120, 134, 138)
		part.Transparency = 0.6
		part.Reflectance = 0.3
		part.CastShadow = false
		part.CanQuery = true
		part.CollisionGroup = "Glass"
		game:GetService("CollectionService"):AddTag(part, "GlassPane")
	else
		table.insert(missing, part.Name)
	end
	if group:match("Stoop$") then
		part.CanCollide = true
		part.CanQuery = true
		pcall(function()
			part.CollisionFidelity = Enum.CollisionFidelity.PreciseConvexDecomposition
		end)
	end
	part.Parent = model
end
model:PivotTo(CFrame.identity)
model.Parent = assets
kit:Destroy()
game:GetService("Selection"):Set({ model })
print("benchmark:", #model:GetChildren(), "meshes; unmapped:", table.concat(missing, ", "))
