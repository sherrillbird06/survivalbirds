--!strict
-- The trains home, drawn (TravelService runs them): each station in this area has one roll out of its
-- tunnel, stand at the platform and roll back, on the timetable the server keeps (Config/Trains,
-- Util/TrainSchedule, Workspace's TrainsFrom). Its horn is heard all over the area as it comes in.

local ContentProvider = game:GetService("ContentProvider")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local SoundService = game:GetService("SoundService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Areas = require(Shared.Config.Areas)
local Map = require(Shared.Config.Map)
local Trains = require(Shared.Config.Trains)
local TrainSchedule = require(Shared.Util.TrainSchedule)

type Train = {
	index: number,
	track: TrainSchedule.Track,
	phase: TrainSchedule.Phase?, -- nil until first worked out: joining mid-arrival sounds no horn
	model: Model?,
	body: Part, -- what you walk into while it stands
}

local player = Players.LocalPlayer
local trains: { Train } = {}
local horn: AudioPlayer? = nil

local TrainController = { priority = 48 }

local function buildHorn()
	local sound = Instance.new("AudioPlayer")
	sound.Name = "TrainHorn"
	sound.Asset = Trains.HORN.id
	local speakers = Instance.new("AudioDeviceOutput")
	speakers.Parent = sound
	local link = Instance.new("Wire")
	link.SourceInstance = sound
	link.TargetInstance = speakers
	link.Parent = sound
	sound.Parent = SoundService
	horn = sound
	task.spawn(function()
		ContentProvider:PreloadAsync({ sound })
	end)
end

local function soundHorn(distance: number)
	local sound = horn
	if sound then
		local config = Trains.HORN
		local far = math.clamp((distance - config.close) / (config.away - config.close), 0, 1)
		sound.Volume = config.near + (config.far - config.near) * far
		sound.TimePosition = 0
		sound:Play()
	end
end

local function modelOf(train: Train): Model?
	if train.model == nil then
		local assets = ReplicatedStorage:FindFirstChild("Assets")
		local kit = assets and assets:FindFirstChild("Hub")
		local source = kit and kit:FindFirstChild("TrainCar")
		if source and source:IsA("Model") then
			local model = source:Clone()
			model.Name = "TrainHome"
			for _, part in model:GetDescendants() do
				if part:IsA("BasePart") then
					part.Anchored = true
					part.CanCollide = false -- `body` stands in for it, and the server's for bullets
					part.CanQuery = false
					part.CanTouch = false
				end
			end
			train.model = model
		end
	end
	return train.model
end

local function newBody(): Part
	local body = Instance.new("Part")
	body.Name = "TrainBody"
	body.Anchored = true
	body.CanTouch = false
	body.CanQuery = false
	body.Transparency = 1
	body.CastShadow = false
	body.Size = Trains.CAR
	return body
end

-- Whether someone at `root` is standing where the car is, so it mustn't turn solid round them.
local function within(body: Part, root: BasePart?): boolean
	if root == nil then
		return false
	end
	local at = body.CFrame:PointToObjectSpace(root.Position)
	local half = body.Size / 2 + Vector3.one
	return math.abs(at.X) < half.X and math.abs(at.Y) < half.Y and math.abs(at.Z) < half.Z
end

local function update(train: Train, elapsed: number, root: BasePart?)
	local phase: TrainSchedule.Phase, into = TrainSchedule.at(elapsed, train.index, #trains)
	local distance = if root then (root.Position - train.track.platform).Magnitude else math.huge
	if phase ~= train.phase then
		if phase == "Arriving" and train.phase ~= nil then
			soundHorn(distance)
		end
		train.phase = phase
	end

	if phase == "Away" or distance > Trains.SEEN then
		if train.model then
			train.model.Parent = nil
		end
		train.body.Parent = nil
		return
	end
	local model = modelOf(train)
	local at = train.track.stop + train.track.out * TrainSchedule.offset(phase, into)
	if model then
		if model.Parent == nil or phase ~= "Stopped" or model:GetPivot().Position ~= at.Position then
			model:PivotTo(at)
		end
		model.Parent = Workspace
	end
	local body = train.body
	if phase ~= "Stopped" then
		body.Parent = nil
	elseif body.Parent == nil then
		body.CFrame = at * CFrame.new(0, Trains.CAR.Y / 2, 0)
		if not within(body, root) then
			body.Parent = Workspace
		end
	end
end

function TrainController.start()
	if Map.WORLD ~= "Greybox" then
		return
	end
	for _, gate in Areas.LIST[Areas.current()].gates do
		local track = if gate.kind == "Station" then TrainSchedule.track(gate.id) else nil
		if track then
			table.insert(trains, { index = #trains + 1, track = track, body = newBody() })
		end
	end
	if #trains == 0 then
		return -- the Undercroft: its own trains leave from the board
	end
	buildHorn()
	RunService.Heartbeat:Connect(function()
		local from = Workspace:GetAttribute("TrainsFrom")
		if type(from) ~= "number" then
			return
		end
		debug.profilebegin("AG_Trains")
		local character = player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart")
		local elapsed = Workspace:GetServerTimeNow() - from
		for _, train in trains do
			update(train, elapsed, if root and root:IsA("BasePart") then root else nil)
		end
		debug.profileend()
	end)
end

return TrainController
