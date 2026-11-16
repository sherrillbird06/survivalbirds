--!strict
-- Underground light, like Metro's stations: when you're down in the Undercroft (Config/Hub), the
-- sky's light goes out. Ambient light drops to almost nothing and goes warm, so the station is lit
-- by its own bulbs and barrel fires: dark between the pools of light. Coming back up eases the
-- surface light back in. Only this client's Lighting changes; the server's look is restored.
-- Sound goes with it: a low rumble of the tunnels fades in (Audio.UNDERGROUND) and everything
-- rings with cave reverb.

local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local SoundService = game:GetService("SoundService")

local Hub = require(ReplicatedStorage.Shared.Config.Hub)
local Audio = require(ReplicatedStorage.Shared.Config.Audio)

local BELOW = Hub.ORIGIN.Y + Hub.HEIGHT + 30 -- under this height you're down in it
local UNDER: { [string]: any } = {
	Ambient = Color3.fromRGB(10, 8, 6),
	OutdoorAmbient = Color3.fromRGB(8, 6, 5),
	Brightness = 0.15,
	ExposureCompensation = -0.9,
	EnvironmentDiffuseScale = 0.05,
	EnvironmentSpecularScale = 0.1,
}

local player = Players.LocalPlayer
local surface: { [string]: any } = {}
local blend = 0

local UndergroundController = {}

local function remember()
	for key in UNDER do
		surface[key] = (Lighting :: any)[key]
	end
end

local function apply(t: number)
	for key, under in UNDER do
		local up = surface[key]
		if typeof(under) == "Color3" then
			(Lighting :: any)[key] = (up :: Color3):Lerp(under, t)
		else
			(Lighting :: any)[key] = up + (under - up) * t
		end
	end
end

function UndergroundController.start()
	remember()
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
	RunService.Heartbeat:Connect(function(dt: number)
		local character = player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart")
		local down = root ~= nil and root:IsA("BasePart") and root.Position.Y < BELOW
		local target = if down then 1 else 0
		SoundService.AmbientReverb = if down then Enum.ReverbType.Cave else Enum.ReverbType.NoReverb
		if blend == 0 and target == 0 then
			remember() -- keep up with the server's surface look (time of day, weather)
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
		apply(blend)
	end)
end

return UndergroundController
