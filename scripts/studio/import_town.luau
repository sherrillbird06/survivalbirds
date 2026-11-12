-- Studio command-bar step after importing assets/export/Town_Kit.fbx (scale 0.01, Upload to
-- Roblox on): makes ReplicatedStorage.Assets.Town, one Model per house pivoted on its origin, each
-- mesh's look from its <Asset>_<Mat> name: built-in materials for walls, trim, roofs, floors and
-- plaster, the benchmark's glass, cloth and boards, alpha ivy and grime.
-- Then selects the folder for Save to File as assets/roblox/Town.rbxm.

local M = Enum.Material
local function rgb(r: number, g: number, b: number): Color3
	return Color3.fromRGB(r, g, b)
end
local function id(n: string): string
	return "rbxassetid://" .. n
end

-- { built-in material, colour }: the engine's own PBR materials read cleanest on these meshes; the
-- generated variants smeared and went glossy. Grime comes from the house's own alpha layer.
local VARIANT = {
	Render = { M.Plaster, rgb(214, 210, 200) },
	Clapboard = { M.WoodPlanks, rgb(176, 182, 172) },
	Trim = { M.Wood, rgb(196, 190, 176) },
	Door = { M.Wood, rgb(84, 64, 50) },
	Shingles = { M.RoofShingles, rgb(84, 82, 80) },
	Concrete = { M.Concrete, rgb(140, 136, 128) },
	Plaster = { M.Plaster, rgb(190, 182, 166) },
	Floor = { M.WoodPlanks, rgb(110, 86, 64) },
}
-- { color, normal?, rough?, alpha?, double-sided? }
local SURFACE = {
	Glass = { id("122533582860458"), nil, id("112250663497589"), true, false },
	Cloth = { id("75042980515911"), nil, nil, false, true },
	PaintWhite = { id("119485372753408"), nil, id("87173788226010"), false, false },
	Detail = { id("93673836366026"), nil, nil, false, false },
	Ivy = { id("75284421028372"), nil, nil, true, true },
	Grime = { id("132796388339691"), nil, nil, true, false },
}
local PLAIN = {
	Gutter = { M.Metal, rgb(52, 52, 50) },
	Room = { M.SmoothPlastic, rgb(24, 24, 26) },
	Dark = { M.Metal, rgb(24, 24, 26) },
	Vine = { M.Wood, rgb(70, 56, 42) },
}

local kit = workspace:FindFirstChild("Town_Kit")
assert(kit, "import assets/export/Town_Kit.fbx first")
local marker = kit:FindFirstChild("Origin_Marker", true) :: BasePart
local origin = marker.Position
local assets = game.ReplicatedStorage.Assets
local old = assets:FindFirstChild("Town")
if old then
	old:Destroy()
end
local folder = Instance.new("Folder")
folder.Name = "Town"
local models = {}
local missing = {}
for _, part in kit:GetDescendants() do
	if not part:IsA("MeshPart") or part == marker then
		continue
	end
	local asset, piece = part.Name:match("^(%a+)%d*_(%w+)$")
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
	part.Color = Color3.new(1, 1, 1)
	part.Material = M.Plastic
	local variant, surface, plain = VARIANT[piece], SURFACE[piece], PLAIN[piece]
	if variant then
		part.Material = variant[1]
		part.Color = variant[2]
	elseif surface then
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
		part.CastShadow = piece ~= "Glass" and piece ~= "Grime"
	elseif plain then
		part.Material = plain[1]
		part.Color = plain[2]
		part.CastShadow = piece ~= "Room"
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
return #folder:GetChildren() .. " houses; unmapped: " .. table.concat(missing, ", ")
