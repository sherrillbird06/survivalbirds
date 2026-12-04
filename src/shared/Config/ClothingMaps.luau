--!strict
-- The baked clothes (docs/superpowers/specs/2026-12-03-clothing-loading-melee-design.md §1): flat
-- clothing at the gear's quality. Each garment is modelled round the blocky body and baked by
-- assets/clothing/bake_body_pbr.py into the body meshes' own layout, Roblox's body composite: one
-- atlas for the torso (both pieces), one per arm (upper, lower, hand), one per leg (upper, lower,
-- foot); colour (with alpha where there's no cloth), normal and roughness. They are worn as
-- SurfaceAppearances on the body parts (Util/Look): the first garment on a part on the part itself,
-- each one over it on a shell of the same shape just outside it. The maps themselves are in
-- ReplicatedStorage.Assets.Clothing.<garment>.<atlas> (scripts/studio/import_clothing.luau).
--
-- An appearance style (Config/Appearance, Wardrobe) that has a baked garment wears it instead of its
-- classic shirt or pants template.

local ClothingMaps = {}

export type Garment = {
	covers: { string }, -- the body parts it reaches
}

local ATLAS_OF: { [string]: string } = {
	UpperTorso = "Torso",
	LowerTorso = "Torso",
	LeftUpperArm = "LeftArm",
	LeftLowerArm = "LeftArm",
	LeftHand = "LeftArm",
	RightUpperArm = "RightArm",
	RightLowerArm = "RightArm",
	RightHand = "RightArm",
	LeftUpperLeg = "LeftLeg",
	LeftLowerLeg = "LeftLeg",
	LeftFoot = "LeftLeg",
	RightUpperLeg = "RightLeg",
	RightLowerLeg = "RightLeg",
	RightFoot = "RightLeg",
}

local ARMS = { "LeftUpperArm", "LeftLowerArm", "LeftHand", "RightUpperArm", "RightLowerArm", "RightHand" }
local LEGS = { "LeftUpperLeg", "LeftLowerLeg", "RightUpperLeg", "RightLowerLeg" }
local FEET = { "LeftFoot", "RightFoot" }

local function parts(...: { string } | string): { string }
	local out = {}
	for _, group in { ... } do
		if type(group) == "string" then
			table.insert(out, group)
		else
			table.move(group, 1, #group, #out + 1, out)
		end
	end
	return table.freeze(out)
end

-- What a top and a pair of trousers reach. The trousers are baked with their boots, so they reach
-- the feet. Parts a garment doesn't really cover (a short sleeve's forearm) come out bare.
local TOP = parts("UpperTorso", "LowerTorso", ARMS)
local BOTTOM = parts("LowerTorso", LEGS, FEET)

ClothingMaps.GARMENTS = table.freeze({
	-- the quilted cotton jacket, hip length, cuffs over the backs of the hands
	Telogreika = { covers = TOP },
	-- padded work trousers to the ankle, black leather boots
	PaddedTrousers = { covers = BOTTOM },
	-- the rest of the clothing items' tops and trousers (assets/clothing/garments.py), each named
	-- after the appearance style it is
	Rags = { covers = TOP },
	SweaterMoss = { covers = TOP },
	BDUWoodland = { covers = TOP },
	LeatherBlack = { covers = TOP },
	ScrubsTeal = { covers = TOP },
	CoverallGrey = { covers = TOP },
	Hazmat = { covers = TOP },
	Robe = { covers = TOP },
	RagsPants = { covers = BOTTOM },
	CargoKhaki = { covers = BOTTOM },
	WorkDuck = { covers = BOTTOM },
	BDUPantsWoodland = { covers = BOTTOM },
	CoverallPantsGrey = { covers = BOTTOM },
	HazmatPants = { covers = BOTTOM },
	RobePants = { covers = BOTTOM },
} :: { [string]: Garment })

-- appearance style -> the garment it wears
ClothingMaps.BY_STYLE = (function()
	local map: { [string]: string } = {
		QuiltedOlive = "Telogreika",
		WorkGrey = "PaddedTrousers",
	}
	-- the generic ones wear the garment of their own name
	for id in ClothingMaps.GARMENTS do
		if id ~= "Telogreika" and id ~= "PaddedTrousers" then
			map[id] = id
		end
	end
	return table.freeze(map)
end)()

-- The atlas a body part reads its cloth from (nil: the head and anything else wears none).
function ClothingMaps.atlasOf(part: string): string?
	return ATLAS_OF[part]
end

function ClothingMaps.garmentFor(style: string?): string?
	return if style then ClothingMaps.BY_STYLE[style] else nil
end

-- Per body part, the garments on it from the innermost out, given the garments in the order they
-- go on (Config/Appearance's SLOT_ORDER: trousers, then a jacket, then a coat). Unknown garments
-- and repeats are left out.
function ClothingMaps.layers(worn: { string }): { [string]: { string } }
	local out: { [string]: { string } } = {}
	local seen: { [string]: boolean } = {}
	for _, id in worn do
		local garment = ClothingMaps.GARMENTS[id]
		if garment and not seen[id] then
			seen[id] = true
			for _, part in garment.covers do
				local list = out[part] or {}
				table.insert(list, id)
				out[part] = list
			end
		end
	end
	return out
end

return table.freeze(ClothingMaps)
