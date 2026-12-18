--!strict
-- Locomotion animation for server-owned NPC rigs, using Roblox's stock R15
-- idle/walk/run and the "tool held" arm pose (the player Animate script only
-- runs on player characters). Tracks played on the server replicate to every
-- client. Faction-specific animations replace these ids in the M9 content pass.
--
-- The hand-to-hand attacks are authored clips (Config/Clips NPC; AG_Clip_Npc_<clip>), loaded once per
-- rig and played from the tell (Agent.tryStrike); every client's pose layer knows them by id and
-- lets go of the arms and trunk while they play. An id left "" keeps the stock slash.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Clips = require(ReplicatedStorage.Shared.Config.Clips)

local ANIMATIONS: { [string]: string } = {
	idle = "rbxassetid://507766666",
	walk = "rbxassetid://507777826",
	run = "rbxassetid://507767714",
	hold = "rbxassetid://507768375",
}
local SLASH = "rbxassetid://522635514" -- stock R15 tool slash: blade swings and throws
local WALK_REFERENCE_SPEED = 10 -- speed the walk clip is authored for
local RUN_THRESHOLD = 13

local slashes: { [Humanoid]: AnimationTrack } = setmetatable({}, { __mode = "k" }) :: any
local attacks: { [Humanoid]: { [string]: AnimationTrack } } = setmetatable({}, { __mode = "k" }) :: any

local NpcAnimator = {}

-- One overhand swing (melee strikes, throws).
function NpcAnimator.swing(humanoid: Humanoid)
	local track = slashes[humanoid]
	if track then
		track:Play(0.05)
	end
end

-- An authored attack (Config/Clips NPC) played from its start at `speed`, or nil when its clip
-- isn't uploaded (the caller falls back to the slash and a timed hit).
function NpcAnimator.attack(humanoid: Humanoid, clip: string, speed: number): AnimationTrack?
	local set = attacks[humanoid]
	if set == nil then
		return nil
	end
	local track: AnimationTrack? = set[clip]
	if track == nil then
		return nil
	end
	for _, other in set do
		if other ~= track and other.IsPlaying then
			other:Stop(Clips.FIRE_FADE)
		end
	end
	if track.IsPlaying then
		track:Stop(0) -- from the top, so its HitStart comes on the tell's time
	end
	track:Play(Clips.FIRE_FADE, 1, speed)
	return track
end

function NpcAnimator.attach(humanoid: Humanoid)
	local animator = humanoid:FindFirstChildOfClass("Animator") :: Animator?
	if animator == nil then
		local created = Instance.new("Animator")
		created.Parent = humanoid
		animator = created
	end
	assert(animator, "Animator missing") -- narrows the type; one was just created

	local tracks: { [string]: AnimationTrack } = {}
	for name, id in ANIMATIONS do
		local animation = Instance.new("Animation")
		animation.AnimationId = id
		local track = animator:LoadAnimation(animation)
		track.Priority = if name == "hold" then Enum.AnimationPriority.Action else Enum.AnimationPriority.Core
		track.Looped = true
		tracks[name] = track
	end

	local slashAnimation = Instance.new("Animation")
	slashAnimation.AnimationId = SLASH
	local slash = animator:LoadAnimation(slashAnimation)
	slash.Priority = Enum.AnimationPriority.Action2
	slash.Looped = false
	slashes[humanoid] = slash

	local set: { [string]: AnimationTrack } = {}
	for clip, id in Clips.NPC do
		if id ~= "" then
			local animation = Instance.new("Animation")
			animation.Name = `{Clips.PREFIX}_Npc_{clip}`
			animation.AnimationId = id
			local track = animator:LoadAnimation(animation)
			track.Priority = Clips.PRIORITY
			track.Looped = false
			set[clip] = track
		end
	end
	attacks[humanoid] = set

	local current: AnimationTrack? = nil
	local function play(name: string, speed: number)
		local track = tracks[name]
		if current ~= track then
			if current then
				current:Stop(0.2)
			end
			track:Play(0.2)
			current = track
		end
		track:AdjustSpeed(speed)
	end

	play("idle", 1)
	humanoid.Running:Connect(function(speed: number)
		if speed < 0.5 then
			play("idle", 1)
		elseif speed < RUN_THRESHOLD then
			play("walk", speed / WALK_REFERENCE_SPEED)
		else
			play("run", speed / 16)
		end
	end)

	local function updateHold()
		local armed = humanoid.Parent ~= nil
			and (humanoid.Parent :: Instance):FindFirstChildOfClass("Tool") ~= nil
		if armed and not tracks.hold.IsPlaying then
			tracks.hold:Play(0.2)
		elseif not armed and tracks.hold.IsPlaying then
			tracks.hold:Stop(0.2)
		end
	end
	local character = humanoid.Parent
	if character then
		character.ChildAdded:Connect(updateHold)
		character.ChildRemoved:Connect(updateHold)
	end
	updateHold()

	humanoid.Died:Connect(function()
		for _, track in tracks do
			track:Stop(0.1)
		end
	end)
end

return NpcAnimator
