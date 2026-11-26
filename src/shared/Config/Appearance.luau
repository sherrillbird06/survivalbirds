--!strict
-- Character appearance catalog (brief §3.2). Everything here is cosmetic and
-- separate from stat gear (transmog): what you wear in Config.Items never
-- changes how you look. A look is a set of choices (Types.Appearance); the
-- builder (Util/Look) dresses an R15 rig with it. Players and human NPCs use
-- the same catalog.
--
-- Art direction: characters stay recognizable Roblox avatars, the blocky R15
-- body with a distinct head, torso, arms, hands and legs, and a flat 2D face.
-- Clothing works like classic Roblox shirts and pants: "paints" recolor whole
-- body parts and "prints" draw flat detail on them (seams, zips, pockets,
-- belts), which Look shades like hand-drawn cloth. Only accessories stand off
-- the body ("pieces": hair, hats, masks, packs, rigs, holsters, coat tails),
-- kept close like Roblox accessories so the avatar silhouette survives any
-- outfit.
--
-- Pieces are boxes / balls / cylinders / wedges on one body part, sized and
-- offset as fractions of that part's size (so they follow body type scaling).
-- Colors name a source: "skin", "hair", "primary" / "secondary" / "tertiary"
-- (the style's own), "dark" / "light" (shades of primary), "accent1" or
-- "accent2" (the player's faction colors). Prints may also use a fixed Color3.
--
-- The newer styles replace all of that with real classic clothing, painted by
-- assets/clothing/build_clothing.py (`shirt`, `trousers`), and hair from the Roblox
-- catalog (`catalog`). Older styles still use paints and prints until they're redrawn.

local Wardrobe = require(script.Parent.Wardrobe)
local Accessories = require(script.Parent.Accessories)
local FaceParts = require(script.Parent.FaceParts)

export type ColorRef = string

export type Piece = {
	on: string, -- R15 part name
	size: Vector3, -- fraction of the part's size
	offset: Vector3?, -- fraction of the part's size, in the part's space (-Z is the front)
	rot: Vector3?, -- degrees
	shape: string?, -- "Block" (default), "Ball", "Cylinder" (axis along X) or "Wedge"
	color: ColorRef,
	material: Enum.Material?,
	transparency: number?,
}

export type Paint = { parts: { string }, color: ColorRef }

-- A model from ReplicatedStorage.Assets.Gear, modelled around the body part it mounts to.
export type Gear = { asset: string, on: string }

-- Print shapes on a 0..1 canvas over one face of a body part (x to the right,
-- y down, as seen from outside). A patch is a box around its center (round 0.5
-- makes it a pill or oval); a seam is a straight line `width` thick (a fraction
-- of the face height).
export type Patch = { x: number, y: number, w: number, h: number, color: ColorRef | Color3, round: number? }
export type Seam = { x0: number, y0: number, x1: number, y1: number, width: number, color: ColorRef | Color3 }

-- Detail on `faces` ("Front", "Back", or "Outer" for a limb's outside) of
-- `parts`. With `mirror`, shapes are laid out for the left limb (the outside
-- edge at x = 1 on the front, the front edge at x = 0 on the outside) and
-- flipped wherever the right limb or a back face needs it.
export type Print = {
	parts: { string },
	faces: { string },
	patches: { Patch }?,
	seams: { Seam }?,
	mirror: boolean?,
}

export type Style = {
	id: string,
	name: string,
	primary: Color3?,
	secondary: Color3?,
	tertiary: Color3?,
	pieces: { Piece }?,
	paint: { Paint }?,
	prints: { Print }?,
	shirt: string?, -- classic Shirt template; replaces paint and prints
	trousers: string?, -- classic Pants template, boots included; replaces paint, prints and the boots slot
	shortSleeves: boolean?, -- the shirt leaves the forearms bare
	catalog: number?, -- hair: a Roblox catalog accessory (see Util/CatalogHair); pieces are the fallback
	native: number?, -- hair: the HAIR_COLORS entry its texture already is; others get a flat tint
	gear: { Gear }?, -- modelled equipment (assets/roblox/Gear.rbxm); replaces pieces once imported
	facePaint: { Patch }?, -- drawn on the face in the hair colour, on the head's front canvas
	faceAlpha: number?, -- how see-through that paint is
	hidesHair: boolean?, -- headwear that covers the hair
	hidesFace: boolean?, -- masks that cover the mouth area (no facial hair drawn)
	headColor: ColorRef?, -- recolors the head (balaclava)
	eyeBand: boolean?, -- skin-colored band around the eyes on a recolored head
}

-- Painted face layers from assets/faces/build_faces.py, stacked on the head's front.
export type FaceArt = { whites: string, iris: string, lines: string, mouth: string, brows: string }

-- A flat Roblox-style face on a 0..1 canvas over the head's front. With `art` the painted
-- layers are used and the shape fields only place a mask's eye band.
export type Face = {
	id: string,
	name: string,
	art: FaceArt?,
	eyeY: number,
	eyeSpacing: number,
	eyeSize: Vector2,
	lid: number, -- how much of the eye the upper lid covers (0..0.6)
	browY: number,
	browAngle: number, -- degrees; + slopes down toward the nose (stern)
	browThickness: number,
	mouth: string, -- "Smile", "Flat", "Frown", "Smirk" or "Grin"
	mouthY: number,
	mouthWidth: number,
}

export type Stroke = { x0: number, y0: number, x1: number, y1: number, width: number }

export type Mark = { id: string, name: string, strokes: { Stroke } }

export type BodyType = { id: string, name: string, width: number, depth: number, height: number }

export type Appearance = { [string]: string | number }

local ARMS = { "LeftUpperArm", "RightUpperArm", "LeftLowerArm", "RightLowerArm" }
local UPPER_ARMS = { "LeftUpperArm", "RightUpperArm" }
local LOWER_ARMS = { "LeftLowerArm", "RightLowerArm" }
local TORSO = { "UpperTorso", "LowerTorso" }
local LEGS = { "LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg" }
local UPPER_LEGS = { "LeftUpperLeg", "RightUpperLeg" }
local LOWER_LEGS = { "LeftLowerLeg", "RightLowerLeg" }
local HANDS = { "LeftHand", "RightHand" }
local FEET = { "LeftFoot", "RightFoot" }
local AROUND = { "Front", "Back", "Outer" }

-- The first wardrobe pieces, from assets/clothing/build_clothing.py (the same uploads as their
-- Config/Wardrobe entries). Original work; see assets/clothing/README.md.
local CLOTHING = {
	HoodieAsh = "rbxassetid://91196437240921",
	HoodieRust = "rbxassetid://123094756682084",
	FieldJacketOlive = "rbxassetid://71662618211340",
	FieldJacketTan = "rbxassetid://115828716797323",
	TeeBone = "rbxassetid://81375830955583",
	PoloSlate = "rbxassetid://114145482070016",
	CargoDrab = "rbxassetid://92876044186030",
	JeansFaded = "rbxassetid://99827370854325",
}

-- Uploaded from assets/faces (build_faces.py). Original work.
local FACE_ART: { [string]: FaceArt } = {
	Steady = {
		whites = "rbxassetid://134613444412976",
		iris = "rbxassetid://119977576390389",
		lines = "rbxassetid://136482416100068",
		mouth = "rbxassetid://106046704575467",
		brows = "rbxassetid://111995732251560",
	},
	Stern = {
		whites = "rbxassetid://101197443146031",
		iris = "rbxassetid://115058849078029",
		lines = "rbxassetid://87252396609932",
		mouth = "rbxassetid://111046135099169",
		brows = "rbxassetid://139574308235200",
	},
	Weary = {
		whites = "rbxassetid://71795314206215",
		iris = "rbxassetid://136621085982510",
		lines = "rbxassetid://103081074392440",
		mouth = "rbxassetid://84746657845743",
		brows = "rbxassetid://134352095433719",
	},
	Bright = {
		whites = "rbxassetid://99064888616304",
		iris = "rbxassetid://104632466827121",
		lines = "rbxassetid://117676171575765",
		mouth = "rbxassetid://104533354566533",
		brows = "rbxassetid://134250104448936",
	},
	Sly = {
		whites = "rbxassetid://78528616144149",
		iris = "rbxassetid://123957643568814",
		lines = "rbxassetid://136381909326905",
		mouth = "rbxassetid://108680384192083",
		brows = "rbxassetid://103383521768383",
	},
	Grin = {
		whites = "rbxassetid://92630757844523",
		iris = "rbxassetid://89968013268668",
		lines = "rbxassetid://132120290906313",
		mouth = "rbxassetid://82891588558537",
		brows = "rbxassetid://93776222486563",
	},
}

local DARK = Color3.fromRGB(26, 27, 29)
local LEATHER = Color3.fromRGB(92, 64, 44)
local FUR = Color3.fromRGB(168, 150, 124)
local OLIVE = Color3.fromRGB(72, 80, 54)
local KHAKI = Color3.fromRGB(128, 116, 88)
local RUBBER = Color3.fromRGB(40, 42, 44)
local GLASS = Color3.fromRGB(120, 150, 160)
local BELT = Color3.fromRGB(46, 36, 28)
local METAL = Color3.fromRGB(176, 172, 160)
local TAPE = Color3.fromRGB(52, 54, 56)
local CORD = Color3.fromRGB(214, 210, 198)

local function v(x: number, y: number, z: number): Vector3
	return Vector3.new(x, y, z)
end

local function join(a: { Piece }, b: { Piece }): { Piece }
	local all = table.clone(a)
	table.move(b, 1, #b, #all + 1, all)
	return all
end

local function rect(
	x: number,
	y: number,
	w: number,
	h: number,
	color: ColorRef | Color3,
	round: number?
): Patch
	return { x = x, y = y, w = w, h = h, color = color, round = round }
end

local function seam(
	x0: number,
	y0: number,
	x1: number,
	y1: number,
	width: number,
	color: ColorRef | Color3
): Seam
	return { x0 = x0, y0 = y0, x1 = x1, y1 = y1, width = width, color = color }
end

-- A hair-colored block on the head (every hairstyle is built from these).
local function lock(size: Vector3, offset: Vector3, shape: string?, rot: Vector3?): Piece
	return {
		on = "Head",
		size = size,
		offset = offset,
		shape = shape,
		rot = rot,
		color = "hair",
		material = Enum.Material.SmoothPlastic,
	}
end

-- A fringe lock hanging over the forehead: a wedge, thick at the hairline.
local function fringe(x: number, width: number, length: number, tilt: number?): Piece
	return lock(v(width, length, 0.12), v(x, 0.38 - length / 2, -0.53), "Wedge", v(0, 0, 180 + (tilt or 0)))
end

local CAP = lock(v(1.1, 0.36, 1.1), v(0, 0.39, 0.03))
local NAPE = lock(v(1.1, 0.62, 0.22), v(0, 0.1, 0.47))
local SIDES = {
	lock(v(0.1, 0.44, 0.7), v(-0.53, 0.18, 0.12)),
	lock(v(0.1, 0.44, 0.7), v(0.53, 0.18, 0.12)),
}

-- Hood pieces on the head (headwear Hood and the parka / hazmat hoods).
local function hood(color: ColorRef): { Piece }
	return {
		{
			on = "Head",
			size = v(1.16, 0.26, 1.14),
			offset = v(0, 0.52, 0.06),
			color = color,
			material = Enum.Material.SmoothPlastic,
		},
		{
			on = "Head",
			size = v(0.12, 1.02, 1.1),
			offset = v(-0.56, 0.02, 0.06),
			color = color,
			material = Enum.Material.SmoothPlastic,
		},
		{
			on = "Head",
			size = v(0.12, 1.02, 1.1),
			offset = v(0.56, 0.02, 0.06),
			color = color,
			material = Enum.Material.SmoothPlastic,
		},
		{
			on = "Head",
			size = v(1.16, 1.02, 0.14),
			offset = v(0, 0.02, 0.58),
			color = color,
			material = Enum.Material.SmoothPlastic,
		},
	}
end

-- Coat tails hanging from the waist: a full back panel and two front panels
-- that stay open over the legs.
local function tails(color: ColorRef, back: number, front: number): { Piece }
	return {
		{
			on = "LowerTorso",
			size = v(1.04, back, 0.12),
			offset = v(0, -back / 2, 0.55),
			color = color,
			material = Enum.Material.SmoothPlastic,
		},
		{
			on = "LowerTorso",
			size = v(0.46, front, 0.1),
			offset = v(-0.28, -front / 2, -0.55),
			color = color,
			material = Enum.Material.SmoothPlastic,
		},
		{
			on = "LowerTorso",
			size = v(0.46, front, 0.1),
			offset = v(0.28, -front / 2, -0.55),
			color = color,
			material = Enum.Material.SmoothPlastic,
		},
	}
end

-- Checks a list of print literals against Print (a bare literal list would
-- take its element type from the first entry).
local function printSet(list: { Print }): { Print }
	return list
end

-- Belt and buckle drawn on the waist (every pair of trousers wears one).
local BELT_PRINTS: { Print } = {
	{ parts = { "LowerTorso" }, faces = { "Front", "Back" }, patches = { rect(0.5, 0.42, 1, 0.55, BELT) } },
	{ parts = { "LowerTorso" }, faces = { "Front" }, patches = { rect(0.5, 0.42, 0.1, 0.62, METAL, 0.15) } },
}

local function withBelt(prints: { Print }): { Print }
	local all = table.clone(BELT_PRINTS)
	table.move(prints, 1, #prints, #all + 1, all)
	return all
end

-- Cuffs drawn round the bottom of the given sleeve parts.
local function cuffs(parts: { string }, color: ColorRef | Color3, height: number): Print
	return { parts = parts, faces = AROUND, patches = { rect(0.5, 1 - height / 2, 1, height, color) } }
end

-- Classic Roblox-avatar skin tones, plus the original yellow.
local SKIN_TONES = {
	Color3.fromRGB(242, 208, 180),
	Color3.fromRGB(226, 186, 150),
	Color3.fromRGB(206, 158, 120),
	Color3.fromRGB(176, 126, 92),
	Color3.fromRGB(141, 98, 70),
	Color3.fromRGB(112, 76, 54),
	Color3.fromRGB(86, 58, 42),
	Color3.fromRGB(62, 42, 32),
	Color3.fromRGB(245, 205, 48),
	Color3.fromRGB(150, 158, 136), -- sickly (ferals)
}

local HAIR_COLORS = {
	Color3.fromRGB(24, 20, 18),
	Color3.fromRGB(58, 40, 28),
	Color3.fromRGB(96, 66, 40),
	Color3.fromRGB(150, 110, 70),
	Color3.fromRGB(196, 168, 120),
	Color3.fromRGB(120, 48, 28),
	Color3.fromRGB(150, 150, 146),
	Color3.fromRGB(220, 218, 210),
}

local EYE_COLORS = {
	Color3.fromRGB(92, 62, 40),
	Color3.fromRGB(52, 36, 26),
	Color3.fromRGB(120, 100, 52),
	Color3.fromRGB(70, 110, 70),
	Color3.fromRGB(70, 110, 160),
	Color3.fromRGB(110, 118, 124),
	Color3.fromRGB(150, 110, 40),
	Color3.fromRGB(214, 214, 200), -- milky, blind (ferals)
}

-- Faction accent palette (armband, backpack patch, sleeve patch).
local ACCENTS = {
	Color3.fromRGB(148, 98, 62),
	Color3.fromRGB(122, 54, 48),
	Color3.fromRGB(150, 130, 74),
	Color3.fromRGB(84, 102, 70),
	Color3.fromRGB(70, 88, 112),
	Color3.fromRGB(88, 70, 100),
	Color3.fromRGB(190, 188, 180),
	Color3.fromRGB(30, 30, 32),
	Color3.fromRGB(96, 120, 118),
	Color3.fromRGB(110, 82, 58),
}

-- Small scale changes only: the body keeps avatar proportions.
local BODY_TYPES: { BodyType } = {
	{ id = "Average", name = "Average", width = 1, depth = 1, height = 1 },
	{ id = "Lean", name = "Lean", width = 0.95, depth = 0.95, height = 1 },
	{ id = "Broad", name = "Broad", width = 1.05, depth = 1.04, height = 1 },
	{ id = "Tall", name = "Tall", width = 0.98, depth = 0.98, height = 1.05 },
}

local FACES: { Face } = {
	{
		id = "Steady",
		name = "Steady",
		art = FACE_ART.Steady,
		eyeY = 0.45,
		eyeSpacing = 0.34,
		eyeSize = Vector2.new(0.15, 0.12),
		lid = 0.15,
		browY = 0.3,
		browAngle = 4,
		browThickness = 0.035,
		mouth = "Flat",
		mouthY = 0.69,
		mouthWidth = 0.2,
	},
	{
		id = "Stern",
		name = "Stern",
		art = FACE_ART.Stern,
		eyeY = 0.45,
		eyeSpacing = 0.33,
		eyeSize = Vector2.new(0.16, 0.11),
		lid = 0.32,
		browY = 0.32,
		browAngle = 16,
		browThickness = 0.05,
		mouth = "Flat",
		mouthY = 0.71,
		mouthWidth = 0.18,
	},
	{
		id = "Weary",
		name = "Weary",
		art = FACE_ART.Weary,
		eyeY = 0.46,
		eyeSpacing = 0.35,
		eyeSize = Vector2.new(0.15, 0.11),
		lid = 0.45,
		browY = 0.31,
		browAngle = -12,
		browThickness = 0.035,
		mouth = "Frown",
		mouthY = 0.71,
		mouthWidth = 0.16,
	},
	{
		id = "Bright",
		name = "Bright",
		art = FACE_ART.Bright,
		eyeY = 0.46,
		eyeSpacing = 0.35,
		eyeSize = Vector2.new(0.15, 0.15),
		lid = 0,
		browY = 0.29,
		browAngle = 0,
		browThickness = 0.03,
		mouth = "Smile",
		mouthY = 0.7,
		mouthWidth = 0.16,
	},
	{
		id = "Sly",
		name = "Sly",
		art = FACE_ART.Sly,
		eyeY = 0.45,
		eyeSpacing = 0.32,
		eyeSize = Vector2.new(0.15, 0.09),
		lid = 0.3,
		browY = 0.31,
		browAngle = 8,
		browThickness = 0.045,
		mouth = "Smirk",
		mouthY = 0.7,
		mouthWidth = 0.18,
	},
	{
		id = "Grin",
		name = "Grin",
		art = FACE_ART.Grin,
		eyeY = 0.45,
		eyeSpacing = 0.36,
		eyeSize = Vector2.new(0.15, 0.13),
		lid = 0.1,
		browY = 0.3,
		browAngle = -4,
		browThickness = 0.04,
		mouth = "Grin",
		mouthY = 0.7,
		mouthWidth = 0.24,
	},
}

-- Tattoos on the forearms (hidden by sleeves and gloves).
local TATTOOS: { Mark } = {
	{ id = "None", name = "None", strokes = {} },
	{
		id = "Bands",
		name = "Bands",
		strokes = {
			{ x0 = 0, y0 = 0.3, x1 = 1, y1 = 0.3, width = 0.08 },
			{ x0 = 0, y0 = 0.45, x1 = 1, y1 = 0.45, width = 0.04 },
		},
	},
	{
		id = "Tally",
		name = "Tally marks",
		strokes = {
			{ x0 = 0.25, y0 = 0.2, x1 = 0.25, y1 = 0.6, width = 0.05 },
			{ x0 = 0.4, y0 = 0.2, x1 = 0.4, y1 = 0.6, width = 0.05 },
			{ x0 = 0.55, y0 = 0.2, x1 = 0.55, y1 = 0.6, width = 0.05 },
			{ x0 = 0.7, y0 = 0.2, x1 = 0.7, y1 = 0.6, width = 0.05 },
			{ x0 = 0.15, y0 = 0.55, x1 = 0.82, y1 = 0.25, width = 0.05 },
		},
	},
	{
		id = "Barbed",
		name = "Barbed wire",
		strokes = {
			{ x0 = 0, y0 = 0.4, x1 = 0.25, y1 = 0.3, width = 0.04 },
			{ x0 = 0.25, y0 = 0.3, x1 = 0.5, y1 = 0.4, width = 0.04 },
			{ x0 = 0.5, y0 = 0.4, x1 = 0.75, y1 = 0.3, width = 0.04 },
			{ x0 = 0.75, y0 = 0.3, x1 = 1, y1 = 0.4, width = 0.04 },
		},
	},
	{
		id = "Arrow",
		name = "Arrow",
		strokes = {
			{ x0 = 0.5, y0 = 0.15, x1 = 0.5, y1 = 0.75, width = 0.05 },
			{ x0 = 0.5, y0 = 0.15, x1 = 0.32, y1 = 0.35, width = 0.05 },
			{ x0 = 0.5, y0 = 0.15, x1 = 0.68, y1 = 0.35, width = 0.05 },
		},
	},
}

-- Faction emblems: shapes on the armband and backpack patch (accent2 on accent1).
local EMBLEMS: { Mark } = {
	{
		id = "Ember",
		name = "Ember",
		strokes = {
			{ x0 = 0.5, y0 = 0.2, x1 = 0.5, y1 = 0.8, width = 0.18 },
			{ x0 = 0.25, y0 = 0.5, x1 = 0.75, y1 = 0.5, width = 0.18 },
		},
	},
	{
		id = "Fang",
		name = "Fang",
		strokes = {
			{ x0 = 0.3, y0 = 0.2, x1 = 0.45, y1 = 0.8, width = 0.12 },
			{ x0 = 0.7, y0 = 0.2, x1 = 0.55, y1 = 0.8, width = 0.12 },
		},
	},
	{
		id = "Crossbars",
		name = "Crossbars",
		strokes = {
			{ x0 = 0.2, y0 = 0.2, x1 = 0.8, y1 = 0.8, width = 0.14 },
			{ x0 = 0.8, y0 = 0.2, x1 = 0.2, y1 = 0.8, width = 0.14 },
		},
	},
	{
		id = "Chevron",
		name = "Chevron",
		strokes = {
			{ x0 = 0.2, y0 = 0.35, x1 = 0.5, y1 = 0.65, width = 0.14 },
			{ x0 = 0.5, y0 = 0.65, x1 = 0.8, y1 = 0.35, width = 0.14 },
		},
	},
	{
		id = "Tower",
		name = "Tower",
		strokes = {
			{ x0 = 0.5, y0 = 0.15, x1 = 0.5, y1 = 0.85, width = 0.1 },
			{ x0 = 0.3, y0 = 0.85, x1 = 0.7, y1 = 0.85, width = 0.1 },
			{ x0 = 0.35, y0 = 0.4, x1 = 0.65, y1 = 0.4, width = 0.08 },
		},
	},
	{
		id = "Bars",
		name = "Bars",
		strokes = {
			{ x0 = 0.3, y0 = 0.2, x1 = 0.3, y1 = 0.8, width = 0.12 },
			{ x0 = 0.5, y0 = 0.2, x1 = 0.5, y1 = 0.8, width = 0.12 },
			{ x0 = 0.7, y0 = 0.2, x1 = 0.7, y1 = 0.8, width = 0.12 },
		},
	},
}

-- Chunky hair "accessories": a cap over the crown, nape and sides, and fringe
-- locks over the forehead, like Roblox hair meshes.
local HAIR: { Style } = {
	{ id = "Bald", name = "Bald" },
	{
		id = "Buzz",
		name = "Buzz cut",
		pieces = {
			lock(v(1.04, 0.3, 1.04), v(0, 0.37, 0.03)),
			lock(v(1.04, 0.4, 0.1), v(0, 0.1, 0.5)),
		},
	},
	{
		id = "Short",
		name = "Short",
		catalog = 376548738, -- Brown Charmer Hair (Roblox)
		native = 3,
		pieces = {
			CAP,
			NAPE,
			SIDES[1],
			SIDES[2],
			fringe(-0.3, 0.38, 0.2),
			fringe(0.02, 0.36, 0.24),
			fringe(0.32, 0.34, 0.18),
		},
	},
	{
		id = "Swept",
		catalog = 4374334355, -- Boys Black Undercut (Beeism)
		native = 1,
		name = "Swept fringe",
		pieces = {
			CAP,
			NAPE,
			SIDES[1],
			SIDES[2],
			lock(v(0.9, 0.2, 0.55), v(0.04, 0.6, -0.18)),
			fringe(-0.12, 0.86, 0.24, -10),
		},
	},
	{
		id = "Spiky",
		name = "Spiky",
		catalog = 13947711266, -- Spiky Anime Boys Emo Hair, Black (Dreamwave Inn)
		native = 1,
		pieces = {
			CAP,
			NAPE,
			SIDES[1],
			SIDES[2],
			lock(v(0.24, 0.36, 0.44), v(-0.26, 0.68, -0.18), "Wedge"),
			lock(v(0.26, 0.42, 0.46), v(0.04, 0.7, 0.04), "Wedge"),
			lock(v(0.24, 0.36, 0.44), v(0.3, 0.66, -0.12), "Wedge"),
			lock(v(0.24, 0.32, 0.4), v(-0.1, 0.64, 0.3), "Wedge"),
			fringe(-0.32, 0.2, 0.22),
			fringe(-0.1, 0.22, 0.28),
			fringe(0.12, 0.22, 0.24),
			fringe(0.34, 0.2, 0.2),
		},
	},
	{
		id = "Long",
		catalog = 6778986933, -- Adorbs black long hair (Zayacti)
		native = 1,
		name = "Long",
		pieces = {
			lock(v(1.12, 0.36, 1.12), v(0, 0.39, 0.03)),
			lock(v(1.12, 1.35, 0.24), v(0, -0.2, 0.47)),
			lock(v(0.12, 1.05, 0.55), v(-0.54, -0.12, 0.18)),
			lock(v(0.12, 1.05, 0.55), v(0.54, -0.12, 0.18)),
			fringe(-0.22, 0.46, 0.22, 6),
			fringe(0.22, 0.46, 0.22, -6),
		},
	},
	{
		id = "Ponytail",
		catalog = 376527350, -- Black Ponytail (Roblox)
		native = 1,
		name = "Ponytail",
		pieces = {
			CAP,
			NAPE,
			SIDES[1],
			SIDES[2],
			fringe(-0.1, 0.8, 0.2, -6),
			lock(v(0.26, 0.26, 0.26), v(0, 0.2, 0.62), "Ball"),
			lock(v(0.24, 0.8, 0.24), v(0, -0.22, 0.7), nil, v(-15, 0, 0)),
		},
	},
	{
		id = "Mohawk",
		name = "Mohawk",
		pieces = {
			lock(v(0.24, 0.36, 0.9), v(0, 0.6, 0.1)),
			lock(v(0.24, 0.3, 0.3), v(0, 0.6, -0.45), "Wedge"),
		},
	},
}

-- appended, not reordered: saved looks store the id
for _, extra: Style in
	{
		{ id = "Messy", name = "Messy", catalog = 7259123616, native = 1 }, -- Black Messy Hairstyle (DIDIgamedev)
		{ id = "Scruffy", name = "Scruffy", catalog = 9007328131, native = 1 }, -- Black Scruffy Boy Hair (bunnexh)
		{ id = "Mullet", name = "Mullet", catalog = 7331212788, native = 1 }, -- Mullet Undercut (genkroco)
		{ id = "Bangs", name = "Bangs", catalog = 6239088262, native = 1 }, -- Black short hair w/ thin bangs (Zayacti)
		{ id = "Dreads", name = "Dreads", catalog = 9174355709, native = 1 }, -- Sideswept Dreads, Black (Roblox)
	} :: { Style }
do
	table.insert(HAIR, extra)
end

local FACIAL_HAIR: { Style } = {
	{ id = "None", name = "None" },
	{
		id = "Stubble",
		name = "Stubble",
		faceAlpha = 0.62,
		facePaint = {
			rect(0.5, 0.82, 0.74, 0.3, "hair", 0.4),
			rect(0.17, 0.64, 0.1, 0.3, "hair"),
			rect(0.83, 0.64, 0.1, 0.3, "hair"),
		},
	},
	{
		id = "Beard",
		name = "Full beard",
		facePaint = {
			rect(0.5, 0.84, 0.76, 0.34, "hair", 0.4),
			rect(0.15, 0.62, 0.11, 0.42, "hair"),
			rect(0.85, 0.62, 0.11, 0.42, "hair"),
			rect(0.5, 0.63, 0.32, 0.07, "hair", 0.5),
		},
	},
	{
		id = "Goatee",
		name = "Goatee",
		facePaint = {
			rect(0.5, 0.82, 0.2, 0.2, "hair", 0.4),
			rect(0.5, 0.63, 0.24, 0.05, "hair", 0.5),
		},
	},
	{
		id = "Moustache",
		name = "Moustache",
		facePaint = { rect(0.5, 0.63, 0.34, 0.07, "hair", 0.5) },
	},
}

-- Cosmetic gear slots. The first style of each slot is the default.
local GEAR: { [string]: { Style } } = {
	headwear = {
		{ id = "None", name = "None" },
		{
			id = "Beanie",
			name = "Beanie",
			primary = DARK,
			hidesHair = true,
			pieces = {
				{
					on = "Head",
					size = v(1.1, 0.5, 1.1),
					offset = v(0, 0.34, 0.03),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
				{
					on = "Head",
					size = v(1.13, 0.14, 1.13),
					offset = v(0, 0.12, 0.03),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
			},
		},
		{ id = "Hood", name = "Hood", primary = OLIVE, hidesHair = true, pieces = hood("primary") },
		{
			id = "Cap",
			name = "Field cap",
			primary = KHAKI,
			hidesHair = true,
			pieces = {
				{
					on = "Head",
					size = v(1.06, 0.32, 1.06),
					offset = v(0, 0.44, 0.02),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
				{
					on = "Head",
					size = v(0.8, 0.06, 0.5),
					offset = v(0, 0.3, -0.66),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
			},
		},
		{
			id = "Helmet",
			name = "Helmet",
			primary = OLIVE,
			hidesHair = true,
			pieces = {
				{
					on = "Head",
					size = v(1.22, 0.56, 1.24),
					offset = v(0, 0.38, 0.02),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
				{
					on = "Head",
					size = v(1.26, 0.08, 1.28),
					offset = v(0, 0.12, 0.02),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
			},
		},
	},
	gasMask = {
		{ id = "None", name = "None" },
		{
			id = "Respirator",
			name = "Gas mask",
			gear = { { asset = "GasMask", on = "Head" } },
			primary = RUBBER,
			secondary = Color3.fromRGB(70, 74, 64),
			hidesFace = true,
			pieces = {
				{
					on = "Head",
					size = v(0.56, 0.42, 0.26),
					offset = v(0, -0.24, -0.58),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
				{
					on = "Head",
					size = v(0.3, 0.26, 0.26),
					offset = v(-0.34, -0.3, -0.58),
					rot = v(0, 0, 90),
					shape = "Cylinder",
					color = "secondary",
					material = Enum.Material.Metal,
				},
				{
					on = "Head",
					size = v(0.3, 0.26, 0.26),
					offset = v(0.34, -0.3, -0.58),
					rot = v(0, 0, 90),
					shape = "Cylinder",
					color = "secondary",
					material = Enum.Material.Metal,
				},
				{
					on = "Head",
					size = v(1.04, 0.07, 1.04),
					offset = v(0, -0.08, 0),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
			},
		},
		{
			id = "FullMask",
			name = "Full gas mask",
			primary = RUBBER,
			secondary = GLASS,
			tertiary = Color3.fromRGB(70, 74, 64),
			hidesFace = true,
			pieces = {
				{
					on = "Head",
					size = v(0.98, 0.95, 0.2),
					offset = v(0, -0.02, -0.53),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
				{
					on = "Head",
					size = v(0.26, 0.26, 0.26),
					offset = v(-0.22, 0.12, -0.63),
					shape = "Ball",
					color = "secondary",
					material = Enum.Material.Glass,
					transparency = 0.2,
				},
				{
					on = "Head",
					size = v(0.26, 0.26, 0.26),
					offset = v(0.22, 0.12, -0.63),
					shape = "Ball",
					color = "secondary",
					material = Enum.Material.Glass,
					transparency = 0.2,
				},
				{
					on = "Head",
					size = v(0.42, 0.36, 0.36),
					offset = v(0, -0.36, -0.76),
					rot = v(0, 90, 0),
					shape = "Cylinder",
					color = "tertiary",
					material = Enum.Material.Metal,
				},
				{
					on = "Head",
					size = v(1.04, 0.08, 1.04),
					offset = v(0, 0.2, 0),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
			},
		},
	},
	faceCover = {
		{ id = "None", name = "None" },
		{
			id = "Balaclava",
			name = "Balaclava",
			primary = DARK,
			hidesFace = true,
			headColor = "primary",
			eyeBand = true,
		},
		{
			id = "Bandana",
			name = "Bandana",
			primary = Color3.fromRGB(110, 40, 36),
			hidesFace = true,
			pieces = {
				{
					on = "Head",
					size = v(1.05, 0.5, 1.05),
					offset = v(0, -0.27, -0.01),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
			},
		},
		{
			id = "BoneMask",
			name = "Bone mask",
			primary = Color3.fromRGB(222, 214, 192),
			secondary = Color3.fromRGB(20, 18, 16),
			hidesFace = true,
			pieces = {
				{
					on = "Head",
					size = v(0.9, 0.86, 0.12),
					offset = v(0, 0.02, -0.53),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
				{
					on = "Head",
					size = v(0.2, 0.12, 0.04),
					offset = v(-0.2, 0.08, -0.6),
					color = "secondary",
					material = Enum.Material.SmoothPlastic,
				},
				{
					on = "Head",
					size = v(0.2, 0.12, 0.04),
					offset = v(0.2, 0.08, -0.6),
					color = "secondary",
					material = Enum.Material.SmoothPlastic,
				},
				{
					on = "Head",
					size = v(0.3, 0.04, 0.04),
					offset = v(0, -0.22, -0.6),
					color = "secondary",
					material = Enum.Material.SmoothPlastic,
				},
			},
		},
		{
			id = "Shemagh",
			name = "Shemagh",
			primary = Color3.fromRGB(176, 166, 140),
			hidesFace = true,
			pieces = {
				{
					on = "Head",
					size = v(1.12, 0.55, 1.12),
					offset = v(0, -0.3, 0),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
				{
					on = "UpperTorso",
					size = v(0.7, 0.18, 1.1),
					offset = v(0, 0.52, 0),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
			},
		},
	},
	jacket = {
		{
			id = "Undershirt",
			name = "T-shirt",
			primary = Color3.fromRGB(176, 170, 154),
			shirt = CLOTHING.TeeBone,
			shortSleeves = true,
			paint = {
				{ parts = { "UpperTorso" }, color = "primary" },
				{ parts = UPPER_ARMS, color = "primary" },
			},
			prints = printSet({
				{
					parts = { "UpperTorso" },
					faces = { "Front" },
					patches = { rect(0.5, 0, 0.34, 0.2, "dark", 0.5), rect(0.5, 0, 0.27, 0.14, "skin", 0.5) },
				},
				{
					parts = { "UpperTorso" },
					faces = { "Back" },
					patches = { rect(0.5, 0, 0.34, 0.12, "dark", 0.5) },
				},
				cuffs(UPPER_ARMS, "dark", 0.08),
			}),
		},
		{
			id = "Hoodie",
			name = "Ash hoodie",
			primary = Color3.fromRGB(112, 112, 108),
			shirt = CLOTHING.HoodieAsh,
		},
		{
			id = "HoodieRust",
			name = "Rust hoodie",
			primary = Color3.fromRGB(116, 78, 62),
			shirt = CLOTHING.HoodieRust,
		},
		{
			id = "FieldJacket",
			name = "Olive field jacket",
			primary = Color3.fromRGB(88, 92, 66),
			shirt = CLOTHING.FieldJacketOlive,
		},
		{
			id = "Polo",
			name = "Slate polo",
			primary = Color3.fromRGB(78, 88, 98),
			shirt = CLOTHING.PoloSlate,
			shortSleeves = true,
		},
		{
			id = "SurvivorCoat",
			name = "Quilted jacket",
			shirt = CLOTHING.FieldJacketTan,
			primary = Color3.fromRGB(134, 116, 88),
			secondary = FUR,
			tertiary = Color3.fromRGB(110, 104, 92),
			paint = { { parts = { "UpperTorso" }, color = "primary" }, { parts = ARMS, color = "primary" } },
			prints = printSet({
				{
					parts = { "UpperTorso" },
					faces = { "Front" },
					patches = {
						rect(0.5, 0.55, 0.24, 1.1, "tertiary"),
						rect(0.2, 0.64, 0.2, 0.06, "dark"),
						rect(0.8, 0.64, 0.2, 0.06, "dark"),
					},
					seams = {
						seam(0.37, 0, 0.45, 0.78, 0.035, "dark"),
						seam(0.63, 0, 0.55, 0.78, 0.035, "dark"),
					},
				},
				{
					parts = { "UpperTorso" },
					faces = { "Back" },
					patches = { rect(0.5, 0.88, 0.7, 0.05, "dark") },
				},
				cuffs(LOWER_ARMS, "dark", 0.2),
			}),
			pieces = join({
				{
					on = "UpperTorso",
					size = v(0.66, 0.24, 1.22),
					offset = v(0, 0.48, 0.02),
					color = "secondary",
					material = Enum.Material.SmoothPlastic,
				},
			}, tails("primary", 3.2, 2.4)),
		},
		{
			id = "Parka",
			name = "Hooded parka",
			primary = Color3.fromRGB(70, 88, 56),
			hidesHair = true,
			paint = { { parts = TORSO, color = "primary" }, { parts = ARMS, color = "primary" } },
			prints = printSet({
				{
					parts = { "UpperTorso" },
					faces = { "Front" },
					patches = {
						rect(0.27, 0.42, 0.24, 0.09, "dark", 0.2),
						rect(0.73, 0.42, 0.24, 0.09, "dark", 0.2),
						rect(0.5, 0.13, 0.05, 0.08, METAL, 0.2),
					},
					seams = {
						seam(0.5, 0.08, 0.5, 1, 0.025, "dark"),
						seam(0.44, 0, 0.43, 0.24, 0.014, CORD),
						seam(0.56, 0, 0.57, 0.24, 0.014, CORD),
					},
				},
				{
					parts = { "UpperTorso" },
					faces = { "Back" },
					seams = { seam(0, 0.25, 1, 0.25, 0.03, "dark") },
				},
				{
					parts = { "LowerTorso" },
					faces = { "Front" },
					patches = { rect(0.5, 0.85, 1, 0.3, "dark") },
					seams = { seam(0.5, 0, 0.5, 1, 0.1, "dark") },
				},
				cuffs(LOWER_ARMS, "dark", 0.16),
			}),
			pieces = hood("primary"),
		},
		{
			id = "Tactical",
			name = "Tactical jacket",
			primary = Color3.fromRGB(34, 36, 38),
			paint = { { parts = { "UpperTorso" }, color = "primary" }, { parts = ARMS, color = "primary" } },
			prints = printSet({
				{
					parts = { "UpperTorso" },
					faces = { "Front" },
					patches = {
						rect(0.27, 0.36, 0.24, 0.05, "light"),
						rect(0.73, 0.36, 0.24, 0.05, "light"),
						rect(0.27, 0.46, 0.22, 0.14, "dark", 0.1),
						rect(0.73, 0.46, 0.22, 0.14, "dark", 0.1),
					},
					seams = { seam(0.5, 0.1, 0.5, 1, 0.025, "light") },
				},
				{
					parts = { "RightUpperArm" },
					faces = { "Outer" },
					patches = { rect(0.5, 0.35, 0.5, 0.28, "accent1", 0.12) },
				},
				cuffs(LOWER_ARMS, "light", 0.1),
			}),
			pieces = {
				{
					on = "UpperTorso",
					size = v(0.68, 0.2, 1.06),
					offset = v(0, 0.5, 0),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
			},
		},
		{
			id = "LabCoat",
			name = "Lab coat",
			primary = Color3.fromRGB(226, 228, 224),
			secondary = Color3.fromRGB(56, 62, 74),
			tertiary = Color3.fromRGB(110, 132, 160),
			paint = { { parts = { "UpperTorso" }, color = "primary" }, { parts = ARMS, color = "primary" } },
			prints = printSet({
				{
					parts = { "UpperTorso" },
					faces = { "Front" },
					patches = {
						rect(0.5, 0.5, 0.22, 1, "tertiary"),
						rect(0.5, 0.52, 0.06, 0.62, "secondary"),
						rect(0.74, 0.46, 0.18, 0.14, "dark", 0.1),
						rect(0.71, 0.37, 0.025, 0.1, Color3.fromRGB(40, 60, 120)),
						rect(0.76, 0.37, 0.025, 0.1, Color3.fromRGB(140, 40, 36)),
					},
					seams = { seam(0.38, 0, 0.45, 0.8, 0.03, "dark"), seam(0.62, 0, 0.55, 0.8, 0.03, "dark") },
				},
				cuffs(LOWER_ARMS, "dark", 0.12),
			}),
			pieces = tails("primary", 3, 2.6),
		},
		{
			id = "Rags",
			name = "Torn shirt",
			primary = Color3.fromRGB(120, 116, 104),
			paint = {
				{ parts = { "UpperTorso" }, color = "primary" },
				{ parts = UPPER_ARMS, color = "primary" },
			},
			prints = printSet({
				{
					parts = { "UpperTorso" },
					faces = { "Front", "Back" },
					patches = {
						rect(0.5, 0, 0.34, 0.2, "dark", 0.5),
						rect(0.3, 0.6, 0.16, 0.22, "skin", 0.4), -- holes
						rect(0.72, 0.35, 0.12, 0.14, "skin", 0.4),
						rect(0.62, 0.75, 0.3, 0.12, Color3.fromRGB(86, 30, 26), 0.5), -- old blood
					},
				},
				cuffs(UPPER_ARMS, "dark", 0.1),
			}),
		},
		{
			id = "FieldShirt",
			name = "Field shirt",
			primary = Color3.fromRGB(86, 96, 64),
			paint = {
				{ parts = { "UpperTorso" }, color = "primary" },
				{ parts = UPPER_ARMS, color = "primary" },
			},
			prints = printSet({
				{
					parts = { "UpperTorso" },
					faces = { "Front" },
					patches = {
						rect(0.5, 0, 0.3, 0.16, "skin", 0.5),
						rect(0.27, 0.42, 0.24, 0.16, "dark", 0.1),
						rect(0.73, 0.42, 0.24, 0.16, "dark", 0.1),
						rect(0.27, 0.34, 0.26, 0.05, "light"),
						rect(0.73, 0.34, 0.26, 0.05, "light"),
					},
					seams = { seam(0.5, 0.08, 0.5, 1, 0.02, "dark") },
				},
				cuffs(UPPER_ARMS, "dark", 0.16), -- rolled sleeves
			}),
		},
		{
			id = "Robe",
			name = "Hooded robe",
			primary = Color3.fromRGB(92, 32, 36),
			secondary = Color3.fromRGB(196, 182, 150),
			hidesHair = true,
			paint = {
				{ parts = TORSO, color = "primary" },
				{ parts = ARMS, color = "primary" },
				{ parts = LEGS, color = "primary" },
			},
			prints = printSet({
				{
					parts = { "UpperTorso" },
					faces = { "Front" },
					seams = { seam(0.5, 0.1, 0.5, 1, 0.03, "dark") },
				},
				{
					parts = { "LowerTorso" },
					faces = { "Front", "Back" },
					patches = { rect(0.5, 0.45, 1, 0.35, "secondary") }, -- rope belt
				},
				{
					parts = { "LowerTorso" },
					faces = { "Front" },
					patches = { rect(0.42, 0.9, 0.05, 0.6, "secondary") },
				},
				cuffs(LOWER_ARMS, "dark", 0.3), -- wide sleeves
				cuffs(LOWER_LEGS, "dark", 0.14), -- hem
			}),
			pieces = hood("primary"),
		},
		{
			id = "Hazmat",
			name = "Hazmat suit",
			primary = Color3.fromRGB(196, 168, 52),
			hidesHair = true,
			paint = {
				{ parts = TORSO, color = "primary" },
				{ parts = ARMS, color = "primary" },
				{ parts = LEGS, color = "primary" },
			},
			prints = printSet({
				{
					parts = { "UpperTorso" },
					faces = { "Front" },
					patches = {
						rect(0.74, 0.34, 0.26, 0.16, Color3.fromRGB(230, 230, 224), 0.08),
						rect(0.74, 0.34, 0.2, 0.04, DARK),
					},
					seams = { seam(0.5, 0.06, 0.5, 1, 0.03, "dark") },
				},
				{
					parts = { "LowerTorso" },
					faces = { "Front", "Back" },
					patches = { rect(0.5, 0.5, 1, 0.6, TAPE) },
				},
				cuffs(LOWER_ARMS, TAPE, 0.24),
				{ parts = LOWER_LEGS, faces = AROUND, patches = { rect(0.5, 0.5, 1, 0.12, TAPE) } },
			}),
			pieces = hood("primary"),
		},
	},
	chestRig = {
		{ id = "None", name = "None" },
		{
			id = "PlateCarrier",
			name = "Plate carrier",
			primary = OLIVE,
			pieces = {
				{
					on = "UpperTorso",
					size = v(0.9, 0.72, 0.24),
					offset = v(0, 0.02, -0.58),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
				{
					on = "UpperTorso",
					size = v(0.9, 0.72, 0.2),
					offset = v(0, 0.02, 0.58),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
				{
					on = "UpperTorso",
					size = v(0.16, 0.3, 0.16),
					offset = v(-0.28, -0.24, -0.74),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
				{
					on = "UpperTorso",
					size = v(0.16, 0.3, 0.16),
					offset = v(0, -0.24, -0.74),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
				{
					on = "UpperTorso",
					size = v(0.16, 0.3, 0.16),
					offset = v(0.28, -0.24, -0.74),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
			},
		},
		{
			id = "Bandolier",
			name = "Bandolier",
			primary = LEATHER,
			secondary = Color3.fromRGB(176, 140, 60),
			pieces = {
				{
					on = "UpperTorso",
					size = v(0.14, 1.3, 1.12),
					offset = v(0, 0, 0),
					rot = v(0, 0, 38),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
				{
					on = "UpperTorso",
					size = v(0.1, 1.1, 0.1),
					offset = v(0.02, 0, -0.6),
					rot = v(0, 0, 38),
					color = "secondary",
					material = Enum.Material.Metal,
				},
			},
		},
		{
			id = "ChestRig",
			name = "Chest rig",
			primary = KHAKI,
			pieces = {
				{
					on = "UpperTorso",
					size = v(0.86, 0.32, 0.3),
					offset = v(0, -0.18, -0.62),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
				{
					on = "UpperTorso",
					size = v(0.1, 1.02, 1.08),
					offset = v(-0.3, 0.02, 0),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
				{
					on = "UpperTorso",
					size = v(0.1, 1.02, 1.08),
					offset = v(0.3, 0.02, 0),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
			},
		},
	},
	backpack = {
		{ id = "None", name = "None" },
		{
			id = "Rucksack",
			name = "Rucksack",
			gear = { { asset = "Rucksack", on = "UpperTorso" } },
			primary = OLIVE,
			secondary = Color3.fromRGB(110, 90, 66),
			pieces = {
				{
					on = "UpperTorso",
					size = v(0.88, 0.95, 0.62),
					offset = v(0, -0.06, 0.82),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
				{
					on = "UpperTorso",
					size = v(0.92, 0.18, 0.3),
					offset = v(0, 0.52, 0.86),
					shape = "Cylinder",
					color = "secondary",
					material = Enum.Material.SmoothPlastic,
				},
			},
		},
		{
			id = "AssaultPack",
			name = "Assault pack",
			primary = Color3.fromRGB(44, 46, 48),
			pieces = {
				{
					on = "UpperTorso",
					size = v(0.78, 0.8, 0.46),
					offset = v(0, 0.04, 0.74),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
			},
		},
		{
			id = "Satchel",
			name = "Satchel",
			gear = {
				{ asset = "SatchelBag", on = "LowerTorso" },
				{ asset = "SatchelStrap", on = "UpperTorso" },
			},
			primary = LEATHER,
			pieces = {
				{
					on = "LowerTorso",
					size = v(0.3, 1.6, 0.6),
					offset = v(0.58, -0.6, 0.1),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
				{
					on = "UpperTorso",
					size = v(0.08, 1.3, 1.1),
					offset = v(0, 0, 0),
					rot = v(0, 0, -38),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
			},
		},
	},
	gloves = {
		{ id = "None", name = "None" },
		{
			id = "Fingerless",
			name = "Fingerless",
			primary = DARK,
			pieces = {
				{
					on = "LeftHand",
					size = v(1.06, 0.6, 1.06),
					offset = v(0, 0.22, 0),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
				{
					on = "RightHand",
					size = v(1.06, 0.6, 1.06),
					offset = v(0, 0.22, 0),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
			},
		},
		{
			id = "Tactical",
			name = "Tactical",
			primary = Color3.fromRGB(40, 40, 38),
			paint = { { parts = HANDS, color = "primary" } },
		},
		{
			id = "Work",
			name = "Work gloves",
			primary = Color3.fromRGB(150, 120, 80),
			paint = { { parts = HANDS, color = "primary" } },
		},
	},
	pants = {
		{
			id = "Cargo",
			name = "Cargo pants",
			primary = KHAKI,
			trousers = CLOTHING.CargoDrab,
			paint = { { parts = LEGS, color = "primary" }, { parts = { "LowerTorso" }, color = "primary" } },
			prints = withBelt({
				{
					parts = UPPER_LEGS,
					faces = { "Front" },
					mirror = true,
					seams = { seam(0.62, 0.02, 0.98, 0.3, 0.03, "dark") },
				},
				{
					parts = UPPER_LEGS,
					faces = { "Outer" },
					patches = { rect(0.5, 0.6, 0.62, 0.34, "dark", 0.1), rect(0.5, 0.44, 0.66, 0.08, "dark") },
				},
				{
					parts = LOWER_LEGS,
					faces = { "Front" },
					patches = { rect(0.5, 0.18, 0.9, 0.025, "dark") },
				},
			}),
		},
		{
			id = "Jeans",
			trousers = CLOTHING.JeansFaded,
			name = "Jeans",
			primary = Color3.fromRGB(62, 74, 96),
			paint = { { parts = LEGS, color = "primary" }, { parts = { "LowerTorso" }, color = "primary" } },
			prints = withBelt({
				{
					parts = UPPER_LEGS,
					faces = { "Front" },
					mirror = true,
					seams = { seam(0.6, 0.02, 0.95, 0.28, 0.03, "light") },
				},
				{
					parts = UPPER_LEGS,
					faces = { "Back" },
					patches = { rect(0.5, 0.24, 0.5, 0.28, "dark", 0.15) },
				},
				{ parts = LEGS, faces = { "Outer" }, seams = { seam(0.5, 0, 0.5, 1, 0.025, "light") } },
			}),
		},
		{
			id = "Tactical",
			name = "Tactical pants",
			primary = Color3.fromRGB(38, 40, 42),
			secondary = Color3.fromRGB(26, 26, 28),
			paint = { { parts = LEGS, color = "primary" }, { parts = { "LowerTorso" }, color = "primary" } },
			prints = withBelt({
				{
					parts = UPPER_LEGS,
					faces = { "Front" },
					mirror = true,
					patches = {
						rect(0.44, 0.52, 0.42, 0.3, "dark", 0.1),
						rect(0.44, 0.38, 0.46, 0.05, "light"),
					},
				},
			}),
			pieces = {
				{
					on = "LeftLowerLeg",
					size = v(0.62, 0.32, 0.2),
					offset = v(0, 0.36, -0.54),
					color = "secondary",
					material = Enum.Material.SmoothPlastic,
				},
				{
					on = "RightLowerLeg",
					size = v(0.62, 0.32, 0.2),
					offset = v(0, 0.36, -0.54),
					color = "secondary",
					material = Enum.Material.SmoothPlastic,
				},
			},
		},
		{
			id = "Torn",
			name = "Torn trousers",
			primary = Color3.fromRGB(70, 66, 58),
			paint = { { parts = LEGS, color = "primary" }, { parts = { "LowerTorso" }, color = "primary" } },
			prints = withBelt({
				{
					parts = UPPER_LEGS,
					faces = { "Front" },
					mirror = true,
					patches = { rect(0.4, 0.7, 0.3, 0.2, "skin", 0.4) },
				},
				{ parts = LOWER_LEGS, faces = AROUND, patches = { rect(0.5, 0.95, 1, 0.14, "skin") } },
			}),
		},
		{
			id = "Fatigues",
			name = "Olive fatigues",
			primary = OLIVE,
			paint = { { parts = LEGS, color = "primary" }, { parts = { "LowerTorso" }, color = "primary" } },
			prints = withBelt({
				{
					parts = UPPER_LEGS,
					faces = { "Outer" },
					patches = { rect(0.5, 0.6, 0.62, 0.34, "dark", 0.1), rect(0.5, 0.44, 0.66, 0.08, "dark") },
				},
				{
					parts = LOWER_LEGS,
					faces = { "Front" },
					patches = { rect(0.5, 0.2, 0.7, 0.22, "dark", 0.2) },
				},
			}),
		},
	},
	boots = {
		{
			id = "Work",
			name = "Work boots",
			primary = LEATHER,
			paint = { { parts = FEET, color = "primary" } },
			pieces = {
				{
					on = "LeftLowerLeg",
					size = v(1.06, 0.3, 1.06),
					offset = v(0, -0.36, 0),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
				{
					on = "RightLowerLeg",
					size = v(1.06, 0.3, 1.06),
					offset = v(0, -0.36, 0),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
			},
		},
		{
			id = "Combat",
			name = "Combat boots",
			primary = DARK,
			paint = { { parts = FEET, color = "primary" } },
			pieces = {
				{
					on = "LeftLowerLeg",
					size = v(1.06, 0.48, 1.06),
					offset = v(0, -0.28, 0),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
				{
					on = "RightLowerLeg",
					size = v(1.06, 0.48, 1.06),
					offset = v(0, -0.28, 0),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
			},
		},
		{
			id = "Sneakers",
			name = "Sneakers",
			primary = Color3.fromRGB(170, 170, 164),
			paint = { { parts = FEET, color = "primary" } },
		},
	},
	holster = {
		{ id = "None", name = "None" },
		{
			id = "Thigh",
			name = "Thigh holster",
			primary = DARK,
			pieces = {
				{
					on = "RightUpperLeg",
					size = v(0.34, 0.6, 0.6),
					offset = v(0.6, -0.08, 0),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
			},
		},
		{
			id = "Hip",
			name = "Hip holster",
			primary = LEATHER,
			pieces = {
				{
					on = "LowerTorso",
					size = v(0.14, 1.6, 0.56),
					offset = v(0.56, -0.5, 0),
					color = "primary",
					material = Enum.Material.SmoothPlastic,
				},
			},
		},
	},
}

-- The old blocky and paint-only styles, gone from the lists, and what each became: saved
-- looks, presets and faction outfits that still name one get its replacement (sanitize).
local REPLACED: { [string]: { [string]: string } } = {
	headwear = {
		Beanie = "BeanieCharcoal",
		Hood = "HoodUpCharcoal",
		Cap = "BallCapOlive",
		Helmet = "HelmetOlive",
	},
	gasMask = { Respirator = "GasMaskBlack", FullMask = "GasMaskOlive" },
	faceCover = {
		Bandana = "BandanaRed",
		BoneMask = "BoneMaskBone",
		Shemagh = "GaiterTan",
		Balaclava = "KnitBalaclavaBlack",
	},
	jacket = {
		Parka = "PufferOlive",
		Tactical = "TacticalBlack",
		FieldShirt = "BDUWoodland",
		LabCoat = "LabCoat",
		Rags = "Rags",
		Robe = "Robe",
		Hazmat = "Hazmat",
	},
	chestRig = { PlateCarrier = "CarrierOlive", Bandolier = "None", ChestRig = "RigOlive" },
	backpack = { AssaultPack = "RucksackBlack", Rucksack = "RucksackOlive", Satchel = "SatchelCanvas" },
	gloves = { Fingerless = "FingerlessBlack", Tactical = "LeatherGlovesBlack", Work = "LeatherGlovesTan" },
	pants = { Tactical = "TacticalPantsBlack", Torn = "RagsPants", Fatigues = "BDUPantsWoodland" },
	boots = { Work = "None", Combat = "None", Sneakers = "None" },
	holster = { Thigh = "HolsterThighBlack", Hip = "HolsterHipBrown" },
}
for slot, gone in REPLACED do
	local list = GEAR[slot]
	if list then
		for index = #list, 1, -1 do
			local style = list[index]
			if gone[style.id] then
				table.remove(list, index)
			elseif style.shirt or style.trousers then
				style.pieces = nil -- the painted garment is the whole look
			end
		end
	end
end
table.insert(GEAR.boots, 1, { id = "None", name = "None" })

-- The painted wardrobe (Config/Wardrobe): every garment not already listed above.
do
	local function listed(list: { Style }, id: string, template: string): boolean
		for _, style in list do
			if style.id == id or style.shirt == template or style.trousers == template then
				return true
			end
		end
		return false
	end
	for _, item in Wardrobe.shirts do
		if not listed(GEAR.jacket, item.id, item.template) then
			table.insert(GEAR.jacket, {
				id = item.id,
				name = item.name,
				primary = item.primary,
				shirt = item.template,
				shortSleeves = if item.short then true else nil,
			})
		end
	end
	for _, item in Wardrobe.pants do
		if not listed(GEAR.pants, item.id, item.template) then
			table.insert(
				GEAR.pants,
				{ id = item.id, name = item.name, primary = item.primary, trousers = item.template }
			)
		end
	end
end

-- The modelled kit (Config/Accessories), in every colourway; the new slots start empty.
for _, slot in { "coat", "neck", "eyewear", "armor", "belt" } do
	if GEAR[slot] == nil then
		GEAR[slot] = { { id = "None", name = "None" } }
	end
end
-- no trousers on: bare legs (a character is dressed from what it wears, AppearanceService)
table.insert(GEAR.pants, { id = "None", name = "None" })
local EXTRA_SLOTS: { [string]: string } = { extraBackpack = "backpack", extraFaceCover = "faceCover" }
for key, styles in Accessories :: { [string]: { Accessories.Accessory } } do
	local slot = EXTRA_SLOTS[key] or key
	local list = GEAR[slot]
	if list then
		for _, accessory in styles do
			table.insert(list, {
				id = accessory.id,
				name = accessory.name,
				primary = accessory.primary,
				secondary = accessory.secondary,
				tertiary = accessory.tertiary,
				gear = accessory.gear,
				hidesHair = accessory.hidesHair,
				hidesFace = accessory.hidesFace,
			})
		end
	end
end

-- Order matters: later paints win (gloves over sleeves, suits over trousers),
-- and a paint wipes earlier prints off the parts it covers.
local SLOT_ORDER = {
	"pants",
	"boots",
	"jacket",
	"coat",
	"neck",
	"gloves",
	"chestRig",
	"backpack",
	"holster",
	"faceCover",
	"gasMask",
	"eyewear",
	"armor",
	"belt",
	"headwear",
}

local SLOT_NAMES: { [string]: string } = {
	headwear = "Headwear",
	gasMask = "Gas mask",
	faceCover = "Face cover",
	chestRig = "Chest rig",
	jacket = "Shirt / jacket",
	coat = "Coat",
	neck = "Neck",
	eyewear = "Eyewear",
	armor = "Pads / armor",
	belt = "Belt",
	backpack = "Backpack",
	gloves = "Gloves",
	pants = "Pants",
	boots = "Boots",
	holster = "Holster",
}

local DEFAULT: Appearance = {
	body = "Average",
	skin = 3,
	face = "Steady",
	eyes = "Steady",
	brows = "Straight",
	nose = "None", -- no nose, as the reference faces are drawn
	mouth = "Flat",
	eyeColor = 1,
	hair = "Scruffy",
	hairColor = 1,
	facialHair = "None",
	marks = "None",
	pierceNose = "None",
	pierceBrow = "None",
	pierceLip = "None",
	tattoo = "None",
	headwear = "None",
	gasMask = "None",
	faceCover = "None",
	jacket = "Hoodie",
	coat = "None",
	neck = "None",
	eyewear = "None",
	armor = "None",
	belt = "None",
	chestRig = "None",
	backpack = "Rucksack",
	gloves = "None",
	pants = "Cargo",
	boots = "None",
	holster = "None",
	emblem = "Ember",
	accent1 = 1,
	accent2 = 8,
}

-- One-click looks: whole characters built the way Deepwoken builds an outfit, in layers. A
-- modelled coat over a painted shirt, something round the neck, a hat, a face, pads, a belt,
-- a pack. `outfit` fills every slot a look doesn't name with "None", so switching looks never
-- leaves a piece of the last one behind.
local function outfit(pieces: { [string]: string }): Appearance
	local look: { [string]: string } = {
		headwear = "None",
		gasMask = "None",
		faceCover = "None",
		coat = "None",
		neck = "None",
		eyewear = "None",
		armor = "None",
		belt = "None",
		chestRig = "None",
		backpack = "None",
		gloves = "None",
		boots = "None",
		holster = "None",
	}
	for slot, id in pieces do
		look[slot] = id
	end
	return look :: any
end

local PRESETS: { { id: string, name: string, look: Appearance } } = {
	{
		id = "Drifter",
		name = "Drifter",
		look = outfit({
			jacket = "FlannelBrown",
			coat = "DusterTan",
			neck = "ScarfRed",
			headwear = "WesternBrown",
			belt = "KitField",
			pants = "JeansDark",
			boots = "TallBootsBrown",
			gloves = "FingerlessOlive",
			backpack = "PathfinderCanvas",
			holster = "HolsterHipBrown",
		}),
	},
	{
		id = "Scout",
		name = "Wasteland scout",
		look = outfit({
			jacket = "ThermalGrey",
			coat = "LongcoatOlive",
			neck = "NeckWrapSand",
			headwear = "BoonieDrab",
			faceCover = "BandanaTan",
			eyewear = "JarGogglesRag",
			armor = "PadsTan",
			belt = "KitField",
			pants = "CargoKhaki",
			boots = "WorkBootsBrown",
			gloves = "FingerlessOlive",
			backpack = "SatchelCanvas",
		}),
	},
	{
		id = "Ranger",
		name = "Winter ranger",
		look = outfit({
			jacket = "SweaterMoss",
			coat = "ParkaOlive",
			neck = "FurMantleFur",
			headwear = "BeanieOlive",
			eyewear = "GogglesBlack",
			belt = "BeltOlive",
			pants = "BDUPantsWoodland",
			boots = "FurBootsBrown",
			gloves = "LeatherGlovesBrown",
			backpack = "RucksackOlive",
		}),
	},
	{
		id = "Shadow",
		name = "Black tactical",
		look = outfit({
			jacket = "TacticalBlack",
			chestRig = "CarrierBlack",
			headwear = "HelmetBlack",
			faceCover = "KnitBalaclavaBlack",
			eyewear = "ShootersBlack",
			armor = "PadsBlack",
			belt = "BeltBlack",
			pants = "TacticalPantsBlack",
			boots = "CombatBootsBlack",
			gloves = "LeatherGlovesBlack",
			backpack = "RucksackBlack",
			holster = "HolsterThighBlack",
		}),
	},
	{
		id = "Courier",
		name = "Night courier",
		look = outfit({
			jacket = "HoodieBlack",
			coat = "TrenchSlate",
			neck = "ScarfGrey",
			headwear = "HoodUpCharcoal",
			faceCover = "HockeyMaskBone",
			belt = "BeltBlack",
			pants = "JeansBlack",
			boots = "TallBootsBlack",
			gloves = "FingerlessBlack",
			backpack = "PathfinderRed",
		}),
	},
	{
		id = "Marshal",
		name = "Marshal",
		look = outfit({
			jacket = "Police",
			coat = "TrenchKhaki",
			headwear = "FedoraBrown",
			eyewear = "AviatorsGold",
			armor = "BandolierLeather",
			belt = "BeltOlive",
			pants = "ChinosTan",
			boots = "WorkBootsBrown",
			gloves = "LeatherGlovesBrown",
			holster = "HolsterHipBrown",
		}),
	},
	{
		id = "Mechanic",
		name = "Mechanic",
		look = outfit({
			jacket = "CoverallGrey",
			headwear = "HardHatYellow",
			faceCover = "RespiratorBlack",
			eyewear = "WeldingBrass",
			armor = "PadsBlack",
			belt = "LanternBrass",
			pants = "CoverallPantsGrey",
			boots = "WorkBootsBlack",
			gloves = "LeatherGlovesTan",
			backpack = "SatchelOlive",
		}),
	},
	{
		id = "Hazmat",
		name = "Hazmat",
		look = outfit({
			jacket = "Hazmat",
			chestRig = "RigBlack",
			gasMask = "GasMaskBlack",
			belt = "BeltBlack",
			pants = "HazmatPants",
			boots = "CombatBootsBlack",
			gloves = "LeatherGlovesBlack",
			backpack = "RucksackBlack",
		}),
	},
}

local function byId<T>(list: { T }, id: unknown): T?
	for _, entry in list do
		if (entry :: any).id == id then
			return entry
		end
	end
	return nil
end

local Appearance = {}

Appearance.SKIN_TONES = SKIN_TONES
Appearance.HAIR_COLORS = HAIR_COLORS
Appearance.EYE_COLORS = EYE_COLORS
Appearance.ACCENTS = ACCENTS
Appearance.BODY_TYPES = BODY_TYPES
Appearance.FACES = FACES
Appearance.FACE_PARTS = FaceParts
Appearance.TATTOOS = TATTOOS
Appearance.EMBLEMS = EMBLEMS
Appearance.HAIR = HAIR
Appearance.FACIAL_HAIR = FACIAL_HAIR
Appearance.GEAR = GEAR
Appearance.SLOT_ORDER = SLOT_ORDER
Appearance.SLOT_NAMES = SLOT_NAMES
Appearance.DEFAULT = DEFAULT
Appearance.PRESETS = PRESETS

-- Option lists for each appearance key: ids (style keys) or palette sizes (color keys).
function Appearance.options(key: string): ({ { id: string, name: string } }?, number?)
	if key == "body" then
		return BODY_TYPES :: any, nil
	elseif key == "eyes" then
		return FaceParts.eyes :: any, nil
	elseif key == "brows" then
		return FaceParts.brows :: any, nil
	elseif key == "nose" then
		return FaceParts.noses :: any, nil
	elseif key == "mouth" then
		return FaceParts.mouths :: any, nil
	elseif key == "face" then
		return FACES :: any, nil
	elseif key == "hair" then
		return HAIR :: any, nil
	elseif key == "facialHair" then
		return FaceParts.facialHair :: any, nil
	elseif key == "marks" or key == "pierceNose" or key == "pierceBrow" or key == "pierceLip" then
		return (FaceParts :: any)[key], nil
	elseif key == "tattoo" then
		return TATTOOS :: any, nil
	elseif key == "emblem" then
		return EMBLEMS :: any, nil
	elseif GEAR[key] then
		return GEAR[key] :: any, nil
	elseif key == "skin" then
		return nil, #SKIN_TONES
	elseif key == "hairColor" then
		return nil, #HAIR_COLORS
	elseif key == "eyeColor" then
		return nil, #EYE_COLORS
	elseif key == "accent1" or key == "accent2" then
		return nil, #ACCENTS
	end
	return nil, nil
end

-- A complete, valid appearance from untrusted input: unknown keys dropped,
-- invalid or missing values replaced by the default.
function Appearance.sanitize(raw: unknown): Appearance
	local result: Appearance = table.clone(DEFAULT)
	if type(raw) ~= "table" then
		return result
	end
	local input = raw :: { [unknown]: unknown }
	for key in DEFAULT do
		local value = input[key]
		local replaced = REPLACED[key]
		if replaced and type(value) == "string" and replaced[value] then
			value = replaced[value]
		end
		local list, count = Appearance.options(key)
		local validStyle = list ~= nil and type(value) == "string" and byId(list, value) ~= nil
		local validColor = count ~= nil
			and type(value) == "number"
			and value % 1 == 0
			and value >= 1
			and value <= count
		if validStyle or validColor then
			result[key] = value :: any
		end
	end
	return result
end

function Appearance.style(slot: string, id: unknown): Style?
	local list = GEAR[slot]
	return if list then byId(list, id) else nil
end

function Appearance.find<T>(list: { T }, id: unknown): T?
	return byId(list, id)
end

return Appearance
