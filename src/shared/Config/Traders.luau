--!strict
-- The Undercroft's traders (Config/Hub): what each sells for scrip, and what loot is worth to the
-- ones who buy. Prices are the server's (TraderService); the client only shows them.

export type Offer = {
	item: string, -- Config/Items id
	price: number, -- scrip
	count: number?, -- stack size bought at once (ammo, filters)
	rarity: string?, -- for weapons and gear
}
export type Trader = {
	id: string,
	name: string,
	title: string,
	greeting: string,
	sells: { Offer },
	buys: boolean, -- takes loot off your hands
	look: { [string]: string | number }, -- Config/Appearance keys
}

local TRADERS: { [string]: Trader } = {
	Supplier = {
		id = "Supplier",
		name = "Old Petra",
		title = "Supplies",
		greeting = "Filters, bandages, rounds. Nothing's free down here, love.",
		buys = true,
		sells = {
			{ item = "Filter", price = 40 },
			{ item = "Filter", price = 180, count = 5 },
			{ item = "Medkit", price = 35 },
			{ item = "ArmorKit", price = 50 },
			{ item = "Gear_Lantern_Mask", price = 120, rarity = "Standard" },
			{ item = "Ammo9mm", price = 30, count = 24 },
			{ item = "Ammo556", price = 45, count = 30 },
		},
		look = {
			skin = 2,
			hair = "Bangs",
			hairColor = 7,
			jacket = "SweaterOatmeal",
			pants = "WorkDuck",
			neck = "ScarfMustard",
			eyes = "Tired",
			mouth = "Flat",
		},
	},
	Gunsmith = {
		id = "Gunsmith",
		name = "Brannock",
		title = "Gunsmith",
		greeting = "Bring me scrip, I'll bring you something that goes bang.",
		buys = true,
		sells = {
			{ item = "P9Sidearm", price = 220, rarity = "Standard" },
			{ item = "R4Carbine", price = 650, rarity = "Standard" },
			{ item = "R4Carbine", price = 1400, rarity = "Specialized" },
			{ item = "K91Rifle", price = 1100, rarity = "Standard" },
			{ item = "Ammo9mm", price = 55, count = 48 },
			{ item = "Ammo556", price = 85, count = 60 },
			{ item = "Ammo762", price = 70, count = 15 },
		},
		look = {
			skin = 5,
			hair = "Buzzcut",
			hairColor = 1,
			facialHair = "Beard",
			jacket = "CoverallGrey",
			pants = "CoverallPantsGrey",
			gloves = "LeatherGlovesBlack",
			eyes = "Sharp",
			brows = "Stern",
			mouth = "Flat",
		},
	},
	Fence = {
		id = "Fence",
		name = "Quill",
		title = "Buys anything",
		greeting = "Whatever you dragged out of the ash, I'll take it. Price is the price.",
		buys = true,
		sells = {},
		look = {
			skin = 3,
			hair = "Messy",
			hairColor = 3,
			jacket = "LeatherBrown",
			pants = "JeansFaded",
			headwear = "BallCapTan",
			eyes = "Narrow",
			mouth = "Smirk",
		},
	},
}

-- What a trader pays for one of an item.
local MATERIAL_PRICE: { [string]: number } = {
	Scrap = 3,
	Cloth = 2,
	BoneShard = 4,
	MutantGland = 25,
	ChitinPlate = 30,
	GloamGland = 30,
	HarrowTalon = 140,
	Filter = 15,
	BunkerKeycard = 260,
	Medkit = 12,
	ArmorKit = 18,
}
local RARITY_PRICE: { [string]: number } = {
	Worn = 8,
	Standard = 30,
	Specialized = 80,
	Superior = 160,
	HighEnd = 320,
	Exotic = 800,
}
local AMMO_PRICE = 0.4 -- per round

local Traders = {}

Traders.TRADERS = TRADERS
Traders.REACH = 14 -- studs from the trader to buy or sell
Traders.STARTING_SCRIP = 150 -- once, for a new character

function Traders.get(id: unknown): Trader?
	return if type(id) == "string" then TRADERS[id] else nil
end

-- Scrip a trader pays for `count` of an item (nil: they won't take it).
function Traders.sellPrice(itemId: string, kind: string, rarity: string, count: number): number?
	if itemId == "Knife" or kind == "Quest" then
		return nil
	end
	if kind == "Ammo" then
		return math.max(1, math.floor(AMMO_PRICE * count))
	end
	local each = MATERIAL_PRICE[itemId]
	if each then
		return each * count
	end
	if kind == "Weapon" or kind == "Gear" then
		local base = RARITY_PRICE[rarity] or RARITY_PRICE.Standard
		return if kind == "Weapon" then base * 2 else base
	end
	return nil
end

return Traders
