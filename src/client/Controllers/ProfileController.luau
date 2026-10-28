--!strict
-- Holds the latest public profile slice the server replicated, and sends
-- settings changes. The server's snapshot is always authoritative.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Signal = require(ReplicatedStorage.Packages.Signal)

local Shared = ReplicatedStorage.Shared
local Types = require(Shared.Types)
local Net = require(Shared.Net)
local SettingsConfig = require(Shared.Config.Settings)

local snapshot: Types.PublicProfile? = nil

local ProfileController = {
	priority = 0,
	-- Fires (profile) whenever a new snapshot arrives or settings change locally.
	Changed = Signal.new(),
}

function ProfileController.get(): Types.PublicProfile?
	return snapshot
end

-- Current settings, or defaults until the profile has loaded.
function ProfileController.settings(): Types.Settings
	return if snapshot then snapshot.settings else SettingsConfig.DEFAULTS
end

-- Applies the patch locally right away; the server validates it and echoes back the stored result.
function ProfileController.updateSettings(patch: Types.SettingsPatch)
	if snapshot then
		local settings = snapshot.settings :: any
		for key, value in patch do
			settings[key] = value
		end
		ProfileController.Changed:Fire(snapshot)
	end
	Net.UpdateSettings:fireServer(patch)
end

function ProfileController.init()
	Net.ProfileSnapshot:onClient(function(profile: Types.PublicProfile)
		snapshot = profile
		ProfileController.Changed:Fire(profile)
	end)
end

return ProfileController
