--!strict
-- Underground, like Metro's stations: when you're down in the Undercroft (Config/Hub), the sky's
-- light goes out (SkyController blends toward Config/Sky.UNDER by blend()): ambient light drops to
-- almost nothing and goes warm, so the station is lit by its own bulbs and barrel fires, dark
-- between the pools of light. Coming back up eases the surface light back in.
-- Sound goes with it: a low rumble of the tunnels fades in (Audio.UNDERGROUND) and everything
-- rings with cave reverb.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local SoundService = game:GetService("SoundService")

local Hub = require(ReplicatedStorage.Shared.Config.Hub)
local Audio = require(ReplicatedStorage.Shared.Config.Audio)

local BELOW = Hub.ORIGIN.Y + Hub.HEIGHT + 30 -- under this height you're down in it

local player = Players.LocalPlayer
local blend = 0

local UndergroundController = {}

-- How far down you are, 0 on the surface to 1 in the Undercroft: SkyController puts the sky's light
-- out by this much (Config/Sky.UNDER).
function UndergroundController.blend(): number
	return blend
end

function UndergroundController.start()
	local rumble = Instance.new("Sound")
	rumble.Name = "Underground"
	rumble.SoundId = Audio.UNDERGROUND.id
	rumble.Looped = true
	rumble.Volume = 0
	rumble.Parent = SoundService
	local world = SoundService:FindFirstChild("World")
	if world and world:IsA("SoundGroup") then
		rumble.SoundGroup = world
	end
	local function profiledUnderground(dt: number)
		local character = player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart")
		local down = root ~= nil and root:IsA("BasePart") and root.Position.Y < BELOW
		local target = if down then 1 else 0
		SoundService.AmbientReverb = if down then Enum.ReverbType.Cave else Enum.ReverbType.NoReverb
		if blend == 0 and target == 0 then
			if rumble.IsPlaying then
				rumble:Stop()
			end
			return
		end
		if not rumble.IsPlaying then
			rumble:Play()
		end
		rumble.Volume = Audio.UNDERGROUND.volume * blend
		blend += (target - blend) * math.min(1, dt * 3)
		if math.abs(blend - target) < 0.01 then
			blend = target
		end
	end
	RunService.Heartbeat:Connect(function(dt: number)
		debug.profilebegin("AG_Underground")
		profiledUnderground(dt)
		debug.profileend()
	end)
end

return UndergroundController
