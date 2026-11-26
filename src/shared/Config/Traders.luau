--!strict
-- The Undercroft's traders (Config/Hub): what each sells for scrip, and what loot is worth to the
-- ones who buy. Prices are the server's (TraderService); the client only shows them.

export type Offer = {
	item: string, -- Config/Items id
	price: number, -- scrip
	count: number?, -- stack size bought at once (ammo, filters)
	rarity: string?, -- for weapons and gear
	-- how many they have to sell, shared by everyone on the server; it comes back every
	-- RESTOCK_SECONDS. Traders back up scavenging, they don't replace it (Phase 3, 2026-11-18).
	stock: number,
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
			{ item = "Filter", price = 55, stock = 4 },
			{ item = "Filter", price = 250, count = 5, stock = 1 },
			{ item = "Medkit", price = 50, stock = 3 },
			{ item = "ArmorKit", price = 65, stock = 2 },
			{ item = "Gear_Lantern_Mask", price = 120, rarity = "Standard", stock = 2 },
			{ item = "Ammo9mm", price = 40, count = 24, stock = 3 },
			{ item = "Ammo556", price = 70, count = 30, stock = 2 },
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
			{ item = "P9Sidearm", price = 220, rarity = "Standard", stock = 2 },
			{ item = "R4Carbine", price = 650, rarity = "Standard", stock = 1 },
			{ item = "R4Carbine", price = 1400, rarity = "Specialized", stock = 1 },
			{ item = "K91Rifle", price = 1100, rarity = "Standard", stock = 1 },
			{ item = "Ammo9mm", price = 70, count = 48, stock = 2 },
			{ item = "Ammo556", price = 130, count = 60, stock = 2 },
			{ item = "Ammo762", price = 90, count = 15, stock = 2 },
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
	Chemicals = 6,
	Electronics = 18,
	Valuables = 45,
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
Traders.RESTOCK_SECONDS = 1200 -- each offer's stock comes back this long after its last sale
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
	if kind == "Weapon" or kind == "Gear" or kind == "Clothing" then
		local base = RARITY_PRICE[rarity] or RARITY_PRICE.Standard
		return if kind == "Weapon" then base * 2 else base
	end
	return nil
end

return Traders
