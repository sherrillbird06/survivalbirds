--!strict
-- The weather you can see and hear (docs/superpowers/specs/2026-12-04-sky-weather-design.md).
-- SkyController does the light; this does what falls, blows and rumbles:
--   * rain, ash, dust and the motes of a fallout ride invisible parts that follow the camera
--     (Config/Sky.PARTICLES), as much of each as the weather has (Util/Weather.amounts);
--   * four times a second, rays up find the roofs: rain and ash fall from a grid of cells overhead,
--     rain off where there's a roof over a cell's corners or middle, ash where there's one over a
--     neighbour too, since it drifts further (Util/WeatherGrid), so under a roof nothing falls on
--     you but you still see it coming down past the edge. Under a roof the rain and wind drop to a murmur
--     (Audio.WEATHER.indoors); underground nothing falls and they go quiet;
--   * in a storm, lightning flashes at Weather.strikes times, the same for everyone, and its thunder
--     follows a second or few later (Weather.thunder);
--   * a minute before a fallout a siren sounds far off and your wrist comes up to the Geiger
--     counter (WatchController.glance).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local SoundService = game:GetService("SoundService")
local Workspace = game:GetService("Workspace")

local Audio = require(ReplicatedStorage.Shared.Config.Audio)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local SkyConfig = require(ReplicatedStorage.Shared.Config.Sky)
local Weather = require(ReplicatedStorage.Shared.Util.Weather)
local WeatherGrid = require(ReplicatedStorage.Shared.Util.WeatherGrid)
local SkyController = require(script.Parent.SkyController)
local SoundController = require(script.Parent.SoundController)
local UndergroundController = require(script.Parent.UndergroundController)
local WatchController = require(script.Parent.WatchController)

local TICK = 0.25 -- seconds between roof checks and weather reads
local ROOF_REACH = 60 -- studs up that a roof keeps the weather off
local SIREN_GLANCE = 2.5 -- seconds the wrist stays up for the siren
local NEAR = 0.75 -- strikes at least this strong are heard as close thunder
local FLICKER = 0.12 -- seconds between a strike's flash and its second, weaker flicker

local player = Players.LocalPlayer
local rng = Random.new()

local WeatherController = { priority = 90 }

type Loop = { sound: Sound, volume: number }
-- A square of sky over the camera: its rain stops when there's a roof over a corner or its middle,
-- its ash when there's one over a neighbour too (Util/WeatherGrid).
type Cell = {
	part: Part,
	offset: Vector3,
	emitters: { [string]: ParticleEmitter },
}

local function carrier(name: string, size: Vector3): Part
	local part = Instance.new("Part")
	part.Name = name
	part.Size = size
	part.Transparency = 1
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	return part
end

-- Its rate stays 0 until the weather asks for it.
local function emitter(name: string, def: SkyConfig.Particle, parent: Part): ParticleEmitter
	local e = Instance.new("ParticleEmitter")
	e.Name = name
	e.Texture = def.texture
	e.Rate = 0
	e.Lifetime = def.lifetime
	e.Speed = def.speed
	local mid, spread = (def.size.Min + def.size.Max) / 2, (def.size.Max - def.size.Min) / 2
	e.Size = NumberSequence.new({
		NumberSequenceKeypoint.new(0, mid, spread),
		NumberSequenceKeypoint.new(1, mid, spread),
	})
	local seen = def.transparency
	e.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.15, seen),
		NumberSequenceKeypoint.new(0.85, seen),
		NumberSequenceKeypoint.new(1, 1),
	})
	e.Color = ColorSequence.new(def.color)
	e.LightEmission = def.lightEmission
	e.LightInfluence = def.lightInfluence
	e.SpreadAngle = def.spread
	e.EmissionDirection = if def.carrier == "High" then Enum.NormalId.Bottom else Enum.NormalId.Front
	e.Shape = Enum.ParticleEmitterShape.Box
	e.ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume
	e.Orientation = if def.streak
		then Enum.ParticleOrientation.VelocityParallel
		else Enum.ParticleOrientation.FacingCamera
	if def.streak then
		-- VelocityParallel lays the texture's x axis along the motion; the streak is drawn upright
		e.Rotation = NumberRange.new(90)
	elseif def.spin then
		e.Rotation = NumberRange.new(0, 360)
		e.RotSpeed = def.spin
	end
	e.Acceleration = Vector3.new(0, -def.fall, 0)
	e.Parent = parent
	return e
