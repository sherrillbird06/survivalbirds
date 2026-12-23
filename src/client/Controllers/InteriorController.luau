--!strict
-- Draws a Suburbs house's furniture only while the camera is near it (Config/HouseInteriors; plan
-- docs/superpowers/plans/2026-12-17-suburbs-house-drawing.md). Each furniture mesh costs a draw
-- call for every house kind in view, though from the street it is only glimpsed through windows.
-- Past a further range (Config.FAR_HIDE) a house also drops what can't be made out from there: the
-- rooms' inside faces, handles, the yard's small things (docs/superpowers/plans/
-- 2026-12-21-suburbs-60fps.md). Far houses keep their walls, curtains and windows. It is done by
-- LocalTransparencyModifier on this client, so nothing is reparented and streaming is untouched.
-- Houses are found by the bake's tag (Build.tagHouses). The modifier is local and survives a house
-- streaming out and back in as the same instance, so every house is set when it is tracked and
-- drawn again when it is dropped. A sight's zoom counts as standing nearer. A camera jump (teleport,
-- respawn) or a change of zoom checks at once.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config.HouseInteriors)
local HouseInteriors = require(ReplicatedStorage.Shared.Util.HouseInteriors)

local InteriorController = {}

local JUMP = 50 -- studs the camera moves in one frame that count as a teleport

type Tier = { parts: { BasePart }, show: number, hide: number, shown: boolean }
type House = { tiers: { Tier }, position: Vector3 }

local houses: { [Model]: House } = {}

local function show(tier: Tier, shown: boolean)
	tier.shown = shown
	local modifier = if shown then 0 else 1
	for _, part in tier.parts do
		part.LocalTransparencyModifier = modifier
	end
end

-- Where the camera is, and how much nearer its zoom brings things.
local function view(): (Vector3?, number)
	local camera = Workspace.CurrentCamera
	if camera == nil then
		return nil, 1
	end
	return camera.CFrame.Position, HouseInteriors.zoom(camera.FieldOfView)
end

local function track(instance: Instance)
	if not instance:IsA("Model") or houses[instance] then
		return
	end
	local position = instance:GetPivot().Position
	local at, zoom = view()
	local function tier(parts: { BasePart }, showAt: number, hideAt: number): Tier
		local near = at == nil
			or HouseInteriors.visible((position - at).Magnitude * zoom, false, showAt, hideAt)
		local made: Tier = { parts = parts, show = showAt, hide = hideAt, shown = near }
		show(made, near)
		return made
	end
	houses[instance] = {
		tiers = {
			tier(HouseInteriors.parts(instance), Config.SHOW, Config.HIDE),
			tier(HouseInteriors.far(instance), Config.FAR_SHOW, Config.FAR_HIDE),
		},
		position = position,
	}
end

local function drop(instance: Instance)
	if not instance:IsA("Model") then
		return
	end
	local house = houses[instance]
	if house then
		for _, tier in house.tiers do
			show(tier, true)
		end
		houses[instance] = nil
	end
end

local function sweep(at: Vector3, zoom: number)
	for _, house in houses do
		local distance = (house.position - at).Magnitude * zoom
		for _, tier in house.tiers do
			local shown = HouseInteriors.visible(distance, tier.shown, tier.show, tier.hide)
			if shown ~= tier.shown then
				show(tier, shown)
			end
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
	local swept = 1 -- the zoom at the last sweep
	RunService.Heartbeat:Connect(function(dt: number)
		local at, zoom = view()
		if at == nil then
			return
		end
		waited += dt
		local jumped = last ~= nil and (at - (last :: Vector3)).Magnitude > JUMP
		last = at
		local zoomed = math.abs(zoom - swept) > Config.ZOOM_STEP * swept
		if waited < Config.CHECK and not jumped and not zoomed then
			return
		end
		waited = 0
		swept = zoom
		debug.profilebegin("AG_Interiors")
		sweep(at, zoom)
		debug.profileend()
	end)
end

return InteriorController
