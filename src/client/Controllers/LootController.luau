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
local Items = require(Shared.Config.Items)
local Pickups = require(Shared.Config.Pickups)
local Weapons = require(Shared.Config.Weapons)
local Masks = require(Shared.Config.Masks)
local WeaponModel = require(Shared.Util.WeaponModel)
local InteractController = require(script.Parent.InteractController)

local BEAM_HEIGHT = { 2.5, 3.5, 5, 7, 9, 12 } -- by rarity rank
local LABEL_DISTANCE = 45
local SPIN_SPEED = 1.2 -- radians per second
local PROMPT_DISTANCE = 7
local MASK_SIZE = 1.1 -- studs across, lying on the ground

local folder: Folder? = nil
local markers: { [string]: { part: BasePart, base: CFrame, still: boolean } } = {}

local LootController = { priority = 45 }

-- The item itself to lie where it dropped, and how it lies; nil keeps the plain marker.
local function pickupModel(itemId: string?, rarity: string?): (Model?, CFrame)
	if itemId == nil then
		return nil, CFrame.identity
	end
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local name = Pickups.model(itemId)
	if name then
		local kit = assets and assets:FindFirstChild("Pickups")
		local source = kit and kit:FindFirstChild(name)
		if source and source:IsA("Model") then
			return source:Clone(), CFrame.identity
		end
	end
	local template = Items.get(itemId)
	if template == nil then
		return nil, CFrame.identity
	end
	if template.weaponId then
		local def = Weapons.get(template.weaponId)
		local ok, model = pcall(function(): Model?
			return if def then WeaponModel.build(def, true, template.model) else nil
		end)
		if ok and model then
			return model, CFrame.Angles(0, 0, math.pi / 2) -- on its side
		end
	elseif template.slot == "Mask" then
		-- the mask its rarity wears (Config/Masks), face up, shrunk to lie on the ground
		local gear = assets and assets:FindFirstChild("Gear")
		local source = gear and gear:FindFirstChild(Masks.forRarity(rarity or "Worn").asset)
		if source and source:IsA("Model") then
			local model = source:Clone()
			local _, size = model:GetBoundingBox()
			local biggest = math.max(size.X, size.Y, size.Z)
			if biggest > 0 then
				model:ScaleTo(model:GetScale() * MASK_SIZE / biggest)
			end
			-- worn, a mask faces -Z (the head's front): tipped back, the glass looks at the sky
			return model, CFrame.Angles(math.pi / 2, 0, 0)
		end
	elseif template.slot == "Backpack" then
		local gear = assets and assets:FindFirstChild("Gear")
		local source = gear and gear:FindFirstChild(Pickups.BACKPACK_MODEL)
		if source and source:IsA("Model") then
			return source:Clone(), CFrame.Angles(0, 0, math.pi / 2) -- on its side: the straps keep their worn shape
		end
	end
	return nil, CFrame.identity
end

-- Puts a model down at `at`, turned by `lie` and a random heading, its lowest point on the ground.
local function lay(model: Model, at: Vector3, lie: CFrame)
	model:PivotTo(CFrame.new(at) * CFrame.Angles(0, math.random() * math.pi * 2, 0) * lie)
	local lowest = math.huge
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			part.Anchored = true
			part.CanCollide = false
			part.CanQuery = false
			part.CanTouch = false
			if part.Transparency < 1 then
				local half = part.Size / 2
				for _, corner in
					{
						Vector3.new(1, 1, 1),
						Vector3.new(-1, 1, 1),
						Vector3.new(1, -1, 1),
						Vector3.new(1, 1, -1),
						Vector3.new(-1, -1, 1),
						Vector3.new(-1, 1, -1),
						Vector3.new(1, -1, -1),
						Vector3.new(-1, -1, -1),
					}
				do
					lowest = math.min(lowest, part.CFrame:PointToWorldSpace(half * corner).Y)
				end
			end
		end
	end
	if lowest < math.huge then
		model:PivotTo(model:GetPivot() + Vector3.new(0, at.Y - lowest, 0))
	end
end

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
	-- the item itself where there's a model for it: the marker stays, unseen, to carry the
	-- beam, the label and the prompt
	local model, lie = pickupModel(drop.itemId, drop.rarity)
	if model then
		lay(model, drop.position, lie)
		model.Name = "Item"
		model.Parent = part
		part.Transparency = 1
	end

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
	prompt.Style = Enum.ProximityPromptStyle.Custom -- drawn by HudController/Prompts
	prompt.ActionText = "Pick up"
	prompt.ObjectText = drop.label
	prompt.KeyboardKeyCode = Enum.KeyCode.F
	prompt.GamepadKeyCode = Enum.KeyCode.DPadUp -- X is dive roll
	prompt.HoldDuration = 0
	prompt.MaxActivationDistance = PROMPT_DISTANCE
	prompt.RequiresLineOfSight = false
	prompt.Triggered:Connect(function()
		-- the hand goes down for it and takes it as it closes (InteractController)
		InteractController.pickup(part, function()
			Net.LootPickup:fireServer(drop.id)
		end)
	end)
	prompt.Parent = part

	part.Parent = folder
	markers[drop.id] = { part = part, base = base, still = model ~= nil }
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

	local function profiledLoot()
		local angle = os.clock() * SPIN_SPEED
		local bob = math.sin(os.clock() * 2) * 0.12
		for _, marker in markers do
			if not marker.still then -- a real item lies still; only the plain marker spins
				marker.part.CFrame = marker.base
					* CFrame.new(0, bob, 0)
					* CFrame.Angles(0, angle, math.rad(45))
			end
		end
	end
	RunService.RenderStepped:Connect(function()
		debug.profilebegin("AG_Loot")
		profiledLoot()
		debug.profileend()
	end)
	-- Drops outlive the owner's death, so markers are not cleared on respawn.
end

return LootController