end

local function loop(name: string, def: { id: string, volume: number }, group: SoundGroup): Loop
	local sound = Instance.new("Sound")
	sound.Name = name
	sound.SoundId = def.id
	sound.Looped = true
	sound.Volume = 0
	sound.SoundGroup = group
	sound.Parent = SoundService
	return { sound = sound, volume = def.volume }
end

-- Fades a loop toward `target` (0-1 of its full volume), pausing it once silent.
local function fade(l: Loop, target: number, dt: number)
	local goal = l.volume * target
	local step = l.volume * dt / Audio.WEATHER.fade
	local now = l.sound.Volume
	local volume = if goal > now then math.min(goal, now + step) else math.max(goal, now - step)
	l.sound.Volume = volume
	if volume > 0 and not l.sound.IsPlaying then
		l.sound:Resume()
	elseif volume <= 0 and l.sound.IsPlaying then
		l.sound:Pause()
	end
end

-- A one-off sound through the world's group, gone when it ends.
local function once(id: string, volume: number, group: SoundGroup, muffled: boolean)
	local sound = Instance.new("Sound")
	sound.SoundId = id
	sound.Volume = volume
	sound.PlaybackSpeed = 1 + rng:NextNumber(-0.05, 0.05)
	sound.SoundGroup = group
	if muffled then -- far off: the highs lost on the way
		local eq = Instance.new("EqualizerSoundEffect")
		eq.HighGain = -10
		eq.MidGain = -3
		eq.LowGain = 0
		eq.Parent = sound
	end
	sound.Parent = SoundService
	sound.Ended:Once(function()
		sound:Destroy()
	end)
	sound:Play()
end

