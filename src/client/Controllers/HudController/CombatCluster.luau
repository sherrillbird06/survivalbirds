--!strict
-- The combat HUD's bottom-right cluster (docs/superpowers/specs/2026-12-10-combat-ui-design.md):
-- the held weapon as a flat white silhouette drawn from its own parts, the magazine and reserve
-- under a thin rule (a reload fills the rule beneath them), health and stamina as two arcs of
-- ticks on the left, and a helmet and a vest drawn small when that gear is worn, dimming as the
-- armor wears. A blade shows no ammo.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Theme = require(Shared.Config.Theme)
local CombatHud = require(Shared.Util.CombatHud)
local WeaponController = require(script.Parent.Parent.WeaponController)
local MovementController = require(script.Parent.Parent.MovementController)
local InventoryController = require(script.Parent.Parent.InventoryController)
local HudStyle = require(script.Parent.HudStyle)

local SIZE = Vector2.new(260, 110)
local MARGIN = 24
local REFERENCE_HEIGHT = 1080 -- the cluster is drawn at 1:1 on a 1080-pixel-tall screen

-- Health and stamina arcs: ticks on circles centred inside the cluster, sweeping its left edge.
local TICKS = 24
local ARC_CENTRE = Vector2.new(125, 55)
local ARC_SWEEP = math.rad(70)
local HEALTH_RADIUS = 100
local STAMINA_RADIUS = 90
local LIT = 0.05
local UNLIT = 0.8
local LOW_HEALTH = 0.25

local SILHOUETTE_FOV = 12
local SILHOUETTE_SKIP: { [string]: boolean } = { Sling = true }
local VIEW_SIZE = Vector2.new(190, 56)
local GEAR_EVERY = 0.5 -- seconds between checks of the worn helmet and vest
-- The dark backing reaches this far past the cluster's top-left, and fades out over its top
-- FEATHER_HEIGHT pixels (in FEATHER_STRIPS strips) and its left FEATHER_SHARE.
local BACKING_REACH = Vector2.new(90, 50)
local FEATHER_HEIGHT = 56
local FEATHER_STRIPS = 8
local FEATHER_SHARE = 0.34

local player = Players.LocalPlayer

local CombatCluster = {}

type Arc = { ticks: { Frame }, value: number, color: Color3? }

local function arc(parent: Instance, name: string, radius: number, tick: Vector2): Arc
	local folder = Instance.new("Frame")
	folder.Name = name
	folder.Size = UDim2.fromScale(1, 1)
	folder.BackgroundTransparency = 1
	folder.Parent = parent
	local ticks: { Frame } = {}
	for index = 1, TICKS do
		-- index 1 at the bottom of the arc, TICKS at the top, so the arc empties downward
		local angle = math.pi + ARC_SWEEP / 2 - (index - 1) / (TICKS - 1) * ARC_SWEEP
		local at = ARC_CENTRE + Vector2.new(math.cos(angle), -math.sin(angle)) * radius
		local frame = Instance.new("Frame")
		frame.AnchorPoint = Vector2.new(0.5, 0.5)
		frame.Position = UDim2.fromOffset(at.X, at.Y)
		frame.Size = UDim2.fromOffset(tick.X, tick.Y)
		frame.Rotation = -math.deg(angle)
		frame.BackgroundColor3 = HudStyle.WHITE
		frame.BackgroundTransparency = UNLIT
		frame.BorderSizePixel = 0
		frame.Parent = folder
		table.insert(ticks, frame)
	end
	return { ticks = ticks, value = -1, color = nil }
end

local function show(target: Arc, value: number, color: Color3)
	if value == target.value and color == target.color then
		return
	end
	target.value, target.color = value, color
	local whole, part = CombatHud.ticks(value, TICKS)
	for index, frame in target.ticks do
		frame.BackgroundColor3 = color
		frame.BackgroundTransparency = if index <= whole
			then LIT
			elseif index == whole + 1 then UNLIT - (UNLIT - LIT) * part
			else UNLIT
	end
end

local function rule(parent: Instance, name: string, position: UDim2, size: UDim2): Frame
	local frame = Instance.new("Frame")
	frame.Name = name
	frame.Position = position
	frame.Size = size
	HudStyle.tag(frame, "HudRule")
	frame.Parent = parent
	return frame
end

