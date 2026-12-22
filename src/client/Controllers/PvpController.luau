--!strict
-- Client side of the PvP layer (brief §6). It holds this player's PvP state
-- for the HUD. It draws a red marker with the bounty over every rogue (from
-- their character's Rogue / Bounty attributes) and an EXTRACTION marker over
-- each Contested Zone landing. It also stages the extraction itself: a red
-- flare once called, and a greybox helicopter that flies in, hovers with the
-- rope down, then leaves. While you stand on a pad with the rope down, an
-- "Attach loot" prompt rides on your own character, so it shows whichever way
-- you look (prompts only show on screen). All visuals are client-only; the
-- server owns the state.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Types = require(Shared.Types)
local Net = require(Shared.Net)
local Theme = require(Shared.Config.Theme)
local PvpConfig = require(Shared.Config.Pvp)

type Landing = {
	state: Types.ExtractionState,
	marker: BillboardGui,
	title: TextLabel,
	detail: TextLabel,
	flare: Part,
	smoke: ParticleEmitter,
	glow: PointLight,
	heli: Model?,
	place: ((pivot: CFrame, spin: number, ropeDown: boolean) -> ())?, -- poses the helicopter
}

local HOVER = 30 -- studs above the pad while the rope is down
local APPROACH_SECONDS = 14 -- the helicopter is seen arriving over the last seconds of the call
local LEAVE_SECONDS = 10
local APPROACH_FROM = Vector3.new(-1, 0, -0.4).Unit -- it comes in from the north-west
local MARKER_UPDATE = 0.2

local player = Players.LocalPlayer
local state: Types.PvpState? = nil
local landings: { [string]: Landing } = {}
local landingOrder: { string } = {}
local rogueMarkers: { [Model]: { gui: BillboardGui, detail: TextLabel } } = {}
local folder: Folder? = nil
local markerFolder: Folder? = nil
local attachPrompt: ProximityPrompt? = nil
local attachTarget: string? = nil -- landing id the prompt attaches to

local PvpController = { priority = 46 }

local function now(): number
	return Workspace:GetServerTimeNow()
end

local function clock(seconds: number): string
	local whole = math.max(0, math.ceil(seconds))
	return string.format("%d:%02d", whole // 60, whole % 60)
end

local function myPosition(): Vector3?
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	return if root then root.Position else nil
end

-- This player's PvP state, for the HUD.
function PvpController.getState(): Types.PvpState?
	return state
end

-- Every landing's latest state, in config order.
function PvpController.getExtractions(): { Types.ExtractionState }
	local list = {}
	for _, id in landingOrder do
		table.insert(list, landings[id].state)
	end
	return list
end

local function label(parent: Instance, size: number, color: Color3, bold: boolean): TextLabel
	local text = Instance.new("TextLabel")
	text.BackgroundTransparency = 1
	text.Size = UDim2.new(1, 0, 0, size + 4)
	text.FontFace = if bold then Theme.FONT_BOLD else Theme.FONT
	text.TextSize = size
	text.TextColor3 = color
	text.TextStrokeTransparency = 0.5
	text.Parent = parent
	return text
end

local function column(gui: BillboardGui)
	local layout = Instance.new("UIListLayout")
	layout.HorizontalAlignment = Enum.HorizontalAlignment.Center
	layout.VerticalAlignment = Enum.VerticalAlignment.Bottom
	layout.Parent = gui
end

local function diamond(parent: Instance, color: Color3)
	local holder = Instance.new("Frame")
	holder.BackgroundTransparency = 1
	holder.Size = UDim2.new(1, 0, 0, 18)
	holder.Parent = parent
	local shape = Instance.new("Frame")
	shape.AnchorPoint = Vector2.new(0.5, 0.5)
	shape.Position = UDim2.fromScale(0.5, 0.5)
	shape.Size = UDim2.fromOffset(11, 11)
	shape.Rotation = 45
	shape.BackgroundColor3 = color
	shape.BorderSizePixel = 0
	shape.Parent = holder
end

-- Rogue markers --------------------------------------------------------------

local function addRogueMarker(character: Model)
	local head = character:FindFirstChild("Head")
	if rogueMarkers[character] or head == nil or markerFolder == nil then
		return
	end
	local gui = Instance.new("BillboardGui")
	gui.Name = "AG_RogueMarker"
	gui.Adornee = head :: BasePart
	gui.Size = UDim2.fromOffset(170, 56)
	gui.StudsOffset = Vector3.new(0, 3, 0)
	gui.AlwaysOnTop = true
	gui.LightInfluence = 0
	gui.MaxDistance = PvpConfig.ROGUE.markerRange
	column(gui)
	diamond(gui, Theme.DANGER)
	label(gui, 13, Theme.DANGER, true).Text = "ROGUE"
	local detail = label(gui, 12, Theme.TEXT, true)
	gui.Parent = markerFolder
	rogueMarkers[character] = { gui = gui, detail = detail }
end

local function removeRogueMarker(character: Model)
	local marker = rogueMarkers[character]
	if marker then
		marker.gui:Destroy()
		rogueMarkers[character] = nil
	end
end

local function updateRogueMarkers()
	local here = myPosition()
	for _, other in Players:GetPlayers() do
		local character = other.Character
		if other ~= player and character then
			if character:GetAttribute("Rogue") == true then
				addRogueMarker(character)
			else
				removeRogueMarker(character)
			end
		end
	end
	for character, marker in rogueMarkers do
		local head = character:FindFirstChild("Head") :: BasePart?
		if character.Parent == nil or head == nil or character:GetAttribute("Rogue") ~= true then
			removeRogueMarker(character)
		else
			local bounty = character:GetAttribute("Bounty")
			local distance = if here then math.floor((head.Position - here).Magnitude * 0.28) else 0
			marker.detail.Text = `BOUNTY {if type(bounty) == "number" then bounty else 0}  ·  {distance} M`
		end
	end
end

-- Extraction landings ----------------------------------------------------------

local function part(parent: Instance, size: Vector3, color: Color3, material: Enum.Material): Part
	local made = Instance.new("Part")
	made.Anchored = true
	made.CanCollide = false
	made.CanQuery = false
	made.CanTouch = false
	made.CastShadow = true
	made.Size = size
	made.Color = color
	made.Material = material
	made.Parent = parent
	return made
end

-- Greybox helicopter; parts are placed every frame relative to its pivot.
local function buildHeli(landing: Landing)
	local model = Instance.new("Model")
	model.Name = "AG_Helicopter"
	local olive = Color3.fromRGB(64, 70, 56)
	local body = part(model, Vector3.new(7, 6, 16), olive, Enum.Material.SmoothPlastic)
	body.Name = "Body"
	model.PrimaryPart = body
	local glass = part(model, Vector3.new(6, 4, 3), Color3.fromRGB(120, 150, 160), Enum.Material.Glass)
	glass.Transparency = 0.3
	local tail = part(model, Vector3.new(1.6, 1.6, 14), olive, Enum.Material.SmoothPlastic)
	local fin = part(model, Vector3.new(0.6, 5, 3), olive, Enum.Material.SmoothPlastic)
	local skidL = part(model, Vector3.new(0.6, 0.6, 14), Color3.fromRGB(40, 40, 40), Enum.Material.Metal)
	local skidR = part(model, Vector3.new(0.6, 0.6, 14), Color3.fromRGB(40, 40, 40), Enum.Material.Metal)
	local rotor = part(model, Vector3.new(36, 0.3, 1.4), Color3.fromRGB(30, 30, 30), Enum.Material.Metal)
	local rotor2 = part(model, Vector3.new(1.4, 0.3, 36), Color3.fromRGB(30, 30, 30), Enum.Material.Metal)
	local rope =
		part(model, Vector3.new(0.4, HOVER, 0.4), Color3.fromRGB(196, 170, 110), Enum.Material.Fabric)
	rope.CastShadow = false
	local offsets: { [BasePart]: CFrame } = {
		[glass] = CFrame.new(0, 0.5, -9),
		[tail] = CFrame.new(0, 1.5, 14),
		[fin] = CFrame.new(0, 3.5, 20.5),
		[skidL] = CFrame.new(-3, -4, 0),
		[skidR] = CFrame.new(3, -4, 0),
	}
	landing.heli = model
	landing.place = function(pivot: CFrame, spin: number, ropeDown: boolean)
		body.CFrame = pivot
		for piece, offset in offsets do
			piece.CFrame = pivot * offset
		end
		local hub = pivot * CFrame.new(0, 3.6, 0) * CFrame.Angles(0, spin, 0)
		rotor.CFrame = hub
		rotor2.CFrame = hub
		rope.Transparency = if ropeDown then 0 else 1
		rope.CFrame = pivot * CFrame.new(0, -3 - HOVER / 2, 0)
	end
end

local function addLanding(info: Types.ExtractionState)
	if folder == nil then
		return
	end
	local flare = part(folder, Vector3.new(0.6, 0.6, 0.6), Color3.fromRGB(255, 60, 40), Enum.Material.Neon)
	flare.Name = `Flare_{info.id}`
	flare.Transparency = 1
	flare.CFrame = CFrame.new(info.position + Vector3.new(19, 4.4, 0))
	local smoke = Instance.new("ParticleEmitter")
	smoke.Color = ColorSequence.new(Color3.fromRGB(220, 50, 40))
	smoke.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(1, 6) })
	smoke.Transparency =
		NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.45), NumberSequenceKeypoint.new(1, 1) })
	smoke.Lifetime = NumberRange.new(5, 8)
	smoke.Rate = 7
	smoke.Speed = NumberRange.new(5, 8)
	smoke.SpreadAngle = Vector2.new(12, 12)
	smoke.Acceleration = Vector3.new(1.5, 1, 0)
	smoke.Enabled = false
	smoke.Parent = flare
	local glow = Instance.new("PointLight")
	glow.Color = Color3.fromRGB(255, 70, 50)
	glow.Range = 24
	glow.Brightness = 2
	glow.Enabled = false
	glow.Parent = flare

	local anchor = part(folder, Vector3.new(1, 1, 1), Color3.new(1, 1, 1), Enum.Material.SmoothPlastic)
	anchor.Name = `Landing_{info.id}`
	anchor.Transparency = 1
	anchor.CFrame = CFrame.new(info.position + Vector3.yAxis * 10)
	local marker = Instance.new("BillboardGui")
	marker.Name = "AG_ExtractionMarker"
	marker.Adornee = anchor
	marker.Size = UDim2.fromOffset(220, 62)
	marker.AlwaysOnTop = true
	marker.LightInfluence = 0
	marker.MaxDistance = 4000
	column(marker)
	diamond(marker, Theme.ACCENT)
	local title = label(marker, 13, Theme.ACCENT, true)
	local detail = label(marker, 12, Theme.TEXT, true)
	marker.Parent = markerFolder

	landings[info.id] = {
		state = info,
		marker = marker,
		title = title,
		detail = detail,
		flare = flare,
		smoke = smoke,
		glow = glow,
	}
	table.insert(landingOrder, info.id)
