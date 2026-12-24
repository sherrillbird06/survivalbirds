--!strict
-- Travel between the game's places (docs/superpowers/specs/2026-11-27-world-split-design.md):
-- trains up from the Undercroft's platform, the stairwell up to Haven, and the trains home. Riders who
-- board the same train within its countdown leave together, to one server.
-- Going home (owner, 2026-12-22: "trains only"): each station in the area has a train come in on a
-- timetable (Config/Trains, Util/TrainSchedule). Everyone here is told; whoever boards while it stands
-- at the platform, and is still there when it goes, rides it. Hatches only ever let you in.
-- Before a teleport the server writes where each rider is going into
-- their profile (expedition.travel); the server they arrive in reads it (ExpeditionService,
-- Util/Travel.arrival). Nothing about a trip comes from the client but the board's choice, which
-- is checked. A Studio test of one of the game's published places teleports like a live server
-- (Roblox opens the destination as a new test server); a local file can't, and there a trip says
-- where it would go and leaves nobody (Util/Travel.canTeleport).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TeleportService = game:GetService("TeleportService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Types = require(Shared.Types)
local Net = require(Shared.Net)
local Guard = require(Shared.Util.Guard)
local Travel = require(Shared.Util.Travel)
local Areas = require(Shared.Config.Areas)
local Trains = require(Shared.Config.Trains)
local TrainSchedule = require(Shared.Util.TrainSchedule)
local Map = require(Shared.Config.Map)
local DataService = require(script.Parent.DataService)
local InventoryService = require(script.Parent.InventoryService)

type AreaId = Areas.AreaId
type Departure = {
	key: string,
	area: AreaId,
	label: string,
	leavesAt: number,
	riders: { [Player]: string | false }, -- the station each rider picked (false: the main one)
	anchor: Vector3, -- riders must still be this close when it leaves
	range: number,
	home: boolean, -- a train back from a zone
}

-- A station in this area, and what its train is doing.
type Platform = {
	gate: Areas.Gate,
	index: number, -- its turn among the area's stations
	at: Vector3,
	prompt: ProximityPrompt,
	cover: Part, -- stops bullets and sight while the train stands (clients draw the train itself)
	phase: TrainSchedule.Phase,
}

-- One trip: everyone sent together, and how it's going.
type Trip = {
	placeId: number,
	area: AreaId,
	attempts: number,
	startedAt: number, -- os.clock()
	pending: boolean, -- a retry is waiting to go
	waiting: { [Player]: boolean }, -- who that retry takes
	failText: string,
	onAbandon: ((Player) -> ())?, -- what happens to a rider whose trip is given up
}

local TICK = 0.5
local RETRIES = 3
local TRIP_TIMEOUT = 90 -- a rider still here this long after leaving never went (a cold server is slow)
local PLATFORM_RANGE = 70 -- the platform and the train car
local GATE_RANGE = 24
local BOARD_REACH = 24 -- how close to the board a choice is accepted from

local TravelService = { priority = 40 }

local departures: { [string]: Departure } = {}
local travelling: { [Player]: Trip } = {}
local studioTeleports = false -- QA: let Studio really try (they fail there), to test failures
local platform: Vector3? = nil -- the board on the Undercroft's platform (HubService)
local platforms: { Platform } = {} -- this area's stations
local trainsFrom = 0 -- server time the trains started running
local stairwell: Vector3? = nil -- the foot of the Undercroft's stairwell (HubService)

local function rootOf(player: Player): BasePart?
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

local function alive(player: Player): boolean
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	return humanoid ~= nil and humanoid.Health > 0
end

local function setRecord(player: Player, record: Types.TravelRecord?)
	local profile = DataService.get(player)
	if profile then
		profile.expedition.travel = record
	end
end

-- A trip that didn't happen: nothing changes for the player but the notice (and, for a trip back
-- out to a logout spot, being let into the Undercroft instead).
local function abandon(player: Player)
	local trip = travelling[player]
	travelling[player] = nil
	setRecord(player, nil)
	if player.Parent == Players and trip then
		InventoryService.notify(player, trip.failText, "Warning")
		if trip.onAbandon then
			trip.onAbandon(player)
		end
	end
end

