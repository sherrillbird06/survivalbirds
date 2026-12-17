--!strict
-- The traveller's side of TravelService: the Undercroft platform's board (pick an area and a
-- station), the countdown while a train or a gate waits to leave, and the loading screen shown
-- while the teleport carries you to another place (ReplicatedFirst/LoadingScreen).

local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TeleportService = game:GetService("TeleportService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Types = require(Shared.Types)
local Net = require(Shared.Net)
local Theme = require(Shared.Config.Theme)
local Areas = require(Shared.Config.Areas)
local Radiation = require(Shared.Config.Radiation)
local Travel = require(Shared.Util.Travel)
local Hints = require(Shared.Config.Hints)
local LoadingScreen = require(game:GetService("ReplicatedFirst").LoadingScreen)
local MenuController = require(script.Parent.MenuController)

local MENU = "Board"
local KEYS = { Enum.KeyCode.Escape, Enum.KeyCode.ButtonB, Enum.KeyCode.F }

local player = Players.LocalPlayer

local TravelController = { priority = 47 }

local boardGui: ScreenGui? = nil
local firstButton: GuiButton? = nil
local banner: TextLabel? = nil
local departure: Types.DepartureState? = nil

local function label(parent: Instance, text: string, size: number, font: Font, color: Color3): TextLabel
	local l = Instance.new("TextLabel")
	l.BackgroundTransparency = 1
	l.Size = UDim2.new(1, 0, 0, size + 8)
	l.Text = text
	l.TextSize = size
	l.FontFace = font
	l.TextColor3 = color
	l.TextXAlignment = Enum.TextXAlignment.Left
	l.Parent = parent
	return l
end

local function close()
	MenuController.close(MENU)
end

local function onKey(_: Enum.KeyCode)
	close()
end

local function buildBoard()
	local screen = Instance.new("ScreenGui")
	screen.Name = "AG_Board"
	screen.IgnoreGuiInset = true
	screen.ResetOnSpawn = false
	screen.DisplayOrder = 14
	screen.Enabled = false

	local panel = Instance.new("Frame")
	panel.AnchorPoint = Vector2.new(0.5, 0.5)
	panel.Position = UDim2.fromScale(0.5, 0.5)
	panel.Size = UDim2.fromOffset(460, 470)
	panel.BackgroundColor3 = Color3.fromRGB(22, 21, 19)
	panel.BackgroundTransparency = 0.06
	panel.BorderSizePixel = 0
	local stroke = Instance.new("UIStroke")
	stroke.Color = Color3.fromRGB(150, 128, 90)
	stroke.Transparency = 0.4
	stroke.Parent = panel
	local pad = Instance.new("UIPadding")
	pad.PaddingLeft = UDim.new(0, 22)
	pad.PaddingRight = UDim.new(0, 22)
	pad.PaddingTop = UDim.new(0, 18)
	pad.PaddingBottom = UDim.new(0, 18)
	pad.Parent = panel
	local list = Instance.new("UIListLayout")
	list.Padding = UDim.new(0, 6)
	list.SortOrder = Enum.SortOrder.LayoutOrder
	list.Parent = panel

	label(panel, "THE UNDERCROFT LINE", 22, Theme.FONT_BOLD, Theme.ACCENT)
	label(
		panel,
		`Pick a stop. The train leaves {Travel.DEPART_SECONDS} s after its first rider boards.`,
		13,
		Theme.FONT,
		Theme.TEXT_DIM
	)
	firstButton = nil
	local firstClean = false -- a controller starts on the first stop in clean air
	for _, area in Areas.SURFACE do
		local def = Areas.LIST[area]
		local head = label(panel, string.upper(def.displayName), 15, Theme.FONT_BOLD, Theme.TEXT)
		head.Size = UDim2.new(1, 0, 0, 28)
		for _, gate in def.gates do
			local button = Instance.new("TextButton")
			button.Size = UDim2.new(1, 0, 0, 30)
			button.BackgroundColor3 = Theme.PANEL
			button.BackgroundTransparency = 0.2
			button.BorderSizePixel = 0
			button.AutoButtonColor = true
			-- what the air is like up there (Config/Radiation)
			local level = Radiation.districtLevelAt(gate.at) -- the district around the stop
			button.Text = `    {gate.name} · {Radiation.describe(level)}`
			button.TextXAlignment = Enum.TextXAlignment.Left
			button.TextSize = 14
			button.FontFace = Theme.FONT
			button.TextColor3 = Theme.TEXT
			button.Parent = panel
			button.Activated:Connect(function()
				Net.Board:fireServer({ area = area, gate = gate.id })
				close()
			end)
			if firstButton == nil or (level == 0 and not firstClean) then
				firstButton = button
				firstClean = level == 0
			end
		end
	end
	panel.Parent = screen
	screen.Parent = player:WaitForChild("PlayerGui")
	boardGui = screen
end

local function openBoard()
	local opened = MenuController.open(MENU, KEYS, onKey, function()
		if boardGui then
			boardGui.Enabled = false
		end
		if GuiService.SelectedObject and boardGui and GuiService.SelectedObject:IsDescendantOf(boardGui) then
			GuiService.SelectedObject = nil
		end
	end)
	if not opened then
		return
	end
	if boardGui then
		boardGui.Enabled = true
	end
	if UserInputService.GamepadEnabled and firstButton then
		GuiService.SelectedObject = firstButton -- a controller picks with the D-pad
	end
end

local function buildBanner()
	local screen = Instance.new("ScreenGui")
	screen.Name = "AG_Departure"
	screen.IgnoreGuiInset = true
	screen.ResetOnSpawn = false
	screen.DisplayOrder = 12
	local text = Instance.new("TextLabel")
	text.AnchorPoint = Vector2.new(0.5, 0)
	text.Position = UDim2.new(0.5, 0, 0, 64)
	text.Size = UDim2.fromOffset(520, 30)
	text.BackgroundColor3 = Color3.fromRGB(18, 17, 15)
	text.BackgroundTransparency = 0.25
	text.BorderSizePixel = 0
	text.TextSize = 15
	text.FontFace = Theme.FONT_BOLD
	text.TextColor3 = Theme.ACCENT
	text.Visible = false
	text.Parent = screen
	screen.Parent = player:WaitForChild("PlayerGui")
	banner = text
end

-- The screen shown while a teleport takes you away (Roblox shows it until the next place's own
-- loading screen takes over): the same loading screen, with where the train is going and a hint
-- that the next place carries on from.
local teleportScreen: ScreenGui? = nil

local function setTeleportScreen(destination: string?)
	if teleportScreen then
		teleportScreen:Destroy()
	end
	local hint = Hints.LIST[math.random(1, #Hints.LIST)]
	local screen = LoadingScreen.build(destination, hint)
	LoadingScreen.setStatus(screen, "The train pulls out")
	teleportScreen = screen
	TeleportService:SetTeleportGui(screen)
end

function TravelController.start()
	buildBoard()
	buildBanner()
	setTeleportScreen(nil)
	Net.OpenBoard:onClient(function()
		openBoard()
	end)
	Net.Departure:onClient(function(state: Types.DepartureState)
		departure = if state.leavesAt > 0 then state else nil
		if state.leavesAt > 0 then
			setTeleportScreen(state.label)
		end
	end)
	local function profiledTravel()
		local text = banner
		if text == nil then
			return
		end
		local state = departure
		if state == nil then
			text.Visible = false
			return
		end
		local left = math.max(0, math.ceil(state.leavesAt - Workspace:GetServerTimeNow()))
		text.Visible = true
		text.Text = if left > 0
			then `TO {state.label} · LEAVING IN {left} · {state.riders} ABOARD`
			else `TO {state.label} · LEAVING`
	end
	RunService.Heartbeat:Connect(function()
		debug.profilebegin("AG_Travel")
		profiledTravel()
		debug.profileend()
	end)
end

return TravelController