end

local function onExtractions(list: { Types.ExtractionState })
	for _, info in list do
		local landing = landings[info.id]
		if landing == nil then
			addLanding(info)
		else
			landing.state = info
		end
	end
end

local function stateText(info: Types.ExtractionState): (string, Color3)
	local left = info.endsAt - now()
	if info.state == "Inbound" then
		return `HELICOPTER INBOUND  {clock(left)}`, Theme.ACCENT
	elseif info.state == "Waiting" then
		return `ROPE DOWN  {clock(left)}`, Theme.HEALTH
	elseif info.state == "Cooldown" then
		return `UNAVAILABLE  {clock(left)}`, Theme.TEXT_DIM
	end
	return "CALL AT THE FLARE STAND", Theme.TEXT
end

local function updateLandingMarkers()
	local here = myPosition()
	local inZone = state ~= nil and state.contested
	for _, id in landingOrder do
		local landing = landings[id]
		local info = landing.state
		local distance = if here then (info.position - here).Magnitude else math.huge
		local active = info.state == "Inbound" or info.state == "Waiting"
		landing.marker.Enabled = inZone
			or distance <= PvpConfig.EXTRACTION.alertRange and (active or distance < 400)
		local text, color = stateText(info)
		landing.title.Text = `EXTRACTION  ·  {string.upper(info.name)}`
		landing.title.TextColor3 = if active then color else Theme.ACCENT
		landing.detail.Text = `{text}  ·  {math.floor(distance * 0.28)} M`
		landing.detail.TextColor3 = color
	end
