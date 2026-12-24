--!strict
-- Client side of the PvP layer (brief §6). It holds this player's PvP state for the HUD, and draws a
-- red marker with the bounty over every rogue (from their character's Rogue / Bounty attributes).
-- The server owns the state.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Types = require(Shared.Types)
local Net = require(Shared.Net)
local Theme = require(Shared.Config.Theme)
local PvpConfig = require(Shared.Config.Pvp)

local MARKER_UPDATE = 0.2

local player = Players.LocalPlayer
local state: Types.PvpState? = nil
local rogueMarkers: { [Model]: { gui: BillboardGui, detail: TextLabel } } = {}
local markerFolder: Folder? = nil

local PvpController = { priority = 46 }

local function myPosition(): Vector3?
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	return if root then root.Position else nil
end

-- This player's PvP state, for the HUD.
function PvpController.getState(): Types.PvpState?
	return state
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

function PvpController.init()
	Net.PvpState:onClient(function(payload: Types.PvpState)
		state = payload
	end)
end

function PvpController.start()
	local container = Instance.new("Folder")
	container.Name = "AG_Pvp"
	container.Parent = Workspace
	-- markers live in the workspace (PlayerGui folders are cleared on respawn)
	local guis = Instance.new("Folder")
	guis.Name = "Markers"
	guis.Parent = container
	markerFolder = guis

	local nextMarkers = 0
	local function profiledPvp()
		if os.clock() >= nextMarkers then
			nextMarkers = os.clock() + MARKER_UPDATE
			updateRogueMarkers()
		end
	end
	RunService.RenderStepped:Connect(function()
		debug.profilebegin("AG_Pvp")
		profiledPvp()
		debug.profileend()
	end)
end

return PvpController
