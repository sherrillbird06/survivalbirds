--!strict
-- Typed remotes. Every remote is declared once at the bottom of this file with
-- its payload type and rate limit; the server creates the instances and the
-- client waits for them. One payload per remote keeps validation to one check.
--
-- Server: Net.X:onServer(validate, handler)  -- validate returns nil to drop
--         Net.X:fireClient(player, payload) / Net.X:fireAll(payload)
-- Client: Net.X:fireServer(payload) / Net.X:onClient(handler)

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Types = require(script.Parent.Types)
local RateLimiter = require(script.Parent.Util.RateLimiter)

export type Remote<T> = {
	name: string,
	fireClient: (self: Remote<T>, player: Player, payload: T) -> (),
	fireAll: (self: Remote<T>, payload: T) -> (),
	onServer: (
		self: Remote<T>,
		validate: (payload: unknown) -> T?,
		handler: (player: Player, payload: T) -> ()
	) -> RBXScriptConnection,
	fireServer: (self: Remote<T>, payload: T) -> (),
	onClient: (self: Remote<T>, handler: (payload: T) -> ()) -> RBXScriptConnection,
}

type Options = {
	rate: number?, -- client->server calls per second (default 4)
	burst: number?, -- bucket size (default rate * 2)
	unreliable: boolean?, -- UnreliableRemoteEvent for high-frequency, loss-tolerant data
}

local IS_SERVER = RunService:IsServer()
local FOLDER_NAME = "Remotes"

local folder: Instance
if IS_SERVER then
	folder = Instance.new("Folder")
	folder.Name = FOLDER_NAME
	folder.Parent = ReplicatedStorage
else
	folder = ReplicatedStorage:WaitForChild(FOLDER_NAME)
end

