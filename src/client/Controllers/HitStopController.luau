--!strict
-- Hit-stop (Config/Melee hitStop): when a melee hit lands, the two bodies in it hold still for a
-- few frames on this client. Their clips crawl at HOLD_SPEED, and PoseController and
-- WeaponController read frozen() and lost() to hold the pose layer and the swing with them.
-- Nothing else stops, and the server decides nothing by it.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage.Shared
local Clips = require(Shared.Config.Clips)
local MeleeFeel = require(Shared.Util.MeleeFeel)

local HOLD_SPEED = 0.05 -- how fast a held body still moves

local clocks: { [Model]: MeleeFeel.Clock } = setmetatable({}, { __mode = "k" }) :: any
-- the tracks held on each frozen body, and the speed each goes back to
local held: { [Model]: { [AnimationTrack]: number } } = {}

local frame = 1 / 60 -- seconds the last frame took

local HitStopController = { priority = 30, HOLD_SPEED = HOLD_SPEED }

local function isHeld(track: AnimationTrack): boolean
	return math.abs(track.Speed - HOLD_SPEED) < 1e-3
end

-- Holds a body still for `seconds`; a hold already under way runs to the later end of the two.
function HitStopController.freeze(model: Model, seconds: number)
	local clock = clocks[model]
	if clock == nil then
		clock = MeleeFeel.newClock()
		clocks[model] = clock
	end
	MeleeFeel.hold(clock, os.clock(), MeleeFeel.framed(seconds, frame))
	local humanoid = model:FindFirstChildOfClass("Humanoid")
	local controller = humanoid or model:FindFirstChildOfClass("AnimationController")
	local animator = controller and controller:FindFirstChildOfClass("Animator")
	if animator == nil then
		return
	end
	local tracks = held[model] or {}
	held[model] = tracks
	for _, track in animator:GetPlayingAnimationTracks() do
		local animation = track.Animation
		local clip = if animation
			then Clips.clipNameOf(Clips.nameOf(animation.Name, animation.AnimationId))
			else nil
		-- the gait loops are set to the body's pace every frame (GaitController), and it still moves
		-- (one already crawling is its owner's own hold, replicated: they let it go)
		if tracks[track] == nil and not isHeld(track) and not (clip and Clips.isGaitLoop(clip)) then
			tracks[track] = track.Speed
			track:AdjustSpeed(HOLD_SPEED)
		end
	end
end

function HitStopController.frozen(model: Model): boolean
	local clock = clocks[model]
	return clock ~= nil and MeleeFeel.frozen(clock, os.clock())
end

-- Seconds this body has been held still so far, in all: time its moves didn't spend.
function HitStopController.lost(model: Model?): number
	local clock = if model then clocks[model] else nil
	return if clock then MeleeFeel.lost(clock, os.clock()) else 0
end

-- Sets a track's speed, or, while it's held, the speed it goes back to.
function HitStopController.setSpeed(track: AnimationTrack, speed: number)
	for _, tracks in held do
		if tracks[track] ~= nil then
			if isHeld(track) then
				tracks[track] = speed
				return
			end
			tracks[track] = nil -- played afresh since: no longer held
		end
	end
	track:AdjustSpeed(speed)
end

local function release()
	for model, tracks in held do
		if not HitStopController.frozen(model) then
			held[model] = nil
			for track, speed in tracks do
				if track.IsPlaying and isHeld(track) then
					track:AdjustSpeed(speed)
				end
			end
		end
	end
end

function HitStopController.start()
	RunService.PreAnimation:Connect(function(dt: number)
		frame = math.min(dt, 1 / 20) -- a hitch isn't the frame rate
		debug.profilebegin("AG_HitStop")
		release()
		debug.profileend()
	end)
end

return HitStopController
