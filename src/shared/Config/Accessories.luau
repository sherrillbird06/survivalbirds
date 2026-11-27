--!strict
-- The wearable kit from assets/blender/scripts/build_wear.py (ReplicatedStorage.Assets.Gear),
-- in every colourway, by appearance slot. Config/Appearance adds these to its own lists. On each
-- model, Cloth takes a style's primary colour, Trim its secondary and Fur its tertiary (see
-- Util/Look); leather, metal and the rest keep their own.

type Gear = { asset: string, on: string }
export type Accessory = {
	id: string,
	name: string,
	primary: Color3,
	secondary: Color3,
	tertiary: Color3,
	gear: { Gear },
	hidesHair: boolean?,
	hidesFace: boolean?,
}

local function c(r: number, g: number, b: number): Color3
	return Color3.fromRGB(r, g, b)
end

-- colours a world twenty years gone would have left
local P = {
	Charcoal = c(56, 56, 58),
	Black = c(32, 32, 34),
	Olive = c(84, 90, 62),
	Drab = c(104, 98, 74),
	Khaki = c(146, 128, 96),
	Tan = c(160, 136, 100),
	Sand = c(178, 160, 124),
	Brown = c(92, 66, 46),
	Rust = c(130, 70, 50),
	Red = c(132, 40, 38),
	Maroon = c(92, 36, 40),
	Navy = c(44, 52, 76),
	Slate = c(76, 88, 100),
	Teal = c(52, 104, 104),
	Grey = c(112, 112, 108),
	Cream = c(196, 186, 162),
	White = c(206, 202, 192),
	Mustard = c(166, 132, 56),
	Yellow = c(206, 170, 44),
	Orange = c(206, 108, 40),
	Fur = c(184, 168, 140),
	DarkFur = c(70, 60, 50),
	WhiteFur = c(220, 214, 200),
}

local function on(asset: string, part: string): Gear
	return { asset = asset, on = part }
end

local function both(asset: string, limb: string): { Gear }
	return { on(asset, "Left" .. limb), on(asset, "Right" .. limb) }
end

