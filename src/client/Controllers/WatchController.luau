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
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Audio = require(ReplicatedStorage.Shared.Config.Audio)
local MeshKit = require(ReplicatedStorage.Shared.Util.MeshKit)
local Models = ReplicatedStorage.Shared.Models
local InputController = require(script.Parent.InputController)
local CameraController = require(script.Parent.CameraController)

local player = Players.LocalPlayer

local GREEN = Color3.fromRGB(80, 235, 110)
local AMBER = Color3.fromRGB(255, 168, 40)
local RED = Color3.fromRGB(255, 50, 40)
local CLICKS_PER_SECOND = { [0] = 0, [1] = 1.4, [2] = 4, [3] = 9, [4] = 16 } :: { [number]: number }
local FILTER_GLANCE = 2.2 -- seconds the wrist stays up for a fresh filter
local HOLD_SLACK = 0.5 -- seconds past a prompt's hold, should its end never be heard
local NEEDLE_SWEEP = 200 -- degrees across the printed zones, safe (left) to danger (right)
-- The RDW-7: the baked model (assets/blender/scripts/build_watch.py, ReplicatedStorage.Assets.Gear
-- .RDW7) is modelled round the forearm, 0.3 up from the wrist, its dial on the arm's outside this
-- far from the arm's axis and this wide. Until it's in the place, the owner's older model
-- (src/shared/Models/RadiationWatch, studs per metre and the centre of the wrist its strap wraps).
local BAKED_DIAL_OUT = 0.71
local BAKED_DIAL_SIZE = 0.46
local WATCH_SCALE = 17
local WRIST_CENTRE = Vector3.new(0, 0.0365, -0.035)
local OLD_DIAL_SIZE = 0.04 * 17
local PIXELS_PER_STUD = 520
-- the printed scale under the needle: ticks every 10 degrees, green, then amber, then red
local ZONES = { { upTo = -20, color = GREEN }, { upTo = 40, color = AMBER }, { upTo = 180, color = RED } }

type Watch = {
	character: Model,
	case: Part, -- invisible disc over the model's dial: the live needle and readout are drawn on it
	model: Model?,
	led: Part,
	light: PointLight,
	faceGui: SurfaceGui,
	needle: Frame,
	digits: TextLabel,
	lamp: Frame,
	click: Sound,
	swing: number,
}

local watches: { [Model]: Watch } = {}
local held = false
local raiseUntil = 0
local busyUntil = 0 -- a prompt is being held until about then: no glance pulls the camera off it
local lastFilter = -1

local WatchController = { priority = 75 }

-- Holding the wrist up to read it: the key, or a moment after a fresh filter goes in.
function WatchController.isRaised(): boolean
	return held or os.clock() < raiseUntil
end

-- Bring the wrist up for a look at the Geiger counter for a moment (the fallout siren does, and a
-- fresh filter). Not over a held prompt: the camera leaning in to the dial takes the prompt off the
-- screen, which let go of the hold.
function WatchController.glance(seconds: number)
	local now = os.clock()
	if now < busyUntil then
		return
	end
	raiseUntil = math.max(raiseUntil, now + seconds)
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

-- A short mark at the dial's edge, `degrees` round from 12 o'clock.
local function tick(
	parent: GuiObject,
	radius: number,
	length: number,
	width: number,
	degrees: number,
	color: Color3
)
	local pivot = Instance.new("Frame")
	pivot.AnchorPoint = Vector2.new(0.5, 0.5)
	pivot.Position = UDim2.fromScale(0.5, 0.5)
	pivot.Size = UDim2.fromOffset(width, radius * 2)
	pivot.BackgroundTransparency = 1
	pivot.Rotation = degrees
	pivot.Parent = parent
	local bar = Instance.new("Frame")
	bar.Size = UDim2.fromScale(1, length / (radius * 2))
	bar.BackgroundColor3 = color
	bar.BorderSizePixel = 0
	bar.Parent = pivot
end

