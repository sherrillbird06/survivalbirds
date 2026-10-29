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
