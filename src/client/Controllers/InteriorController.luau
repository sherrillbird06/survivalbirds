--!strict
-- Draws a Suburbs house's furniture only while the camera is near it (Config/HouseInteriors; plan
-- docs/superpowers/plans/2026-12-17-suburbs-house-drawing.md). Each furniture mesh costs a draw
-- call for every house kind in view, though from the street it is only glimpsed through windows.
-- Far houses keep their walls, rooms, curtains and windows; only the furniture goes, by
-- LocalTransparencyModifier on this client, so nothing is reparented and streaming is untouched.
-- Houses are found by the bake's tag (Build.tagHouses). The modifier is local and survives a house
-- streaming out and back in as the same instance, so every house is set when it is tracked and
-- drawn again when it is dropped. A camera jump (teleport, respawn) checks at once.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config.HouseInteriors)
local HouseInteriors = require(ReplicatedStorage.Shared.Util.HouseInteriors)

local InteriorController = {}

local JUMP = 50 -- studs the camera moves in one frame that count as a teleport

type House = { parts: { BasePart }, position: Vector3, shown: boolean }

local houses: { [Model]: House } = {}

local function show(house: House, shown: boolean)
	house.shown = shown
	local modifier = if shown then 0 else 1
	for _, part in house.parts do
		part.LocalTransparencyModifier = modifier
	end
end

local function cameraAt(): Vector3?
	local camera = Workspace.CurrentCamera
	return if camera then camera.CFrame.Position else nil
end

local function track(instance: Instance)
	if not instance:IsA("Model") or houses[instance] then
		return
	end
	local position = instance:GetPivot().Position
	local at = cameraAt()
	local near = at == nil or HouseInteriors.visible((position - at).Magnitude, false)
	local house: House = { parts = HouseInteriors.parts(instance), position = position, shown = near }
	houses[instance] = house
	show(house, near)
end

local function drop(instance: Instance)
	if not instance:IsA("Model") then
		return
	end
	local house = houses[instance]
	if house then
		show(house, true)
		houses[instance] = nil
	end
end

local function sweep(at: Vector3)
	for _, house in houses do
		local shown = HouseInteriors.visible((house.position - at).Magnitude, house.shown)
		if shown ~= house.shown then
			show(house, shown)
		end
	end
end

function InteriorController.start()
	CollectionService:GetInstanceAddedSignal(Config.TAG):Connect(track)
	CollectionService:GetInstanceRemovedSignal(Config.TAG):Connect(drop)
	for _, instance in CollectionService:GetTagged(Config.TAG) do
		track(instance)
	end
	local waited = 0
	local last: Vector3? = nil
	RunService.Heartbeat:Connect(function(dt: number)
		local at = cameraAt()
		if at == nil then
			return
		end
		waited += dt
		local jumped = last ~= nil and (at - (last :: Vector3)).Magnitude > JUMP
		last = at
		if waited < Config.CHECK and not jumped then
			return
		end
		waited = 0
		debug.profilebegin("AG_Interiors")
		sweep(at)
		debug.profileend()
	end)
end

return InteriorController