-- Dark see-through backing behind the cluster, so its white reads on pale tile and fog as well
-- as on dark walls. A UIGradient feathers one direction only, so the left edge is a gradient
-- and the top edge is a stack of strips stepping up in strength. HudController's fade() sets
-- each strip's transparency from its Strength, outside the CanvasGroup (which would clip it).
local function backing(holder: Frame)
	local container = Instance.new("Frame")
	container.Name = "Backing"
	container.AnchorPoint = Vector2.new(1, 1)
	container.Position = UDim2.new(1, MARGIN, 1, MARGIN)
	container.Size = UDim2.new(1, BACKING_REACH.X + MARGIN, 1, BACKING_REACH.Y + MARGIN)
	container.BackgroundTransparency = 1
	container.ZIndex = 0
	container:SetAttribute("Backing", true)
	container.Parent = holder
	local leftEdge = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(FEATHER_SHARE * 0.35, 0.75),
		NumberSequenceKeypoint.new(FEATHER_SHARE * 0.7, 0.25),
		NumberSequenceKeypoint.new(FEATHER_SHARE, 0),
		NumberSequenceKeypoint.new(1, 0),
	})
	local stripHeight = FEATHER_HEIGHT / FEATHER_STRIPS
	local function strip(position: UDim2, size: UDim2, strength: number)
		local frame = Instance.new("Frame")
		frame.Position = position
		frame.Size = size
		frame.BackgroundColor3 = HudStyle.BLACK
		frame.BackgroundTransparency = CombatHud.backingTransparency(HudStyle.BACKING, strength)
		frame.BorderSizePixel = 0
		frame.ZIndex = 0
		frame:SetAttribute("Strength", strength)
		frame.Parent = container
		local gradient = Instance.new("UIGradient")
		gradient.Transparency = leftEdge
		gradient.Parent = frame
	end
	for index, strength in CombatHud.featherStrengths(FEATHER_STRIPS) do
		strip(UDim2.fromOffset(0, (index - 1) * stripHeight), UDim2.new(1, 0, 0, stripHeight), strength)
	end
	strip(UDim2.fromOffset(0, FEATHER_HEIGHT), UDim2.new(1, 0, 1, -FEATHER_HEIGHT), 1)
end

-- A small flat glyph built from frames: a helmet's dome over its brim, or a vest's body with
-- two shoulder straps.
local function glyph(parent: Instance, kind: "Helmet" | "Vest", x: number): Frame
	local holder = Instance.new("Frame")
	holder.Name = kind
	holder.Position = UDim2.fromOffset(x, 74)
	holder.Size = UDim2.fromOffset(22, 22)
	holder.BackgroundTransparency = 1
	holder.Parent = parent
	local function piece(position: Vector2, size: Vector2, round: number?): Frame
		local frame = Instance.new("Frame")
		frame.Position = UDim2.fromOffset(position.X, position.Y)
		frame.Size = UDim2.fromOffset(size.X, size.Y)
		frame.BackgroundColor3 = HudStyle.WHITE
		frame.BorderSizePixel = 0
		frame:SetAttribute("Piece", true)
		frame.Parent = holder
		if round then
			local corner = Instance.new("UICorner")
			corner.CornerRadius = UDim.new(0, round)
			corner.Parent = frame
		end
		return frame
	end
	if kind == "Helmet" then
		local clip = Instance.new("Frame")
		clip.Position = UDim2.fromOffset(2, 4)
		clip.Size = UDim2.fromOffset(18, 10)
		clip.BackgroundTransparency = 1
		clip.ClipsDescendants = true
		clip.Parent = holder
		local dome = piece(Vector2.zero, Vector2.new(18, 20), 9)
		dome.Parent = clip
		piece(Vector2.new(0, 15), Vector2.new(22, 2))
	else
		piece(Vector2.new(4, 6), Vector2.new(14, 15), 3)
		piece(Vector2.new(5, 1), Vector2.new(3, 6))
		piece(Vector2.new(14, 1), Vector2.new(3, 6))
	end
	return holder
end

local function setGlyph(holder: Frame, worn: boolean, strength: number)
	holder.Visible = worn
	for _, frame in holder:GetDescendants() do
		if frame:IsA("Frame") and frame:GetAttribute("Piece") then
			frame.BackgroundTransparency = 0.15 + 0.6 * (1 - strength)
		end
	end
end

local function hasArmor(slot: string): boolean
	local item = InventoryController.getEquipped(slot)
	local armor = item and item.rolls.armor
	return type(armor) == "number" and armor > 0
end

