--!strict
-- Melee's own sounds (Config/Audio MELEE) on the Audio API: each weapon's whoosh and what its
-- blows sound like on what they strike. Yours play straight to the speakers; anyone else's play
-- from an emitter where the blow landed. Built once: two pools of players that take turns, one
-- listener on the camera, and an equalizer that muffles it all while the gas mask is in use.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SoundService = game:GetService("SoundService")

local Audio = require(ReplicatedStorage.Shared.Config.Audio)
local MeleeFeel = require(ReplicatedStorage.Shared.Util.MeleeFeel)

type Gains = { high: number, mid: number, low: number }
type Voice = { player: AudioPlayer, emitter: AudioEmitter?, attachment: Attachment? }

local OWN, WORLD = 6, 10 -- voices in each pool
local NEAR = 8 -- studs: full volume this close
local GROUP = "AG_Blows" -- the listener hears these emitters and no others
local PITCH, VOLUME = 0.05, 0.1 -- random spread either side

local Blows = {}

local rng = Random.new()
local own: { Voice } = {}
local world: { Voice } = {}
local nextOwn, nextWorld = 1, 1
local last: { [Audio.MeleeSound]: number } = {}
local equalizer: AudioEqualizer? = nil
local host: Part? = nil
local listener: AudioListener? = nil

local function wire(source: Instance, target: Instance)
	local link = Instance.new("Wire")
	link.SourceInstance = source
	link.TargetInstance = target
	link.Parent = target
end

function Blows.init(muffle: Gains)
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

	for index = 1, OWN do
		local player = Instance.new("AudioPlayer")
		player.Name = `Own{index}`
		player.Parent = chain
		wire(player, eq)
		own[index] = { player = player }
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
	for index = 1, WORLD do
		local attachment = Instance.new("Attachment")
		attachment.Parent = part
		local emitter = Instance.new("AudioEmitter")
		emitter.AudioInteractionGroup = GROUP
		emitter.Parent = attachment
		local player = Instance.new("AudioPlayer")
		player.Name = `World{index}`
		player.Parent = attachment
		wire(player, emitter)
		world[index] = { player = player, emitter = emitter, attachment = attachment }
	end

	local ears = Instance.new("AudioListener")
	ears.AudioInteractionGroup = GROUP
	wire(ears, eq)
	equalizer, host, listener = eq, part, ears
	chain.Parent = SoundService
end

function Blows.start(camera: Camera)
	if host and listener then
		host.Parent = camera
		listener.Parent = camera
	end
end

-- The recording and speed for a sound: one of its own, never the same twice running, or until
-- those are imported the stand-in, pitched to the weapon.
local function pick(sound: Audio.MeleeSound): (string?, number)
	local ids, speed = sound.ids, 1
	if #ids == 0 then
		local standIn = Audio.SOUNDS[sound.standIn.name]
		ids, speed = standIn.ids, sound.standIn.speed
	end
	if #ids == 0 then
		return nil, 1
	end
	local index = MeleeFeel.variant(#ids, last[sound], rng:NextNumber())
	last[sound] = index
	return ids[index], speed * (1 + rng:NextNumber(-PITCH, PITCH))
end

-- Plays a weapon's sound (Swing, Flesh, Head, Wood, Hard, Metal): your own with no position.
function Blows.play(weaponId: string, kind: string, position: Vector3?)
	local sounds = Audio.MELEE[weaponId]
	local sound = sounds and sounds[kind]
	if sound == nil or #own == 0 then
		return
	end
	local id, speed = pick(sound)
	if id == nil then
		return
	end
	local voice: Voice
	if position then
		voice = world[nextWorld]
		nextWorld = nextWorld % #world + 1
		local attachment, emitter = voice.attachment, voice.emitter
		if attachment and emitter then
			attachment.WorldPosition = position
			emitter:SetDistanceAttenuation({
				[0] = 1,
				[NEAR] = 1,
				[NEAR + (sound.rollOff - NEAR) * 0.3] = 0.4,
				[sound.rollOff] = 0,
			})
		end
	else
		voice = own[nextOwn]
		nextOwn = nextOwn % #own + 1
	end
	local player = voice.player
	player:Stop()
	player.Asset = id
	player.Volume = sound.volume * (1 + rng:NextNumber(-VOLUME, VOLUME))
	player.PlaybackSpeed = speed
	player.TimePosition = 0
	player:Play()
end

function Blows.setMuffled(on: boolean)
	if equalizer then
		equalizer.Bypass = not on
	end
end

return Blows