end

-- Flare and helicopter for one landing, every frame.
local function stage(landing: Landing, t: number)
	local info = landing.state
	local flaring = info.state == "Inbound" or info.state == "Waiting"
	landing.smoke.Enabled = flaring
	landing.glow.Enabled = flaring

	local pad = info.position + Vector3.yAxis * (HOVER + 4)
	local pivot: CFrame? = nil
	local ropeDown = false
	if info.state == "Inbound" then
		local left = info.endsAt - t
		if left <= APPROACH_SECONDS then
			local f = math.clamp(left / APPROACH_SECONDS, 0, 1)
			local position = pad + APPROACH_FROM * (f * 420) + Vector3.yAxis * (f * 160)
			pivot = CFrame.lookAt(position, position - APPROACH_FROM) * CFrame.Angles(math.rad(-8 * f), 0, 0)
		end
	elseif info.state == "Waiting" then
		local bob = math.sin(t * 1.3) * 0.8
		pivot = CFrame.lookAt(pad, pad - APPROACH_FROM) * CFrame.new(0, bob, 0)
		ropeDown = true
	elseif info.state == "Cooldown" then
		local elapsed = t - (info.endsAt - PvpConfig.EXTRACTION.cooldown)
		if elapsed < LEAVE_SECONDS then
			local f = elapsed / LEAVE_SECONDS
			local position = pad - APPROACH_FROM * (f * f * 500) + Vector3.yAxis * (f * 140)
			pivot = CFrame.lookAt(position, position - APPROACH_FROM) * CFrame.Angles(math.rad(-10 * f), 0, 0)
		end
	end

	if pivot then
		if landing.heli == nil then
			buildHeli(landing)
		end
		local heli = landing.heli :: Model
		local place = landing.place :: (CFrame, number, boolean) -> ()
		heli.Parent = folder
		place(pivot, t * 18, ropeDown)
	elseif landing.heli then
		landing.heli.Parent = nil
	end
