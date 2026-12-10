--!strict
-- Shot tails on the Audio API (Config/Audio TAIL, Util/ShotTail). Every shot's recording is also
-- played into one chain, built once: a pool of AudioPlayers, an equalizer that muffles it like the
-- rest of the world while the gas mask is in use, a reverb and an echo set by the space the camera
-- is in, then the speakers. The reverb carries no dry signal: the crack itself is the Sound the
-- shot already plays, so this adds only the space's ring.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SoundService = game:GetService("SoundService")

local Audio = require(ReplicatedStorage.Shared.Config.Audio)
local ShotTail = require(ReplicatedStorage.Shared.Util.ShotTail)

type Gains = { high: number, mid: number, low: number }

local Tail = {}

local players: { AudioPlayer } = {}
local nextPlayer = 1
local equalizer: AudioEqualizer? = nil
local reverb: AudioReverb? = nil
local echo: AudioEcho? = nil
local space: ShotTail.Space? = nil

local function wire(source: Instance, target: Instance, parent: Instance)
	local link = Instance.new("Wire")
	link.SourceInstance = source
	link.TargetInstance = target
	link.Parent = parent
end

function Tail.init(muffle: Gains)
	local chain = Instance.new("Folder")
	chain.Name = "AG_ShotTail"

	local eq = Instance.new("AudioEqualizer")
	eq.HighGain = muffle.high
	eq.MidGain = muffle.mid
	eq.LowGain = muffle.low
	eq.Bypass = true
	eq.Parent = chain
	local room = Instance.new("AudioReverb")
	room.DryLevel = -80
	room.Parent = chain
	local back = Instance.new("AudioEcho")
	back.DryLevel = 0
	back.Parent = chain
	local speakers = Instance.new("AudioDeviceOutput")
	speakers.Parent = chain

	for index = 1, Audio.TAIL.pool do
		local player = Instance.new("AudioPlayer")
		player.Name = `Tail{index}`
		player.Parent = chain
		wire(player, eq, chain)
		players[index] = player
	end
	wire(eq, room, chain)
	wire(room, back, chain)
	wire(back, speakers, chain)

	equalizer, reverb, echo = eq, room, back
	chain.Parent = SoundService
	Tail.setSpace("Open")
end

-- A shot's tail: the same recording as its crack, at `gain` (ShotTail.gain) and `speed` (its pitch).
-- The players take turns, and reusing one restarts it, so full auto never runs out and none leak.
function Tail.play(id: string, gain: number, speed: number)
	if gain <= 0 or #players == 0 then
		return
	end
	local player = players[nextPlayer]
	nextPlayer = nextPlayer % #players + 1
	player:Stop()
	player.Asset = id
	player.Volume = gain
	player.PlaybackSpeed = speed
	player.TimePosition = 0
	player:Play()
end

-- The space the listener is in sets how the tail rings.
function Tail.setSpace(wanted: ShotTail.Space)
	if wanted == space or reverb == nil or echo == nil then
		return
	end
	space = wanted
	local settings = Audio.TAIL.spaces[wanted]
	reverb.DecayTime = settings.decay
	reverb.WetLevel = settings.wet
	echo.DelayTime = settings.echoDelay
	echo.Feedback = settings.echoFeedback
	echo.WetLevel = settings.echoWet
end

function Tail.getSpace(): ShotTail.Space?
	return space
end

-- Muffled with the rest of the world while the gas mask is in use.
function Tail.setMuffled(on: boolean)
	if equalizer then
		equalizer.Bypass = not on
	end
end

return Tail
