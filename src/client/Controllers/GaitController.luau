--!strict
-- Plays the authored run, crouch-walk and walk loops (Config/Clips: Run, CrouchWalk, Walk) on the
-- local character while it sprints forward, crouch-walks or walks ahead, each at the pace the body
-- really moves over the ground on its own legs (Clips.gaitSpeed), so the feet stay planted whether
-- aiming, hurt or tiring.
-- With a weapon in hand the Legs loops play instead and leave the arms to the weapon's hold.
-- Anything else (strafing, a crouch shuffled sideways, sliding, in the air) is the pose
-- layer's procedural gait (Util/Pose). Played on the character's own Animator, the loops
-- replicate to every other player, whose pose layer yields the legs to them by name.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Clips = require(ReplicatedStorage.Shared.Config.Clips)
local MovementController = require(script.Parent.MovementController)
local WeaponController = require(script.Parent.WeaponController)

local GAITS = { "Run", "RunLegs", "CrouchWalk", "CrouchWalkLegs", "Walk", "WalkLegs" }
local FADE = 0.2
local AIR_GRACE = 0.25 -- seconds off the ground (a curb, a step down) the loop runs through

local player = Players.LocalPlayer
local tracks: { [string]: AnimationTrack } = {}
local loadedFor: Animator? = nil
local playing: string? = nil
local airSince: number? = nil
local lastState: string? = nil -- MovementController's state last frame
local climbed = "Vault" -- the Vault state's move: a vault or a mantle (MovementController.ActionStarted)
-- the move that just handed the legs over, until a gait loop picks up from it (the body may touch
-- down a frame or two after the move's state ends) or its tail is over
local handedOver: string? = nil
local handedAt = 0

local GaitController = { priority = 66 }

-- The body's own leg (thigh plus shin, from its rig attachments), for the loops' pace
-- (Clips.gaitSpeed); nil until the legs are there.
local legLength: number? = nil

local function measureLeg(character: Model): number?
	local upper = character:FindFirstChild("LeftUpperLeg")
	local lower = character:FindFirstChild("LeftLowerLeg")
	if upper == nil or lower == nil then
		return nil
	end
	local hip = upper:FindFirstChild("LeftHipRigAttachment")
	local knee = upper:FindFirstChild("LeftKneeRigAttachment")
	local kneeBelow = lower:FindFirstChild("LeftKneeRigAttachment")
	local ankle = lower:FindFirstChild("LeftAnkleRigAttachment")
	if
		not (hip and hip:IsA("Attachment"))
		or not (knee and knee:IsA("Attachment"))
		or not (kneeBelow and kneeBelow:IsA("Attachment"))
		or not (ankle and ankle:IsA("Attachment"))
	then
		return nil
	end
	return (hip.Position - knee.Position).Magnitude + (kneeBelow.Position - ankle.Position).Magnitude
end

local function load(target: Animator)
	if loadedFor == target then
		return
	end
	table.clear(tracks)
	loadedFor = target
	playing = nil
	for _, name in GAITS do
		local id = Clips.BODY[name]
		if id and id ~= "" then
			local animation = Instance.new("Animation")
			animation.Name = `{Clips.PREFIX}_Body_{name}`
			animation.AnimationId = id
			local ok, track = pcall(function()
				return target:LoadAnimation(animation)
			end)
			if ok and track then
				track.Priority = Clips.PRIORITY_OF[name] or Enum.AnimationPriority.Movement
				track.Looped = true
				tracks[name] = track
			else
				warn(`[GaitController] couldn't load {name} ({id})`)
			end
		end
	end
end

-- The loop the body should be playing, and the ground speed it plays at.
local function choose(humanoid: Humanoid, root: BasePart): (string?, number)
	if humanoid.Health <= 0 then
		return nil, 0
	end
	if humanoid.FloorMaterial == Enum.Material.Air then
		airSince = airSince or os.clock()
		if os.clock() - (airSince :: number) > AIR_GRACE then
			return nil, 0
		end
	else
		airSince = nil
	end
	local velocity = root.AssemblyLinearVelocity
	local flat = Vector3.new(velocity.X, 0, velocity.Z)
	local speed = flat.Magnitude
	local look = root.CFrame.LookVector
	local facing = Vector3.new(look.X, 0, look.Z)
	if facing.Magnitude < 1e-3 then
		return nil, 0
	end
	local forward = flat:Dot(facing.Unit)
	local was = if playing then (string.gsub(playing, "Legs$", "")) else nil
	local clip = Clips.chooseGait(MovementController.getState(), speed, forward, was)
	if clip and WeaponController.getEquipped() ~= nil then
		clip ..= "Legs"
	end
	return clip, speed
end

local function step()
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local target = humanoid and humanoid:FindFirstChildOfClass("Animator")
	if humanoid == nil or root == nil or not root:IsA("BasePart") or target == nil then
		return
	end
	load(target)
	if legLength == nil and character then
		legLength = measureLeg(character)
	end
	-- the move that handed the legs over (a roll, a slide, a vault), while it still may
	local state = MovementController.getState()
	if lastState ~= state then
		handedOver = if lastState == "Vault" then climbed else lastState
		handedAt = os.clock()
	end
	lastState = state
	local endedMove = if handedOver and os.clock() - handedAt <= (Clips.MOVE_TAIL[handedOver] or 0)
		then handedOver
		else nil
	local clip, speed = choose(humanoid, root)
	if clip and (tracks :: { [string]: AnimationTrack? })[clip] == nil then
		clip = nil -- not uploaded: the procedural gait keeps it
	end
	if clip ~= playing then
		if playing then
			-- a body stopping dead: the loop it leaves slows with it as it fades, so the planted
			-- foot stays planted instead of stepping on over the ground
			tracks[playing]:AdjustSpeed(Clips.gaitSpeed(playing, speed, legLength))
			tracks[playing]:Stop(FADE)
		end
		if clip then
			local track = tracks[clip]
			local entry = Clips.gaitEntry(endedMove, clip)
			handedOver = nil
			if entry and track.Length > 0 then
				-- picked up where the move's feet are, at full weight under the move's clip as that
				-- fades out (Action4 over Movement): two tracks fading against each other across
				-- priorities leave part of the body to the pose beneath, which drags the feet
				track:Play(0)
				local since = (os.clock() - handedAt) * Clips.gaitSpeed(clip, speed, legLength)
				track.TimePosition = (entry * track.Length + since) % track.Length
			else
				track:Play(FADE)
			end
		end
		playing = clip
	end
	if clip then
		tracks[clip]:AdjustSpeed(Clips.gaitSpeed(clip, speed, legLength))
	end
end

function GaitController.start()
	MovementController.ActionStarted:Connect(function(move: string)
		if move == "Vault" or move == "Mantle" then
			climbed = move -- a mantle ends standing on the top: no planted landing to pick up from
		end
	end)
	RunService.RenderStepped:Connect(function()
		debug.profilebegin("AG_Gait")
		step()
		debug.profileend()
	end)
	player.CharacterAdded:Connect(function()
		table.clear(tracks) -- the old Animator went with the old character
		loadedFor = nil
		playing = nil
		airSince = nil
		lastState = nil
		handedOver = nil
		legLength = nil -- a new body may have other proportions
	end)
end

return GaitController