end

-- The Attach loot prompt, on an attachment in the character's root.
local function mountAttachPrompt(character: Model)
	local root = character:WaitForChild("HumanoidRootPart", 10)
	if root == nil then
		return
	end
	local anchor = Instance.new("Attachment")
	anchor.Name = "AG_AttachPrompt"
	anchor.Position = Vector3.new(0, 1, 0)
	anchor.Parent = root
	local made = Instance.new("ProximityPrompt")
	made.Style = Enum.ProximityPromptStyle.Custom -- drawn by HudController/Prompts
	made.ActionText = "Attach loot"
	made.ObjectText = "Extraction"
	made.KeyboardKeyCode = Enum.KeyCode.F
	made.GamepadKeyCode = Enum.KeyCode.DPadUp -- X is dive roll
	made.HoldDuration = 1
	made.MaxActivationDistance = 10
	made.RequiresLineOfSight = false
	made.Enabled = false
	made.Triggered:Connect(function()
		if attachTarget then
			Net.ExtractAttach:fireServer(attachTarget)
		end
	end)
	made.Parent = anchor
	attachPrompt = made
end

-- Shows the attach prompt while this player stands on a landing with its rope down.
local function updateAttachPrompt()
	local here = myPosition()
	attachTarget = nil
	if here then
		for _, id in landingOrder do
			local info = landings[id].state
			if
				info.state == "Waiting"
				and (info.position - here).Magnitude <= PvpConfig.EXTRACTION.radius
			then
				attachTarget = id
			end
		end
	end
	local made = attachPrompt
	if made then
		made.Enabled = attachTarget ~= nil
		made.ObjectText = if attachTarget then landings[attachTarget].state.name else "Extraction"
	end
end

function PvpController.init()
	Net.PvpState:onClient(function(payload: Types.PvpState)
		state = payload
	end)
	Net.ExtractionState:onClient(onExtractions)
end

function PvpController.start()
	local container = Instance.new("Folder")
	container.Name = "AG_Pvp"
	container.Parent = Workspace
	folder = container
	-- markers live in the workspace (PlayerGui folders are cleared on respawn)
	local guis = Instance.new("Folder")
	guis.Name = "Markers"
	guis.Parent = container
	markerFolder = guis

	local nextMarkers = 0
	local function profiledPvp()
		local t = now()
		for _, id in landingOrder do
			stage(landings[id], t)
		end
		if os.clock() >= nextMarkers then
			nextMarkers = os.clock() + MARKER_UPDATE
			updateRogueMarkers()
			updateLandingMarkers()
			updateAttachPrompt()
		end
	end
	RunService.RenderStepped:Connect(function()
		debug.profilebegin("AG_Pvp")
		profiledPvp()
		debug.profileend()
	end)
	player.CharacterAdded:Connect(mountAttachPrompt)
	if player.Character then
		task.spawn(mountAttachPrompt, player.Character)
	end
end

return PvpController
