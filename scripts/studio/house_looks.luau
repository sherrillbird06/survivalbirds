--!strict
-- The house kit's looks (assets/blender/scripts/build_houses.py meshes, <Asset>_<Mat>): built-in
-- materials for the building, the benchmark's glass and cloth, and the kit's own painted textures
-- (weathering shells, inside walls, leaves). Used by import_houses.luau, and as a ModuleScript to
-- dress a test import while judging.
--
-- A part carrying an alpha SurfaceAppearance sits at Transparency 0.02: at 0 the engine cuts the
-- alpha at 0.5 instead of blending it, which turns soft grime into hard-edged stickers.

local Looks = {}

local M = Enum.Material
local function rgb(r: number, g: number, b: number): Color3
	return Color3.fromRGB(r, g, b)
end
local function id(n: string): string
	return "rbxassetid://" .. n
end

Looks.VARIANT = {
	Render = { M.Plaster, rgb(214, 210, 200) },
	Clapboard = { M.WoodPlanks, rgb(176, 174, 166) },
	Timber = { M.WoodPlanks, rgb(104, 84, 64) },
	Trim = { M.Wood, rgb(196, 190, 176) },
	Door = { M.Wood, rgb(84, 64, 50) },
	Shingles = { M.RoofShingles, rgb(84, 82, 80) },
	Concrete = { M.Concrete, rgb(140, 136, 128) },
	Stone = { M.Slate, rgb(112, 108, 102) },
	Masonry = { M.Concrete, rgb(128, 124, 116) },
	Rubble = { M.Concrete, rgb(104, 99, 92) },
	WallA = { M.Plaster, rgb(126, 128, 112) },
	WallB = { M.Plaster, rgb(146, 132, 120) },
	Ceiling = { M.Plaster, rgb(182, 178, 168) },
	Floor = { M.WoodPlanks, rgb(112, 88, 66) },
	Stair = { M.WoodPlanks, rgb(92, 70, 52) },
	Furn = { M.Wood, rgb(88, 64, 46) },
	FurnLight = { M.Wood, rgb(146, 120, 90) },
	Fabric = { M.Leather, rgb(150, 128, 104) },
	FabricB = { M.Leather, rgb(118, 130, 134) },
	Mattress = { M.Fabric, rgb(166, 156, 136) },
	Blanket = { M.Fabric, rgb(112, 96, 110) },
	Carpet = { M.Carpet, rgb(112, 66, 56) },
	Box = { M.Cardboard, rgb(156, 124, 88) },
	Cabinet = { M.Wood, rgb(138, 148, 126) },
	Worktop = { M.Marble, rgb(176, 172, 162) },
	Steel = { M.Metal, rgb(150, 152, 150) },
	Appliance = { M.SmoothPlastic, rgb(196, 192, 180) },
	Ceramic = { M.SmoothPlastic, rgb(214, 210, 200) },
	BookA = { M.Fabric, rgb(112, 44, 38) },
	BookB = { M.Fabric, rgb(42, 60, 86) },
	Screen = { M.Glass, rgb(22, 26, 26) },
	Beam = { M.Wood, rgb(74, 60, 46) },
	IvyStem = { M.Wood, rgb(74, 60, 46) },
	Picket = { M.Wood, rgb(200, 196, 184) },
	Post = { M.Wood, rgb(120, 112, 100) },
	Board = { M.WoodPlanks, rgb(126, 116, 100) },
	Block = { M.Concrete, rgb(150, 146, 138) },
}
-- { colour map, roughness?, alpha? }
Looks.SURFACE = {
	Glass = { id("122533582860458"), id("112250663497589"), true },
	Cloth = { id("75042980515911"), nil, false },
	PaintWhite = { id("119485372753408"), id("87173788226010"), false },
	Detail = { id("93673836366026"), nil, false },
	Grime = { id("125254622899159"), nil, true },
	Clutter = { id("106221556220002"), nil, true },
	Picture = { id("108564350217553"), nil, false },
	Blades = { id("127922532284457"), nil, true },
	IvyLeaf = { id("131169273132381"), nil, false },
	Chain = { id("97028523472738"), nil, true }, -- the street kit's chain-link
}
Looks.PLAIN = {
	Gutter = { M.Metal, rgb(52, 52, 50) },
	Room = { M.SmoothPlastic, rgb(24, 24, 26) },
	Dark = { M.Metal, rgb(24, 24, 26) },
}
-- each house's own painted textures, by asset: { Weather, Roof, Inside }
Looks.OWN = {} :: { [string]: { [string]: string } }
-- a terrace pair's second house carries its own set: Weather2, RoofWeather2, Inside2
local OWN_PIECE = {
	Weather = "Weather",
	RoofWeather = "Roof",
	Inside = "Inside",
	Weather2 = "Weather2",
	RoofWeather2 = "Roof2",
	Inside2 = "Inside2",
}
local NO_SHADOW = {
	Glass = true,
	Grime = true,
	Clutter = true,
	Picture = true,
	Chain = true,
	Weather = true,
	RoofWeather = true,
	Inside = true,
	Weather2 = true,
	RoofWeather2 = true,
	Inside2 = true,
}

local function surface(part: MeshPart, colour: string, rough: string?, alpha: boolean)
	local look = Instance.new("SurfaceAppearance")
	look.ColorMap = colour
	if rough then
		look.RoughnessMap = rough
	end
	if alpha then
		look.AlphaMode = Enum.AlphaMode.Transparency
		part.Transparency = 0.02
	end
	look.Parent = part
end

-- Dresses one mesh part from its piece name; false if the piece has no look.
function Looks.apply(part: MeshPart, asset: string, piece: string): boolean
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
	part.CastShadow = not NO_SHADOW[piece]
	local own = OWN_PIECE[piece]
	local variant, look, plain = Looks.VARIANT[piece], Looks.SURFACE[piece], Looks.PLAIN[piece]
	if own then
		local set = Looks.OWN[asset]
		if not set or not set[own] then
			return false
		end
		surface(part, set[own], nil, true)
	elseif variant then
		part.Material = variant[1]
		part.Color = variant[2]
	elseif look then
		surface(part, look[1], look[2], look[3])
	elseif plain then
		part.Material = plain[1]
		part.Color = plain[2]
		part.CastShadow = piece ~= "Room"
	else
		return false
	end
	return true
end

-- An Open Cloud model upload of the kit's FBX comes in scaled up and turned to face the camera:
-- puts it back at true size with its origin marker at `at`, unturned.
function Looks.settle(model: Model, at: CFrame)
	local marker: BasePart? = nil
	local any: BasePart? = nil
	for _, part in model:GetDescendants() do
		if part:IsA("MeshPart") then
			any = any or part
			if part.Name:find("Origin") then
				marker = part
			end
		end
	end
	assert(marker and any, "no Origin marker in the kit")
	model.WorldPivot = CFrame.new(marker.Position)
	model:ScaleTo(model:GetScale() * 0.2 / marker.Size.X)
	model:PivotTo(CFrame.new(marker.Position) * any.CFrame.Rotation:Inverse())
	model.WorldPivot = CFrame.new(marker.Position)
	model:PivotTo(at)
	marker.Transparency = 1
end

return Looks
