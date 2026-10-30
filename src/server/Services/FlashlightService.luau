--!strict
-- Flashlight and battery (brief §5.4; Config/Flashlight). The owner toggles
-- it with L; the server puts a SpotLight in the character's head so everyone
-- sees the beam, drains the battery while it's on, recharges it while it's
-- off, and marks the character (Flashlight attribute) so light-shy creatures
-- react to the beam.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local Net = require(Shared.Net)
local Guard = require(Shared.Util.Guard)
local FlashlightConfig = require(Shared.Config.Flashlight)
local InventoryService = require(script.Parent.InventoryService)

type State = { on: boolean, battery: number, sentAt: number }

local TICK = 0.5
local LIGHT_NAME = "AG_Flashlight"

local states: { [Player]: State } = {}

local FlashlightService = { priority = 45 }

local function send(player: Player, state: State)
	state.sentAt = os.clock()
	Net.FlashlightState:fireClient(player, {
		on = state.on,
		battery = state.battery,
		max = FlashlightConfig.BATTERY,
	})
end

local function apply(player: Player, state: State)
	local character = player.Character
	local head = character and character:FindFirstChild("Head")
	if character == nil or head == nil then
		return
	end
	local light = head:FindFirstChild(LIGHT_NAME) :: SpotLight?
	if light == nil and state.on then
		local made = Instance.new("SpotLight")
		made.Name = LIGHT_NAME
		made.Face = Enum.NormalId.Front
		made.Angle = FlashlightConfig.HALF_ANGLE * 2
		made.Range = FlashlightConfig.RANGE
		made.Brightness = FlashlightConfig.BRIGHTNESS
		made.Color = Color3.fromRGB(255, 244, 222)
		made.Shadows = true
		made.Parent = head
		light = made
	end
	if light then
		light.Enabled = state.on
	end
	character:SetAttribute("Flashlight", if state.on then true else nil)
end

local function set(player: Player, on: boolean)
	local state = states[player]
	if state == nil then
		return
	end
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if on and (state.battery <= 0 or humanoid == nil or humanoid.Health <= 0) then
		InventoryService.notify(player, "BATTERY DEAD", "Warning")
		on = false
	end
	state.on = on
	apply(player, state)
	send(player, state)
end

local function onPlayer(player: Player)
	local state: State = { on = false, battery = FlashlightConfig.BATTERY, sentAt = 0 }
	states[player] = state
	player.CharacterAdded:Connect(function(character: Model)
		character:WaitForChild("Head", 10)
		state.on = false
		apply(player, state)
		send(player, state)
	end)
end

local function tick()
	for player, state in states do
		local before = state.battery
		if state.on then
			state.battery = math.max(0, state.battery - TICK)
			if state.battery <= 0 then
				InventoryService.notify(player, "BATTERY DEAD", "Warning")
				state.on = false
				apply(player, state)
			end
		else
			state.battery =
				math.min(FlashlightConfig.BATTERY, state.battery + FlashlightConfig.RECHARGE * TICK)
		end
		local changed = state.battery ~= before
		if
			changed
			and (state.on or os.clock() - state.sentAt > 2 or state.battery >= FlashlightConfig.BATTERY)
		then
			send(player, state)
		end
	end
end

function FlashlightService.init()
	Net.Flashlight:onServer(function(payload: unknown): boolean?
		return Guard.boolean(payload)
	end, set)
end

function FlashlightService.start()
	Players.PlayerAdded:Connect(onPlayer)
	for _, player in Players:GetPlayers() do
		onPlayer(player)
	end
	Players.PlayerRemoving:Connect(function(player: Player)
		states[player] = nil
	end)
	task.spawn(function()
		while true do
			task.wait(TICK)
			tick()
		end
	end)
end

return FlashlightService
