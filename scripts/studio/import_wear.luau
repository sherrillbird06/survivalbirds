-- Studio command-bar step after importing assets/export/Wear_Kit.fbx (scale 0.01): turns the
-- imported model into accessories in ReplicatedStorage.Assets.Gear (each pivoted on the body
-- part it mounts to, replacing any of the same name), then selects the folder for Save to File
-- as assets/roblox/Gear.rbxm. Cloth, Trim, Fur and Plastic stay plain so Util/Look can colour
-- them per style; the rest take the PBR sets from import_gear.luau.

local M = Enum.Material
local function rgb(r: number, g: number, b: number): Color3
	return Color3.fromRGB(r, g, b)
end
local function id(n: string): string
	return "rbxassetid://" .. n
end
local METAL = id("127787853451683")
local STEEL = { id("124352383166814"), id("82353943699168"), id("84287847061393"), METAL }
local RUBBER = { id("100223367529861"), id("108788758673614"), id("86540419271803") }
local LEATHER = { id("113709381640614"), id("86289570400595"), id("113600254877596") }
local CANVAS = { id("134000042768403"), id("118891075142722") }

-- { maps, tint }
local LOOKS = {
	Leather = { LEATHER, rgb(150, 120, 100) },
	Metal = { STEEL, rgb(220, 220, 214) },
	Brass = { STEEL, rgb(214, 170, 92) },
	Rubber = { RUBBER, rgb(120, 120, 120) },
	Strap = { CANVAS, rgb(70, 70, 64) },
}
-- { material, default colour, transparency }: recoloured by Look
local PLAIN = {
	Cloth = { M.SmoothPlastic, rgb(86, 88, 70), 0 },
	Trim = { M.SmoothPlastic, rgb(120, 40, 34), 0 },
	Fur = { M.Fabric, rgb(176, 160, 132), 0 },
	Plastic = { M.SmoothPlastic, rgb(196, 160, 40), 0 },
	Lens = { M.Glass, rgb(30, 36, 40), 0.2 },
	Clear = { M.Glass, rgb(200, 214, 220), 0.65 },
	Light = { M.Neon, rgb(255, 236, 180), 0 },
}

local kit = workspace.Wear_Kit
local marker = kit:FindFirstChild("Origin_Marker", true) :: BasePart
local origin = marker.Position
local assets = game.ReplicatedStorage.Assets
local gear = assets:FindFirstChild("Gear")
if gear == nil then
	gear = Instance.new("Folder")
	gear.Name = "Gear"
	gear.Parent = assets
end

local models = {}
for _, part in kit:GetDescendants() do
	if part:IsA("MeshPart") and part ~= marker then
		local asset, piece = part.Name:match("^(%w+)_(%w+)$")
		local model = models[asset]
		if not model then
			local old = gear:FindFirstChild(asset)
			if old then
				old:Destroy()
			end
			model = Instance.new("Model")
			model.Name = asset
			model.WorldPivot = CFrame.new(origin)
			model.Parent = gear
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
		part.CastShadow = piece ~= "Lens" and piece ~= "Light"
		part.CollisionFidelity = Enum.CollisionFidelity.Box
		part.DoubleSided = true
		local look = LOOKS[piece]
		if look then
			part.Material = M.Plastic
			part.Color = Color3.new(1, 1, 1)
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
			surface.Color = look[2]
			surface.Parent = part
		else
			local plain = PLAIN[piece] or PLAIN.Cloth
			part.Material = plain[1]
			part.Color = plain[2]
			part.Transparency = plain[3]
		end
		part.Parent = model
	end
end
local count = 0
for _, model in models do
	model:PivotTo(CFrame.identity)
	count += 1
end
kit:Destroy()
game:GetService("Selection"):Set({ gear })
return { imported = count, gear = #gear:GetChildren() }
