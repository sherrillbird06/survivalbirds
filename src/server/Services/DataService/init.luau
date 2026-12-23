--!strict
-- Player profiles (brief §10): ProfileStore session lock, schema migrations,
-- autosave, and replication of the public slice to the owning client.
-- ProfileStore flushes every active session on BindToClose and falls back to an
-- in-memory store in Studio when API access is off.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerScriptService = game:GetService("ServerScriptService")

local ProfileStore = require(ServerScriptService.ServerPackages.ProfileStore)
local Signal = require(ReplicatedStorage.Packages.Signal)

local Shared = ReplicatedStorage.Shared
local Types = require(Shared.Types)
local Net = require(Shared.Net)
local Guard = require(Shared.Util.Guard)
local GameConfig = require(Shared.Config.Game)
local SettingsConfig = require(Shared.Config.Settings)

local TestMode = require(script.Parent.Parent.Config.TestMode)
local Migrations = require(script.Migrations)
local Template = require(script.Template)

type Profile = Types.Profile

-- The subset of a ProfileStore session we use; `Data` is cast to our schema.
type Session = {
	Data: Profile,
	IsActive: (self: Session) -> boolean,
	EndSession: (self: Session) -> (),
	AddUserId: (self: Session, userId: number) -> (),
	Reconcile: (self: Session) -> (),
	OnSessionEnd: { Connect: (self: any, listener: () -> ()) -> any },
}

local store = ProfileStore.New(GameConfig.Data.STORE_NAME, Template :: any)
-- testers play on a save of their own; their real one is never opened (Config/TestMode)
local testStore = if TestMode.ENABLED then ProfileStore.New(TestMode.STORE_NAME, Template :: any) else nil
local sessions: { [Player]: Session } = {}

local DataService = {
	priority = 0,
	-- Fires (player, profile) once the profile is loaded, migrated and replicated.
	ProfileLoaded = Signal.new(),
	-- a player is leaving: the last chance to change their profile before it's saved
	Leaving = Signal.new(),
}

-- Set once the server starts shutting down. A shutdown removes every player first (PlayerRemoving
-- runs before BindToClose, seen in Studio), so a leave can't tell it from a real exit at the time.
local closing = false

-- A leave whose last change waits to see whether the server is closing (DataService.holdLeave).
type Hold = { seconds: number, after: () -> () }
local holds: { [Player]: Hold } = {}

local function toPublic(profile: Profile): Types.PublicProfile
	return {
		appearance = profile.characters[1].appearance,
		created = profile.characters[1].created == true, -- nil on profiles migrated before Reconcile ran
		level = profile.level,
		xp = profile.xp,
		skills = profile.skills,
		currency = profile.currency,
		faction = profile.faction,
		rogueStatus = profile.rogueStatus,
		settings = profile.settings,
	}
end

-- From a Leaving handler: keep the profile open `seconds` more, then run `after` (a last change to
-- it) and save; if the server starts shutting down meanwhile, `after` is skipped and the profile
-- is saved as it is. For what only a real exit should cost (ExpeditionService's combat-log).
function DataService.holdLeave(player: Player, seconds: number, after: () -> ())
	holds[player] = { seconds = seconds, after = after }
end

-- Runs a held leave's change now (the QA hook's "leave", which doesn't really leave).
function DataService.settleHold(player: Player)
	local hold = holds[player]
	holds[player] = nil
	if hold then
		hold.after()
	end
end

-- Returns the loaded profile, or nil while loading / after the player left.
-- Mutate the returned table directly, then call DataService.replicate(player).
function DataService.get(player: Player): Profile?
	local session = sessions[player]
	return if session then session.Data else nil
end

-- Yields until the profile is loaded. Returns nil if the player leaves first.
function DataService.await(player: Player): Profile?
	while player.Parent == Players do
		local profile = DataService.get(player)
		if profile then
			return profile
		end
		task.wait()
	end
	return nil
end

function DataService.replicate(player: Player)
	local profile = DataService.get(player)
	if profile then
		Net.ProfileSnapshot:fireClient(player, toPublic(profile))
	end
end

local function loadProfile(player: Player)
	local from: any = if testStore and TestMode.isTester(player) then testStore else store
	local session = from:StartSessionAsync(
		`Player_{player.UserId}`,
		{
			Cancel = function(): boolean
				return player.Parent ~= Players
			end,
		} :: any
	) :: any

	if session == nil then
		if player.Parent == Players then
			player:Kick("Your survivor data could not be loaded. Please rejoin.")
		end
		return
	end
	local loaded = session :: Session

	if not Migrations.run(loaded.Data :: any) then
		loaded:EndSession()
		player:Kick("This server is running an older build. Please rejoin to join an updated server.")
		return
	end

	loaded:AddUserId(player.UserId) -- GDPR right-to-erasure association
	loaded:Reconcile()

	loaded.OnSessionEnd:Connect(function()
		sessions[player] = nil
		if player.Parent == Players then
			player:Kick("Your session was opened on another server. Please rejoin.")
		end
	end)

	if player.Parent ~= Players then
		loaded:EndSession()
		return
	end

	sessions[player] = loaded
	DataService.replicate(player)
	DataService.ProfileLoaded:Fire(player, loaded.Data)
end

local function validateSettingsPatch(payload: unknown): Types.SettingsPatch?
	local raw = Guard.table(payload, 16)
	if raw == nil then
		return nil
	end
	local patch: Types.SettingsPatch = {}
	for key, value in raw do
		local rule = if type(key) == "string" then SettingsConfig.RULES[key] else nil
		if rule == nil then
			return nil
		end
		local clean: (number | boolean)?
		if rule.kind == "number" then
			clean = Guard.number(value, rule.min, rule.max)
		else
			clean = Guard.boolean(value)
		end
		if clean == nil then
			return nil
		end
		patch[key :: string] = clean
	end
	return patch
end

function DataService.init()
	ProfileStore.SetConstant("AUTO_SAVE_PERIOD", GameConfig.Data.AUTOSAVE_SECONDS)

	Net.UpdateSettings:onServer(validateSettingsPatch, function(player: Player, patch: Types.SettingsPatch)
		local profile = DataService.get(player)
		if profile == nil then
			return
		end
		local settings = profile.settings :: any
		for key, value in patch do
			settings[key] = value
		end
		DataService.replicate(player)
	end)
end

function DataService.start()
	Players.PlayerAdded:Connect(loadProfile)
	for _, player in Players:GetPlayers() do
		task.spawn(loadProfile, player)
	end

	game:BindToClose(function()
		closing = true
	end)
	Players.PlayerRemoving:Connect(function(player: Player)
		local session = sessions[player]
		if session then
			DataService.Leaving:Fire(player) -- handlers run synchronously, before the save
		end
		local hold = holds[player]
		holds[player] = nil
		local function finish()
			sessions[player] = nil
			if session then
				session:EndSession()
			end
		end
		if session and hold then
			task.delay(hold.seconds, function()
				if not closing then
					xpcall(hold.after, function(err: unknown)
						warn(`[DataService] last change for {player.UserId} failed: {err}`)
					end)
				end
				finish()
			end)
		else
			finish()
		end
	end)
end

return DataService
