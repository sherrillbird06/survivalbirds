--!strict
-- Plays the authored run and crouch-walk loops (Config/Clips: Run, CrouchWalk) on the local
-- character while it sprints forward or crouch-walks ahead, each at the pace the body really moves
-- over the ground (Clips.gaitSpeed), so the feet stay planted whether aiming, hurt or tiring.
-- With a weapon in hand the Legs loops play instead and leave the arms to the weapon's hold.
-- Anything else (walking, strafing, a crouch shuffled sideways, sliding, in the air) is the pose
-- layer's procedural gait (Util/Pose). Played on the character's own Animator, the loops
-- replicate to every other player, whose pose layer yields the legs to them by name.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Clips = require(ReplicatedStorage.Shared.Config.Clips)
local MovementController = require(script.Parent.MovementController)
local WeaponController = require(script.Parent.WeaponController)

local GAITS = { "Run", "RunLegs", "CrouchWalk", "CrouchWalkLegs" }
local FADE = 0.2
local AIR_GRACE = 0.25 -- seconds off the ground (a curb, a step down) the loop runs through

local player = Players.LocalPlayer
local tracks: { [string]: AnimationTrack } = {}
local loadedFor: Animator? = nil
local playing: string? = nil
local airSince: number? = nil

local GaitController = { priority = 66 }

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
	local clip, speed = choose(humanoid, root)
	if clip and (tracks :: { [string]: AnimationTrack? })[clip] == nil then
		clip = nil -- not uploaded: the procedural gait keeps it
	end
	if clip ~= playing then
		if playing then
			tracks[playing]:Stop(FADE)
		end
		if clip then
			tracks[clip]:Play(FADE)
		end
		playing = clip
	end
	if clip then
		tracks[clip]:AdjustSpeed(Clips.gaitSpeed(clip, speed))
	end
end

function GaitController.start()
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
	end)
end

return GaitController
