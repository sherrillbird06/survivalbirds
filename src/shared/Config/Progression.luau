--!strict
-- Player level and XP (brief §3.3). XP comes from quests in M5; kill and
-- activity XP join later. Gear score scaling by level arrives with the M9 content pass.

local Progression = {}

Progression.MAX_LEVEL = 30

-- XP needed to go from `level` to `level + 1`.
function Progression.xpToNext(level: number): number
	return 1000 + 250 * (level - 1)
end

-- Adds XP to a level/xp pair; returns the new pair and how many levels were gained.
function Progression.add(level: number, xp: number, amount: number): (number, number, number)
	local gained = 0
	xp += amount
	while level < Progression.MAX_LEVEL and xp >= Progression.xpToNext(level) do
		xp -= Progression.xpToNext(level)
		level += 1
		gained += 1
	end
	if level >= Progression.MAX_LEVEL then
		xp = 0
	end
	return level, xp, gained
end

return table.freeze(Progression)