-- Clones the held tool's parts into the viewport as a flat white shape seen side-on, muzzle right.
local function silhouette(viewport: ViewportFrame, camera: Camera, tool: Tool?)
	for _, child in viewport:GetChildren() do
		if child ~= camera then
			child:Destroy()
		end
	end
	if tool == nil then
		return
	end
	local model = Instance.new("Model")
	for _, part in tool:GetDescendants() do
		-- the Handle is kept even when it is invisible: it is the frame the gun is built on; a
		-- hanging sling would blur the outline, so it is left out
		if
			part:IsA("BasePart")
			and ((part.Transparency < 1 and not SILHOUETTE_SKIP[part.Name]) or part.Name == "Handle")
		then
			local copy = part:Clone()
			for _, child in copy:GetChildren() do
				if not child:IsA("SpecialMesh") and not child:IsA("Attachment") then
					child:Destroy()
				end
			end
			copy.Anchored = true
			copy.Color = HudStyle.WHITE
			copy.Material = Enum.Material.SmoothPlastic
			copy.Parent = model
			if part.Name == "Handle" then
				model.PrimaryPart = copy
			end
		end
	end
	if #model:GetChildren() == 0 then
		return
	end
	model.Parent = viewport
	-- Weapon models are built on their Handle, at identity: the barrel runs along -Z toward the
	-- muzzle and +Y is up (Util/WeaponModel), so the box is taken in the Handle's frame.
	local box, size = model:GetBoundingBox()
	local along, up = box.LookVector, box.UpVector
	local length, height = size.Z, size.Y
	if model.PrimaryPart == nil then
		-- no Handle: fall back to the box's longest axis
		local axes = {
			{ vector = box.RightVector, length = size.X },
			{ vector = box.UpVector, length = size.Y },
			{ vector = box.LookVector, length = size.Z },
		}
		table.sort(axes, function(a, b)
			return a.length > b.length
		end)
		along, up, length, height = axes[1].vector, axes[2].vector, axes[1].length, axes[2].length
		if up:Dot(Vector3.yAxis) < 0 then
			up = -up
		end
	end
	local aspect = VIEW_SIZE.X / VIEW_SIZE.Y
	local half = math.tan(math.rad(SILHOUETTE_FOV) / 2)
	local distance = math.max(length * 0.55 / (half * aspect), height * 0.55 / half)
	local back = along:Cross(up).Unit
	camera.FieldOfView = SILHOUETTE_FOV
	camera.CFrame = CFrame.fromMatrix(box.Position + back * distance, along, up)
end

