--!strict
-- The loading screen, in the main menu's look: at the bottom the place you're going to, a thin
-- progress line and one tip, and nothing else. ReplicatedFirst's Loader shows it on
-- joining any place; TravelController hands the same screen to TeleportService as the teleport GUI,
-- so leaving one place and arriving in the next read as one load.
--
-- It lives in ReplicatedFirst because it's on screen before anything else has replicated, so the
-- palette is Config/Theme's, copied here.

local TweenService = game:GetService("TweenService")

local FONT = Font.new("rbxasset://fonts/families/GothamSSm.json", Enum.FontWeight.Medium)
local FONT_BOLD = Font.new("rbxasset://fonts/families/GothamSSm.json", Enum.FontWeight.Bold)
local BACKGROUND = Color3.fromRGB(11, 11, 12)
local TEXT = Color3.fromRGB(214, 212, 204)
local TEXT_DIM = Color3.fromRGB(136, 136, 132)
local ACCENT = Color3.fromRGB(196, 180, 150)
local LINE = Color3.fromRGB(150, 150, 146)
local REFERENCE_HEIGHT = 900 -- the layout's units: scaled to the screen's height, like the menu
local BAR_WIDTH = 460

local LoadingScreen = {}

local function text(parent: Instance, name: string, font: Font, size: number, color: Color3): TextLabel
	local label = Instance.new("TextLabel")
	label.Name = name
	label.BackgroundTransparency = 1
	label.FontFace = font
	label.TextSize = size
	label.TextColor3 = color
	label.TextXAlignment = Enum.TextXAlignment.Left
	label.TextYAlignment = Enum.TextYAlignment.Top
	label.Parent = parent
	return label
end

-- A new screen (not parented): `place` is where you're going, `hint` the tip.
function LoadingScreen.build(place: string?, hint: string?): ScreenGui
	local screen = Instance.new("ScreenGui")
	screen.Name = "AG_Loading"
	screen.IgnoreGuiInset = true
	screen.ResetOnSpawn = false
	screen.DisplayOrder = 100 -- over the menu and the HUD until it's gone

	local root = Instance.new("CanvasGroup") -- so the whole screen fades as one
	root.Name = "Root"
	root.Size = UDim2.fromScale(1, 1)
	root.BackgroundColor3 = BACKGROUND
	root.BorderSizePixel = 0
	root.Parent = screen

	-- a faint lift in the middle, darker at the edges
	local glow = Instance.new("Frame")
	glow.Size = UDim2.fromScale(1, 1)
	glow.BackgroundColor3 = Color3.fromRGB(34, 33, 30)
	glow.BorderSizePixel = 0
	local gradient = Instance.new("UIGradient")
	gradient.Rotation = 90
	gradient.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.55, 0.55),
		NumberSequenceKeypoint.new(1, 0.9),
	})
	gradient.Parent = glow
	glow.Parent = root

	-- the layout, in REFERENCE_HEIGHT units, scaled to the screen
	local content = Instance.new("Frame")
	content.Name = "Content"
	content.BackgroundTransparency = 1
	content.Size = UDim2.fromScale(1, 1)
	content.Parent = root
	local scale = Instance.new("UIScale")
	scale.Parent = content
	local function fit()
		local height = math.max(screen.AbsoluteSize.Y, 1)
		scale.Scale = math.clamp(height / REFERENCE_HEIGHT, 0.55, 1.6)
		content.Size = UDim2.fromScale(1 / scale.Scale, 1 / scale.Scale)
	end
	screen:GetPropertyChangedSignal("AbsoluteSize"):Connect(fit)
	fit()

	local foot = Instance.new("Frame")
	foot.Name = "Foot"
	foot.BackgroundTransparency = 1
	foot.AnchorPoint = Vector2.new(0, 1)
	foot.Position = UDim2.new(0, 62, 1, -64)
	foot.Size = UDim2.fromOffset(560, 132)
	foot.Parent = content

	local placeLabel = text(foot, "Place", FONT_BOLD, 17, ACCENT)
	placeLabel.Size = UDim2.fromOffset(560, 22)
	placeLabel.Text = string.upper(place or "")

	local status = text(foot, "Status", FONT, 12, TEXT_DIM)
	status.Position = UDim2.fromOffset(0, 26)
	status.Size = UDim2.fromOffset(BAR_WIDTH, 16)
	status.Text = "LOADING"

	local track = Instance.new("Frame")
	track.Name = "Track"
	track.BorderSizePixel = 0
	track.BackgroundColor3 = LINE
	track.BackgroundTransparency = 0.82
	track.Position = UDim2.fromOffset(0, 48)
	track.Size = UDim2.fromOffset(BAR_WIDTH, 2)
	track.Parent = foot
	local fill = Instance.new("Frame")
	fill.Name = "Fill"
	fill.BorderSizePixel = 0
	fill.BackgroundColor3 = ACCENT
	fill.Size = UDim2.fromScale(0, 1)
	fill.Parent = track

	local hintLabel = text(foot, "Hint", FONT, 15, TEXT)
	hintLabel.Position = UDim2.fromOffset(0, 66)
	hintLabel.Size = UDim2.fromOffset(BAR_WIDTH + 40, 42)
	hintLabel.TextWrapped = true
	hintLabel.Text = hint or ""
	return screen
end

local function find(screen: ScreenGui, path: { string }): Instance?
	local at: Instance? = screen:FindFirstChild("Root")
	for _, name in path do
		at = if at then at:FindFirstChild(name) else nil
	end
	return at
end

function LoadingScreen.setPlace(screen: ScreenGui, place: string)
	local label = find(screen, { "Content", "Foot", "Place" })
	if label and label:IsA("TextLabel") then
		label.Text = string.upper(place)
	end
end

function LoadingScreen.setStatus(screen: ScreenGui, status: string)
	local label = find(screen, { "Content", "Foot", "Status" })
	if label and label:IsA("TextLabel") then
		label.Text = string.upper(status)
	end
end

-- 0..1 along the line.
function LoadingScreen.setProgress(screen: ScreenGui, fraction: number)
	local fill = find(screen, { "Content", "Foot", "Track", "Fill" })
	if fill and fill:IsA("Frame") then
		fill.Size = UDim2.fromScale(math.clamp(fraction, 0, 1), 1)
	end
end

function LoadingScreen.setHint(screen: ScreenGui, hint: string)
	local label = find(screen, { "Content", "Foot", "Hint" })
	if label and label:IsA("TextLabel") then
		label.Text = hint
	end
end

function LoadingScreen.hintOf(screen: ScreenGui): string?
	local label = find(screen, { "Content", "Foot", "Hint" })
	if label and label:IsA("TextLabel") and label.Text ~= "" then
		return label.Text
	end
	return nil
end

function LoadingScreen.placeOf(screen: ScreenGui): string?
	local label = find(screen, { "Content", "Foot", "Place" })
	if label and label:IsA("TextLabel") and label.Text ~= "" then
		return label.Text
	end
	return nil
end

-- Fades the whole screen out over `seconds`, then destroys it.
function LoadingScreen.dismiss(screen: ScreenGui, seconds: number)
	local root = screen:FindFirstChild("Root")
	if not (root and root:IsA("CanvasGroup")) then
		screen:Destroy()
		return
	end
	local tween =
		TweenService:Create(root, TweenInfo.new(seconds, Enum.EasingStyle.Sine), { GroupTransparency = 1 })
	tween.Completed:Once(function()
		screen:Destroy()
	end)
	tween:Play()
end

return LoadingScreen
