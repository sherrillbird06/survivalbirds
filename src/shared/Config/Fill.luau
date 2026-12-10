--!strict
-- World fill (MapService/Fill): the street kit (assets/roblox/StreetKit.rbxm, built by
-- assets/blender/scripts/build_street_kit.py to the benchmark street's standard) spread over
-- the parts of the map the city doesn't already dress. Counts are per district.

local Fill = {}

Fill.ENABLED = true
Fill.SEED_OFFSET = 11 -- draws from its own Random, so it never shifts the rest of the layout

-- Wired utility-pole lines down a road's shoulder, on every `lineEvery`-th road of a district.
Fill.POLES = table.freeze({
	spacing = 118,
	jitter = 8,
	offset = 5, -- studs outside the road edge
	lineEvery = 2,
	wireWidth = 0.13,
	wireColor = Color3.fromRGB(24, 24, 24),
	sag = 0.022, -- of the span
	wires = { 1, 2, 3, 4, 6, 7 }, -- which insulators (StreetKitLayout.WIRES.Pole) carry a wire
})

-- Flora kit plants (assets/roblox/Flora.rbxm) planted round props and houses.
Fill.WEEDS = table.freeze({ "Tuft", "Tussock", "TussockDry", "Tussock", "Dock", "Nettle", "Foxtail", "Tuft" })
Fill.BUSHES = table.freeze({ "BushLow", "BushLow", "BushA" })
Fill.GARDEN = table.freeze({ bushes = 3, weeds = 5 }) -- per house

Fill.CAR_COLORS = table.freeze({
	Color3.fromRGB(46, 62, 92),
	Color3.fromRGB(150, 138, 118),
	Color3.fromRGB(176, 152, 66),
	Color3.fromRGB(58, 74, 70),
	Color3.fromRGB(110, 44, 38),
	Color3.fromRGB(122, 124, 120),
	Color3.fromRGB(36, 38, 40),
	Color3.fromRGB(176, 172, 160),
	Color3.fromRGB(84, 64, 46),
})
Fill.TENT_COLORS = table.freeze({
	Color3.fromRGB(118, 124, 96),
	Color3.fromRGB(92, 104, 82),
	Color3.fromRGB(150, 96, 52),
	Color3.fromRGB(70, 90, 118),
})
Fill.TARP_COLORS = table.freeze({
	Color3.fromRGB(64, 92, 124),
	Color3.fromRGB(84, 106, 70),
	Color3.fromRGB(150, 140, 110),
	Color3.fromRGB(56, 60, 64),
})

-- A tree or bush Fill plants (Assets.Wild or Assets.Flora), picked by weight, scaled within `scale`.
export type Tree = { kit: string, name: string, weight: number, scale: { number } }

export type Style = {
	poles: boolean, -- wired pole lines along roads
	wrecks: number, -- abandoned cars per 1000 studs of road
	jam: number, -- chance a wreck is the head of a jam of 3-5
	checkpoints: number, -- chance per road end at a district border (or mid-road where there are no ends)
	camps: number,
	dumps: number, -- dumped furniture, carts, tyres, pallets, bags on open ground
	fences: number, -- fence runs
	fence: "Wood" | "Chain",
	razor: number, -- chance a chain run is topped with razor wire
	wrecksOffRoad: number, -- cars left on open ground (yards, verges)
	-- trees (docs/superpowers/specs/2026-12-04-overgrowth-design.md): `verge` studs apart down
	-- each side of a road (none when nil), `lots` more on open ground anywhere in the district
	trees: { verge: number?, lots: number, kinds: { Tree } }?,
	street: { -- what lies along a road (Assets.Yard), per step studs of road a side
		step: number,
		puddles: number,
		litter: number,
		barriers: number,
		signs: number, -- a stop sign at each road end
		speed: number, -- a speed sign somewhere along it
	}?,
}

local function style(t: Style): Style
	return table.freeze(t)
end

-- Most trees one district plants (verges and lots together): a surface area holds at most its
-- district count times this.
Fill.TREE_CAP = 500
-- Terrain a tree takes root in: soft ground, and paving the roots have lifted (plazas, yards and
-- lots, like the owner's dusk-lot reference). Not rock or sand.
Fill.TREE_GROUND = table.freeze({
	Grass = true,
	LeafyGrass = true,
	Mud = true,
	Ground = true,
	Pavement = true,
	Concrete = true,
	Asphalt = true,
}) :: { [string]: boolean }

local function tree(kit: string, name: string, weight: number, low: number, high: number): Tree
	return table.freeze({ kit = kit, name = name, weight = weight, scale = table.freeze({ low, high }) })
end

-- Birches, oaks cut to street size, a dead snag, saplings and bushes: what takes a town back.
local BROADLEAF = table.freeze({
	tree("Wild", "BirchA", 4, 0.75, 1.05),
	tree("Wild", "BirchB", 3, 0.75, 1.05),
	tree("Wild", "OakA", 2, 0.45, 0.62),
	tree("Wild", "OakB", 2, 0.45, 0.62),
	tree("Wild", "OakC", 1, 0.45, 0.6),
	tree("Wild", "SnagA", 1, 0.75, 1),
	tree("Flora", "Sapling", 3, 0.9, 1.4),
	tree("Flora", "BushA", 2, 1, 1.4),
	tree("Flora", "BushB", 2, 0.9, 1.3),
})
-- The same with spruces, for the hills and the reservoir's shores.
local MIXED = table.freeze({
	tree("Wild", "SpruceA", 3, 0.6, 0.9),
	tree("Wild", "SpruceB", 3, 0.6, 0.9),
	tree("Wild", "SpruceC", 2, 0.6, 0.85),
	tree("Wild", "BirchA", 3, 0.75, 1.05),
	tree("Wild", "BirchB", 2, 0.75, 1.05),
	tree("Wild", "SnagA", 1, 0.75, 1),
	tree("Flora", "Sapling", 2, 0.9, 1.4),
	tree("Flora", "BushA", 2, 1, 1.4),
})

local function trees(verge: number?, lots: number, kinds: { Tree })
	return table.freeze({ verge = verge, lots = lots, kinds = kinds })
end

Fill.STYLES = table.freeze({
	Forest = style({
		trees = trees(50, 0, MIXED),
		poles = true,
		wrecks = 4,
		jam = 0.35,
		checkpoints = 2,
		camps = 9,
		dumps = 18,
		fences = 10,
		fence = "Wood",
		razor = 0,
		wrecksOffRoad = 6,
	}),
	Suburbs = style({
		trees = trees(60, 160, BROADLEAF),
		poles = true,
		wrecks = 1.2,
		jam = 0.2,
		checkpoints = 0.3,
		camps = 7,
		dumps = 160,
		fences = 0, -- the lots are fenced post to post (TownSection)
		fence = "Wood",
		razor = 0,
		wrecksOffRoad = 40,
		street = { step = 38, puddles = 0.3, litter = 0.3, barriers = 0.04, signs = 0.7, speed = 0.4 },
	}),
	Industrial = style({
		trees = trees(90, 140, BROADLEAF),
		poles = true,
		wrecks = 0.8,
		jam = 0.15,
		checkpoints = 0.35,
		camps = 4,
		dumps = 70,
		fences = 40,
		fence = "Chain",
		razor = 0.45,
		wrecksOffRoad = 14,
	}),
	RailYard = style({
		trees = trees(80, 140, BROADLEAF),
		poles = false,
		wrecks = 0,
		jam = 0,
		checkpoints = 0,
		camps = 5,
		dumps = 60,
		fences = 34,
		fence = "Chain",
		razor = 0.5,
		wrecksOffRoad = 12,
	}),
	Port = style({
		trees = trees(100, 80, BROADLEAF),
		poles = false,
		wrecks = 0,
		jam = 0,
		checkpoints = 0,
		camps = 3,
		dumps = 40,
		fences = 22,
		fence = "Chain",
		razor = 0.6,
		wrecksOffRoad = 8,
	}),
	Reservoir = style({
		trees = trees(70, 120, MIXED),
		poles = false,
		wrecks = 6,
		jam = 0.3,
		checkpoints = 1,
		camps = 4,
		dumps = 14,
		fences = 6,
		fence = "Chain",
		razor = 0.3,
		wrecksOffRoad = 4,
	}),
	-- city districts are dressed by City.luau already: only camps, dumps and border checkpoints
	Downtown = style({
		trees = trees(80, 160, BROADLEAF),
		poles = false,
		wrecks = 0,
		jam = 0,
		checkpoints = 0.25,
		camps = 4,
		dumps = 50,
		fences = 0,
		fence = "Chain",
		razor = 0,
		wrecksOffRoad = 0,
	}),
	Financial = style({
		trees = trees(70, 220, BROADLEAF),
		poles = false,
		wrecks = 0,
		jam = 0,
		checkpoints = 0.25,
		camps = 3,
		dumps = 36,
		fences = 0,
		fence = "Chain",
		razor = 0,
		wrecksOffRoad = 0,
	}),
	Hospital = style({
		trees = trees(70, 120, BROADLEAF),
		poles = false,
		wrecks = 0,
		jam = 0,
		checkpoints = 0.3,
		camps = 3,
		dumps = 30,
		fences = 8,
		fence = "Chain",
		razor = 0.5,
		wrecksOffRoad = 0,
	}),
	Contested = style({
		trees = trees(90, 120, BROADLEAF),
		poles = false,
		wrecks = 0,
		jam = 0,
		checkpoints = 0.45,
		camps = 2,
		dumps = 40,
		fences = 14,
		fence = "Chain",
		razor = 0.8,
		wrecksOffRoad = 0,
	}),
} :: { [string]: Style })

return table.freeze(Fill)
