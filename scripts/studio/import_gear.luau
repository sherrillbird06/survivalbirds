-- Studio command-bar step after importing assets/export/Gear_Kit.fbx (scale 0.01): turns the
-- imported model into ReplicatedStorage.Assets.Weapons (guns, each with a Handle at the grip
-- and Muzzle / Sight attachments, the rest welded to it) and ReplicatedStorage.Assets.Gear
-- (equipment, pivoted on the body part it mounts to), then selects both for Save to File as
-- assets/roblox/Weapons.rbxm and assets/roblox/Gear.rbxm. PBR sets are from
-- assets/textures/build_kit_tex.py and build_benchmark_tex.py.

local M = Enum.Material
local function rgb(r: number, g: number, b: number): Color3
	return Color3.fromRGB(r, g, b)
end
local function id(n: string): string
	return "rbxassetid://" .. n
end
local METAL = id("127787853451683")
local STEEL = { id("124352383166814"), id("82353943699168"), id("84287847061393"), METAL }
local POLYMER = { id("118710946043356"), id("119184829500153"), id("86768475868592") }
local RUBBER = { id("100223367529861"), id("108788758673614"), id("86540419271803") }
local LEATHER = { id("113709381640614"), id("86289570400595"), id("113600254877596") }
local CANVAS = { id("134000042768403"), id("118891075142722") }
local PAINT = { id("119485372753408"), nil, id("87173788226010") }

-- { maps, tint }. A tint multiplies the map, so colourways share one texture.
local LOOKS = {
	Steel = { STEEL },
	Worn = { STEEL, rgb(255, 250, 240) },
	Polymer = { POLYMER },
	Furniture = { PAINT, rgb(108, 100, 80) },
	Rubber = { RUBBER, rgb(150, 150, 150) },
	Mask = { RUBBER },
	Filter = { PAINT, rgb(88, 94, 70) },
	Buckle = { STEEL, rgb(255, 250, 235) },
	Leather = { LEATHER },
	Canvas = { CANVAS, rgb(150, 154, 118) },
	Flap = { CANVAS, rgb(122, 126, 96) },
	Roll = { CANVAS, rgb(170, 148, 112) },
}
local PLAIN = {
	Glass = { M.Glass, rgb(120, 140, 136), 0.72 },
	Dot = { M.Neon, rgb(255, 60, 40), 0 },
}
local WEAPONS = {
	R4Carbine = { muzzle = Vector3.new(0, 0.4, -2.38), sight = Vector3.new(0, 0.76, -0.3) },
	P9Sidearm = { muzzle = Vector3.new(0, 0.31, -0.66), sight = Vector3.new(0, 0.46, 0.12) },
}

local kit = workspace.Gear_Kit
local marker = kit:FindFirstChild("Origin_Marker", true) :: BasePart
local origin = marker.Position
local assets = game.ReplicatedStorage.Assets
for _, name in { "Weapons", "Gear" } do
	local old = assets:FindFirstChild(name)
	if old then
		old:Destroy()
	end
end
local weapons = Instance.new("Folder")
weapons.Name = "Weapons"
local gear = Instance.new("Folder")
gear.Name = "Gear"

local models = {}
for _, part in kit:GetDescendants() do
	if part:IsA("MeshPart") and part ~= marker then
		local asset, piece = part.Name:match("^(%w+)_(%w+)$")
		local model = models[asset]
		if not model then
			model = Instance.new("Model")
			model.Name = asset
			model.WorldPivot = CFrame.new(origin)
			model.Parent = if WEAPONS[asset] then weapons else gear
			models[asset] = model
		end
		for _, child in part:GetChildren() do
			child:Destroy()
		end
		part.Name = piece
		part.TextureID = ""
		part.Anchored = true
		part.CanCollide = false
		part.CanQuery = false
		part.CanTouch = false
		part.Massless = true
		part.CastShadow = piece ~= "Glass" and piece ~= "Dot"
		part.CollisionFidelity = Enum.CollisionFidelity.Box
		part.Color = Color3.new(1, 1, 1)
		part.Material = M.Plastic
		local look = LOOKS[piece]
		if look then
			local maps = look[1]
			local surface = Instance.new("SurfaceAppearance")
			surface.ColorMap = maps[1]
			if maps[2] then
				surface.NormalMap = maps[2]
			end
			if maps[3] then
				surface.RoughnessMap = maps[3]
			end
			if maps[4] then
				surface.MetalnessMap = maps[4]
			end
			if look[2] then
				surface.Color = look[2]
			end
			surface.Parent = part
		else
			local plain = PLAIN[piece]
			part.Material = plain[1]
			part.Color = plain[2]
			part.Transparency = plain[3]
		end
		part.Parent = model
	end
end

for name, spec in WEAPONS do
	local model = models[name]
	local handle = Instance.new("Part")
	handle.Name = "Handle"
	handle.Size = Vector3.new(0.2, 0.5, 0.3)
	handle.Transparency = 1
	handle.CanCollide = false
	handle.CanQuery = false
	handle.CanTouch = false
	handle.Massless = true
	handle.Anchored = true
	handle.CFrame = CFrame.new(origin)
	handle.Parent = model
	model.PrimaryPart = handle
	for attachment, position in { Muzzle = spec.muzzle, Sight = spec.sight } do
		local at = Instance.new("Attachment")
		at.Name = attachment
		at.Position = position
		at.Parent = handle
	end
	for _, part in model:GetChildren() do
		if part:IsA("BasePart") and part ~= handle then
			local weld = Instance.new("WeldConstraint")
			weld.Part0 = handle
			weld.Part1 = part
			weld.Parent = part
		end
	end
end
for _, model in models do
	model:PivotTo(CFrame.identity)
end
weapons.Parent = assets
gear.Parent = assets
kit:Destroy()
game:GetService("Selection"):Set({ weapons, gear })
return { weapons = #weapons:GetChildren(), gear = #gear:GetChildren() }
