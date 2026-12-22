--!strict
-- Layered gunshots (Config/Audio GUNS, Util/GunSound) on the Audio API. A shot of your own plays
-- its layers straight to the speakers, with one slap off a wall close by; anyone else's comes from
-- an emitter where it was fired, in the version its distance calls for and as late as sound is.
-- Cases land where they're thrown. Everything is scheduled on the mixer's clock, so layers line up
-- to the sample at any frame rate. Built once: two pools of players, one listener on the camera,
-- and an equalizer that muffles it all while the gas mask is in use.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SoundService = game:GetService("SoundService")
local Workspace = game:GetService("Workspace")

local Audio = require(ReplicatedStorage.Shared.Config.Audio)
local GunSound = require(ReplicatedStorage.Shared.Util.GunSound)
local MeleeFeel = require(ReplicatedStorage.Shared.Util.MeleeFeel)

type Gains = { high: number, mid: number, low: number }
type Voice = {
	player: AudioPlayer,
	busyUntil: number,
	loud: number,
	attachment: Attachment?,
	emitter: AudioEmitter?,
}

local GROUP = "AG_Guns" -- the listener hears these emitters and no others
local OWN_LAYERS = { "Mech", "Snap", "Body", "Sub" }

local Guns = {}

local rng = Random.new()
local own: { Voice } = {}
local slaps: { Voice } = {}
local world: { Voice } = {}
local last: { [Audio.Bank]: number } = {}
local equalizer: AudioEqualizer? = nil
local host: Part? = nil
local listener: AudioListener? = nil

local shotCurve: { [number]: number } = {}
for _, point in Audio.GUN.loudness do
	shotCurve[point.at] = point.volume
end
local casingCurve: { [number]: number } = {
	[0] = 1,
	[Audio.GUN.casing.near] = 1,
	[Audio.GUN.casing.reach * 0.5] = 0.3,
	[Audio.GUN.casing.reach] = 0,
}

local function wire(source: Instance, target: Instance)
	local link = Instance.new("Wire")
	link.SourceInstance = source
	link.TargetInstance = target
	link.Parent = target
end

local function voice(name: string, parent: Instance, target: Instance): Voice
	local player = Instance.new("AudioPlayer")
	player.Name = name
	player.Parent = parent
	wire(player, target)
	return { player = player, busyUntil = 0, loud = 0 }
end

function Guns.init(muffle: Gains)
	local chain = Instance.new("Folder")
	chain.Name = GROUP
	local eq = Instance.new("AudioEqualizer")
	eq.HighGain = muffle.high
	eq.MidGain = muffle.mid
	eq.LowGain = muffle.low
	eq.Bypass = true
	eq.Parent = chain
	local speakers = Instance.new("AudioDeviceOutput")
	speakers.Parent = chain
	wire(eq, speakers)
	-- a wall gives the report back without its top
	local wall = Instance.new("AudioEqualizer")
	wall.HighGain = Audio.GUN.slap.high
	wall.MidGain = Audio.GUN.slap.mid
	wall.LowGain = 0
	wall.Parent = chain
	wire(wall, eq)

	local slapVoices = Audio.GUN.slap.voices
	for index = 1, Audio.GUN.own - slapVoices do
		own[index] = voice(`Own{index}`, chain, eq)
	end
	for index = 1, slapVoices do
		slaps[index] = voice(`Slap{index}`, chain, wall)
	end

	local part = Instance.new("Part")
	part.Name = GROUP
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.Transparency = 1
	part.Size = Vector3.one * 0.1
	part.CFrame = CFrame.new(0, -500, 0)
	for index = 1, Audio.GUN.world do
		local attachment = Instance.new("Attachment")
		attachment.Parent = part
		local emitter = Instance.new("AudioEmitter")
		emitter.AudioInteractionGroup = GROUP
		emitter.Parent = attachment
		local made = voice(`World{index}`, attachment, emitter)
		made.attachment, made.emitter = attachment, emitter
		world[index] = made
	end

	local ears = Instance.new("AudioListener")
	ears.AudioInteractionGroup = GROUP
	wire(ears, eq)
	equalizer, host, listener = eq, part, ears
	chain.Parent = SoundService
end

function Guns.start(camera: Camera)
	if host and listener then
		host.Parent = camera
		listener.Parent = camera
	end
	-- Every recording is kept in memory by a player of its own that never plays: a voice handed one
	-- nothing holds starts it up to 0.25 s late, after the layers that were ready.
	local held = Instance.new("Folder")
	held.Name = "Held"
	local function hold(bank: Audio.Bank)
		for _, id in bank.ids do
			local player = Instance.new("AudioPlayer")
			player.Asset = id
			player.Parent = held
		end
	end
	for _, gun in Audio.GUNS do
		for _, layer in gun.layers do
			hold(layer)
		end
	end
	for _, casing in Audio.CASINGS do
		hold(casing)
	end
	held.Parent = equalizer and equalizer.Parent
end

-- Whether this gun's layers are imported (every one of them, so a shot is never missing a part).
function Guns.has(weaponId: string): boolean
	local gun = Audio.GUNS[weaponId]
	if gun == nil then
		return false
	end
	for _, layer in gun.layers do
		if #layer.ids == 0 then
			return false
		end
	end
	return true
end

