--!strict
-- Draws what GlassService decides: a star of cracks at CrackAt, and at BrokenAt the
-- crack goes and shards fall, from a fixed pool of parts. Streamed-in panes catch up
-- from their attributes, so a pane broken while you were away is already gone.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local GlassConfig = require(ReplicatedStorage.Shared.Config.Glass)
local SoundController = require(script.Parent.SoundController)

local SHARD = GlassConfig.SHARD

local rng = Random.new()
local fx: Folder? = nil
local cracks: { [BasePart]: BasePart } = {}
local pool: { WedgePart } = {}
local nextShard = 1

local GlassController = {}

local function folder(): Folder
	if fx == nil then
		local made = Instance.new("Folder")
		made.Name = "GlassFx"
		made.Parent = Workspace
		fx = made
	end
	return fx :: Folder
end

-- The pane's outward normal, toward the camera: its thinnest axis for flat glass.
local function normalOf(pane: BasePart, point: Vector3): Vector3
	local camera = Workspace.CurrentCamera
	local toCamera = if camera then (camera.CFrame.Position - point).Unit else -Vector3.zAxis
	local size = pane.Size
	local axis = if size.X <= size.Y and size.X <= size.Z
		then pane.CFrame.RightVector
		elseif size.Y <= size.Z then pane.CFrame.UpVector
		else pane.CFrame.LookVector
	return if axis:Dot(toCamera) >= 0 then axis else -axis
end

local function clearCrack(pane: BasePart)
	local crack = cracks[pane]
	if crack then
		crack:Destroy()
		cracks[pane] = nil
	end
end

local function drawCrack(pane: BasePart, point: Vector3)
	clearCrack(pane)
	local normal = normalOf(pane, point)
	local across = math.min(GlassConfig.CRACK.size, math.max(pane.Size.X, pane.Size.Z, 1))
	local crack = Instance.new("Part")
	crack.Name = "GlassCrack"
	crack.Anchored = true
	crack.CanCollide = false
	crack.CanQuery = false
	crack.CanTouch = false
	crack.CastShadow = false
	crack.Transparency = 1
	crack.Size = Vector3.new(across, across, 0.02)
	crack.CFrame = CFrame.lookAlong(point + normal * 0.03, normal)
	for _, face in { Enum.NormalId.Front, Enum.NormalId.Back } do
		local decal = Instance.new("Decal")
		decal.Texture = GlassConfig.CRACK.texture
		decal.Face = face
		decal.Parent = crack
	end
	crack.Parent = folder()
	cracks[pane] = crack
end

local function shard(): WedgePart
	local part: WedgePart? = pool[nextShard]
	if part == nil then
		local made = Instance.new("WedgePart")
		made.Name = "GlassShard"
		made.Material = Enum.Material.Glass
		made.Color = SHARD.color
		made.Transparency = SHARD.transparency
		made.CanQuery = false
		made.CanTouch = false
		made.CastShadow = false
		made.CollisionGroup = GlassConfig.SHARDS
		pool[nextShard] = made
		part = made
	end
	nextShard = nextShard % SHARD.pool + 1
	return part :: WedgePart
end

local function shatter(pane: BasePart, point: Vector3)
	clearCrack(pane)
	SoundController.playAt("Glass_Shatter", point)
	local camera = Workspace.CurrentCamera
	if camera == nil or (camera.CFrame.Position - point).Magnitude > SHARD.maxDistance then
		return
	end
	local away = (point - camera.CFrame.Position).Unit
	local size = pane.Size
	local count = math.clamp(math.floor(size.X * size.Y * SHARD.perStud), 6, SHARD.maxPerPane)
	for _ = 1, count do
		local part = shard()
		part.Anchored = true
		part.Size =
			Vector3.new(rng:NextNumber(0.04, 0.08), rng:NextNumber(0.3, 1.5), rng:NextNumber(0.25, 1.1))
		local offset = Vector3.new(rng:NextNumber(-0.5, 0.5) * size.X, rng:NextNumber(-0.5, 0.5) * size.Y, 0)
		part.CFrame = pane.CFrame
			* CFrame.new(offset)
			* CFrame.Angles(rng:NextNumber(0, 6), rng:NextNumber(0, 6), rng:NextNumber(0, 6))
		part.Parent = folder()
		part.Anchored = false
		part.AssemblyLinearVelocity = away * rng:NextNumber(2, 14)
			+ Vector3.new(rng:NextNumber(-5, 5), rng:NextNumber(-1, 6), rng:NextNumber(-5, 5))
		part.AssemblyAngularVelocity = rng:NextUnitVector() * rng:NextNumber(4, 16)
		task.delay(SHARD.seconds, function()
			-- a recycled shard may have flown again: only the newest throw puts it away
			if part.Parent and part.AssemblyLinearVelocity.Magnitude < 8 then
				part.Parent = nil
			end
		end)
	end
end

local function track(instance: Instance)
	if not instance:IsA("BasePart") then
		return
	end
	local pane = instance
	local crackAt = pane:GetAttribute("CrackAt")
	if typeof(crackAt) == "Vector3" and pane:GetAttribute("BrokenAt") == nil then
		drawCrack(pane, crackAt)
	end
	pane:GetAttributeChangedSignal("CrackAt"):Connect(function()
		local point = pane:GetAttribute("CrackAt")
		if typeof(point) == "Vector3" then
			drawCrack(pane, point)
			SoundController.playAt("Glass_Crack", point)
		else
			clearCrack(pane)
		end
	end)
	pane:GetAttributeChangedSignal("BrokenAt"):Connect(function()
		local point = pane:GetAttribute("BrokenAt")
		if typeof(point) == "Vector3" then
			shatter(pane, point)
		end
	end)
end

function GlassController.start()
	CollectionService:GetInstanceAddedSignal(GlassConfig.TAG):Connect(track)
	CollectionService:GetInstanceRemovedSignal(GlassConfig.TAG):Connect(function(instance: Instance)
		if instance:IsA("BasePart") then
			clearCrack(instance)
		end
	end)
	for _, instance in CollectionService:GetTagged(GlassConfig.TAG) do
		track(instance)
	end
end

return GlassController