local retry: (trip: Trip, riders: { Player }, result: string) -> ()

-- Teleports the riders still on `trip` together.
local function teleport(trip: Trip, players: { Player })
	local riders = {}
	for _, player in players do
		if travelling[player] == trip and player.Parent == Players then
			table.insert(riders, player)
		end
	end
	if #riders == 0 then
		return
	end
	local options = Instance.new("TeleportOptions")
	-- only the client's menu reads this (to go straight in); where they arrive is in the profile
	options:SetTeleportData({ travelled = true })
	local ok, err = pcall(function()
		TeleportService:TeleportAsync(trip.placeId, riders, options)
	end)
	if not ok then
		warn(`[TravelService] teleport to {trip.placeId} failed: {err}`)
		retry(trip, riders, "Failure")
	end
end

-- One retry at a time per trip, taking everyone who failed meanwhile together; given up when the
-- failure won't pass (Util/Travel.retryable) or after RETRIES tries.
retry = function(trip: Trip, riders: { Player }, result: string)
	for _, player in riders do
		if travelling[player] == trip then
			trip.waiting[player] = true
		end
	end
	if trip.pending then
		return
	end
	trip.attempts += 1
	if not Travel.retryable(result) or trip.attempts >= RETRIES then
		for player in trip.waiting do
			abandon(player)
		end
		table.clear(trip.waiting)
		return
	end
	trip.pending = true
	task.delay(2 * trip.attempts, function()
		trip.pending = false
		local again = {}
		for player in trip.waiting do
			table.insert(again, player)
		end
		table.clear(trip.waiting)
		trip.startedAt = os.clock()
		teleport(trip, again)
	end)
end

