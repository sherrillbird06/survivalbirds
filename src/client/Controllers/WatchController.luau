--!strict
-- The watch on your left wrist, as Metro has it (Config/Radiation, RadiationService). Nothing about
-- the air is on the screen: it's on your arm. Every player wears one, built here on each client:
--   the watch     a round dial whose needle is the filter left in your mask (a full sweep is one
--                 filter), the same in amber digits, and a light: green clean air, amber the mask
--                 is holding, red you're breathing it in
--   the counter   a Geiger gauge further up the forearm, its needle swinging into the red the
--                 hotter the air is here, ticking as it goes (you hear other players' too)
-- Hold T and the arm comes up across your chest (Util/Pose, replicated as CheckingWatch) and the
-- camera leans in to read it. It comes up on its own for a moment when a fresh filter goes in.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Radiation = require(ReplicatedStorage.Shared.Config.Radiation)
local Audio = require(ReplicatedStorage.Shared.Config.Audio)
local InputController = require(script.Parent.InputController)
local CameraController = require(script.Parent.CameraController)

local player = Players.LocalPlayer

local GREEN = Color3.fromRGB(80, 235, 110)
local AMBER = Color3.fromRGB(255, 168, 40)
local RED = Color3.fromRGB(255, 50, 40)
local CLICKS_PER_SECOND = { [0] = 0, [1] = 1.4, [2] = 4, [3] = 9, [4] = 16 } :: { [number]: number }
local DIAL_SWEEP = 300 -- degrees the needle travels over one whole filter
local PIXELS_PER_STUD = 520

type Watch = {
	character: Model,
	case: Part,
	gauge: Part,
	led: Part,
	light: PointLight,
	faceGui: SurfaceGui,
	gaugeGui: SurfaceGui,
	needle: Frame,
	digits: TextLabel,
	spares: TextLabel,
	lamp: Frame,
	geigerNeedle: Frame,
	click: Sound,
	nextClick: number,
	swing: number,
}

local watches: { [Model]: Watch } = {}
local held = false
local raiseUntil = 0
local lastFilter = -1

local WatchController = { priority = 75 }

-- Holding the wrist up to read it: the key, or a moment after a fresh filter goes in.
function WatchController.isRaised(): boolean
	return held or os.clock() < raiseUntil
end

local function part(name: string, size: Vector3, color: Color3, material: Enum.Material): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Size = size
	p.Color = color
	p.Material = material
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.Massless = true
	p.CastShadow = false
	return p
end

local function weld(p: BasePart, to: BasePart, offset: CFrame)
	p.CFrame = to.CFrame * offset
	local w = Instance.new("WeldConstraint")
	w.Part0 = to
	w.Part1 = p
	w.Parent = p
end

local function round(frame: GuiObject)
	local c = Instance.new("UICorner")
	c.CornerRadius = UDim.new(0.5, 0)
	c.Parent = frame
end

local function gui(name: string, on: BasePart): SurfaceGui
	local g = Instance.new("SurfaceGui")
	g.Name = name
	g.Face = Enum.NormalId.Right
	g.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	g.PixelsPerStud = PIXELS_PER_STUD
	g.LightInfluence = 0.35
	g.Brightness = 1.4
	g.ResetOnSpawn = false
	g.ClipsDescendants = true
	g.Parent = on
	return g
end

-- A thin bar pivoting about the centre of its parent, pointing at `degrees` (0 = straight up).
local function hand(parent: GuiObject, length: number, width: number, color: Color3): (Frame, Frame)
	local pivot = Instance.new("Frame")
	pivot.AnchorPoint = Vector2.new(0.5, 0.5)
	pivot.Position = UDim2.fromScale(0.5, 0.5)
	pivot.Size = UDim2.fromOffset(width, length * 2)
	pivot.BackgroundTransparency = 1
	pivot.Parent = parent
	local bar = Instance.new("Frame")
	bar.AnchorPoint = Vector2.new(0.5, 0)
	bar.Position = UDim2.fromScale(0.5, 0)
	bar.Size = UDim2.fromScale(1, 0.5)
	bar.BackgroundColor3 = color
	bar.BorderSizePixel = 0
	bar.Parent = pivot
	return pivot, bar
end

local function ticks(
	parent: GuiObject,
	count: number,
	from: number,
	sweep: number,
	radius: number,
	color: Color3
)
	for i = 0, count do
		local major = i % 2 == 0
		local pivot = hand(parent, radius, if major then 4 else 2, Color3.new())
		local bar = pivot:FindFirstChildOfClass("Frame") :: Frame
		bar.BackgroundColor3 = color
		bar.Size = UDim2.new(1, 0, 0, if major then 20 else 11)
		pivot.Rotation = from + sweep * i / count
	end
end

local function build(character: Model): Watch?
	local arm = character:WaitForChild("LeftLowerArm", 10)
	if arm == nil or not arm:IsA("BasePart") or character.Parent == nil then
		return nil
	end
	local size = arm.Size
	local folder = Instance.new("Folder")
	folder.Name = "AG_Watch"

	-- the strap round the wrist, and the watch on the outside of it (the arm's -x)
	local wristY = -size.Y / 2 + 0.26
	local strap = part(
		"Strap",
		Vector3.new(size.X + 0.05, 0.26, size.Z + 0.05),
		Color3.fromRGB(44, 33, 25),
		Enum.Material.Fabric
	)
	weld(strap, arm, CFrame.new(0, wristY, 0))
	strap.Parent = folder
	-- the case's +x (its round face) looks out of the arm's -x, its +y (12 o'clock) along the arm's +z
	local facing = CFrame.fromMatrix(Vector3.zero, -Vector3.xAxis, Vector3.zAxis, Vector3.yAxis)
	local case = part("Case", Vector3.new(0.16, 0.52, 0.52), Color3.fromRGB(62, 63, 58), Enum.Material.Metal)
	case.Shape = Enum.PartType.Cylinder
	weld(case, arm, CFrame.new(-size.X / 2 - 0.16, wristY, 0) * facing)
	case.Parent = folder
	local led = part("Lamp", Vector3.new(0.06, 0.06, 0.06), GREEN, Enum.Material.Neon)
	led.Shape = Enum.PartType.Ball
	weld(led, case, CFrame.new(0.05, 0.2, -0.2))
	led.Parent = folder
	local light = Instance.new("PointLight")
	light.Range = 2.5
	light.Brightness = 0.8
	light.Shadows = false
	light.Parent = led

	-- the Geiger counter, further up toward the elbow
	local gauge =
		part("Geiger", Vector3.new(0.12, 0.36, 0.4), Color3.fromRGB(74, 66, 42), Enum.Material.Metal)
	weld(gauge, arm, CFrame.new(-size.X / 2 - 0.12, size.Y / 2 - 0.22, 0) * facing)
	gauge.Parent = folder

	-- the dial
	local faceGui = gui("Face", case)
	local dial = Instance.new("Frame")
	dial.Size = UDim2.fromScale(1, 1)
	dial.BackgroundColor3 = Color3.fromRGB(14, 16, 15)
	dial.BorderSizePixel = 0
	round(dial)
	local bezel = Instance.new("UIStroke")
	bezel.Thickness = 14
	bezel.Color = Color3.fromRGB(120, 116, 102)
	bezel.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	bezel.Parent = dial
	dial.Parent = faceGui
	ticks(dial, 10, -DIAL_SWEEP / 2, DIAL_SWEEP, 118, Color3.fromRGB(215, 210, 190))
	local needle = hand(dial, 98, 6, Color3.fromRGB(255, 120, 40))
	local cap = Instance.new("Frame")
	cap.AnchorPoint = Vector2.new(0.5, 0.5)
	cap.Position = UDim2.fromScale(0.5, 0.5)
	cap.Size = UDim2.fromOffset(26, 26)
	cap.BackgroundColor3 = Color3.fromRGB(150, 144, 126)
	round(cap)
	cap.Parent = dial
	local digits = Instance.new("TextLabel")
	digits.AnchorPoint = Vector2.new(0.5, 0)
	digits.Position = UDim2.fromScale(0.5, 0.6)
	digits.Size = UDim2.fromOffset(112, 38)
	digits.BackgroundColor3 = Color3.fromRGB(26, 16, 8)
	digits.BorderSizePixel = 0
	digits.Font = Enum.Font.Code
	digits.TextSize = 32
	digits.TextColor3 = AMBER
	digits.Text = "0:00"
	digits.Parent = dial
	local spares = Instance.new("TextLabel")
	spares.AnchorPoint = Vector2.new(0.5, 0)
	spares.Position = UDim2.fromScale(0.5, 0.79)
	spares.Size = UDim2.fromOffset(120, 26)
	spares.BackgroundTransparency = 1
	spares.Font = Enum.Font.Code
	spares.TextSize = 20
	spares.TextColor3 = Color3.fromRGB(190, 184, 160)
	spares.Text = ""
	spares.Parent = dial
	local lamp = Instance.new("Frame")
	lamp.AnchorPoint = Vector2.new(0.5, 0.5)
	lamp.Position = UDim2.fromScale(0.5, 0.27)
	lamp.Size = UDim2.fromOffset(30, 30)
	lamp.BorderSizePixel = 0
	round(lamp)
	local halo = Instance.new("UIStroke")
	halo.Thickness = 6
	halo.Transparency = 0.45
	halo.Parent = lamp
	lamp.Parent = dial

	-- the Geiger gauge: an arc from green to red and a needle
	local gaugeGui = gui("Gauge", gauge)
	local plate = Instance.new("Frame")
	plate.Size = UDim2.fromScale(1, 1)
	plate.BackgroundColor3 = Color3.fromRGB(176, 166, 132)
	plate.BorderSizePixel = 0
	local plateStroke = Instance.new("UIStroke")
	plateStroke.Thickness = 14
	plateStroke.Color = Color3.fromRGB(46, 42, 28)
	plateStroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	plateStroke.Parent = plate
	plate.Parent = gaugeGui
	local arc = Instance.new("Frame")
	arc.AnchorPoint = Vector2.new(0.5, 0.5)
	arc.Position = UDim2.fromScale(0.5, 0.78)
	arc.Size = UDim2.fromOffset(0, 0)
	arc.BackgroundTransparency = 1
	arc.Parent = plate
	local segments = 9
	for i = 0, segments do
		local share = i / segments
		local color = if share < 0.4
			then GREEN:Lerp(Color3.fromRGB(230, 220, 60), share / 0.4)
			else Color3.fromRGB(230, 220, 60):Lerp(RED, (share - 0.4) / 0.6)
		local pivot = hand(arc, 122, 18, color)
		local bar = pivot:FindFirstChildOfClass("Frame") :: Frame
		bar.Size = UDim2.new(1, 0, 0, 20)
		pivot.Rotation = -60 + 120 * share
	end
	local geigerNeedle = hand(arc, 112, 5, Color3.fromRGB(20, 20, 20))
	local mark = Instance.new("TextLabel")
	mark.AnchorPoint = Vector2.new(0.5, 1)
	mark.Position = UDim2.fromScale(0.5, 0.95)
	mark.Size = UDim2.fromOffset(120, 30)
	mark.BackgroundTransparency = 1
	mark.Font = Enum.Font.Code
	mark.TextSize = 22
	mark.TextColor3 = Color3.fromRGB(60, 54, 36)
	mark.Text = "RAD"
	mark.Parent = plate

	local click = Instance.new("Sound")
	click.Name = "Geiger"
	click.SoundId = Audio.GEIGER.id
	click.Looped = true
	click.Volume = Audio.GEIGER.volume * (if character == player.Character then 1 else 0.7)
	click.RollOffMaxDistance = 28
	click.RollOffMinDistance = 4
	click.Parent = gauge

	folder.Parent = character
	return {
		character = character,
		case = case,
		gauge = gauge,
		led = led,
		light = light,
		faceGui = faceGui,
		gaugeGui = gaugeGui,
		needle = needle,
		digits = digits,
		spares = spares,
		lamp = lamp,
		geigerNeedle = geigerNeedle,
		click = click,
		nextClick = 0,
		swing = 0,
	}
end

local function numberOf(character: Model, name: string): number
	local value = character:GetAttribute(name)
	return if type(value) == "number" then value else 0
end

local function update(watch: Watch, dt: number, now: number, near: boolean)
	local character = watch.character
	local seconds = numberOf(character, "FilterLeft")
	local masked = character:GetAttribute("Masked") == true
	local clean = character:GetAttribute("CleanAir") == true
	local level = if clean then 0 else numberOf(character, "RadLevel")
	local state = if clean then "clean" elseif masked and seconds > 0 then "masked" else "exposed"

	-- the light, which anyone close enough can see
	local color = if state == "clean" then GREEN elseif state == "masked" and seconds > 30 then AMBER else RED
	local blink = state == "exposed" and math.floor(now * 3) % 2 == 0
	watch.led.Color = color
	watch.led.Transparency = if blink then 0.7 else 0
	watch.light.Color = color
	watch.light.Enabled = not blink

	-- the Geiger counter crackles for everyone within earshot: a loop of clicks, run faster the
	-- hotter the air (level 1 slow and sparse .. level 4 a near-continuous rattle)
	local rate = CLICKS_PER_SECOND[level] or 0
	if rate > 0 then
		watch.click.PlaybackSpeed = 0.55 + rate / 10
		if not watch.click.IsPlaying then
			watch.click:Play()
		end
	elseif watch.click.IsPlaying then
		watch.click:Stop()
	end

	-- the faces only need drawing up close
	local hidden = watch.case.LocalTransparencyModifier > 0.5
	watch.faceGui.Enabled = near and not hidden
	watch.gaugeGui.Enabled = near and not hidden
	if not near or hidden then
		return
	end
	watch.needle.Rotation = -DIAL_SWEEP / 2
		+ DIAL_SWEEP * math.clamp(seconds / Radiation.FILTER_SECONDS, 0, 1)
	local s = math.max(0, math.floor(seconds))
	watch.digits.Text = string.format("%d:%02d", s // 60, s % 60)
	watch.digits.TextColor3 = if seconds <= 30 and math.floor(now * 2) % 2 == 0 then RED else AMBER
	watch.spares.Text = `+{numberOf(character, "Filters")}`
	watch.lamp.BackgroundColor3 = color
	watch.lamp.BackgroundTransparency = if blink then 0.75 else 0
	local halo = watch.lamp:FindFirstChildOfClass("UIStroke")
	if halo then
		halo.Color = color
	end
	-- the needle settles on the level with a nervous jitter, more the hotter it is
	local target = math.clamp(level / 4, 0, 1)
	watch.swing += (target - watch.swing) * math.min(1, dt * 4)
	local jitter = if level > 0 then (math.noise(now * 7, level) * 0.08 * (0.5 + target)) else 0
	watch.geigerNeedle.Rotation = -60 + 120 * math.clamp(watch.swing + jitter, 0, 1)
end

local function track(character: Model)
	if watches[character] then
		return
	end
	task.spawn(function()
		local watch = build(character)
		if watch and character.Parent then
			watches[character] = watch
		end
	end)
end

local function watchPlayer(other: Player)
	other.CharacterAdded:Connect(track)
	if other.Character then
		track(other.Character)
	end
end

-- Where the camera looks from to read your own watch: square on to its face (the arm turns the face
-- to the eyes, Util/Pose), 12 o'clock up.
local function readingView(): CFrame?
	local watch = player.Character and watches[player.Character]
	if watch == nil or not WatchController.isRaised() then
		return nil
	end
	local face = watch.case.CFrame
	local centre = face.Position:Lerp(watch.gauge.Position, 0.3)
	return CFrame.lookAt(centre + face.XVector * 1.6, centre, face.YVector)
end

function WatchController.start()
	InputController.on("Watch", function(pressed: boolean): boolean?
		held = pressed
		return true
	end)
	Players.PlayerAdded:Connect(watchPlayer)
	for _, other in Players:GetPlayers() do
		watchPlayer(other)
	end
	CameraController.setInspect(readingView)

	RunService.Heartbeat:Connect(function(dt: number)
		local now = os.clock()
		local camera = Workspace.CurrentCamera
		local eye = if camera then camera.CFrame.Position else Vector3.zero
		for character, watch in watches do
			if character.Parent == nil or watch.case.Parent == nil then
				watches[character] = nil
			else
				update(watch, dt, now, (watch.case.Position - eye).Magnitude < 14)
			end
		end
		-- a fresh filter going in brings the wrist up for a look
		local mine = player.Character
		if mine then
			local seconds = numberOf(mine, "FilterLeft")
			if lastFilter >= 0 and seconds > lastFilter + 5 then
				raiseUntil = now + 2.2
			end
			lastFilter = seconds
		end
	end)
	player.CharacterAdded:Connect(function()
		lastFilter = -1
		held = false
	end)
end

return WatchController