local function join(...: { Gear }): { Gear }
	local all = {}
	for _, list in { ... } do
		table.move(list, 1, #list, #all + 1, all)
	end
	return all
end

-- One style per colourway: { suffix, primary, secondary?, tertiary? }.
local function ways(
	id: string,
	name: string,
	gear: { Gear },
	colours: { { any } },
	flags: { hidesHair: boolean?, hidesFace: boolean? }?
): { Accessory }
	local out = {}
	for _, way in colours do
		local primary = way[2]
		table.insert(out, {
			id = id .. way[1],
			name = way[1] .. " " .. name,
			primary = primary,
			secondary = way[3] or primary:Lerp(Color3.new(0, 0, 0), 0.4),
			tertiary = way[4] or P.Fur,
			gear = gear,
			hidesHair = flags and flags.hidesHair,
			hidesFace = flags and flags.hidesFace,
		})
	end
	return out
end

local function coat(model: string): { Gear }
	return join(
		{ on(model .. "Body", "UpperTorso"), on(model .. "Skirt", "LowerTorso") },
		both(model .. "SleeveUp", "UpperArm"),
		both(model .. "SleeveLow", "LowerArm")
	)
end

local function boots(model: string): { Gear }
	return join(both(model .. "Shaft", "LowerLeg"), both(model .. "Foot", "Foot"))
end

-- Tints for the baked, realistic gear (Config/GearLooks): it carries its colour in its texture,
-- so white leaves it as it is and the others shade it.
local AS_BAKED = c(255, 255, 255)
local DUSTY = c(232, 222, 200)
local BLACKED = c(118, 120, 124)

local HAT = { hidesHair = true }
local MASK = { hidesFace = true }

local function all(...: { Accessory }): { Accessory }
	local list = {}
	for _, group in { ... } do
		table.move(group, 1, #group, #list + 1, list)
	end
	return list
end

return table.freeze({
	headwear = all(
		ways("Beanie", "beanie", { on("Beanie", "Head") }, {
			{ "Charcoal", P.Charcoal },
			{ "Olive", P.Olive },
			{ "Rust", P.Rust },
			{ "Navy", P.Navy },
			{ "Cream", P.Cream },
		}, HAT),
		ways("Fedora", "fedora", { on("Fedora", "Head") }, {
			{ "Grey", P.Grey, P.Black },
			{ "Brown", P.Brown, P.Tan },
			{ "Black", P.Black, P.Red },
			{ "Tan", P.Tan, P.Brown },
		}, HAT),
		ways(
			"Western",
			"western hat",
			{ on("WesternHat", "Head") },
			{ { "Brown", P.Brown }, { "Black", P.Black }, { "Sand", P.Sand } },
			HAT
		),
		ways(
			"Boonie",
			"boonie",
			{ on("Boonie", "Head") },
			{ { "Olive", P.Olive }, { "Khaki", P.Khaki }, { "Drab", P.Drab }, { "Black", P.Black } },
			HAT
		),
		ways(
			"PatrolCap",
			"patrol cap",
			{ on("PatrolCap", "Head") },
			{ { "Navy", P.Navy, P.Black }, { "Olive", P.Olive, P.Black }, { "Slate", P.Slate, P.Black } },
			HAT
		),
		ways("BallCap", "cap", { on("BallCap", "Head") }, {
			{ "Red", P.Red },
			{ "Navy", P.Navy },
			{ "Black", P.Black },
			{ "Olive", P.Olive },
			{ "Tan", P.Tan },
		}, HAT),
		ways(
			"HardHat",
			"hard hat",
			{ on("HardHat", "Head") },
			{ { "Yellow", P.Yellow }, { "Orange", P.Orange }, { "White", P.White } },
			HAT
		),
		ways(
			"Helmet",
			"helmet",
			{ on("Helmet", "Head") },
			{ { "Olive", P.Olive }, { "Desert", P.Sand }, { "Black", P.Black } },
			HAT
		),
		ways("HoodUp", "hood", { on("Hood", "Head") }, {
			{ "Charcoal", P.Charcoal, P.Red },
			{ "Brown", P.Brown, P.Tan },
			{ "Olive", P.Olive, P.Khaki },
			{ "Black", P.Black, P.White },
		}, HAT),
		ways(
			"KnitBand",
			"knit cap",
			{ on("KnitBand", "Head") },
			{ { "Red", P.Red }, { "Charcoal", P.Charcoal }, { "Mustard", P.Mustard } },
			HAT
		),
		-- a headband keeps the hair
		ways("Headband", "headband", { on("Headband", "Head") }, {
			{ "Red", P.Red },
			{ "Black", P.Black },
			{ "Olive", P.Olive },
			{ "Beige", P.Sand },
		})
	),
	faceCover = all(
		ways("Gaiter", "gaiter", { on("Gaiter", "Head") }, {
			{ "Black", P.Black, P.Grey },
			{ "Olive", P.Olive, P.Khaki },
			{ "Grey", P.Grey, P.Charcoal },
			{ "Tan", P.Tan, P.Brown },
		}, MASK),
		ways(
			"KnitMask",
			"knit mask",
			{ on("KnitMask", "Head") },
			{ { "Red", P.Red }, { "Charcoal", P.Charcoal }, { "Navy", P.Navy } },
			MASK
		),
		ways("Bandana", "bandana", { on("OutlawMask", "Head") }, {
			{ "Red", P.Red, P.Cream },
			{ "Navy", P.Navy, P.Cream },
			{ "Black", P.Black, P.Grey },
			{ "Tan", P.Tan, P.Brown },
		}, MASK),
		ways(
			"Respirator",
			"respirator",
			{ on("Respirator", "Head") },
			{ { "Black", P.Black, P.Red }, { "Olive", P.Olive, P.Yellow } },
			MASK
		),
		ways(
			"DustMask",
			"dust mask",
			{ on("DustMask", "Head") },
			{ { "White", P.White, P.Grey }, { "Grey", P.Grey, P.Charcoal } },
			MASK
		),
		ways("HockeyMask", "hockey mask", { on("HockeyMask", "Head") }, {
			{ "White", P.White, P.Red },
			{ "Bone", c(206, 196, 168), P.Maroon },
			{ "Black", P.Charcoal, P.Orange },
		}, MASK),
		ways(
			"ScrapMask",
			"scrap mask",
			{ on("ScrapMask", "Head") },
			{ { "Rusted", P.Rust, P.Rust }, { "Steel", P.Grey, P.Charcoal } },
			MASK
		),
		ways("KnitBalaclava", "balaclava", { on("Balaclava", "Head") }, {
			{ "Black", P.Black },
			{ "Olive", P.Olive },
			{ "Grey", P.Grey },
		}, { hidesHair = true, hidesFace = true }),
		ways("ClothWrap", "cloth wrap", { on("ClothWrap", "Head") }, {
			{ "Beige", P.Sand, P.Brown },
			{ "Olive", P.Olive, P.Drab },
			{ "Red", P.Red, P.Black },
		}, MASK)
	),
	eyewear = all(
		ways("Goggles", "goggles", { on("Goggles", "Head") }, { { "Black", P.Black } }),
		ways("Welding", "welding goggles", { on("RoundGoggles", "Head") }, { { "Brass", P.Brown } }),
		ways("Sunglasses", "sunglasses", { on("Sunglasses", "Head") }, { { "Round", P.Black } }),
		ways("Eyepatch", "eyepatch", { on("Eyepatch", "Head") }, { { "Leather", P.Black } }),
		ways("Eyeglasses", "round glasses", { on("Eyeglasses", "Head") }, { { "Steel", P.Grey } }),
		ways(
			"Glasses",
			"glasses",
			{ on("RectGlasses", "Head") },
			{ { "Black", P.Black }, { "Brown", P.Brown } }
		),
		ways("Aviators", "aviators", { on("Aviators", "Head") }, { { "Gold", P.Mustard } }),
		ways("SafetyGoggles", "safety goggles", { on("SafetyGoggles", "Head") }, { { "Clear", P.Charcoal } }),
		ways(
			"Shooters",
			"shooting glasses",
			{ on("TacticalGlasses", "Head") },
			{ { "Black", P.Black }, { "Tan", P.Tan } }
		),
		ways("JarGoggles", "jar-lid goggles", { on("JarGoggles", "Head") }, { { "Rag", P.Drab } })
	),
	neck = all(
		ways("Scarf", "scarf", { on("Scarf", "UpperTorso") }, {
			{ "Red", P.Red, P.Cream },
			{ "Grey", P.Grey, P.Charcoal },
			{ "Olive", P.Olive, P.Tan },
			{ "Navy", P.Navy, P.Cream },
			{ "Mustard", P.Mustard, P.Brown },
		}),
		ways(
			"NeckWrap",
			"neck wrap",
			{ on("Wrap", "UpperTorso") },
			{ { "Sand", P.Sand }, { "Charcoal", P.Charcoal }, { "Rust", P.Rust } }
		),
		ways("FurMantle", "fur mantle", { on("FurMantle", "UpperTorso") }, {
			{ "Fur", P.Fur, P.Fur, P.Fur },
			{ "Dark", P.DarkFur, P.DarkFur, P.DarkFur },
			{ "White", P.WhiteFur, P.WhiteFur, P.WhiteFur },
		}),
		ways(
			"Cape",
			"shoulder cape",
			{ on("ShoulderCape", "UpperTorso") },
			{ { "Black", P.Black, P.Maroon }, { "Drab", P.Drab, P.Brown }, { "Navy", P.Navy, P.Slate } }
		)
	),
	coat = all(
		ways("Longcoat", "longcoat", coat("Longcoat"), {
			{ "Charcoal", P.Charcoal, P.Black },
			{ "Brown", P.Brown, P.Tan },
			{ "Olive", P.Olive, P.Rust },
			{ "Black", P.Black, P.Maroon },
		}),
		ways(
			"Duster",
			"duster",
			coat("Duster"),
			{ { "Tan", P.Tan, P.Brown }, { "Brown", P.Brown, P.Rust }, { "Grey", P.Grey, P.Charcoal } }
		),
		ways("Parka", "parka", coat("Parka"), {
			{ "Olive", P.Olive, P.Black, P.Fur },
			{ "Navy", P.Navy, P.Black, P.WhiteFur },
			{ "Orange", P.Orange, P.Black, P.DarkFur },
		}),
		ways(
			"Trench",
			"trench coat",
			coat("Trench"),
			{ { "Khaki", P.Khaki, P.Brown }, { "Black", P.Black, P.Charcoal }, { "Slate", P.Slate, P.Black } }
		)
	),
	armor = all(
		ways(
			"Pads",
			"knee and elbow pads",
			join(both("KneePad", "LowerLeg"), both("ElbowPad", "LowerArm")),
			{ { "Black", P.Black }, { "Olive", P.Olive }, { "Tan", P.Tan } }
		),
		ways("Bandolier", "bandolier", { on("Bandolier", "UpperTorso") }, { { "Leather", P.Brown } })
	),
	chestRig = all(
		ways(
			"Carrier",
			"plate carrier",
			{ on("PlateCarrier", "UpperTorso") },
			{ { "Olive", P.Olive, P.Drab }, { "Black", P.Black, P.Charcoal }, { "Coyote", P.Khaki, P.Tan } }
		),
		ways(
			"Rig",
			"chest rig",
			{ on("ChestRig", "UpperTorso") },
			{ { "Olive", P.Olive, P.Drab }, { "Black", P.Black, P.Charcoal }, { "Tan", P.Tan, P.Khaki } }
		),
		-- the gear tiers (Config/GearLooks), baked in assets/blender/scripts/build_gear_tiers.py
		ways(
			"PatchedVest",
			"patched quilted vest",
			{ on("PatchedVest", "UpperTorso") },
			{ { "Field", AS_BAKED } }
		),
		ways("FieldRig", "canvas chest rig", { on("ChestRigTinted", "UpperTorso") }, { { "Dusty", DUSTY } }),
		ways(
			"PlateCarrier",
			"plate carrier with radio",
			{ on("PlateCarrier", "UpperTorso") },
			{ { "Olive", AS_BAKED }, { "Dusty", DUSTY }, { "Black", BLACKED } }
		)
	),
	backpack = all(
		ways("Pathfinder", "pathfinder pack", { on("Backpack", "UpperTorso") }, {
			{ "Canvas", P.Drab, P.Brown, P.Fur },
			{ "Olive", P.Olive, P.Black, P.DarkFur },
			{ "Red", P.Rust, P.Brown, P.Cream },
		}),
		ways("RopeSack", "kit sack on a rope", { on("RopeSack", "UpperTorso") }, { { "Canvas", AS_BAKED } }),
		ways("FieldPack", "canvas rucksack", { on("RucksackTinted", "UpperTorso") }, { { "Dusty", DUSTY } }),
		ways(
			"FramePack",
			"frame pack",
			{ on("FramePack", "UpperTorso") },
			{ { "Olive", AS_BAKED }, { "Dusty", DUSTY }, { "Black", BLACKED } }
		)
	),
	belt = all(
		-- the gear tiers (Config/GearLooks), baked in assets/blender/scripts/build_gear_tiers.py
		ways("RopeBelt", "rope belt", { on("RopeBelt", "LowerTorso") }, { { "Hemp", AS_BAKED } }),
		ways(
			"LeatherBelt",
			"leather belt and pouches",
			{ on("LeatherBelt", "LowerTorso") },
			{ { "Field", AS_BAKED }, { "Dusty", DUSTY } }
		),
		ways(
			"BattleBelt",
			"battle belt",
			{ on("BattleBelt", "LowerTorso") },
			{ { "Olive", AS_BAKED }, { "Dusty", DUSTY }, { "Black", BLACKED } }
		),
		ways(
			"Belt",
			"utility belt",
			{ on("UtilityBelt", "LowerTorso") },
			{ { "Olive", P.Olive }, { "Black", P.Black } }
		),
		ways("Lantern", "lantern", { on("Lantern", "LowerTorso") }, { { "Brass", P.Brown } }),
		ways(
			"Kit",
			"belt and lantern",
			{ on("UtilityBelt", "LowerTorso"), on("Lantern", "LowerTorso") },
			{ { "Field", P.Drab } }
		)
	),
	boots = all(
		ways("WrappedBoots", "wrapped boots", boots("WrappedBoots"), { { "Rag", AS_BAKED } }),
		ways("Kirza", "kirza boots", boots("Kirza"), { { "Black", AS_BAKED }, { "Dusty", DUSTY } }),
		ways(
			"AssaultBoots",
			"assault boots with shin guards",
			boots("CombatBoots"),
			{ { "Brown", AS_BAKED }, { "Dusty", DUSTY }, { "Black", BLACKED } }
		),
		ways(
			"WorkBoots",
			"work boots",
			boots("WorkBoot"),
			{ { "Brown", P.Brown, P.Tan }, { "Black", P.Black, P.Charcoal } }
		),
		ways(
			"CombatBoots",
			"combat boots",
			boots("CombatBoot"),
			{ { "Black", P.Black, P.Charcoal }, { "Desert", P.Tan, P.Sand } }
		),
		ways(
			"FurBoots",
			"fur boots",
			boots("FurBoot"),
			{ { "Brown", P.Brown, P.Brown, P.Fur }, { "Grey", P.Grey, P.Grey, P.WhiteFur } }
		),
		ways(
			"TallBoots",
			"riding boots",
			boots("TallBoot"),
			{ { "Black", P.Black, P.Black }, { "Brown", P.Brown, P.Tan } }
		)
	),
	gloves = all(
		ways("WoolMitts", "knitted mitts", both("WoolMitts", "Hand"), { { "Grey", AS_BAKED } }),
		ways(
			"WorkGloves",
			"leather work gloves",
			both("WorkGloves", "Hand"),
			{ { "Leather", AS_BAKED }, { "Dusty", DUSTY } }
		),
		ways(
			"TacGloves",
			"armoured gloves",
			both("TacGloves", "Hand"),
			{ { "Olive", AS_BAKED }, { "Dusty", DUSTY }, { "Black", BLACKED } }
		),
		ways(
			"LeatherGloves",
			"leather gloves",
			both("Gloves", "Hand"),
			{ { "Brown", P.Brown, P.Tan }, { "Black", P.Black, P.Charcoal }, { "Tan", P.Tan, P.Brown } }
		),
		ways(
			"Fingerless",
			"fingerless gloves",
			both("Fingerless", "Hand"),
			{ { "Black", P.Black }, { "Olive", P.Olive } }
		)
	),
	gasMask = all(
		-- the owner's six masks, baked (assets/blender/scripts/build_masks.py): worn by rarity
		-- (Config/Masks); the IMP masks are hooded
		ways(
			"MaskGM41Shakhta",
			"GM-41 Shakhta",
			{ on("MaskGM41Shakhta", "Head") },
			{ { "Baked", AS_BAKED } },
			{
				hidesFace = true,
			}
		),
		ways(
			"MaskGM41SBokovoy",
			"GM-41S Bokovoy",
			{ on("MaskGM41SBokovoy", "Head") },
			{ { "Baked", AS_BAKED } },
			{
				hidesFace = true,
			}
		),
		ways("MaskIMPSavan", "IMP Savan", { on("MaskIMPSavan", "Head") }, { { "Baked", AS_BAKED } }, {
			hidesFace = true,
			hidesHair = true,
		}),
		ways(
			"MaskIMPStrannik",
			"IMP Strannik",
			{ on("MaskIMPStrannik", "Head") },
			{ { "Baked", AS_BAKED } },
			{
				hidesFace = true,
				hidesHair = true,
			}
		),
		ways("MaskPV12Dvoyka", "PV-12 Dvoyka", { on("MaskPV12Dvoyka", "Head") }, { { "Baked", AS_BAKED } }, {
			hidesFace = true,
		}),
		ways(
			"MaskPV9Panorama",
			"PV-9 Panorama",
			{ on("MaskPV9Panorama", "Head") },
			{ { "Baked", AS_BAKED } },
			{
				hidesFace = true,
			}
		),
		ways(
			"GasMask",
			"gas mask",
			{ on("GasMask", "Head") },
			{ { "Black", P.Black, P.Charcoal }, { "Olive", P.Olive, P.Olive } },
			{ hidesFace = true }
		),
		ways(
			"WeldingHood",
			"welding hood",
			{ on("WeldingMask", "Head") },
			{ { "Black", P.Charcoal }, { "Orange", P.Orange } },
			{ hidesFace = true }
		)
	),
	holster = all(
		ways(
			"HolsterThigh",
			"thigh holster",
			{ on("HolsterThigh", "RightUpperLeg") },
			{ { "Black", P.Black }, { "Olive", P.Olive }, { "Tan", P.Tan } }
		),
		ways(
			"HolsterHip",
			"hip holster",
			{ on("HolsterHip", "LowerTorso") },
			{ { "Brown", P.Brown }, { "Black", P.Black } }
		)
	),
	extraBackpack = all(
		ways(
			"Rucksack",
			"rucksack",
			{ on("Rucksack", "UpperTorso") },
			{ { "Olive", P.Olive, P.Drab }, { "Black", P.Black, P.Charcoal }, { "Coyote", P.Khaki, P.Tan } }
		),
		ways(
			"Satchel",
			"satchel",
			{ on("SatchelBag", "LowerTorso"), on("SatchelStrap", "UpperTorso") },
			{ { "Canvas", P.Drab, P.Brown }, { "Olive", P.Olive, P.Brown } }
		)
	),
	extraFaceCover = all(
		ways(
			"BoneMask",
			"bone mask",
			{ on("BoneMask", "Head") },
			{ { "Bone", c(214, 204, 176), P.Maroon }, { "Charred", c(80, 72, 64), P.Black } },
			{ hidesFace = true }
		)
	),
})