-- The watch's mesh on the forearm: the baked RDW-7 if the place has it, else the older model.
-- Returns where the dial's centre is in the arm's wrist frame, how wide the dial is, and the model.
local function wear(arm: BasePart, wrist: CFrame, folder: Folder): (Vector3, number, Model?)
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local gear = assets and assets:FindFirstChild("Gear")
	local baked = gear and gear:FindFirstChild("RDW7")
	if baked and baked:IsA("Model") then
		local model = baked:Clone()
		model:PivotTo(arm.CFrame * wrist)
		for _, piece in model:GetDescendants() do
			if piece:IsA("BasePart") then
				piece.Anchored = false
				piece.CanCollide = false
				piece.CanQuery = false
				piece.CanTouch = false
				piece.Massless = true
				local w = Instance.new("WeldConstraint")
				w.Part0 = arm
				w.Part1 = piece
				w.Parent = piece
			end
		end
		model.Name = "RDW7"
		model.Parent = folder
		-- the dial looks out of the arm's -x (the outside of the left forearm)
		return Vector3.new(-BAKED_DIAL_OUT, 0, 0), BAKED_DIAL_SIZE, model
	end
	-- The owner's model: its strap wraps the source's x axis, its dial looks along +z with 12
	-- o'clock at +y. On the forearm: the source's x runs along the arm (-y), the dial looks out of
	-- the arm's -x, 12 o'clock toward the arm's +z.
	local data = require(Models.RadiationWatch) :: any
	local onArm = CFrame.fromMatrix(Vector3.zero, -Vector3.yAxis, Vector3.zAxis, -Vector3.xAxis)
	local model = MeshKit.build(data, WATCH_SCALE)
	if model and model.PrimaryPart then
		local wristCentre = WRIST_CENTRE * WATCH_SCALE
		model:PivotTo(arm.CFrame * wrist * onArm * CFrame.new(-wristCentre))
		local weldOn = Instance.new("WeldConstraint")
		weldOn.Part0 = arm
		weldOn.Part1 = model.PrimaryPart
		weldOn.Parent = model.PrimaryPart
		model.Name = "RDW7"
		model.Parent = folder
	end
	local dialCentre = ((data.anchor or WRIST_CENTRE) - WRIST_CENTRE) * WATCH_SCALE
	return (onArm * CFrame.new(dialCentre + Vector3.new(0, 0, 0.012))).Position, OLD_DIAL_SIZE, model
end