-- Sends `players` to `area`: each one's trip is written into their profile first (the arriving
-- server places them by it), then they leave together. `onAbandon` runs for anyone whose trip is
-- given up (and `failText` is what they're told).
function TravelService.send(
	players: { Player },
	area: AreaId,
	gates: { [Player]: string | false }?,
	onAbandon: ((Player) -> ())?,
	failText: string?
)
	local placeId = Areas.placeIdOf(area)
	local label = Areas.LIST[area].displayName
	local going = {}
	for _, player in players do
		if travelling[player] == nil and player.Parent == Players then
			local picked = gates and gates[player]
			local gate: string? = if type(picked) == "string" then picked else nil
			setRecord(player, { area = area, gate = gate, at = os.time() })
			table.insert(going, player)
		end
	end
	if #going == 0 then
		return
	end
	if
		(not Travel.canTeleport(RunService:IsStudio(), game.GameId) and not studioTeleports)
		or placeId == nil
	then
		-- a local file in Studio has no places to go to: say where it would have gone, and leave
		-- everyone where they are
		for _, player in going do
			setRecord(player, nil)
			InventoryService.notify(
				player,
				`WOULD TRAVEL TO {string.upper(label)} · OPEN THE PUBLISHED PLACE TO RIDE`,
				"Info"
			)
		end
		return
	end
	local trip: Trip = {
		placeId = placeId :: number,
		area = area,
		attempts = 0,
		startedAt = os.clock(),
		pending = false,
		waiting = {},
		failText = failText or "THE TRAIN COULDN'T LEAVE · TRY AGAIN",
		onAbandon = onAbandon,
	}
	for _, player in going do
		travelling[player] = trip
	end
	task.spawn(teleport, trip, going)
end

-- Whether a player is on their way out to another place (their leaving isn't a quit).
function TravelService.isTravelling(player: Player): boolean
	return travelling[player] ~= nil
end

local function stateOf(departure: Departure): Types.DepartureState
	local riders = 0
	for _ in departure.riders do
		riders += 1
	end
	return {
		label = departure.label,
		leavesAt = departure.leavesAt,
		riders = riders,
		home = if departure.home then true else nil,
	}
end

local function tell(departure: Departure)
	local state = stateOf(departure)
	for player in departure.riders do
		Net.Departure:fireClient(player, state)
	end
end

local function clear(player: Player)
	Net.Departure:fireClient(player, { label = "", leavesAt = 0, riders = 0 })
end

-- Puts a player on a departure (off any other), starting its countdown if they're the first.
local function join(
	player: Player,
	key: string,
	area: AreaId,
	gate: string?,
	seconds: number,
	anchor: Vector3,
	range: number,
	home: boolean?
)
	if travelling[player] or not alive(player) then
		return
	end
	for otherKey, other in departures do
		if otherKey ~= key and other.riders[player] ~= nil then
			other.riders[player] = nil
			tell(other)
		end
	end
	local departure = departures[key]
	if departure == nil then
		local def = Areas.LIST[area]
		departure = {
			key = key,
			area = area,
			label = string.upper(def.displayName),
			leavesAt = Workspace:GetServerTimeNow() + seconds,
			riders = {},
			anchor = anchor,
			range = range,
			home = home == true,
		}
		departures[key] = departure
	end
	departure.riders[player] = gate or false
	tell(departure)
end

local function leave(departure: Departure)
	departures[departure.key] = nil
	local boarders: { [Player]: AreaId } = {}
	for player in departure.riders do
		boarders[player] = departure.area
	end
	local groups = Travel.depart(boarders, function(player: Player): boolean
		local root = rootOf(player)
		return player.Parent == Players
			and alive(player)
			and root ~= nil
			and (root.Position - departure.anchor).Magnitude <= departure.range
	end)
	for player in departure.riders do
		if player.Parent == Players then
			clear(player)
		end
	end
	local group = groups[departure.area]
	if group then
		TravelService.send(group, departure.area, departure.riders)
	end
end

-- The Undercroft: where the platform's board and the stairwell stand (HubService builds them).
function TravelService.setPlatform(position: Vector3)
	platform = position
end
function TravelService.setStairwell(position: Vector3)
	stairwell = position
end

-- A choice from the board (checked by the remote's guard): only from the platform, by the board.
function TravelService.board(player: Player, request: Types.BoardRequest): boolean
	local root = rootOf(player)
	if platform == nil or root == nil or (root.Position - platform).Magnitude > BOARD_REACH then
		return false
	end
	join(
		player,
		`Train@{request.area}`,
		request.area,
		request.gate,
		Travel.DEPART_SECONDS,
		platform,
		PLATFORM_RANGE
	)
	return true
end

function TravelService.openBoard(player: Player)
	Net.OpenBoard:fireClient(player, true)
end

-- The Undercroft's stairwell: up to Haven, in the Suburbs.
function TravelService.climb(player: Player)
	if stairwell then
		join(player, "Stairwell", "Suburbs", "HavenHatch", Travel.GATE_SECONDS, stairwell, GATE_RANGE)
	end
end

local function trainAt(station: Platform): (TrainSchedule.Phase, number)
	return TrainSchedule.at(Workspace:GetServerTimeNow() - trainsFrom, station.index, #platforms)
end

local function platformOf(gateId: string): Platform?
	for _, station in platforms do
		if station.gate.id == gateId then
			return station
		end
	end
	return nil
end

-- Boards the train standing at a station, home to the Undercroft. False when there is none, or the
-- player isn't on the platform (a client can fire a prompt from anywhere).
function TravelService.boardHome(player: Player, gateId: string): boolean
	local station = platformOf(gateId)
	local root = rootOf(player)
	if station == nil or root == nil or (root.Position - station.at).Magnitude > Trains.NEAR then
		return false
	end
	local phase, into = trainAt(station)
	if phase ~= "Stopped" then
		return false
	end
	local key = `Home@{gateId}`
	join(player, key, "Hub", nil, Trains.STOP - into, station.at, Trains.NEAR, true)
	local departure = departures[key]
	return departure ~= nil and departure.riders[player] ~= nil
end

-- What each station's train is doing: tells everyone here as one comes in, opens boarding while it stands.
local function runTrains()
	for _, station in platforms do
		local phase: TrainSchedule.Phase = trainAt(station)
		if phase == station.phase then
			continue
		end
		station.phase = phase
		station.prompt.Enabled = phase == "Stopped"
		station.cover.CanQuery = phase == "Stopped"
		if phase == "Arriving" then
			for _, player in Players:GetPlayers() do
				InventoryService.notify(player, `Train arriving at {station.gate.name}.`, "Info")
			end
		end
	end
end

-- Riders who died or walked off the platform are off the train: they and the rest are told.
local function checkRiders(departure: Departure)
	local changed = false
	for player in departure.riders do
		local root = rootOf(player)
		if
			not alive(player)
			or root == nil
			or (root.Position - departure.anchor).Magnitude > departure.range
		then
			departure.riders[player] = nil
			clear(player)
			changed = true
		end
	end
	if changed then
		tell(departure)
	end
end

-- QA: brings a station's next train in now (its area's other trains move up with it).
function TravelService.callTrain(gateId: string): boolean
	local station = platformOf(gateId)
	if station == nil or trainAt(station) ~= "Away" then
		return false
	end
	for key, departure in departures do -- whoever is boarding elsewhere would miss theirs
		if departure.home then
			departures[key] = nil
			for rider in departure.riders do
				clear(rider)
			end
		end
	end
	local elapsed = Workspace:GetServerTimeNow() - trainsFrom
	trainsFrom -= TrainSchedule.untilNext(elapsed, station.index, #platforms)
	Workspace:SetAttribute("TrainsFrom", trainsFrom)
	return true
end

-- QA: let Studio really attempt teleports (they fail there) to test the failure handling.
function TravelService.setStudioTeleports(on: boolean)
	studioTeleports = on
end

-- Deploying in the Undercroft with a logout spot out in an area: straight back there (Util/Travel
-- arrival puts them on the spot). True when they're on their way, so nothing spawns here; if the
-- trip is given up, the spot is dropped and `spawnHere` lets them into the Undercroft instead.
function TravelService.resume(player: Player, spawnHere: (Player) -> ()): boolean
	if
		Map.WORLD ~= "Greybox"
		or Areas.current() ~= "Hub"
		or (RunService:IsStudio() and not studioTeleports)
	then
		return false
	end
	local profile = DataService.get(player)
	local logout = profile and profile.expedition.logout
	if logout == nil then
		return false
	end
	local area = logout.area or Areas.areaAt(Vector3.new(logout.x, logout.y, logout.z))
	if area == nil or area == "Hub" or Areas.LIST[area] == nil or Areas.placeIdOf(area) == nil then
		return false
	end
	TravelService.send({ player }, area, nil, function(left: Player)
		local leftProfile = DataService.get(left)
		if leftProfile then
			leftProfile.expedition.logout = nil -- or every rejoin would try again
		end
		spawnHere(left)
	end, "COULDN'T GET BACK OUT THERE · YOU'RE IN THE UNDERCROFT")
	return travelling[player] ~= nil
end

-- the gates of this place's area: stations (the platform under each) and hatches
local function promptAt(
	at: Vector3,
	action: string,
	object: string,
	triggered: (Player) -> ()
): (Part, ProximityPrompt)
	local anchor = Instance.new("Part")
	anchor.Name = "Gate"
	anchor.Anchored = true
	anchor.CanCollide = false
	anchor.CanQuery = false
	anchor.CanTouch = false
	anchor.Transparency = 1
	anchor.Size = Vector3.new(2, 2, 2)
	anchor.Position = at
	local p = Instance.new("ProximityPrompt")
	p.Style = Enum.ProximityPromptStyle.Custom -- drawn by HudController/Prompts
	p.ActionText = action
	p.ObjectText = object
	p.KeyboardKeyCode = Enum.KeyCode.F
	p.GamepadKeyCode = Enum.KeyCode.DPadUp
	p.HoldDuration = 0.6
	p.MaxActivationDistance = 12
	p.RequiresLineOfSight = false
	p.Parent = anchor
	p.Triggered:Connect(triggered)
	return anchor, p
end

local function hatch(parent: Instance, at: Vector3)
	local lid = Instance.new("Part")
	lid.Name = "Hatch"
	lid.Anchored = true
	lid.Size = Vector3.new(6, 0.6, 6)
	lid.Position = at + Vector3.new(0, 0.3, 0)
	lid.Color = Color3.fromRGB(70, 72, 74)
	lid.Material = Enum.Material.DiamondPlate
	lid.Parent = parent
	local frame = Instance.new("Part")
	frame.Name = "HatchFrame"
	frame.Anchored = true
	frame.Size = Vector3.new(7.4, 0.4, 7.4)
	frame.Position = at + Vector3.new(0, 0.1, 0)
	frame.Color = Color3.fromRGB(105, 64, 42)
	frame.Material = Enum.Material.CorrodedMetal
	frame.Parent = parent
end

local function buildGates()
	local area = Areas.current()
	local def = Areas.LIST[area]
	if def.rect == nil then
		return
	end
	local folder = Instance.new("Folder")
	folder.Name = "Gates"
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	local ground = { Workspace.Terrain, Workspace:FindFirstChild("Map") :: Instance? }
	params.FilterDescendantsInstances = ground :: { Instance }
	for _, gate in def.gates do
		local track = if gate.kind == "Station" then TrainSchedule.track(gate.id) else nil
		if track then
			local anchor, prompt = promptAt(
				track.platform,
				"Board the train",
				"To the Undercroft",
				function(player: Player)
					TravelService.boardHome(player, gate.id)
				end
			)
			prompt.Enabled = false -- until one is in
			anchor.Parent = folder
			local cover = Instance.new("Part")
			cover.Name = "TrainCover"
			cover.Anchored = true
			cover.CanCollide = false -- each client's own is solid (TrainController)
			cover.CanTouch = false
			cover.CanQuery = false
			cover.CastShadow = false
			cover.Transparency = 1
			cover.Size = Trains.CAR
			cover.CFrame = track.stop * CFrame.new(0, Trains.CAR.Y / 2, 0)
			cover.Parent = folder
			table.insert(platforms, {
				gate = gate,
				index = #platforms + 1,
				at = track.platform,
				prompt = prompt,
				cover = cover,
				phase = "Away" :: TrainSchedule.Phase,
			})
		elseif gate.kind == "Hatch" and gate.id ~= "HavenHatch" then -- HubService builds Haven's
			local hit = Workspace:Raycast(gate.at + Vector3.yAxis * 600, Vector3.yAxis * -1200, params)
			hatch(folder, if hit then hit.Position else gate.at)
		end
	end
	folder.Parent = Workspace
end

function TravelService.init()
	Net.Board:onServer(function(payload: unknown): Types.BoardRequest?
		local raw = Guard.table(payload, 2)
		local area = raw and Guard.string(raw.area, 16)
		local gate = if raw and raw.gate ~= nil then Guard.string(raw.gate, 24) else nil
		if area == nil or not Travel.validBoard(area, gate) then
			return nil
		end
		return { area = area, gate = gate }
	end, function(player: Player, request: Types.BoardRequest)
		TravelService.board(player, request)
	end)
	TeleportService.TeleportInitFailed:Connect(
		function(player: Player, result: Enum.TeleportResult, message: string)
			local trip = travelling[player]
			if trip == nil or result == Enum.TeleportResult.IsTeleporting then
				return -- not ours, or already on its way
			end
			warn(`[TravelService] {player.UserId} couldn't leave ({result.Name}): {message}`)
			retry(trip, { player }, result.Name)
		end
	)
end

function TravelService.start()
	if Map.WORLD == "Greybox" then
		buildGates()
		trainsFrom = Workspace:GetServerTimeNow()
		Workspace:SetAttribute("TrainsFrom", trainsFrom) -- TrainController keeps the same timetable
	end
	task.spawn(function()
		while true do
			local now = Workspace:GetServerTimeNow()
			runTrains()
			for _, departure in departures do
				if now >= departure.leavesAt then
					leave(departure)
				elseif departure.home then
					checkRiders(departure)
				end
			end
			-- a rider who should have left long ago and is still here never went
			local clock = os.clock()
			for player, trip in travelling do
				if
					player.Parent == Players
					and not trip.pending
					and clock - trip.startedAt > TRIP_TIMEOUT
				then
					abandon(player)
				end
			end
			task.wait(TICK)
		end
	end)
	Players.PlayerRemoving:Connect(function(player: Player)
		for _, departure in departures do
			if departure.riders[player] ~= nil then
				departure.riders[player] = nil
				tell(departure)
			end
		end
		-- kept a while: the leave that follows a teleport asks whether they were travelling
		task.delay(30, function()
			travelling[player] = nil
		end)
	end)
end

return TravelService
