--!strict
-- Pure item generation: loot-table picks, rarity, gear score, stat and talent
-- rolls. Takes the Random to use, so results are reproducible in tests. Only
-- the server turns a roll into an owned item (with a fresh GUID).

local Config = script.Parent.Parent.Config
local Items = require(Config.Items)
local LootTables = require(Config.LootTables)
local Rarities = require(Config.Rarities)
local Talents = require(Config.Talents)

export type Roll = {
	itemId: string,
	rarity: string,
	level: number,
	rolls: { [string]: number },
	talent: string?,
	count: number?,
	contaminated: boolean?, -- set on gear found in the Contested Zone
	loaded: number?, -- rounds in a gun's magazine (Types.ItemInstance)
	condition: number?, -- wear (Config/Upkeep)
	jammed: boolean?,
	issued: boolean?, -- the respawn kit (Types.ItemInstance)
}

local WEAPON_MINORS = { "headshotDamage", "creatureDamage", "reloadSpeed" }
local GEAR_MINORS = { "armor", "health", "weaponDamage", "headshotDamage", "creatureDamage", "reloadSpeed" }
local LEVEL_SPREAD = 3

local ItemRoll = {}

local function pickWeighted<T>(rng: Random, list: { T }, weightOf: (T) -> number): T?
	local total = 0
	for _, entry in list do
		total += weightOf(entry)
	end
	if total <= 0 then
		return nil
	end
	local pick = rng:NextNumber() * total
	for _, entry in list do
		pick -= weightOf(entry)
		if pick <= 0 then
			return entry
		end
	end
	return list[#list]
end

-- Rarity id; `bias` 0 uses base weights, higher values favour rarer tiers. Exotic only drops as named exotics.
function ItemRoll.rarity(rng: Random, bias: number): string
	local picked = pickWeighted(rng, Rarities.LIST, function(rarity: Rarities.Rarity): number
		if rarity.id == "Exotic" then
			return 0
		end
		return rarity.weight * (1 + bias * (Rarities.rank(rarity.id) - 1) * 1.5)
	end)
	return if picked then picked.id else "Worn"
end

local function statValue(
	statId: string,
	range: { min: number, max: number },
	level: number,
	scale: number,
	rng: Random
): number
	local stat = Items.STATS[statId]
	local value = (range.min + (range.max - range.min) * rng:NextNumber()) * (level / 100) * scale
	local precision = if stat and stat.percent then 1000 else 10
	return math.floor(value * precision + 0.5) / precision
end

-- Rolls one non-stackable item (weapon or gear) at a base gear score.
-- A piece of clothing at a rarity: each of its effects rolled in its range and scaled by the
-- rarity's statScale. No gear score, brands or talents.
function ItemRoll.clothing(template: Items.ItemTemplate, rarityId: string, rng: Random): Roll
	local rarity = Rarities.get(rarityId)
	local rolls: { [string]: number } = {}
	local effects: { Items.Effect } = template.effects or {}
	for _, effect in effects do
		local value = (effect.min + (effect.max - effect.min) * rng:NextNumber()) * rarity.statScale
		rolls[effect.stat] = if effect.stat == "armor" or effect.stat == "carry"
			then math.floor(value + 0.5)
			else math.floor(value * 1000 + 0.5) / 1000
	end
	return { itemId = template.id, rarity = rarity.id, level = 0, rolls = rolls }
end

function ItemRoll.equipment(
	template: Items.ItemTemplate,
	rarityId: string,
	baseLevel: number,
	rng: Random
): Roll
	if template.kind == "Clothing" then
		return ItemRoll.clothing(template, rarityId, rng)
	end
	local rarity = Rarities.get(if template.exoticTalent then "Exotic" else rarityId)
	local level = baseLevel + rarity.levelBonus + rng:NextInteger(-LEVEL_SPREAD, LEVEL_SPREAD)
	local rolls: { [string]: number } = {}

	local coreId: string
	if template.kind == "Weapon" then
		coreId = "weaponDamage"
	else
		local brand = template.brand and Items.BRANDS[template.brand]
		coreId = if brand then brand.core else "armor"
	end
	local core = Items.STATS[coreId].core or Items.STATS[coreId].minor
	if core then
		rolls[coreId] = statValue(coreId, core, level, rarity.statScale, rng)
	end

	local pool = table.clone(if template.kind == "Weapon" then WEAPON_MINORS else GEAR_MINORS)
	local coreIndex = table.find(pool, coreId)
	if coreIndex then
		table.remove(pool, coreIndex)
	end
	for _ = 1, math.min(rarity.minors, #pool) do
		local statId = table.remove(pool, rng:NextInteger(1, #pool)) :: string
		local range = Items.STATS[statId].minor
		if range then
			rolls[statId] = statValue(statId, range, level, rarity.statScale, rng)
		end
	end

	local talent: string? = template.exoticTalent
	if talent == nil and rng:NextNumber() < rarity.talentChance then
		local options = Talents.pool(if template.kind == "Weapon" then "Weapon" else "Gear")
		if #options > 0 then
			talent = options[rng:NextInteger(1, #options)].id
		end
	end

	return { itemId = template.id, rarity = rarity.id, level = level, rolls = rolls, talent = talent }
end

-- A stack of ammo, materials or consumables.
function ItemRoll.stack(template: Items.ItemTemplate, count: number): Roll
	return { itemId = template.id, rarity = "Standard", level = 0, rolls = {}, count = count }
end

-- What decides whether two stacks are one: an item instance or a roll.
export type Stackable = { itemId: string, issued: boolean?, contaminated: boolean? }

-- Whether two stacks of a stackable may merge: the same item, both issued or both found (an
-- issued Filter never swallows a found one, which stays yours to sell), both clean or both not.
function ItemRoll.canMerge(a: Stackable, b: Stackable): boolean
	return a.itemId == b.itemId
		and (a.issued == true) == (b.issued == true)
		and (a.contaminated == true) == (b.contaminated == true)
end

-- Every item one loot table yields (ItemRoll.loot, or a table built in a spec).
function ItemRoll.rollTable(
	lootTable: LootTables.LootTable,
	rng: Random,
	level: number?,
	bias: number?
): { Roll }
	local results: { Roll } = {}
	for _ = 1, lootTable.rolls do
		local entry = pickWeighted(rng, lootTable.entries, function(e: LootTables.Entry): number
			return e.weight
		end)
		if entry and entry.item ~= "Nothing" then
			local template: Items.ItemTemplate?
			local pool = string.match(entry.item, "^Clothing:(.+)$")
			if entry.item == "AnyGear" or entry.item == "AnyWeapon" then
				local options = Items.ofKind(if entry.item == "AnyGear" then "Gear" else "Weapon")
				template = if #options > 0 then options[rng:NextInteger(1, #options)] else nil
			elseif pool then
				local options = Items.clothingIn(pool)
				template = if #options > 0 then options[rng:NextInteger(1, #options)] else nil
			else
				template = Items.get(entry.item)
			end
			if template then
				if Items.isStackable(template) then
					local count = if entry.count then rng:NextInteger(entry.count.min, entry.count.max) else 1
					table.insert(results, ItemRoll.stack(template, count))
				else
					local rarity = ItemRoll.rarity(rng, math.min(1, lootTable.rarityBias + (bias or 0)))
					table.insert(
						results,
						ItemRoll.equipment(template, rarity, lootTable.level + (level or 0), rng)
					)
				end
			end
		end
	end
	return results
end

-- Every item a loot table yields for one kill or crate.
-- `level` and `bias` are added to the table's gear score and rarity bias (a district's tier).
function ItemRoll.loot(tableId: string, rng: Random, level: number?, bias: number?): { Roll }
	local lootTable = LootTables.get(tableId)
	if lootTable == nil then
		return {}
	end
	return ItemRoll.rollTable(lootTable, rng, level, bias)
end

return ItemRoll
