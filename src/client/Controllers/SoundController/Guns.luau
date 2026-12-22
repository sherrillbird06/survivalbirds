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
	id: string,
	busyUntil: number,
	since: number,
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
-- when the last case heard landed, on the mixer's clock: your own (true) and everyone else's
local lastCase: { [boolean]: number } = {}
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
	return { player = player, id = "", busyUntil = 0, since = 0, loud = 0 }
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
	local already: { [string]: boolean } = {}
	local function hold(ids: { string })
		for _, id in ids do
			if already[id] then
				continue -- a scrap gun's, borrowed from its parent
			end
			already[id] = true
			local player = Instance.new("AudioPlayer")
			player.Asset = id
			player.Parent = held
		end
	end
	for _, gun in Audio.GUNS do
		for _, layer in gun.layers do
			hold(layer.ids)
		end
	end
	for _, casing in Audio.CASINGS do
		hold(casing.ids)
	end
	for _, sound in Audio.SOUNDS do
		if sound.source == "GUNS" then
			hold(sound.ids) -- the hands: reloads, bolts, dry clicks
		end
	end
	held.Parent = equalizer and equalizer.Parent
end

-- Whether this gun's layers are imported (every one of them, so a shot is never missing a part).
function Guns.has(gunId: string): boolean
	local gun = Audio.GUNS[gunId]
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

type Take = { volume: number, speed: number, now: number, wait: number, hold: number }

local function play(chosen: Voice, id: string, loud: number, how: Take)
	local player = chosen.player
	player:Stop()
	if chosen.id ~= id then
		chosen.id = id
		player.Asset = id
	end
	player.Volume = how.volume
	player.PlaybackSpeed = how.speed
	player.TimePosition = 0
	player:Play(how.now + Audio.GUN.lead + how.wait)
	chosen.busyUntil = how.now + how.wait + how.hold
	chosen.since = how.now + how.wait
	chosen.loud = loud
end

local function take(pool: { Voice }, id: string, how: Take, loud: number): Voice?
	local index = GunSound.voice(pool :: { any }, id, how.now, how.now + how.wait, loud)
	return if index then pool[index] else nil
end

local function playOwn(pool: { Voice }, id: string, weight: number, how: Take)
	-- a full pool cuts its quietest sound: your own shot is always heard
	local chosen = take(pool, id, how, math.huge)
	if chosen then
		play(chosen, id, weight, how)
	end
end

-- `loud` is about how loud it reaches the camera, to rank it against the rest.
local function playAt(id: string, at: Vector3, curve: { [number]: number }, loud: number, how: Take): boolean
	local chosen = take(world, id, how, loud)
	local attachment, emitter = chosen and chosen.attachment, chosen and chosen.emitter
	if chosen and attachment and emitter then
		attachment.WorldPosition = at
		emitter:SetDistanceAttenuation(curve)
		play(chosen, id, loud, how)
		return true
	end
	return false
end

local function vary(): (number, number)
	local gun = Audio.GUN
	return 1 + rng:NextNumber(-gun.pitch, gun.pitch), 1 - rng:NextNumber(0, gun.volume)
end

-- A shot of your own (`gunId` in Config/Audio GUNS), in the space you're in (ShotTail.Space), with
-- walls this many studs around you. Returns its report and speed, for the space's ring.
function Guns.own(gunId: string, space: string, walls: { number }): (string?, number)
	local layers, hold, weight = Audio.GUNS[gunId].layers, Audio.GUN.hold, Audio.GUN.weight
	local now = SoundService:GetMixerTime()
	local speed, volume = vary()
	local report: string? = nil
	for _, name in OWN_LAYERS do
		local id = pick(layers[name])
		if id then
			playOwn(
				own,
				id,
				weight[name],
				{ volume = volume, speed = speed, now = now, wait = 0, hold = hold[name] }
			)
			if name == "Body" then
				report = id
			end
		end
	end
	local open = Audio.GUN.tail[space] or 0
	local air = if open > 0 then pick(layers.Tail) else nil
	if air then
		playOwn(
			own,
			air,
			weight.Tail,
			{ volume = volume * open, speed = speed, now = now, wait = 0, hold = hold.Tail }
		)
	end
	local slap = GunSound.slap(walls)
	if slap and report then
		playOwn(slaps, report, weight.Body, {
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
function Guns.remote(gunId: string, at: Vector3, distance: number): (string?, number)
	local layers, weight = Audio.GUNS[gunId].layers, Audio.GUN.weight
	local now = SoundService:GetMixerTime()
	local speed, volume = vary()
	local wait, heard = GunSound.delay(distance), GunSound.loudness(distance)
	local close, mid, far = GunSound.versions(distance)
	local report: string? = nil
	local shares: { [string]: number } = { Snap = close, Body = close, Mid = mid, Far = far }
	for name, share in shares do
		local id = if share > 0.01 then pick(layers[name]) else nil
		if id then
			playAt(id, at, shotCurve, heard * share * weight[name], {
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

-- A case landing at `at` on this surface (Config/Effects), `wait` seconds from now, played at `size`
-- (Audio.Gun `case`). `mine`: thrown by your own gun.
function Guns.casing(surface: string, at: Vector3, wait: number, size: number, mine: boolean)
	local now = SoundService:GetMixerTime()
	if not GunSound.caseDue(lastCase[mine], now + wait) then
		return
	end
	local bank = Audio.CASINGS[surface]
	local id = bank and pick(bank)
	if id then
		local speed, volume = vary()
		local reach = Audio.GUN.casing.reach
		local camera = Workspace.CurrentCamera
		local distance = if camera then (at - camera.CFrame.Position).Magnitude else 0
		if distance >= reach then
			return -- silent from here, so it takes no one's place
		end
		local heard = playAt(id, at, casingCurve, Audio.GUN.weight.Casing * (1 - distance / reach), {
			volume = Audio.GUN.casing.volume * volume,
			speed = speed * size,
			now = now,
			wait = wait,
			hold = Audio.GUN.hold.Casing / size,
		})
		if heard then
			lastCase[mine] = now + wait
		end
	end
end

function Guns.setMuffled(on: boolean)
	if equalizer then
		equalizer.Bypass = not on
	end
end

return Guns
