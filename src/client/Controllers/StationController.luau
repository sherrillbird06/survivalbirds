--!strict
-- The station's small life (docs/superpowers/specs/2026-12-04-undercroft-station-design.md): two
-- fluorescent tubes that stutter (parts HubService tags StationFlicker) and the clock on the south
-- platform keeping the world's time (the kit's ClockPost: each HourHand and MinuteHand turned about
-- its nearest ClockFace's centre). Client side; nothing happens where there's no Undercroft.
-- Streaming: a tube or a hand that streams back in is picked up again as it arrives.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local HubLayout = require(ReplicatedStorage.Shared.Util.HubLayout)
local WorldClock = require(ReplicatedStorage.Shared.Util.WorldClock)

local TICK = 0.5 -- how often the hands move

type Hand = { part: BasePart, rest: CFrame, centre: Vector3, axis: Vector3, minute: boolean }

local random = Random.new()
local flickering: { [BasePart]: true } = {}
local hands: { [BasePart]: Hand } = {}
local clock: Model? = nil

local StationController = {}

-- Off for a blink or a few at random gaps, the tube and its light together.
local function flicker(tube: Instance)
	if not tube:IsA("BasePart") or flickering[tube] then
		return
	end
	flickering[tube] = true
	local lit = tube.Material
	task.spawn(function()
		while tube.Parent ~= nil do
			task.wait(random:NextNumber(0.5, 6))
			local light = tube:FindFirstChildWhichIsA("Light")
			for _ = 1, random:NextInteger(1, 3) do
				if not tube.Parent then
					break
				end
				tube.Material = Enum.Material.SmoothPlastic
				if light then
					light.Enabled = false
				end
				task.wait(random:NextNumber(0.05, 0.2))
				tube.Material = lit
				if light then
					light.Enabled = true
				end
				task.wait(random:NextNumber(0.04, 0.12))
			end
		end
		flickering[tube] = nil
	end)
end

-- The axis a flat part is thinnest along: a clock face's normal.
local function thinAxis(part: BasePart): Vector3
	local size, frame = part.Size, part.CFrame
	if size.X <= size.Y and size.X <= size.Z then
		return frame.RightVector
	elseif size.Y <= size.Z then
		return frame.UpVector
	end
	return frame.LookVector
end

-- A hand seen for the first time stands at twelve, as the kit models it: that pose is its rest, and
-- it turns about the nearest face's centre, clockwise as seen from in front of that face.
local function adopt(part: BasePart, faces: { BasePart }): Hand?
	local face: BasePart?, best = nil, math.huge
	for _, candidate in faces do
		local distance = (candidate.Position - part.Position).Magnitude
		if distance < best then
			face, best = candidate, distance
		end
	end
	if face == nil then
		return nil
	end
	local front = thinAxis(face)
	if (part.Position - face.Position):Dot(front) < 0 then
		front = -front
	end
	-- turning about -front is clockwise to someone looking at the face
	return {
		part = part,
		rest = part.CFrame,
		centre = face.Position,
		axis = -front,
		minute = part.Name == "MinuteHand",
	}
end

local function turnHands(model: Model)
	local faces: { BasePart } = {}
	for _, child in model:GetChildren() do
		if child:IsA("BasePart") and child.Name == "ClockFace" then
			table.insert(faces, child)
		end
	end
	for _, child in model:GetChildren() do
		if
			child:IsA("BasePart")
			and (child.Name == "HourHand" or child.Name == "MinuteHand")
			and not hands[child]
		then
			local hand = adopt(child, faces)
			if hand then
				hands[child] = hand
			end
		end
	end
	local hour, minute = HubLayout.clockAngles(WorldClock.hour())
	for part, hand in hands do
		if part.Parent == nil then
			hands[part] = nil
			continue
		end
		local angle = math.rad(if hand.minute then minute else hour)
		part.CFrame = CFrame.new(hand.centre)
			* CFrame.fromAxisAngle(hand.axis, angle)
			* CFrame.new(-hand.centre)
			* hand.rest
	end
end

local function watch(hall: Instance)
	for _, tube in CollectionService:GetTagged("StationFlicker") do
		flicker(tube)
	end
	CollectionService:GetInstanceAddedSignal("StationFlicker"):Connect(flicker)
	-- the kit's clock (a Model; the greybox's ClockPost collider is a Part)
	local function consider(child: Instance)
		if child:IsA("Model") and child.Name == "ClockPost" then
			clock = child
		end
	end
	for _, child in hall:GetChildren() do
		consider(child)
	end
	hall.ChildAdded:Connect(consider)
	while true do
		local model = clock
		if model and model.Parent ~= nil then
			turnHands(model)
		end
		task.wait(TICK)
	end
end

function StationController.start()
	task.spawn(function()
		local hall = Workspace:WaitForChild("Undercroft", 60)
		if hall then
			watch(hall)
		end
	end)
end

return StationController
