--!strict
-- The first thing the client runs, in every place: Roblox's own loading screen goes and ours
-- (LoadingScreen) stays up while the place loads, with the place's name, a progress line and one
-- tip (Config/Hints). It goes when the game has loaded and the client's controllers have
-- started (init.client sets AG_ClientReady), or after MAX_SECONDS whatever happens, so a stuck
-- asset never keeps anyone out.

local ContentProvider = game:GetService("ContentProvider")
local Players = game:GetService("Players")
local ReplicatedFirst = game:GetService("ReplicatedFirst")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TeleportService = game:GetService("TeleportService")

local LoadingScreen = require(script.Parent.LoadingScreen)

type Hints = {
	LIST: { string },
}

local MIN_SECONDS = 2.5 -- long enough to read a tip, never a flash
local MAX_SECONDS = 45 -- it goes by then, loaded or not
local FADE_SECONDS = 0.8
local READY_ATTRIBUTE = "AG_ClientReady"

local player = Players.LocalPlayer
local started = os.clock()

ReplicatedFirst:RemoveDefaultLoadingScreen()

-- arriving by train: the teleport GUI carried where we're going and the tip that was showing
local arriving = TeleportService:GetArrivingTeleportGui()
local place = if arriving then LoadingScreen.placeOf(arriving) else nil
local firstHint = if arriving then LoadingScreen.hintOf(arriving) else nil
local data = TeleportService:GetLocalPlayerTeleportData()
local travelled = type(data) == "table" and (data :: any).travelled == true

local screen = LoadingScreen.build(place, firstHint)
screen.Parent = player:WaitForChild("PlayerGui")
if arriving then
	arriving:Destroy()
end

local function waitForShared(path: { string }): ModuleScript?
	local at: Instance? = ReplicatedStorage:WaitForChild("Shared", MAX_SECONDS)
	for _, name in path do
		at = if at then at:WaitForChild(name, MAX_SECONDS) else nil
	end
	return if at and at:IsA("ModuleScript") then at else nil
end

-- the place's name, once the shared config has replicated (unless the train brought it)
if place == nil then
	task.spawn(function()
		local module = waitForShared({ "Config", "Areas" })
		if module == nil then
			return
		end
		local ok, name = pcall(function(): string
			local Areas = (require :: any)(module)
			return Areas.LIST[Areas.current()].displayName
		end)
		if ok and screen.Parent then
			LoadingScreen.setPlace(screen, name)
		end
	end)
end

-- one tip for the whole load, so it's never cut off mid-read (a train brings its own)
if firstHint == nil then
	task.spawn(function()
		local module = waitForShared({ "Config", "Hints" })
		if module == nil then
			return
		end
		local ok, Hints = pcall(function(): Hints
			return (require :: any)(module) :: Hints
		end)
		if ok and #Hints.LIST > 0 and screen.Parent then
			LoadingScreen.setHint(screen, Hints.LIST[math.random(1, #Hints.LIST)])
		end
	end)
end

-- Progress: the asset queue draining (most of the line), then the controllers starting, then (off
-- a train, with no menu in between) the character arriving.
local peak = 1
local shown = 0

local function ready(): boolean
	if player:GetAttribute(READY_ATTRIBUTE) ~= true then
		return false
	end
	return not travelled or player.Character ~= nil
end

local function target(): number
	local queue = ContentProvider.RequestQueueSize
	peak = math.max(peak, queue)
	local assets = 1 - queue / peak
	local loaded = game:IsLoaded()
	local value = (if loaded then 0.6 else 0.6 * assets) + (if ready() then 0.3 else 0)
	if loaded and queue == 0 then
		value += 0.1
	end
	return value
end

local function status(): string
	if not game:IsLoaded() then
		return "Loading the area"
	elseif player:GetAttribute(READY_ATTRIBUTE) ~= true then
		return "Waking up"
	elseif travelled and player.Character == nil then
		return "Arriving"
	end
	return "Ready"
end

local connection: RBXScriptConnection
local function profiledLoader(dt: number)
	local elapsed = os.clock() - started
	local goal = target()
	-- ease toward the goal, never back
	shown = math.max(shown, shown + (goal - shown) * math.min(1, dt * 4))
	LoadingScreen.setProgress(screen, shown)
	LoadingScreen.setStatus(screen, status())
	local done = game:IsLoaded() and ready() and ContentProvider.RequestQueueSize <= 4
	if (done and elapsed >= MIN_SECONDS) or elapsed >= MAX_SECONDS then
		connection:Disconnect()
		LoadingScreen.setProgress(screen, 1)
		task.delay(0.25, function()
			LoadingScreen.dismiss(screen, FADE_SECONDS)
		end)
	end
end
connection = RunService.RenderStepped:Connect(function(dt: number)
	debug.profilebegin("AG_Loader")
	profiledLoader(dt)
	debug.profileend()
end)
