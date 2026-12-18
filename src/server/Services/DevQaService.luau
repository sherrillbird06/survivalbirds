--!strict
-- Studio-only QA hook for automated playtests. Studio's command bar has its own
-- module cache, so it can't reach the live services; it invokes this
-- BindableFunction instead: ServerStorage.AG_DevQA:Invoke(command, ...).
-- It lives in ServerStorage (clients can't see it) and is never created
-- outside Studio.
--
--   "@Name", command, ...      -> any command below, as that player (default: the first)
--   "tests"                    -> runs the specs in src/server/Tests: "<n> passed, <n> failed" and failures
--   "profile"                  -> inventory, stash and equipped summary
--   "grant", itemId, rarity?, "issued"?
--                              -> adds one rolled item (or a stack of `rarity` count for stackables);
--                                 "issued" marks it as respawn kit
--   "drop", tableId            -> rolls a loot table as a personal drop at the player's feet
--   "kill"                     -> kills the nearest enemy as if the player shot it
--   "teleport", position       -> moves the player's character
--   "hurt", amount             -> damages the player through the shared damage path (armor first)
--   "search"                   -> searches the nearest supply crate as the player
--   "deploy"                   -> spawns the character as if PLAY was pressed in the main menu
--   "quest", "accept"|"turnin", questId -> without walking to the giver
--   "quests"                   -> active quests with stage / progress, and completed ids
--   "emit", type, fields, count? -> feeds a quest event (e.g. PlayerKilled, which needs PvP)
--   "activity", activityId     -> starts a Hold activity; returns its state
--   "rogue", on?               -> makes the player rogue (true, default) or clears it (false)
--   "pvp"                      -> rogue status, bounty, scrip and contaminated count
--   "dirty", count?            -> adds contaminated gear, as if found in the Contested Zone
--   "extract", landingId       -> fires the flare at a landing as the player
--   "season"                   -> season week and progress keys
--   "week", n                  -> pretends week n is the latest unlocked one
--   "hour", h                  -> sets the time of day (19.5+ is night)
--   "weather", state?          -> forces the weather (Config/Sky.STATES); nil goes back to the schedule
--   "apex"                     -> spawns the Skyharrow now if it isn't up; returns where it is
--   "wear", itemId, condition? -> sets a carried item's condition (Config/Upkeep); returns it and any jam
--   "roll", itemId, stat, value -> sets one rolled stat on a carried item (e.g. radResist on a shirt)
--                                 and recomputes stats; returns the player's stats
--   "equip", id                -> puts a carried item on (holster, back, face): its instance id,
--                                 the short id "profile" prints, or an item id
--   "creature", id, position   -> spawns one creature of that kind there (a pack of one)
--   "npc", faction, role, position -> spawns one AI agent there (e.g. "Cultists", "Zealot": the
--                                 melee charger, for timing its attacks)
--   "shoot", amount, weaponId? -> damages the nearest enemy as the player (body hit)
--   "guard", raised?           -> raises (true, default) or lowers the nearest enemy's guard, as a
--                                 player's would go up (GuardService): for testing parries
--   "swipe" / "enter"          -> Vault 7: swipe a card at the reader / go in through the open door
--   "board", area, gate?       -> boards the platform's train as the board would (stand by it first)
--   "climb"                    -> takes the Undercroft's stairwell up
--   "down", gateId             -> takes a gate down to the Undercroft
--   "travelling"               -> whether the player is on their way to another place
--   "logout", area             -> sets a logout spot at that area's main station
--   "teleports", on?           -> lets Studio really attempt teleports (they fail), to test failures
--   "arrive", gateId           -> places the character as if it had just come up through that gate
--   "encounter", count?        -> sends encounter groups after the player now (load tests)
--   "leave"                    -> runs what leaving the game does to the profile (logout place,
--                                 combat-log drop) without leaving; returns the expedition state

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local ServerStorage = game:GetService("ServerStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Items = require(Shared.Config.Items)
local CombatConfig = require(Shared.Config.Combat)
local ItemRoll = require(Shared.Util.ItemRoll)
local DataService = require(script.Parent.DataService)
local Spec = require(script.Parent.Parent.Tests.Spec)
local CombatService = require(script.Parent.CombatService)
local GuardService = require(script.Parent.GuardService)
local InventoryService = require(script.Parent.InventoryService)
local LootService = require(script.Parent.LootService)
local QuestService = require(script.Parent.QuestService)
local ActivityService = require(script.Parent.ActivityService)
local SessionService = require(script.Parent.SessionService)
local PvpService = require(script.Parent.PvpService)
local ExtractionService = require(script.Parent.ExtractionService)
local SeasonService = require(script.Parent.SeasonService)
local WorldClockService = require(script.Parent.WorldClockService)
local ApexService = require(script.Parent.ApexService)
local CreatureService = require(script.Parent.CreatureService)
local AiService = require(script.Parent.AiService)
local BunkerService = require(script.Parent.BunkerService)
local TravelService = require(script.Parent.TravelService)
local ExpeditionService = require(script.Parent.ExpeditionService)
local EncounterService = require(script.Parent.EncounterService)
local Travel = require(ReplicatedStorage.Shared.Util.Travel)
local Areas = require(ReplicatedStorage.Shared.Config.Areas)

local DevQaService = { priority = 90 }

local function rootOf(model: Model?): BasePart?
	return if model then model:FindFirstChild("HumanoidRootPart") :: BasePart? else nil
end

local function profileSummary(player: Player): string
	local profile = DataService.get(player)
	if profile == nil then
		return "no profile"
	end
	local lines = {}
	local function dump(title: string, list: { any })
		table.insert(lines, `{title} ({#list})`)
		for _, item in list do
			local rolls = {}
			for statId, value in item.rolls do
				table.insert(rolls, `{statId}={value}`)
			end
			table.insert(
				lines,
				`  {item.itemId}{if item.issued then " ISSUED" else ""} {item.rarity} L{item.level} x{item.count or 1} {item.talent or ""} {table.concat(
					rolls,
					" "
				)} [{string.sub(item.id, 1, 8)}]`
			)
		end
	end
	dump("inventory", profile.inventory)
	dump("stash", profile.stash)
	local equipped = {}
	for slot, id in profile.characters[1].equipped do
		table.insert(equipped, `{slot}={string.sub(id, 1, 8)}`)
	end
	table.insert(lines, `equipped: {table.concat(equipped, " ")}`)
	local stats = InventoryService.getStats(player)
	if stats then
		table.insert(
			lines,
			`stats: armor={stats.armor} health={stats.health} wd={stats.weaponDamage} carry={stats.carry}`
		)
	end
	local character = player.Character
	if character then
		local humanoid = character:FindFirstChildOfClass("Humanoid")
		table.insert(
			lines,
			`character: armor={character:GetAttribute("Armor")}/{character:GetAttribute("MaxArmor")} health={humanoid and humanoid.Health}/{humanoid and humanoid.MaxHealth}`
		)
	end
	return table.concat(lines, "\n")
end

local function nearestEnemy(player: Player): Model?
	local root = rootOf(player.Character)
	if root == nil then
		return nil
	end
	local best: Model? = nil
	local bestDistance = math.huge
	for _, tagged in CollectionService:GetTagged(CombatConfig.COMBATANT_TAG) do
		local model = tagged :: Model
		local humanoid = model:FindFirstChildOfClass("Humanoid")
		local targetRoot = rootOf(model)
		local enemy = model:GetAttribute("Faction") ~= nil or model:GetAttribute("Creature") ~= nil
		if enemy and humanoid and humanoid.Health > 0 and targetRoot then
			local distance = (targetRoot.Position - root.Position).Magnitude
			if distance < bestDistance then
				best, bestDistance = model, distance
			end
		end
	end
	return best
end

local function invoke(command: string, ...: any): any
	local player = Players:GetPlayers()[1]
	local args = { ... }
	-- "@Player2", command, ... runs the command as that player (multi-client tests)
	if string.sub(command, 1, 1) == "@" then
		local named = Players:FindFirstChild(string.sub(command, 2))
		player = if named and named:IsA("Player") then named else nil
		command = tostring(table.remove(args, 1))
	end
	if player == nil then
		return "no player"
	end
	if command == "tests" then
		-- the pure-logic specs (src/server/Tests), run inside the playtest
		local result = Spec.run(script.Parent.Parent.Tests)
		local lines = { `{result.passed} passed, {result.failed} failed` }
		table.move(result.failures, 1, #result.failures, 2, lines)
		return table.concat(lines, "\n")
	elseif command == "profile" then
		return profileSummary(player)
	elseif command == "grant" then
		local template = Items.get(args[1])
		if template == nil then
			return "unknown item"
		end
		local roll = if template.maxStack
			then ItemRoll.stack(template, tonumber(args[2]) or 1)
			else ItemRoll.equipment(template, args[2] or "HighEnd", 100, Random.new())
		if args[3] == "issued" then
			roll.issued = true
		end
		local overflow = InventoryService.grant(player, { roll }, true)
		return if #overflow == 0 then "granted" else "did not fit"
	elseif command == "drop" then
		local root = rootOf(player.Character)
		if root == nil then
			return "no character"
		end
		local rolls = ItemRoll.loot(args[1] or "Crate", Random.new())
		LootService.drop(player, rolls, root.Position + root.CFrame.LookVector * 4)
		return `dropped {#rolls}`
	elseif command == "kill" then
		local target = nearestEnemy(player)
		if target == nil or player.Character == nil then
			return "no target"
		end
		CombatService.damage(target, 1e6, player.Character, "R4Carbine", false)
		return `killed {target.Name}`
	elseif command == "search" then
		local root = rootOf(player.Character)
		local nearest: BasePart? = nil
		for _, crate in CollectionService:GetTagged("LootCrate") do
			if
				root
				and crate:IsA("BasePart")
				and (
					nearest == nil
					or (crate.Position - root.Position).Magnitude
						< (nearest.Position - root.Position).Magnitude
				)
			then
				nearest = crate
			end
		end
		if nearest == nil then
			return "no crate"
		end
		LootService.search(nearest, player)
		return `searched {nearest.Name}`
	elseif command == "deploy" then
		return tostring(SessionService.deploy(player))
	elseif command == "quest" then
		return QuestService.qa(player, tostring(args[1]), args[2])
	elseif command == "quests" then
		local profile = DataService.get(player)
		if profile == nil then
			return "no profile"
		end
		local lines = {}
		for questId, state in profile.quests.active do
			table.insert(lines, `active {questId}: stage {state.stage} count {state.count}`)
		end
		for questId in profile.quests.completed do
			table.insert(lines, `completed {questId}`)
		end
		table.insert(lines, `level {profile.level} xp {profile.xp} scrip {profile.currency.scrip}`)
		return table.concat(lines, "\n")
	elseif command == "emit" then
		QuestService.emit(player, { type = args[1], fields = args[2] or {}, count = args[3] })
		return "ok"
	elseif command == "activity" then
		local started = ActivityService.begin(tostring(args[1]), player)
		return `{started} {ActivityService.state(tostring(args[1]))}`
	elseif command == "items" then
		-- every pack item with its full id, and what's equipped (for trader and trade tests)
		local profile = DataService.get(player)
		if profile == nil then
			return "no profile"
		end
		local lines = {}
		for _, item in profile.inventory do
			table.insert(lines, `{item.id} {item.itemId} x{item.count or 1}`)
		end
		for slot, id in profile.characters[1].equipped do
			table.insert(lines, `equipped {slot}={id}`)
		end
		table.insert(lines, `scrip {profile.currency.scrip}`)
		return table.concat(lines, "\n")
	elseif command == "unequip" then
		local profile = DataService.get(player)
		if profile == nil then
			return "no profile"
		end
		profile.characters[1].equipped[tostring(args[1])] = nil
		InventoryService.refresh(player)
		return "ok"
	elseif command == "hurt" then
		local character = player.Character
		if character == nil then
			return "no character"
		end
		CombatService.damage(character, tonumber(args[1]) or 10, nil, "QA", false)
		local humanoid = character:FindFirstChildOfClass("Humanoid")
		return `armor={character:GetAttribute("Armor")} health={humanoid and humanoid.Health}`
	elseif command == "strike" then
		-- a hit from a stand-in attacker `args[3]` studs in front of (or behind, if negative) the
		-- player, with weapon id args[2]: for testing the guard (GuardService)
		local character = player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
		if character == nil or root == nil then
			return "no character"
		end
		local attacker = Instance.new("Model")
		attacker.Name = "QA_Striker"
		local body = Instance.new("Part")
		body.Name = "HumanoidRootPart"
		body.Anchored = true
		body.CanCollide = false
		body.Transparency = 1
		body.CFrame = root.CFrame * CFrame.new(0, 0, -(tonumber(args[3]) or 4))
		body.Parent = attacker
		attacker.Parent = workspace
		local humanoid = character:FindFirstChildOfClass("Humanoid")
		local before = humanoid and humanoid.Health or 0
		CombatService.damage(
			character,
			tonumber(args[1]) or 20,
			attacker,
			tostring(args[2] or "Machete"),
			false
		)
		local after = humanoid and humanoid.Health or 0
		local reeling = attacker:GetAttribute("StunnedUntil") ~= nil
		attacker:Destroy()
		return `took={before - after} posture={character:GetAttribute("Posture")} blocking={character:GetAttribute(
			"Blocking"
		)} attackerReels={reeling} meReels={character:GetAttribute("StunnedUntil") ~= nil}`
	elseif command == "teleport" then
		local character = player.Character
		if character and typeof(args[1]) == "Vector3" then
			pcall(function()
				player:RequestStreamAroundAsync(args[1], 10) -- load the destination first (StreamingEnabled)
			end)
			character:PivotTo(CFrame.new(args[1]))
			return "ok"
		end
		return "bad args"
	elseif command == "rogue" then
		if args[1] == false then
			PvpService.clearRogue(player, nil)
		else
			PvpService.goRogue(player)
		end
		return "ok"
	elseif command == "pvp" then
		local profile = DataService.get(player)
		if profile == nil then
			return "no profile"
		end
		local status = profile.rogueStatus
		return `rogue={status.active} bounty={status.bounty} expiresIn={math.floor(
			status.expiresAt - workspace:GetServerTimeNow()
		)} scrip={profile.currency.scrip} contaminated={InventoryService.countContaminated(player)}`
	elseif command == "dirty" then
		local options = Items.ofKind("Gear")
		local rolls = {}
		for _ = 1, tonumber(args[1]) or 1 do
			local roll = ItemRoll.equipment(options[math.random(1, #options)], "HighEnd", 110, Random.new())
			roll.contaminated = true
			table.insert(rolls, roll)
		end
		local overflow = InventoryService.grant(player, rolls, true)
		return `granted {#rolls - #overflow}, refused {#overflow}`
	elseif command == "extract" then
		return if ExtractionService.call(args[1], player) then "called" else "not idle / unknown"
	elseif command == "season" then
		local profile = DataService.get(player)
		local keys = {}
		local progress: { [string]: number } = if profile then profile.quests.season.progress else {}
		for key, value in progress do
			table.insert(keys, `{key}={value}`)
		end
		table.sort(keys)
		return `week {SeasonService.currentWeek()} | {table.concat(keys, " ")}`
	elseif command == "week" then
		SeasonService.setWeekOverride(tonumber(args[1]))
		return `week {SeasonService.currentWeek()}`
	elseif command == "weather" then
		local state = args[1]
		Workspace:SetAttribute("WeatherForce", if type(state) == "string" then state else nil)
		return `weather {Workspace:GetAttribute("WeatherForce") or "scheduled"}`
	elseif command == "hour" then
		WorldClockService.setHour(tonumber(args[1]) or 12)
		return `hour {math.floor(WorldClockService.hour() * 10) / 10}`
	elseif command == "roll" then
		local profile = DataService.get(player)
		local value = tonumber(args[3])
		if profile == nil or type(args[2]) ~= "string" or value == nil then
			return "usage: roll itemId stat value"
		end
		for _, item in profile.inventory do
			if item.itemId == args[1] then
				item.rolls[args[2]] = value
				InventoryService.refresh(player)
				local stats = InventoryService.getStats(player)
				return if stats
					then `armor={stats.armor} radResist={stats.radResist} concealment={stats.concealment} carry={stats.carry}`
					else "no stats"
			end
		end
		return "not carried"
	elseif command == "wear" then
		local profile = DataService.get(player)
		if profile == nil then
			return "no profile"
		end
		for _, item in profile.inventory do
			if item.itemId == args[1] then
				if args[2] ~= nil then
					item.condition = tonumber(args[2])
					item.jammed = nil
				end
				return `{item.itemId} condition={item.condition} jammed={item.jammed} loaded={item.loaded}`
			end
		end
		return "not carried"
	elseif command == "equip" then
		-- a full instance id, the short one "profile" prints, or an item id (the first carried)
		local wanted = tostring(args[1])
		local profile = DataService.get(player)
		local found = nil
		if profile then
			for _, item in profile.inventory do
				if
					item.id == wanted
					or string.sub(item.id, 1, #wanted) == wanted
					or item.itemId == wanted
				then
					found = item.id
					break
				end
			end
		end
		if found == nil then
			return "not carried"
		end
		InventoryService.equip(player, found)
		return "equipped"
	elseif command == "encounter" then
		local wanted = if type(args[1]) == "number" and args[1] == args[1] then args[1] else 1
		local count = math.clamp(math.floor(wanted), 1, 20)
		return `sent {EncounterService.sendNow(player, count)} of {count}`
	elseif command == "creature" then
		local position = args[2]
		if typeof(position) ~= "Vector3" then
			return "need a position"
		end
		local pack = CreatureService.spawnPack({ creature = args[1], origin = position, size = 1 })
		return if pack then `spawned {args[1]}` else "unknown creature"
	elseif command == "npc" then
		local position = args[3]
		if type(args[1]) ~= "string" or type(args[2]) ~= "string" or typeof(position) ~= "Vector3" then
			return "need a faction, a role and a position"
		end
		local agent = AiService.spawn({ faction = args[1], role = args[2] :: any, position = position })
		return if agent then `spawned {agent.model.Name}` else "could not spawn"
	elseif command == "shoot" then
		local target = nearestEnemy(player)
		if target == nil or player.Character == nil then
			return "no target"
		end
		CombatService.damage(target, tonumber(args[1]) or 20, player.Character, args[2] or "R4Carbine", false)
		return `shot {target.Name}`
	elseif command == "guard" then
		local target = nearestEnemy(player)
		if target == nil then
			return "no target"
		end
		GuardService.setGuard(target, args[1] ~= false)
		return `{target.Name} blocking={target:GetAttribute("Blocking")}`
	elseif command == "swipe" then
		BunkerService.swipe(player)
		return "swiped"
	elseif command == "enter" then
		return if BunkerService.enter(player) then "went in" else "the door is shut"
	elseif command == "board" then
		local area, gate = args[1], args[2]
		if
			type(area) ~= "string"
			or not Travel.validBoard(area, if type(gate) == "string" then gate else nil)
		then
			return "no such stop"
		end
		local ok =
			TravelService.board(player, { area = area, gate = if type(gate) == "string" then gate else nil })
		return if ok then "boarded" else "not by the board"
	elseif command == "climb" then
		TravelService.climb(player)
		return "climbing"
	elseif command == "down" then
		for _, gate in Areas.LIST[Areas.current()].gates do
			if gate.id == args[1] then
				TravelService.goDown(player, gate)
				return "going down"
			end
		end
		return "no such gate here"
	elseif command == "travelling" then
		return tostring(TravelService.isTravelling(player))
	elseif command == "logout" then
		-- as if they'd quit out in that area, at its main station (for a rejoin's trip back)
		local area = if type(args[1]) == "string" then args[1] else ""
		local def = Areas.LIST[area]
		local profile = DataService.get(player)
		if def == nil or def.gates[1] == nil or profile == nil then
			return "no such area"
		end
		local at = def.gates[1].at
		profile.expedition.logout = { x = at.X, y = at.Y, z = at.Z, area = area }
		return `logout spot in {area}`
	elseif command == "teleports" then
		TravelService.setStudioTeleports(args[1] ~= false)
		return `studio teleports {if args[1] ~= false then "on" else "off"}`
	elseif command == "arrive" then
		local area = Areas.current()
		local character = player.Character
		if character == nil then
			return "no character"
		end
		local gate = if type(args[1]) == "string" then args[1] else nil
		local arrival = Travel.arrival(area, { area = area, gate = gate, at = os.time() }, nil, os.time())
		ExpeditionService.place(player, character, arrival, "QA ARRIVAL")
		local root = character:FindFirstChild("HumanoidRootPart") :: BasePart?
		return if root
			then `{arrival.kind} at {math.floor(root.Position.X)},{math.floor(root.Position.Y)},{math.floor(
				root.Position.Z
			)}`
			else "?"
	elseif command == "leave" then
		DataService.Leaving:Fire(player)
		DataService.settleHold(player) -- as if the server stayed up through the grace
		local profile = DataService.get(player)
		if profile == nil then
			return "no profile"
		end
		local logout = profile.expedition.logout
		return `logout={if logout then `{math.floor(logout.x)},{math.floor(logout.z)}` else "none"} combatLogged={profile.expedition.combatLogged} carried={#profile.inventory}`
	elseif command == "apex" then
		local model = ApexService.get()
		return if model then tostring(model:GetPivot().Position) else "no roosts"
	end
	return "unknown command"
end

function DevQaService.init()
	if not RunService:IsStudio() then
		return
	end
	local hook = Instance.new("BindableFunction")
	hook.Name = "AG_DevQA"
	hook.OnInvoke = invoke
	hook.Parent = ServerStorage
end

return DevQaService
