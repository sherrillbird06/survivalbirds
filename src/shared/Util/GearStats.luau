--!strict
-- Pure stat math for equipped gear: totals, brand set bonuses, carry capacity,
-- and the display text the inventory shows. Shared so the client can preview
-- exactly what the server applies.

local Config = script.Parent.Parent.Config
local Items = require(Config.Items)
local Talents = require(Config.Talents)
local Wearables = require(Config.Wearables)
local Types = require(script.Parent.Parent.Types)

local GearStats = {}

local function empty(): Types.PlayerStats
	return {
		armor = 0,
		health = 0,
		weaponDamage = 0,
		headshotDamage = 0,
		creatureDamage = 0,
		reloadSpeed = 0,
		carry = Items.BASE_CARRY,
		radResist = 0,
		concealment = 0,
		talents = {},
		brands = {},
	}
end

local function add(stats: Types.PlayerStats, statId: string, value: number)
	local current = (stats :: any)[statId]
	if type(current) == "number" then
		(stats :: any)[statId] = current + value
	end
end

-- Totals for a set of equipped gear items (pass gear only; weapon rolls are per weapon).
function GearStats.compute(gear: { Types.ItemInstance }): Types.PlayerStats
	local stats = empty()
	for _, item in gear do
		local template = Items.get(item.itemId)
		if template and template.kind == "Clothing" then
			-- clothing adds its effects: armour, pockets, radiation resistance, concealment
			for statId, value in item.rolls do
				add(stats, statId, value)
			end
		elseif template and template.kind == "Gear" then
			for statId, value in item.rolls do
				add(stats, statId, value)
			end
			if template.brand then
				stats.brands[template.brand] = (stats.brands[template.brand] or 0) + 1
			end
			if template.slot == "Backpack" then
				stats.carry += Items.BACKPACK_CARRY
			end
			if item.talent and not table.find(stats.talents, item.talent) then
				table.insert(stats.talents, item.talent) -- the same talent twice counts once
			end
		end
	end

	local armorPct = 0
	for brandId, pieces in stats.brands do
		local brand = Items.BRANDS[brandId]
		if brand then
			for threshold, bonus in brand.bonuses do
				if pieces >= threshold then
					for statId, value in bonus do
						if statId == "armorPct" then
							armorPct += value
						else
							add(stats, statId, value)
						end
					end
				end
			end
		end
	end
	stats.armor = math.floor(stats.armor * (1 + armorPct) + 0.5)
	stats.radResist = math.min(stats.radResist, Wearables.RAD_RESIST_CAP)
	stats.concealment = math.min(stats.concealment, Wearables.CONCEALMENT_CAP)
	stats.health = math.floor(stats.health + 0.5)
	return stats
end

export type HitContext = { headshot: boolean, creature: boolean, crouched: boolean }

-- Talents active while `weapon` is held: every gear talent plus the weapon's own.
function GearStats.activeTalents(stats: Types.PlayerStats, weapon: Types.ItemInstance): { string }
	local list = table.clone(stats.talents)
	if weapon.talent and not table.find(list, weapon.talent) then
		table.insert(list, weapon.talent)
	end
	return list
end

-- Damage multiplier for one hit with `weapon`. Bonuses from weapon rolls, gear
-- and talents add together (no stacking multipliers), Division style.
function GearStats.damageMultiplier(
	stats: Types.PlayerStats,
	weapon: Types.ItemInstance,
	hit: HitContext
): number
	local rolls = weapon.rolls
	local bonus = stats.weaponDamage + (rolls.weaponDamage or 0)
	local headshot = stats.headshotDamage + (rolls.headshotDamage or 0)
	local creature = stats.creatureDamage + (rolls.creatureDamage or 0)
	local crouched = 0
	for _, talentId in GearStats.activeTalents(stats, weapon) do
		local talent = Talents.get(talentId)
		if talent then
			bonus += talent.damage or 0
			headshot += talent.headshotDamage or 0
			creature += talent.creatureDamage or 0
			crouched += talent.crouchedDamage or 0
		end
	end
	if hit.headshot then
		bonus += headshot
	end
	if hit.creature then
		bonus += creature
	end
	if hit.crouched then
		bonus += crouched
	end
	return 1 + bonus
end

-- Fraction of the magazine a kill refills (the strongest active talent wins).
function GearStats.refillOnKill(stats: Types.PlayerStats, weapon: Types.ItemInstance): number
	local best = 0
	for _, talentId in GearStats.activeTalents(stats, weapon) do
		local talent = Talents.get(talentId)
		if talent and talent.refillOnKill then
			best = math.max(best, talent.refillOnKill)
		end
	end
	return best
end

-- Reload time for `weapon` after reload speed bonuses.
function GearStats.reloadTime(stats: Types.PlayerStats, weapon: Types.ItemInstance, baseTime: number): number
	return baseTime / (1 + stats.reloadSpeed + (weapon.rolls.reloadSpeed or 0))
end

-- Total weight of an item list (stacks count per unit).
function GearStats.weight(items: { Types.ItemInstance }): number
	local total = 0
	for _, item in items do
		local template = Items.get(item.itemId)
		if template then
			total += template.weight * (item.count or 1)
		end
	end
	return math.floor(total * 10 + 0.5) / 10
end

-- "+12.4% Weapon Damage" / "+64 Armor"
-- Armour left after the max changes from `oldMax` to `newMax` (a gear swap): the same share of it,
-- rounded down, so taking a piece off and putting it back can lose a point but never gains one.
function GearStats.armorAfterChange(armor: number, oldMax: number, newMax: number): number
	if oldMax <= 0 or newMax <= 0 then
		return 0
	end
	return math.clamp(math.floor(armor / oldMax * newMax + 1e-6), 0, newMax)
end

-- What clothing rolls (Config/Items Effect) are called, and whether they read as a percentage.
local CLOTHING_STATS: { [string]: { displayName: string, percent: boolean } } = {
	radResist = { displayName = "Radiation Resistance", percent = true },
	concealment = { displayName = "Concealment", percent = true },
	carry = { displayName = "Carry", percent = false },
}

function GearStats.formatStat(statId: string, value: number): string
	local stat = Items.STATS[statId] or CLOTHING_STATS[statId]
	if stat == nil then
		return `+{value} {statId}`
	end
	if stat.percent then
		return string.format("+%.1f%% %s", value * 100, stat.displayName)
	end
	return string.format("+%d %s", math.floor(value + 0.5), stat.displayName)
end

-- Set bonus lines for a brand: { text, active }.
function GearStats.setBonusLines(brandId: string, pieces: number): { { text: string, active: boolean } }
	local brand = Items.BRANDS[brandId]
	local lines = {}
	if brand == nil then
		return lines
	end
	local thresholds = {}
	for threshold in brand.bonuses do
		table.insert(thresholds, threshold)
	end
	table.sort(thresholds)
	for _, threshold in thresholds do
		local parts = {}
		for statId, value in brand.bonuses[threshold] do
			if statId == "armorPct" then
				table.insert(parts, string.format("+%d%% Total Armor", math.floor(value * 100 + 0.5)))
			else
				table.insert(parts, GearStats.formatStat(statId, value))
			end
		end
		table.insert(
			lines,
			{ text = `{threshold} pieces: {table.concat(parts, ", ")}`, active = pieces >= threshold }
		)
	end
	return lines
end

function GearStats.talentText(talentId: string): string
	local talent = Talents.get(talentId)
	return if talent then `{string.upper(talent.displayName)}: {talent.description}` else talentId
end

return GearStats