function CombatCluster.mount(_gui: ScreenGui, combat: Frame): ((dt: number) -> ())?
	local holder = Instance.new("Frame")
	holder.Name = "Cluster"
	holder.AnchorPoint = Vector2.new(1, 1)
	holder.Position = UDim2.new(1, -MARGIN, 1, -MARGIN)
	holder.Size = UDim2.fromOffset(SIZE.X, SIZE.Y)
	holder.BackgroundTransparency = 1
	holder.Parent = combat
	local scale = Instance.new("UIScale")
	scale.Parent = holder

	backing(holder)

	local health = arc(holder, "Health", HEALTH_RADIUS, Vector2.new(6, 2))
	local stamina = arc(holder, "Stamina", STAMINA_RADIUS, Vector2.new(4, 1))

	local viewport = Instance.new("ViewportFrame")
	viewport.Name = "Weapon"
	viewport.AnchorPoint = Vector2.new(1, 0)
	viewport.Position = UDim2.fromScale(1, 0)
	viewport.Size = UDim2.fromOffset(VIEW_SIZE.X, VIEW_SIZE.Y)
	viewport.BackgroundTransparency = 1
	viewport.Ambient = Color3.new(1, 1, 1)
	viewport.LightColor = Color3.new(0, 0, 0)
	viewport.ImageTransparency = 0.08
	viewport.Parent = holder
	local camera = Instance.new("Camera")
	viewport.CurrentCamera = camera
	camera.Parent = viewport

	rule(holder, "Rule", UDim2.fromOffset(60, 62), UDim2.fromOffset(200, 1))

	local ammo = Instance.new("Frame")
	ammo.Name = "Ammo"
	ammo.AnchorPoint = Vector2.new(1, 1)
	ammo.Position = UDim2.new(1, 0, 1, -8)
	ammo.Size = UDim2.fromOffset(150, 36)
	ammo.BackgroundTransparency = 1
	ammo.Parent = holder
	local layout = Instance.new("UIListLayout")
	layout.FillDirection = Enum.FillDirection.Horizontal
	layout.HorizontalAlignment = Enum.HorizontalAlignment.Right
	layout.VerticalAlignment = Enum.VerticalAlignment.Bottom
	layout.Padding = UDim.new(0, 6)
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.Parent = ammo
	local mag = Instance.new("TextLabel")
	mag.Name = "Mag"
	mag.AutomaticSize = Enum.AutomaticSize.X
	mag.Size = UDim2.fromOffset(0, 34)
	mag.LayoutOrder = 1
	mag.TextXAlignment = Enum.TextXAlignment.Right
	HudStyle.tag(mag, "Hud", "HudBig")
	mag.Parent = ammo
	local reserve = Instance.new("TextLabel")
	reserve.Name = "Reserve"
	reserve.AutomaticSize = Enum.AutomaticSize.X
	reserve.Size = UDim2.fromOffset(0, 24)
	reserve.LayoutOrder = 2
	HudStyle.tag(reserve, "Hud", "HudSmall")
	reserve.Parent = ammo

	local reload = rule(holder, "Reload", UDim2.new(1, -150, 1, -4), UDim2.fromOffset(150, 1))
	reload.Visible = false
	local reloadFill = Instance.new("Frame")
	reloadFill.Name = "Fill"
	reloadFill.Size = UDim2.fromScale(0, 1)
	reloadFill.BackgroundColor3 = HudStyle.WHITE
	reloadFill.BorderSizePixel = 0
	reloadFill.Parent = reload

	local helmet = glyph(holder, "Helmet", 64)
	local vest = glyph(holder, "Vest", 92)

	-- A drawn tool can reach the character before its parts do, so the silhouette is redrawn
	-- whenever the held tool gains a part.
	local shownTool: Tool? = nil
	local toolChanged = false
	local toolWatch: RBXScriptConnection? = nil
	local shownMag, shownReserve = -1, -1
	local shownHeight = -1
	local gearAt = -math.huge
	local shownGear = ""

	return function()
		local character = player.Character
		local tool = character and character:FindFirstChildOfClass("Tool")
		if tool ~= shownTool then
			shownTool = tool
			toolChanged = true
			if toolWatch then
				toolWatch:Disconnect()
				toolWatch = nil
			end
			if tool then
				toolWatch = tool.DescendantAdded:Connect(function(added)
					if added:IsA("BasePart") then
						toolChanged = true
					end
				end)
			end
		end
		if toolChanged then
			toolChanged = false
			silhouette(viewport, camera, tool)
		end

		local viewportCamera = Workspace.CurrentCamera
		local height = if viewportCamera then viewportCamera.ViewportSize.Y else REFERENCE_HEIGHT
		if height ~= shownHeight then
			shownHeight = height
			scale.Scale = math.clamp(height / REFERENCE_HEIGHT, 0.75, 1.5)
		end

		local def = WeaponController.getEquipped()
		local blade = def ~= nil and def.melee == true
		ammo.Visible = def ~= nil and not blade
		if ammo.Visible then
			local current, spare = WeaponController.getAmmo()
			if current ~= shownMag or spare ~= shownReserve then
				shownMag, shownReserve = current, spare
				mag.Text, reserve.Text = CombatHud.ammoText(current, spare)
			end
		end
		local progress = WeaponController.getReloadProgress()
		reload.Visible = progress ~= nil and not blade
		if progress then
			reloadFill.Size = UDim2.fromScale(progress, 1)
		end

		local humanoid = character and character:FindFirstChildOfClass("Humanoid")
		local life = if humanoid and humanoid.MaxHealth > 0 then humanoid.Health / humanoid.MaxHealth else 0
		show(health, life, if life < LOW_HEALTH then Theme.DANGER else HudStyle.WHITE)
		local breath, most = MovementController.getStamina()
		show(stamina, if most > 0 then breath / most else 0, HudStyle.WHITE)

		local now = os.clock()
		if now - gearAt >= GEAR_EVERY then
			gearAt = now
			local armor = character and character:GetAttribute("Armor")
			local maxArmor = character and character:GetAttribute("MaxArmor")
			local strength = if type(armor) == "number"
					and type(maxArmor) == "number"
					and maxArmor > 0
				then math.clamp(armor / maxArmor, 0, 1)
				else 0
			local head, chest = hasArmor("Head"), hasArmor("Chest")
			local key = `{head}{chest}{math.floor(strength * 20)}`
			if key ~= shownGear then
				shownGear = key
				setGlyph(helmet, head, strength)
				setGlyph(vest, chest, strength)
			end
		end
	end
end

return CombatCluster
