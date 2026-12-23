-- Studio command-bar step after importing assets/export/City_Kit.fbx: turns the
-- imported City_Kit model into ReplicatedStorage.Assets.CityKit, with one MeshPart
-- per window panel (Panels) and one Model per prop, then selects it for Save to File.
-- Atlas ids are from assets/textures/build_facades.py after upload.

local FACADE_COLOR = "rbxassetid://90699610251818"
local FACADE_ROUGH = "rbxassetid://123637446188111"
local FACADE_METAL = "rbxassetid://104239690576420"
local FOLIAGE_COLOR = "rbxassetid://97569595777564"

-- Pieces with no atlas: material and colour, as Config/Props does for the prop kit.
local LOOKS = {
	TreeBroad_Trunk = { Enum.Material.Wood, Color3.fromRGB(70, 58, 46) },
	TreeSlim_Trunk = { Enum.Material.Wood, Color3.fromRGB(78, 68, 56) },
	Hydrant_Body = { Enum.Material.Metal, Color3.fromRGB(150, 42, 34) },
	TrashCan_Body = { Enum.Material.DiamondPlate, Color3.fromRGB(48, 56, 50) },
	TrafficSignal_Pole = { Enum.Material.Metal, Color3.fromRGB(112, 112, 106) },
	TrafficSignal_Head = { Enum.Material.Metal, Color3.fromRGB(168, 132, 36) },
	TrafficSignal_Lens = { Enum.Material.Glass, Color3.fromRGB(26, 28, 28) },
	UtilityPole_Pole = { Enum.Material.Wood, Color3.fromRGB(70, 56, 44) },
	UtilityPole_Gear = { Enum.Material.Metal, Color3.fromRGB(96, 98, 96) },
}
local SOLID =
	{ Hydrant_Body = true, TrashCan_Body = true, TrafficSignal_Pole = true, UtilityPole_Pole = true }

local function isFacade(name: string): boolean
	return name:match("^Panel") ~= nil or name:match("^House") ~= nil or name == "IndustrialFront"
end

local function isFoliage(name: string): boolean
	return name:match("^Grass") ~= nil or name == "Fern" or name:match("_Leaves$") ~= nil
end

local kit = workspace.City_Kit
local origin = kit.Origin_Marker.Position
local assets = game.ReplicatedStorage:FindFirstChild("Assets")
	or Instance.new("Folder", game.ReplicatedStorage)
assets.Name = "Assets"
local old = assets:FindFirstChild("CityKit")
if old then
	old:Destroy()
end
local folder = Instance.new("Folder")
folder.Name = "CityKit"
local panels = Instance.new("Folder")
panels.Name = "Panels"
panels.Parent = folder
local models: { [string]: Model } = {}

local function modelFor(name: string): Model
	local model = models[name]
	if not model then
		model = Instance.new("Model")
		model.Name = name
		model.WorldPivot = CFrame.new(origin) -- bottom centre, as modelled in Blender
		model.Parent = folder
		models[name] = model
	end
	return model
end

for _, part in kit:GetChildren() do
	if not part:IsA("MeshPart") or part.Name == "Origin_Marker" then
		continue
	end
	local name = part.Name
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
	if isFacade(name) then
		local look = Instance.new("SurfaceAppearance")
		look.ColorMap = FACADE_COLOR
		look.RoughnessMap = FACADE_ROUGH
		look.MetalnessMap = FACADE_METAL
		look.Parent = part
		part.Parent = panels
	elseif isFoliage(name) then
		local look = Instance.new("SurfaceAppearance")
		look.ColorMap = FOLIAGE_COLOR
		look.AlphaMode = Enum.AlphaMode.Transparency
		look.Parent = part
		pcall(function()
			part.DoubleSided = true
		end)
		part.CastShadow = name:match("_Leaves$") ~= nil
		local prop = name:match("^(%w+)_") or name
		part.Name = name:match("_(%w+)$") or "Blades"
		part.Parent = modelFor(prop)
	else
		local look = LOOKS[name]
		part.Material = look[1]
		part.Color = look[2]
		if SOLID[name] then
			part.CanCollide = true
			part.CanQuery = true
			part.CollisionFidelity = Enum.CollisionFidelity.Hull
		end
		local prop = name:match("^(%w+)_") or name
		part.Name = name:match("_(%w+)$") or name
		part.Parent = modelFor(prop)
	end
end
for _, model in models do
	model:PivotTo(CFrame.identity)
end
folder.Parent = assets
kit:Destroy()
game:GetService("Selection"):Set({ folder })
print("city kit:", #panels:GetChildren(), "panels,", #folder:GetChildren() - 1, "props")
