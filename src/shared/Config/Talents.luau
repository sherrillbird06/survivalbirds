--!strict
-- Talents (brief §4.3): one per item at most. Effects are applied by
-- CombatService from these numbers; the text is what the inventory shows.

export type Talent = {
	id: string,
	displayName: string,
	description: string,
	appliesTo: "Weapon" | "Gear" | "Any",
	exotic: boolean?,
	-- effect knobs (0 when unused)
	damage: number?, -- flat bonus damage fraction
	creatureDamage: number?,
	headshotDamage: number?,
	crouchedDamage: number?, -- while crouched or prone
	refillOnKill: number?, -- fraction of the magazine refilled on a kill
}

local LIST: { Talent } = {
	{
		id = "Reloader",
		displayName = "Reloader",
		description = "Kills refill 20% of the magazine.",
		appliesTo = "Weapon",
		refillOnKill = 0.2,
	},
	{
		id = "Predator",
		displayName = "Predator",
		description = "+15% damage to mutated creatures.",
		appliesTo = "Any",
		creatureDamage = 0.15,
	},
	{
		id = "Marksman",
		displayName = "Marksman",
		description = "Headshots deal +20% damage.",
		appliesTo = "Weapon",
		headshotDamage = 0.2,
	},
	{
		id = "Composure",
		displayName = "Composure",
		description = "+12% damage while crouched or prone.",
		appliesTo = "Any",
		crouchedDamage = 0.12,
	},
	{
		id = "Ashbreaker",
		displayName = "Ashbreaker",
		description = "+40% damage to mutated creatures. Kills refill the whole magazine.",
		appliesTo = "Weapon",
		exotic = true,
		creatureDamage = 0.4,
		refillOnKill = 1,
	},
}

local BY_ID: { [string]: Talent } = {}
for _, talent in LIST do
	BY_ID[talent.id] = talent
end

local Talents = {}

Talents.LIST = LIST

function Talents.get(id: string): Talent?
	return BY_ID[id]
end

-- Non-exotic talents that can roll on this kind of item.
function Talents.pool(kind: "Weapon" | "Gear"): { Talent }
	local pool = {}
	for _, talent in LIST do
		if not talent.exotic and (talent.appliesTo == "Any" or talent.appliesTo == kind) then
			table.insert(pool, talent)
		end
	end
	return pool
end

return table.freeze(Talents)
