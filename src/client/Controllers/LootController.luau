--!strict
-- Loot markers. The server sends each personal drop only to the player who
-- earned it (and public drops, what a dead player lost, to everyone), so these
-- are client-only parts: a rarity-colored cube with a light beam (taller for
-- rarer items), a name tag in range (flagged when contaminated), and an F
-- prompt that asks the server to pick it up.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Types = require(Shared.Types)
local Net = require(Shared.Net)
local Theme = require(Shared.Config.Theme)
local Rarities = require(Shared.Config.Rarities)

local BEAM_HEIGHT = { 2.5, 3.5, 5, 7, 9, 12 } -- by rarity rank
local LABEL_DISTANCE = 45
local SPIN_SPEED = 1.2 -- radians per second
local PROMPT_DISTANCE = 7

local folder: Folder? = nil
local markers: { [string]: { part: BasePart, base: CFrame } } = {}

local LootController = { priority = 45 }

local function addMarker(drop: Types.LootDrop)
	if markers[drop.id] or folder == nil then
		return
	end
	local rarity = Rarities.get(drop.rarity)
	local rank = Rarities.rank(drop.rarity)

	local part = Instance.new("Part")
	part.Name = drop.id
	part.Size = Vector3.new(0.7, 0.7, 0.7)
	part.Color = rarity.color
	part.Material = Enum.Material.Neon
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
	local base = CFrame.new(drop.position + Vector3.yAxis * 0.6)
	part.CFrame = base

	local bottom = Instance.new("Attachment")
	bottom.Parent = part
	local top = Instance.new("Attachment")
	top.Position = Vector3.yAxis * (BEAM_HEIGHT[rank] or 3)
	top.Parent = part
	local beam = Instance.new("Beam")
	beam.Attachment0 = bottom
	beam.Attachment1 = top
	beam.Color = ColorSequence.new(rarity.color)
	beam.Transparency = NumberSequence.new(0.2, 1)
	beam.LightEmission = 1
	beam.Width0 = 0.35
	beam.Width1 = 0.05
	beam.FaceCamera = true
	beam.Segments = 1
	beam.Parent = part

	if rank >= 4 then
		local light = Instance.new("PointLight")
		light.Color = rarity.color
		light.Range = 8
		light.Brightness = 1.5
		light.Parent = part
	end

	local tag = Instance.new("BillboardGui")
	tag.Size = UDim2.fromOffset(220, 22)
	tag.StudsOffset = Vector3.new(0, 1.6, 0)
	tag.MaxDistance = LABEL_DISTANCE
	tag.AlwaysOnTop = true
	tag.LightInfluence = 0
	local text = Instance.new("TextLabel")
	text.BackgroundTransparency = 1
	text.Size = UDim2.fromScale(1, 1)
	text.FontFace = Theme.FONT_BOLD
	text.TextSize = 13
	text.TextColor3 = if drop.contaminated then Theme.HAZARD else rarity.color
	text.TextStrokeTransparency = 0.4
	local name = if drop.count > 1
		then `{string.upper(drop.label)} x{drop.count}`
		else string.upper(drop.label)
	text.Text = if drop.contaminated then `CONTAMINATED  {name}` else name
	text.Parent = tag
	tag.Parent = part

	local prompt = Instance.new("ProximityPrompt")
	prompt.ActionText = "Pick up"
	prompt.ObjectText = drop.label
	prompt.KeyboardKeyCode = Enum.KeyCode.F
	prompt.GamepadKeyCode = Enum.KeyCode.DPadUp -- X is dive roll
	prompt.HoldDuration = 0
	prompt.MaxActivationDistance = PROMPT_DISTANCE
	prompt.RequiresLineOfSight = false
	prompt.Triggered:Connect(function()
		Net.LootPickup:fireServer(drop.id)
	end)
	prompt.Parent = part

	part.Parent = folder
	markers[drop.id] = { part = part, base = base }
end

local function removeMarker(id: string)
	local marker = markers[id]
	if marker then
		marker.part:Destroy()
		markers[id] = nil
	end
end

function LootController.init()
	Net.LootDropped:onClient(addMarker)
	Net.LootRemoved:onClient(removeMarker)
end

function LootController.start()
	local container = Instance.new("Folder")
	container.Name = "AG_Loot"
	container.Parent = Workspace
	folder = container

	RunService.RenderStepped:Connect(function()
		local angle = os.clock() * SPIN_SPEED
		local bob = math.sin(os.clock() * 2) * 0.12
		for _, marker in markers do
			marker.part.CFrame = marker.base * CFrame.new(0, bob, 0) * CFrame.Angles(0, angle, math.rad(45))
		end
	end)
	-- Drops outlive the owner's death, so markers are not cleared on respawn.
end

return LootController
