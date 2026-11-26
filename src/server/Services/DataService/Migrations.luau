--!strict
-- Profile schema migrations. MIGRATIONS[n] upgrades a profile from version n to
-- n + 1, in place. Append only: never edit or reorder a migration that has
-- shipped. CURRENT_VERSION follows from the list length.

type Data = { [string]: any }

local MIGRATIONS: { (data: Data) -> () } = {
	-- v1 -> v2 (M4 loot): every profile gets character slot 1 to hold its equipped items.
	[1] = function(data: Data)
		if type(data.characters) ~= "table" then
			data.characters = {}
		end
		if data.characters[1] == nil then
			data.characters[1] = { appearance = {}, equipped = {} }
		end
		data.grants = data.grants or {}
	end,
	-- v2 -> v3 (wearables): nothing is picked in a customizer any more. The saved look goes (a
	-- character shows what it wears, and its owner's own face), every survivor counts as created,
	-- and everything already owned counts as seen, so none of it is tagged NEW.
	[2] = function(data: Data)
		if type(data.characters) ~= "table" then
			data.characters = {}
		end
		local slot = data.characters[1]
		if type(slot) ~= "table" then
			slot = { equipped = {} }
			data.characters[1] = slot
		end
		slot.appearance = {}
		slot.created = true
		local seen: { [string]: boolean } = if type(data.seen) == "table" then data.seen else {}
		for _, list in { data.inventory, data.stash } do
			if type(list) == "table" then
				for _, item in list do
					if type(item) == "table" and type(item.itemId) == "string" then
						seen[item.itemId] = true
					end
				end
			end
		end
		data.seen = seen
	end,
}

local Migrations = {}

Migrations.CURRENT_VERSION = #MIGRATIONS + 1

-- Brings `data` up to CURRENT_VERSION. Returns false when the profile was saved
-- by a newer build (e.g. after a rollback); the caller must not load it, or the
-- older code would silently drop fields on save.
function Migrations.run(data: Data): boolean
	local version = if type(data.version) == "number" then data.version else 1
	if version > Migrations.CURRENT_VERSION then
		return false
	end
	while version < Migrations.CURRENT_VERSION do
		MIGRATIONS[version](data)
		version += 1
		data.version = version
	end
	return true
end

return Migrations
