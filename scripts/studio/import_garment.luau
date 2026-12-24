-- Studio command-bar step after importing assets/export/clothing/Telogreika.fbx (scale 0.01): makes
-- ReplicatedStorage.Assets.Garments.Telogreika, one MeshPart per R15 body part, named after it, with its
-- maps on. Each piece's CFrame is its place on that body part: weld it at bodyPart.CFrame * piece.CFrame.
-- First paste the ids of the uploaded maps (assets/export/clothing/Telogreika_<part>_*.png) below.
-- Then save Assets.Garments to file as assets/roblox/Garments.rbxm.

local GARMENT = "Telogreika"
local TINT = Color3.fromRGB(140, 128, 102) -- dusty khaki tan; the maps are pale, so any plain colour works

-- body part -> { Color, Normal, Roughness, Metalness }, and where the part's centre sits on the player's
-- rig from the HumanoidRootPart's centre (assets/blender/scripts/anim_lib.py)
local PIECES: { [string]: { maps: { string }, at: Vector3 } } = {
	UpperTorso = { maps = { "", "", "", "" }, at = Vector3.new(0, 0.2, 0) },
	LowerTorso = { maps = { "", "", "", "" }, at = Vector3.new(0, -0.8, 0) },
	RightUpperArm = { maps = { "", "", "", "" }, at = Vector3.new(1.5, 0.3687, 0) },
	RightLowerArm = { maps = { "", "", "", "" }, at = Vector3.new(1.5, -0.2241, 0) },
}

local kit = workspace:FindFirstChild(GARMENT) or error("import " .. GARMENT .. ".fbx first")
local marker = kit:FindFirstChild("Origin_Marker", true) :: BasePart
local front = kit:FindFirstChild("Front_Marker", true) :: BasePart
assert(marker and front, "no markers: import again without merging meshes")
assert(math.abs((front.Position - marker.Position).Magnitude - 2) < 0.05, "wrong scale: import at 0.01")
local root = CFrame.lookAt(marker.Position, front.Position) -- the importer may turn the model round

for name, piece in PIECES do
	assert(kit:FindFirstChild(GARMENT .. "_" .. name, true), "missing piece " .. name)
	for i, id in piece.maps do -- a bare number, or rbxassetid:// and a number
		piece.maps[i] = id:match("^%s*(%d+)%s*$")
			or id:match("^%s*rbxassetid://(%d+)%s*$")
			or error("paste the 4 map ids for " .. name)
	end
end

local assets = game.ReplicatedStorage:FindFirstChild("Assets") or error("no Assets")
local library = assets:FindFirstChild("Garments")
if library == nil then
	library = Instance.new("Folder")
	library.Name = "Garments"
	library.Parent = assets
end
local old = library:FindFirstChild(GARMENT)
if old then
	old:Destroy()
end
local folder = Instance.new("Folder")
folder.Name = GARMENT
folder.Parent = library

for name, piece in PIECES do
	local part = kit:FindFirstChild(GARMENT .. "_" .. name, true) :: MeshPart
	part:ClearAllChildren()
	part.Name = name
	part.TextureID = ""
	part.Material = Enum.Material.Fabric
	part.Color = Color3.new(1, 1, 1)
	part.DoubleSided = true -- the cloth is seen from inside at the cuffs and under the collar
	part.CollisionFidelity = Enum.CollisionFidelity.Box
	part.Anchored = true
	part.CanCollide, part.CanQuery, part.CanTouch = false, false, false
	part.Massless = true
	part:SetAttribute("FitsR15", true) -- already fitted: Util/Look must not squash it under the chin
	part.CFrame = CFrame.new(-piece.at) * root:ToObjectSpace(part.CFrame)
	local surface = Instance.new("SurfaceAppearance")
	surface.ColorMap = "rbxassetid://" .. piece.maps[1]
	surface.NormalMap = "rbxassetid://" .. piece.maps[2]
	surface.RoughnessMap = "rbxassetid://" .. piece.maps[3]
	surface.MetalnessMap = "rbxassetid://" .. piece.maps[4]
	surface.AlphaMode = Enum.AlphaMode.TintMask -- buttons, wadding and the patch keep their own colour
	surface.Color = TINT
	surface.Parent = part
	part.Parent = folder
end
kit:Destroy()
game:GetService("Selection"):Set({ folder })
print(GARMENT .. " is in ReplicatedStorage.Assets.Garments")