function WeatherController.start()
	if Map.WORLD ~= "Greybox" then
		return
	end
	local config = SkyConfig.PARTICLES
	local camera = Workspace.CurrentCamera
	local holder = Instance.new("Folder")
	holder.Name = "AG_Weather"

	-- the grid high overhead: rain and ash, a cell at a time
	local cells: { Cell } = {}
	local side, size = config.cells, config.cellSize
	local lattice: { Vector3 } = {} -- the cells' corners, shared between neighbours
	for i = 0, side do
		for j = 0, side do
			lattice[WeatherGrid.corner(side, i, j)] =
				Vector3.new((i - side / 2) * size, 0, (j - side / 2) * size)
		end
	end
	for i = 0, side - 1 do
		for j = 0, side - 1 do
			local offset = Vector3.new((i + 0.5 - side / 2) * size, 0, (j + 0.5 - side / 2) * size)
			local part = carrier("AG_WeatherCell", Vector3.new(size, 1, size))
			local cell: Cell = { part = part, offset = offset, emitters = {} }
			for name, def in config.emitters do
				if def.carrier == "High" then
					cell.emitters[name] = emitter(name, def, part)
				end
			end
			part.Parent = holder
			cells[WeatherGrid.cell(side, i, j)] = cell
		end
	end
	-- round the camera: dust and motes
	local round = carrier("AG_WeatherRound", config.roundSize)
	local drifting: { [string]: ParticleEmitter } = {}
	for name, def in config.emitters do
		if def.carrier == "Round" then
			drifting[name] = emitter(name, def, round)
		end
	end
	round.Parent = holder
	holder.Parent = camera

	local group = SoundController.group()
	local rain = loop("WeatherRain", Audio.WEATHER.rain, group)
	local wind = loop("WeatherWind", Audio.WEATHER.wind, group)

	local roofParams = RaycastParams.new()
	roofParams.FilterType = Enum.RaycastFilterType.Exclude
	roofParams.RespectCanCollide = true

	local covered = false -- a roof over the camera
	local amounts = Weather.amounts(Weather.current())
	local state = "Clear"
	local warnedFor = -1
	local lastScan = Workspace:GetServerTimeNow()
	local nextTick = 0
	local along = CFrame.lookAlong(Vector3.zero, config.wind) -- the round carrier sends dust downwind

	local function roofOver(point: Vector3): boolean
		return Workspace:Raycast(point, Vector3.new(0, ROOF_REACH, 0), roofParams) ~= nil
	end

	local function strike(at: number)
		local under = UndergroundController.blend()
		if under > 0.5 then
			return -- no sky down there
		end
		local strength, delay = Weather.thunder(at)
		local seen = strength * (if covered then 0.4 else 1)
		SkyController.flash(seen)
		task.delay(FLICKER, SkyController.flash, seen * 0.6)
		local near = strength >= NEAR
		local def = if near then Audio.WEATHER.thunderNear else Audio.WEATHER.thunderFar
		task.delay(delay, once, def.ids[rng:NextInteger(1, #def.ids)], def.volume * strength, group, not near)
	end

	-- Every strike between the last scan and now (the slots are 10 s long).
	local function scan(now: number)
		local from = math.max(lastScan, now - 1) -- a long hitch skips its strikes rather than stacking them
		lastScan = now
		if state ~= "Storm" then
			return
		end
		for slot = math.floor(from / 10), math.floor(now / 10) do
			for _, at in Weather.strikes(slot * 10, state) do
				if at > from and at <= now then
					strike(at)
				end
			end
		end
	end

	local function read(eye: Vector3)
		local character = player.Character
		roofParams.FilterDescendantsInstances = if character then { character } else {}
		covered = roofOver(eye)
		local now = Weather.current()
		amounts = Weather.amounts(now)
		state = Weather.effective(now)
		if Weather.warnsOfFallout(now) then
			local at = math.floor(Workspace:GetServerTimeNow() + now.untilChange + 0.5)
			if at ~= warnedFor then
				warnedFor = at
				once(Audio.WEATHER.siren.id, Audio.WEATHER.siren.volume, group, true)
				WatchController.glance(SIREN_GLANCE)
			end
		end
		local sky = 1 - UndergroundController.blend() -- nothing falls underground
		local blow = config.wind * amounts.wind
		local function set(e: ParticleEmitter, name: string, open: number, share: number)
			local def = config.emitters[name]
			local amount = (amounts :: any)[string.lower(name)] :: number -- "Rain" is amounts.rain
			e.Rate = def.rate * amount * open * sky * share
			e.Acceleration = Vector3.new(0, -def.fall, 0) + blow * def.drift
		end
		local roofed: { boolean } = {}
		for index, point in lattice do
			roofed[index] = roofOver(eye + point)
		end
		local middles: { boolean } = {}
		for index, cell in cells do
			middles[index] = roofOver(eye + cell.offset)
		end
		local open = WeatherGrid.open(side, roofed, middles)
		local clear = WeatherGrid.clear(side, open)
		for index, cell in cells do
			for name, e in cell.emitters do
				local through = if config.emitters[name].shelter == "neighbours"
					then clear[index]
					else open[index]
				set(e, name, if through then 1 else 0, 1 / #cells)
			end
		end
		for name, e in drifting do
			set(e, name, if covered then 0 else 1, 1)
		end
	end

	RunService.Heartbeat:Connect(function(dt: number)
		local cam = Workspace.CurrentCamera
		if cam == nil then
			return
		end
		if holder.Parent ~= cam then -- the camera was replaced
			holder.Parent = cam
		end
		local eye = cam.CFrame.Position
		local up = Vector3.new(0, config.high, 0)
		for _, cell in cells do
			cell.part.CFrame = CFrame.new(eye + cell.offset + up)
		end
		round.CFrame = along + eye

		local clock = os.clock()
		if clock >= nextTick then
			nextTick = clock + TICK
			read(eye)
		end
		scan(Workspace:GetServerTimeNow())

		local under = UndergroundController.blend()
		local inside = if covered then Audio.WEATHER.indoors else 1
		local level = inside * (1 - under)
		fade(rain, amounts.rain * level, dt)
		fade(wind, amounts.wind * level, dt)
	end)
end

return WeatherController