local function define(name: string, options: Options): any
	local instance: any
	if IS_SERVER then
		instance = Instance.new(if options.unreliable then "UnreliableRemoteEvent" else "RemoteEvent")
		instance.Name = name
		instance.Parent = folder
	else
		instance = folder:WaitForChild(name)
	end

	local rate = options.rate or 4
	local limiter = if IS_SERVER then RateLimiter.new(rate, options.burst or rate * 2) else nil
	local remote = { name = name }

	function remote.fireClient(_, player: Player, payload: unknown)
		if player.Parent == nil then
			return -- gone (a leave's last change can run after the player is removed)
		end
		instance:FireClient(player, payload)
	end

	function remote.fireAll(_, payload: unknown)
		instance:FireAllClients(payload)
	end

	function remote.onServer(_, validate: (unknown) -> unknown?, handler: (Player, unknown) -> ())
		assert(limiter, `[Net] {name}:onServer called on the client`)
		return instance.OnServerEvent:Connect(function(player: Player, payload: unknown)
			if not limiter.take(player) then
				return
			end
			local valid = validate(payload)
			if valid == nil then
				warn(`[Net] rejected {name} payload from {player.Name} ({player.UserId})`)
				return
			end
			handler(player, valid)
		end)
	end

	function remote.fireServer(_, payload: unknown)
		instance:FireServer(payload)
	end

	function remote.onClient(_, handler: (unknown) -> ())
		return instance.OnClientEvent:Connect(handler)
	end

	return remote
end

return table.freeze({
	-- server -> owning client: public profile slice after load and after every change
	ProfileSnapshot = define("ProfileSnapshot", {}) :: Remote<Types.PublicProfile>,
	-- client -> server: partial settings update, checked against Config.Settings.RULES
	UpdateSettings = define("UpdateSettings", { rate = 2, burst = 6 }) :: Remote<Types.SettingsPatch>,
	-- client -> server: current stance, for hitboxes and stance replication to other clients
	SetStance = define("SetStance", { rate = 6, burst = 12 }) :: Remote<Types.Stance>,
	-- client -> server: look pitch and lean (~10 Hz while changing), shown on other clients
	AimState = define("AimState", { rate = 14, burst = 20, unreliable = true }) :: Remote<Types.AimState>,

	-- client -> server: hotbar slot to equip (0 = holster); equipping the held slot holsters
	Equip = define("Equip", { rate = 6, burst = 8 }) :: Remote<number>,
	-- client -> server: one fired round; per-weapon RPM is enforced by CombatService
	Fire = define("Fire", { rate = 25, burst = 30 }) :: Remote<Types.ShotPayload>,
	-- client -> server: reload the equipped weapon (payload = weapon id)
	Reload = define("Reload", { rate = 2, burst = 4 }) :: Remote<string>,
	-- server -> shooter: authoritative ammo after equip, reload, or a rejected shot
	AmmoState = define("AmmoState", {}) :: Remote<Types.AmmoState>,
	-- server -> shooter: validated hit, for hitmarkers and damage numbers
	HitConfirm = define("HitConfirm", {}) :: Remote<Types.HitConfirm>,
	-- server -> victim: you were hit
	DamageTaken = define("DamageTaken", {}) :: Remote<Types.DamageTaken>,
	-- client -> server: ask to trade, accept, put things on the table, ready up (TradeService)
	TradeAction = define("TradeAction", { rate = 10, burst = 16 }) :: Remote<Types.TradeAction>,
	-- server -> player: a trade request, the table as it stands, or the end of a trade
	TradeEvent = define("TradeEvent", {}) :: Remote<Types.TradeEvent>,
	-- server -> player: open this trader's shop (Config/Traders)
	OpenTrader = define("OpenTrader", {}) :: Remote<string>,
	-- server -> player: the workbench's crafting list (true) ; client -> server: make a recipe
	OpenCraft = define("OpenCraft", {}) :: Remote<boolean>,
	Craft = define("Craft", { rate = 4, burst = 6 }) :: Remote<string>,
	-- client -> server: buy or sell at a trader's counter
	TraderAction = define("TraderAction", { rate = 6, burst = 10 }) :: Remote<Types.TraderAction>,
	-- client -> server: a roll started; hand-to-hand hits pass through for a moment (DodgeService)
	Dodge = define("Dodge", { rate = 3, burst = 4 }) :: Remote<boolean>,
	-- client -> server: a tagged gate opened or shut as the hand reaches it (GateService)
	GateSwing = define("GateSwing", { rate = 3, burst = 4 }) :: Remote<Types.GateSwing>,
	-- a hand-keyed action started (Config/Actions), so everyone sees it
	Act = define("Act", { rate = 4, burst = 6 }) :: Remote<string>,
	-- client -> server: start a critical attack with the blade held (Config/Melee)
	Crit = define("Crit", { rate = 1, burst = 2 }) :: Remote<boolean>,
	-- client -> server: an M1 swing started (its hit follows once the wind-up is through), so
	-- everyone sees it wind up and the server counts the combo (Util/SwingTiming)
	Swing = define("Swing", { rate = 4, burst = 6 }) :: Remote<boolean>,
	-- client -> server: the block raised (true) or lowered (false) (BlockService)
	Block = define("Block", { rate = 8, burst = 12 }) :: Remote<boolean>,
	-- server -> nearby players: someone else's shot, for tracers
	ShotFired = define("ShotFired", { unreliable = true }) :: Remote<Types.ShotReplication>,

	-- server -> owner: full inventory, stash, equipped items and gear stats after every change
	InventorySnapshot = define("InventorySnapshot", {}) :: Remote<Types.InventorySnapshot>,
	-- client -> server: equip / unequip / store / take / discard / use one item
	InventoryAction = define("InventoryAction", { rate = 8, burst = 16 }) :: Remote<Types.InventoryAction>,
	-- server -> owner: open the inventory in a mode ("Stash")
	OpenInventory = define("OpenInventory", {}) :: Remote<string>,
	-- server -> owner (or everyone, for public drops): a loot drop appeared / went away (id)
	LootDropped = define("LootDropped", {}) :: Remote<Types.LootDrop>,
	LootRemoved = define("LootRemoved", {}) :: Remote<string>,
	-- client -> server: pick up a loot drop (id): your own, or a public one
	LootPickup = define("LootPickup", { rate = 6, burst = 10 }) :: Remote<string>,
	-- client -> server: put a stack from your pack on the ground for anyone (instance id); only
	-- crafting materials (Util/DropRules)
	DropItem = define("DropItem", { rate = 2, burst = 4 }) :: Remote<string>,
	-- client -> server: a tester's pick from the weapon menu (item id); TestKitService refuses
	-- anyone who isn't one
	TestKit = define("TestKit", { rate = 4, burst = 6 }) :: Remote<string>,
	-- server -> owner: toast (loot picked up, inventory full, ...)
	Notify = define("Notify", {}) :: Remote<Types.Notice>,

	-- server -> owner: active and completed quests after every change
	QuestSnapshot = define("QuestSnapshot", {}) :: Remote<Types.QuestSnapshot>,
	-- server -> owner: open a giver's dialog (giver id), after the Talk prompt
	QuestDialog = define("QuestDialog", {}) :: Remote<string>,
	-- client -> server: accept / abandon / turn in a quest
	QuestAction = define("QuestAction", { rate = 4, burst = 8 }) :: Remote<Types.QuestAction>,
	-- client -> server: enter the world from the main menu (spawns the character)
	Deploy = define("Deploy", { rate = 1, burst = 3 }) :: Remote<boolean>,
	-- server -> owner: open the Undercroft platform's board (after its prompt)
	OpenBoard = define("OpenBoard", {}) :: Remote<boolean>,
	-- client -> server: board a train to an area (and station) from the board
	Board = define("Board", { rate = 1, burst = 3 }) :: Remote<Types.BoardRequest>,
	-- server -> riders: the train or gate group they're in, counting down (TravelService)
	Departure = define("Departure", {}) :: Remote<Types.DepartureState>,
	-- server -> players at an activity: progress for the event banner
	ActivityState = define("ActivityState", {}) :: Remote<Types.ActivityState>,
	-- server -> owner: rogue status, bounty, zone and contaminated load, after every change
	PvpState = define("PvpState", {}) :: Remote<Types.PvpState>,
	-- server -> all: every extraction landing, whenever one changes (and on join)
	ExtractionState = define("ExtractionState", {}) :: Remote<{ Types.ExtractionState }>,
	-- server -> owner: season manhunt progress after load and every change
	SeasonSnapshot = define("SeasonSnapshot", {}) :: Remote<Types.SeasonSnapshot>,
	-- client -> server: switch the flashlight on (true) or off
	Flashlight = define("Flashlight", { rate = 4, burst = 6 }) :: Remote<boolean>,
	-- server -> owner: flashlight on/off and battery
	FlashlightState = define("FlashlightState", {}) :: Remote<Types.FlashlightState>,
	-- client -> server: attach contaminated loot to a landing's rope (landing id)
	ExtractAttach = define("ExtractAttach", { rate = 2, burst = 4 }) :: Remote<string>,
})