-- One of a bank's recordings, never the same twice running.
local function pick(bank: Audio.Bank): string?
	if #bank.ids == 0 then
		return nil
	end
	local index = MeleeFeel.variant(#bank.ids, last[bank], rng:NextNumber())
	last[bank] = index
	return bank.ids[index]
end

-- A free voice, one that already holds this recording if there is one. With none free, the quietest
-- gives way to anything at least as loud (of equals, the one done soonest); nil if none does.
local function take(pool: { Voice }, id: string, now: number, loud: number): Voice?
	local free: Voice? = nil
	local quietest = pool[1]
	for _, candidate in pool do
		if candidate.busyUntil <= now then
			if candidate.player.Asset == id then
				return candidate
			end
			free = free or candidate
		end
		if
			candidate.loud < quietest.loud
			or (candidate.loud == quietest.loud and candidate.busyUntil < quietest.busyUntil)
		then
			quietest = candidate
		end
	end
	return free or (if quietest.loud <= loud then quietest else nil)
end

type Take = { volume: number, speed: number, now: number, wait: number, hold: number }

local function play(chosen: Voice, id: string, loud: number, how: Take)
	local player = chosen.player
	player:Stop()
	if player.Asset ~= id then
		player.Asset = id
	end
	player.Volume = how.volume
	player.PlaybackSpeed = how.speed
	player.TimePosition = 0
	player:Play(how.now + Audio.GUN.lead + how.wait)
	chosen.busyUntil = how.now + how.wait + how.hold
	chosen.loud = loud
end

local function playOwn(pool: { Voice }, id: string, how: Take)
	-- a full pool cuts its quietest sound: your own shot is always heard
	local chosen = take(pool, id, how.now, math.huge)
	if chosen then
		play(chosen, id, how.volume, how)
	end
end

-- `heard` is how much of its volume reaches the camera.
local function playAt(id: string, at: Vector3, curve: { [number]: number }, heard: number, how: Take)
	local loud = how.volume * heard
	local chosen = take(world, id, how.now, loud)
	local attachment, emitter = chosen and chosen.attachment, chosen and chosen.emitter
	if chosen and attachment and emitter then
		attachment.WorldPosition = at
		emitter:SetDistanceAttenuation(curve)
		play(chosen, id, loud, how)
	end
end

local function vary(): (number, number)
	local gun = Audio.GUN
	return 1 + rng:NextNumber(-gun.pitch, gun.pitch), 1 - rng:NextNumber(0, gun.volume)
end

-- A shot of your own, in the space you're in (ShotTail.Space), with walls this many studs around
-- you. Returns its report and speed, for the space's ring.
function Guns.own(weaponId: string, space: string, walls: { number }): (string?, number)
	local layers, hold = Audio.GUNS[weaponId].layers, Audio.GUN.hold
	local now = SoundService:GetMixerTime()
	local speed, volume = vary()
	local report: string? = nil
	for _, name in OWN_LAYERS do
		local id = pick(layers[name])
		if id then
			playOwn(own, id, { volume = volume, speed = speed, now = now, wait = 0, hold = hold[name] })
			if name == "Body" then
				report = id
			end
		end
	end
	local open = Audio.GUN.tail[space] or 0
	local air = if open > 0 then pick(layers.Tail) else nil
	if air then
		playOwn(own, air, { volume = volume * open, speed = speed, now = now, wait = 0, hold = hold.Tail })
	end
	local slap = GunSound.slap(walls)
	if slap and report then
		playOwn(slaps, report, {
			volume = volume * Audio.GUN.slap.volume,
			speed = speed,
			now = now,
			wait = slap,
			hold = hold.Body,
		})
	end
	return report, speed
end

-- Someone else's shot, `distance` studs from the camera. Returns the close version's report (if
-- that's what you hear) and its speed.
function Guns.remote(weaponId: string, at: Vector3, distance: number): (string?, number)
	local layers = Audio.GUNS[weaponId].layers
	local now = SoundService:GetMixerTime()
	local speed, volume = vary()
	local wait, heard = GunSound.delay(distance), GunSound.loudness(distance)
	local close, mid, far = GunSound.versions(distance)
	local report: string? = nil
	local shares: { [string]: number } = { Snap = close, Body = close, Mid = mid, Far = far }
	for name, share in shares do
		local id = if share > 0.01 then pick(layers[name]) else nil
		if id then
			playAt(id, at, shotCurve, heard, {
				volume = volume * share,
				speed = speed,
				now = now,
				wait = wait,
				hold = Audio.GUN.hold[name],
			})
			if name == "Body" then
				report = id
			end
		end
	end
	return report, speed
end

-- A case landing at `at` on this surface (Config/Effects), `wait` seconds from now.
function Guns.casing(surface: string, at: Vector3, wait: number)
	local bank = Audio.CASINGS[surface]
	local id = bank and pick(bank)
	if id then
		local speed, volume = vary()
		local reach = Audio.GUN.casing.reach
		local camera = Workspace.CurrentCamera
		local distance = if camera then (at - camera.CFrame.Position).Magnitude else 0
		playAt(id, at, casingCurve, math.max(1 - distance / reach, 0), {
			volume = Audio.GUN.casing.volume * volume,
			speed = speed,
			now = SoundService:GetMixerTime(),
			wait = wait,
			hold = Audio.GUN.hold.Casing,
		})
	end
end

function Guns.setMuffled(on: boolean)
	if equalizer then
		equalizer.Bypass = not on
	end
end

return Guns
