-- Studio command-bar step after importing assets/export/Wild_Kit.fbx (scale 0.01): turns the
-- imported model into ReplicatedStorage.Assets.Wild, one Model per asset pivoted on its origin,
-- with PBR sets from each mesh's <Asset>_<Material> name, then selects it for Save to File as
-- assets/roblox/Wild.rbxm. Sets are from assets/textures/build_kit_tex.py and
-- build_benchmark_tex.py, the same standard as the benchmark street.

local M = Enum.Material
local function rgb(r: number, g: number, b: number): Color3
	return Color3.fromRGB(r, g, b)
end
local function id(n: string): string
	return "rbxassetid://" .. n
end
local ATLAS = { id("72397478613022") } -- Atlas_Wild, 3 x 3 cells
local BARK = { id("70597295114722"), id("103058714714463") }
local LOG = { id("120005836405984"), id("117247049060007"), id("90768985496826") }
local PLANKS = { id("126954650377061"), id("136210029812012"), id("77908881624151") }
local RUST = { id("79728466358360"), id("125983343998494"), id("140419001046457") }
local MOSS = { id("105388406935408"), id("137307810319718") }
local ROCK = { id("114843037835806"), id("94671110102732"), id("94186437909570") }
local STONE = { id("126679898283590"), id("70590114141890"), id("131595458569605") }
local CONCRETE = { id("74604452018138"), id("98567479167935"), id("81892867619444") }
local BLOCK = { id("99256830057462"), id("127240550906214"), id("113516208294162") }
local CANVAS = { id("134000042768403"), id("118891075142722") }
local CLOTH = { id("75042980515911") }
local CHAR = { id("98376934880804"), id("137178256554592") }
local PAINT_DARK = { id("81497962806014"), nil, id("101720573316304") }

-- { maps, tint }
local BRICK = { id("135160936340803"), id("92400290323630"), id("77501743554354") }
local SHINGLE = { id("96117432884708"), id("109252791050120"), id("89060192238178") }
local SIDING = { id("119485372753408"), nil, id("87173788226010") }
local LOOKS = {
	Siding = { { id("133194699822979"), id("77841090355986"), id("104092551075620") }, rgb(214, 208, 194) }, -- clapboard
	Sheath = { PLANKS, rgb(96, 88, 78) },
	Shingle = { SHINGLE, rgb(148, 142, 136) },
	Brick = { BRICK },
	Plaster = { CONCRETE, rgb(196, 186, 164) },
	Birch = { SIDING, rgb(214, 212, 200) },
	Bark = { BARK },
	Moss = { MOSS },
	Rock = { ROCK },
	Log = { LOG },
	Plank = { PLANKS },
	Rust = { RUST },
	Stone = { STONE },
	Trim = { PLANKS, rgb(170, 160, 150) },
	Cloth = { CLOTH },
	Tarp = { CANVAS, rgb(118, 124, 96) },
	Metal = { PAINT_DARK },
	Char = { CHAR },
	Concrete = { CONCRETE },
	Block = { BLOCK },
	Paint = { CONCRETE, rgb(176, 168, 150) },
}
local OVERRIDE = {
	RoadStop_Trim = { PAINT_DARK },
}
local PLAIN = {
	Ash = { M.Sand, rgb(108, 106, 100) },
	Rope = { M.Fabric, rgb(96, 86, 66) },
	RoadStop_Rope = { M.Rubber, rgb(26, 26, 26) },
}
local ATLAS_PIECE = {
	Fern = true,
	Leaves = true,
	Needles = true,
	Ivy = true,
	Grass = true,
	Bramble = true,
	Litter = true,
	MossCard = true,
}
local CASTS = { Leaves = true, Needles = true }
local SOLID = {
	LogA = Enum.CollisionFidelity.Box,
	LogB = Enum.CollisionFidelity.Box,
	RockA = Enum.CollisionFidelity.Hull,
	RockB = Enum.CollisionFidelity.Hull,
	StumpA = Enum.CollisionFidelity.Box,
}

local kit = workspace.Wild_Kit
local marker = kit:FindFirstChild("Origin_Marker", true) :: BasePart
local origin = marker.Position
local assets = game.ReplicatedStorage.Assets
local old = assets:FindFirstChild("Wild")
if old then
	old:Destroy()
end
local folder = Instance.new("Folder")
folder.Name = "Wild"
local models = {}
local missing = {}
for _, part in kit:GetDescendants() do
	if part:IsA("MeshPart") and part ~= marker then
		local fullName = part.Name
		local asset, piece = fullName:match("^(%w+)_(%w+)$")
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
		part.CollisionFidelity = Enum.CollisionFidelity.Box
		if ATLAS_PIECE[piece] then
			local surface = Instance.new("SurfaceAppearance")
			surface.ColorMap = ATLAS[1]
			surface.AlphaMode = Enum.AlphaMode.Transparency
			surface.Parent = part
			part.CastShadow = CASTS[piece] == true and not asset:match("^Shrub")
			pcall(function()
				part.DoubleSided = true
			end)
		else
			local look = OVERRIDE[fullName] or LOOKS[piece]
			local plain = PLAIN[fullName] or PLAIN[piece]
			if plain then
				part.Material = plain[1]
				part.Color = plain[2]
			elseif look then
				local maps = look[1]
				local surface = Instance.new("SurfaceAppearance")
				surface.ColorMap = maps[1]
				if maps[2] then
					surface.NormalMap = maps[2]
				end
				if maps[3] then
					surface.RoughnessMap = maps[3]
				end
				if look[2] then
					surface.Color = look[2]
				end
				surface.Parent = part
			else
				table.insert(missing, fullName)
			end
		end
		if SOLID[asset] and not ATLAS_PIECE[piece] then
			part.CanCollide = true
			part.CanQuery = true
			part.CollisionFidelity = SOLID[asset]
		end
		part.Name = piece
		part.Parent = model
	end
end
for _, model in models do
	model:PivotTo(CFrame.identity)
end
folder.Parent = assets
kit:Destroy()
game:GetService("Selection"):Set({ folder })
return { models = #folder:GetChildren(), missing = missing }
