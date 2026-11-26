--!strict
-- Default profile for new players. ProfileStore's Reconcile() fills keys added
-- here into existing profiles, so new fields only need a default, not a migration.
-- Use a migration only when existing data must be reshaped or renamed.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Types = require(ReplicatedStorage.Shared.Types)
local GameConfig = require(ReplicatedStorage.Shared.Config.Game)
local SettingsConfig = require(ReplicatedStorage.Shared.Config.Settings)
local Migrations = require(script.Parent.Migrations)

local skills: { [string]: number } = {}
for _, skill in GameConfig.SKILLS do
	skills[skill] = 0
end

local template: Types.Profile = {
	version = Migrations.CURRENT_VERSION,
	level = 1,
	xp = 0,
	skills = skills,
	currency = { scrip = 0, credits = 0 },
	characters = { { appearance = {}, equipped = {}, created = true } },
	stash = {},
	inventory = {},
	blueprints = {},
	quests = {
		active = {},
		completed = {},
		season = { week = 1, progress = {} },
	},
	faction = "",
	crewId = "",
	rogueStatus = { active = false, bounty = 0, expiresAt = 0 },
	settings = table.clone(SettingsConfig.DEFAULTS),
	grants = {},
	filterSeconds = 0,
	expedition = { doleAt = 0 },
	seen = {},
	kitDue = true, -- Reconcile gives existing profiles this too: their first spawn gets the kit
}

return template