local function build(character: Model): Watch?
	local arm = character:WaitForChild("LeftLowerArm", 10)
	if arm == nil or not arm:IsA("BasePart") or character.Parent == nil then
		return nil
	end
	local size = arm.Size
	local folder = Instance.new("Folder")
	folder.Name = "AG_Watch"
	local wrist = CFrame.new(0, -size.Y / 2 + 0.3, 0)
	local dialAt, dialSize, model = wear(arm, wrist, folder)

	-- the live face: a clear disc just over the dial, 12 o'clock toward the arm's +z
	local facing = CFrame.fromMatrix(Vector3.zero, -Vector3.xAxis, Vector3.zAxis, Vector3.yAxis)
	local case =
		part("Case", Vector3.new(0.02, dialSize, dialSize), Color3.new(), Enum.Material.SmoothPlastic)
	case.Transparency = 1
	weld(case, arm, wrist * CFrame.new(dialAt) * facing)
	case.Parent = folder
	local led = part("Lamp", Vector3.new(0.045, 0.045, 0.045), GREEN, Enum.Material.Neon)
	led.Shape = Enum.PartType.Ball
	weld(led, case, CFrame.new(0.02, dialSize * 0.34, -dialSize * 0.34))
	led.Parent = folder
	local light = Instance.new("PointLight")
	light.Range = 2.5
	light.Brightness = 0.8
	light.Shadows = false
	light.Parent = led

	local faceGui = gui("Face", case)
	faceGui.LightInfluence = 0.15
	local dial = Instance.new("Frame")
	dial.Size = UDim2.fromScale(1, 1)
	dial.BackgroundTransparency = 1
	dial.Parent = faceGui
	-- the printed scale: ticks round the top, coloured by zone, longer every 50 degrees, the name
	local radius = dialSize * PIXELS_PER_STUD * 0.46
	for degrees = -NEEDLE_SWEEP / 2, NEEDLE_SWEEP / 2, 10 do
		local color = GREEN
		for _, zone in ZONES do
			if degrees <= zone.upTo then
				color = zone.color
				break
			end
		end
		local major = degrees % 50 == 0
		tick(
			dial,
			radius,
			if major then radius * 0.2 else radius * 0.11,
			if major then 5 else 3,
			degrees,
			color
		)
	end
	local name = Instance.new("TextLabel")
	name.AnchorPoint = Vector2.new(0.5, 0.5)
	name.Position = UDim2.fromScale(0.5, 0.7)
	name.Size = UDim2.fromScale(0.34, 0.08)
	name.BackgroundTransparency = 1
	name.Font = Enum.Font.SourceSansSemibold
	name.TextScaled = true
	name.TextColor3 = Color3.fromRGB(196, 190, 170)
	name.Text = "RDW-7"
	name.Parent = dial
	-- the needle sweeps the printed zones: green at the left, through amber, to red at the right
	local needle = hand(dial, dialSize * PIXELS_PER_STUD * 0.36, 4, Color3.fromRGB(226, 214, 176))
	-- the readout window: filter time left
	local digits = Instance.new("TextLabel")
	digits.AnchorPoint = Vector2.new(0.5, 0.5)
	digits.Position = UDim2.fromScale(0.5, 0.36)
	digits.Size = UDim2.fromScale(0.3, 0.1)
	digits.BackgroundTransparency = 1
	digits.Font = Enum.Font.Code
	digits.TextScaled = true
	digits.TextColor3 = AMBER
	digits.Text = "0:00"
	digits.Parent = dial
	-- the glow round the crystal, in the air's colour
	local lamp = Instance.new("Frame")
	lamp.AnchorPoint = Vector2.new(0.5, 0.5)
	lamp.Position = UDim2.fromScale(0.5, 0.5)
	lamp.Size = UDim2.fromScale(0.96, 0.96)
	lamp.BackgroundTransparency = 1
	round(lamp)
	local halo = Instance.new("UIStroke")
	halo.Thickness = 5
	halo.Transparency = 0.35
	halo.Parent = lamp
	lamp.Parent = dial

	local click = Instance.new("Sound")
	click.Name = "Geiger"
	click.SoundId = Audio.GEIGER.id
	click.Looped = true
	click.Volume = Audio.GEIGER.volume * (if character == player.Character then 1 else 0.7)
	click.RollOffMaxDistance = 28
	click.RollOffMinDistance = 4
	click.Parent = case

	folder.Parent = character
	return {
		character = character,
		case = case,
		model = model,
		led = led,
		light = light,
		faceGui = faceGui,
		needle = needle,
		digits = digits,
		lamp = lamp,
		click = click,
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
	local clean = character:GetAttribute("SafeAir") == true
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
	if not near or hidden then
		return
	end
	local s = math.max(0, math.floor(seconds))
	watch.digits.Text = string.format("%d:%02d", s // 60, s % 60)
	watch.digits.TextColor3 = if seconds <= 30 and math.floor(now * 2) % 2 == 0 then RED else AMBER
	local halo = watch.lamp:FindFirstChildOfClass("UIStroke")
	if halo then
		halo.Color = color
	end
	-- the needle settles on the level with a nervous jitter, more the hotter it is
	local target = math.clamp(level / 4, 0, 1)
	watch.swing += (target - watch.swing) * math.min(1, dt * 4)
	local jitter = if level > 0 then (math.noise(now * 7, level) * 0.08 * (0.5 + target)) else 0
	watch.needle.Rotation = -NEEDLE_SWEEP / 2 + NEEDLE_SWEEP * math.clamp(watch.swing + jitter, 0, 1)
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
	local centre = face.Position
	return CFrame.lookAt(centre + face.XVector * 1.6, centre, face.YVector)
end

function WatchController.start()
	InputController.on("Watch", function(pressed: boolean): boolean?
		held = pressed
		return true
	end)
	ProximityPromptService.PromptButtonHoldBegan:Connect(function(prompt: ProximityPrompt)
		busyUntil = os.clock() + prompt.HoldDuration + HOLD_SLACK
		raiseUntil = 0 -- a glance already up gives way (the key still holds it)
	end)
	ProximityPromptService.PromptButtonHoldEnded:Connect(function()
		busyUntil = 0
	end)
	Players.PlayerAdded:Connect(watchPlayer)
	for _, other in Players:GetPlayers() do
		watchPlayer(other)
	end
	CameraController.setInspect(readingView)

	local function profiledWatch(dt: number)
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
				WatchController.glance(FILTER_GLANCE)
			end
			lastFilter = seconds
		end
	end
	RunService.Heartbeat:Connect(function(dt: number)
		debug.profilebegin("AG_Watch")
		profiledWatch(dt)
		debug.profileend()
	end)
	player.CharacterAdded:Connect(function()
		lastFilter = -1
		held = false
	end)
end

return WatchController
