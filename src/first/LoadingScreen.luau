--!strict
-- The loading screen, in the main menu's look: the distressed logo top-left, and at the bottom
-- the place you're going to, a thin progress line and a hint. ReplicatedFirst's Loader shows it on
-- joining any place; TravelController hands the same screen to TeleportService as the teleport GUI,
-- so leaving one place and arriving in the next read as one load.
--
-- It lives in ReplicatedFirst because it's on screen before anything else has replicated, so the
-- palette and fonts are Config/Theme's, copied here.

local TextService = game:GetService("TextService")
local TweenService = game:GetService("TweenService")

local PT_SANS = 12187606934
local FONT = Font.fromId(PT_SANS, Enum.FontWeight.Regular)
local FONT_BOLD = Font.fromId(PT_SANS, Enum.FontWeight.Bold)
-- The logo as image lettering (assets/export/ui/logo_aftergrowth.png, tools/make_logo.py). Put
-- the imported image's id here; while it's empty the title is set in PT Sans.
local LOGO_IMAGE = ""
local LOGO_SIZE = Vector2.new(400, 62.5) -- the image's 1024 x 160
local FONT_WAIT = 5 -- seconds; a font that won't download never holds the screen up
local BACKGROUND = Color3.fromRGB(11, 11, 12)
local TEXT = Color3.fromRGB(214, 212, 204)
local TEXT_DIM = Color3.fromRGB(136, 136, 132)
local ACCENT = Color3.fromRGB(196, 180, 150)
local LINE = Color3.fromRGB(150, 150, 146)
local REFERENCE_HEIGHT = 900 -- the layout's units: scaled to the screen's height, like the menu
local BAR_WIDTH = 460
local HINT_FADE = 0.35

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

-- The title in `group`, the menu's and this screen's: the logo image, or until it's imported the
-- name in PT Sans with chips and scratches knocked out of it.
function LoadingScreen.title(group: GuiObject)
	if LOGO_IMAGE ~= "" then
		local image = Instance.new("ImageLabel")
		image.Name = "Title"
		image.BackgroundTransparency = 1
		image.AnchorPoint = Vector2.new(0, 0.5)
		image.Position = UDim2.fromScale(0, 0.5)
		image.Size = UDim2.fromOffset(LOGO_SIZE.X, LOGO_SIZE.Y)
		image.Image = LOGO_IMAGE
		image.Parent = group
		return
	end
	local title = text(group, "Title", FONT_BOLD, 54, Color3.fromRGB(206, 203, 194))
	title.Size = UDim2.fromScale(1, 1)
	title.TextYAlignment = Enum.TextYAlignment.Center
	title.Text = "AFTERGROWTH"
	local rng = Random.new(7)
	for _ = 1, 16 do
		local chip = Instance.new("Frame")
		chip.BorderSizePixel = 0
		chip.BackgroundColor3 = BACKGROUND
		chip.BackgroundTransparency = rng:NextNumber(0.1, 0.5)
		chip.Position = UDim2.fromOffset(rng:NextNumber(0, 320), rng:NextNumber(10, 54))
		chip.Size = UDim2.fromOffset(rng:NextNumber(3, 22), rng:NextNumber(1, 2))
		chip.Rotation = rng:NextNumber(-25, 25)
		chip.ZIndex = 2
		chip.Parent = group
	end
end

local function logo(parent: Instance)
	local group = Instance.new("Frame")
	group.Name = "Logo"
	group.BackgroundTransparency = 1
	group.Position = UDim2.fromOffset(62, 60)
	group.Size = UDim2.fromOffset(LOGO_SIZE.X, 64)
	group.Parent = parent
	LoadingScreen.title(group)
	local rule = Instance.new("Frame")
	rule.BorderSizePixel = 0
	rule.BackgroundColor3 = LINE
	rule.BackgroundTransparency = 0.4
	rule.Position = UDim2.fromOffset(66, 128)
	rule.Size = UDim2.fromOffset(64, 1)
	rule.Parent = parent
end

-- Waits (not for long) until PT Sans has downloaded, so the first frame isn't in fallback type.
function LoadingScreen.preload()
	local waiting = 0
	for _, font in { FONT, FONT_BOLD } do
		waiting += 1
		task.spawn(function()
			local params = Instance.new("GetTextBoundsParams")
			params.Font = font
			params.Text = "Ag"
			params.Size = 16
			pcall(function()
				TextService:GetTextBoundsAsync(params)
			end)
			waiting -= 1
		end)
	end
	local deadline = os.clock() + FONT_WAIT
	while waiting > 0 and os.clock() < deadline do
		task.wait()
	end
end

-- A new screen (not parented): `place` is where you're going, `hint` the first tip.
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

	logo(content)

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

	local hintHead = text(foot, "HintHead", FONT_BOLD, 11, TEXT_DIM)
	hintHead.Position = UDim2.fromOffset(0, 66)
	hintHead.Size = UDim2.fromOffset(BAR_WIDTH, 14)
	hintHead.Text = "HINT"
	hintHead.Visible = hint ~= nil

	local hintLabel = text(foot, "Hint", FONT, 15, TEXT)
	hintLabel.Position = UDim2.fromOffset(0, 84)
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

-- Shows `hint`; `animate` fades the old one out and the new one in (not in a teleport GUI, which
-- runs no scripts).
function LoadingScreen.setHint(screen: ScreenGui, hint: string, animate: boolean?)
	local label = find(screen, { "Content", "Foot", "Hint" })
	local head = find(screen, { "Content", "Foot", "HintHead" })
	if not (label and label:IsA("TextLabel")) then
		return
	end
	if head and head:IsA("TextLabel") then
		head.Visible = true
	end
	if not animate then
		label.Text = hint
		label.TextTransparency = 0
		return
	end
	local info = TweenInfo.new(HINT_FADE, Enum.EasingStyle.Sine)
	local out = TweenService:Create(label, info, { TextTransparency = 1 })
	out.Completed:Once(function()
		label.Text = hint
		TweenService:Create(label, info, { TextTransparency = 0 }):Play()
	end)
	out:Play()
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
