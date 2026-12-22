--!strict
-- The look, sound and weight of melee moves (Config/Melee, Util/MeleeFeel) on every rig: each
-- weapon's whoosh as its cut starts, and a hit landing: both bodies held for the move's hit-stop,
-- the blow's own sound and its drops or sparks, and on your own hits the camera jolted along the
-- swing. A miss does none of it. The heaviest blows (the pipe's slam, the criticals) leave a faint
-- trail; a critical's tell is a red glint flaring at the blade as it's wound up. The moves
-- themselves are WeaponController's (local) and the server's; the poses are Util/Pose's.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Debris = game:GetService("Debris")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local CombatConfig = require(Shared.Config.Combat)
local Weapons = require(Shared.Config.Weapons)
local MeleeConfig = require(Shared.Config.Melee)
local Effects = require(Shared.Config.Effects)
local Dodge = require(Shared.Config.Dodge)
local Blocking = require(Shared.Util.Blocking)
local Net = require(Shared.Net)
local Types = require(Shared.Types)
local MeleeFeel = require(Shared.Util.MeleeFeel)
local CameraController = require(script.Parent.CameraController)
local HitStopController = require(script.Parent.HitStopController)
local PoseController = require(script.Parent.PoseController)
local VfxController = require(script.Parent.VfxController)
local WeaponController = require(script.Parent.WeaponController)
local SoundController = require(script.Parent.SoundController)

type Blade = { tool: Tool, tip: Attachment, trail: Trail, last: Vector3? }

local TRAIL_SPEED = 20 -- studs per second of the tip against the body before the trail shows
local CONFIRM_WITHIN = 1 -- seconds a blow waits for the server to say it landed
-- the accessories that count as the head, as the server judges it (CombatService/HitValidation)
local HEAD_ACCESSORIES: { [Enum.AccessoryType]: boolean } = {
	[Enum.AccessoryType.Hat] = true,
	[Enum.AccessoryType.Hair] = true,
	[Enum.AccessoryType.Face] = true,
	[Enum.AccessoryType.Eyebrow] = true,
	[Enum.AccessoryType.Eyelash] = true,
}
local GLINT = Color3.fromRGB(255, 70, 50)

local player = Players.LocalPlayer
local blades: { [Tool]: Blade } = {}
local watched: { [Model]: boolean } = setmetatable({}, { __mode = "k" }) :: any

local MeleeController = { priority = 52 }

-- The blade's base and tip: the far end of the tool along its longest axis from the grip.
local function bladeOf(tool: Tool): Blade?
	local handle = tool:FindFirstChild("Handle")
	if handle == nil or not handle:IsA("BasePart") then
		return nil
	end
	local frame = handle.CFrame
	local far, farDistance = Vector3.zero, 0
	for _, part in tool:GetDescendants() do
		if part:IsA("BasePart") then
			local half = part.Size / 2
			for _, corner in
				{
					Vector3.new(half.X, half.Y, half.Z),
					Vector3.new(-half.X, -half.Y, -half.Z),
					Vector3.new(half.X, -half.Y, half.Z),
					Vector3.new(-half.X, half.Y, -half.Z),
				}
			do
				local point = frame:PointToObjectSpace(part.CFrame:PointToWorldSpace(corner))
				if point.Magnitude > farDistance then
					far, farDistance = point, point.Magnitude
				end
			end
		end
	end
	if farDistance < 0.3 then
		return nil
	end
	local base = Instance.new("Attachment")
	base.Name = "AG_BladeBase"
	base.Position = far * 0.35
	base.Parent = handle
	local tip = Instance.new("Attachment")
	tip.Name = "AG_BladeTip"
	tip.Position = far
	tip.Parent = handle
	local trail = Instance.new("Trail")
	trail.Attachment0 = base
	trail.Attachment1 = tip
	trail.Lifetime = 0.14
	trail.MinLength = 0.05
	trail.FaceCamera = false
	trail.LightEmission = 0.6
	trail.Color = ColorSequence.new(Color3.fromRGB(235, 232, 222))
	trail.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.72),
		NumberSequenceKeypoint.new(1, 1),
	})
	trail.Enabled = false
	trail.Parent = handle
	return { tool = tool, tip = tip, trail = trail, last = nil }
end

local function glint(model: Model, color: Color3?)
	local tint = color or GLINT
	-- a person flashes at the hand (the blade); a creature at the head (the jaws)
	local hand = model:FindFirstChild("RightHand")
		or model:FindFirstChild("Head")
		or model:FindFirstChild("HumanoidRootPart")
	if hand == nil or not hand:IsA("BasePart") then
		return
	end
	local tool = model:FindFirstChildOfClass("Tool")
	local blade = if tool then blades[tool] else nil
	local at: Instance = if blade then blade.tip else hand
	local gui = Instance.new("BillboardGui")
	gui.Size = UDim2.fromScale(0.1, 0.1)
	gui.LightInfluence = 0
	gui.AlwaysOnTop = true
	gui.Adornee = at :: any
	local star = Instance.new("ImageLabel")
	star.BackgroundTransparency = 1
	star.AnchorPoint = Vector2.new(0.5, 0.5)
	star.Position = UDim2.fromScale(0.5, 0.5)
	star.Size = UDim2.fromScale(1, 1)
	star.Image = "rbxasset://textures/particles/sparkles_main.dds"
	star.ImageColor3 = tint
	star.Parent = gui
	gui.Parent = hand
	local grow =
		TweenService:Create(gui, TweenInfo.new(0.16, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
			Size = UDim2.fromScale(3.4, 3.4),
		})
	local fade = TweenService:Create(
		star,
		TweenInfo.new(0.3, Enum.EasingStyle.Quad, Enum.EasingDirection.In, 0, false, 0.12),
		{
			ImageTransparency = 1,
			Rotation = 90,
		}
	)
	grow:Play()
	fade:Play()
	local light = Instance.new("PointLight")
	light.Color = tint
	light.Range = 10
	light.Brightness = 3
	light.Parent = hand
	Debris:AddItem(gui, 0.5)
	Debris:AddItem(light, 0.25)
	SoundController.playAt("Draw", hand.Position)
end

local function heldMelee(model: Model): Weapons.WeaponDef?
	local tool = model:FindFirstChildOfClass("Tool")
	local def = if tool then Weapons.get(tool.Name) else nil
	return if def and def.melee then def else nil
end

-- The whoosh of a move that just started, as its blade leaves the chamber: your own unpositioned.
local function whoosh(model: Model, def: Weapons.WeaponDef?, kind: number)
	if def == nil then
		return
	end
	task.delay(MeleeFeel.whooshAt(def.id, 60 / def.rpm, kind), function()
		local root = model:FindFirstChild("HumanoidRootPart")
		if root == nil or not root:IsA("BasePart") or heldMelee(model) ~= def then
			return -- put away, or gone, before the cut
		end
		SoundController.blow(def.id, "Swing", if model == player.Character then nil else root.Position)
	end)
end

-- Whether a blow lands on this body rather than passing through: alive, not just spawned, not mid-roll.
local function lands(victim: Model): boolean
	local humanoid = victim:FindFirstChildOfClass("Humanoid")
	if humanoid == nil or humanoid.Health <= 0 or victim:FindFirstChildOfClass("ForceField") then
		return false
	end
	local dodgedAt = victim:GetAttribute("DodgeAt")
	return type(dodgedAt) ~= "number" or Workspace:GetServerTimeNow() - dodgedAt >= Dodge.DODGE_IFRAMES
end

local function bodyOf(part: Instance): Model?
	local model = part:FindFirstAncestorOfClass("Model")
	while model and model:FindFirstChildOfClass("Humanoid") == nil do
		model = model:FindFirstAncestorOfClass("Model")
	end
	return model
end

local function isHead(part: Instance?): boolean
	if part == nil then
		return false
	end
	local accessory = part:FindFirstAncestorOfClass("Accessory")
	return part.Name == "Head" or (accessory ~= nil and HEAD_ACCESSORIES[accessory.AccessoryType] == true)
end

-- Whether a body's block stops a blow from this attacker (as BlockService decides it).
local function blocks(victim: Model, attackerRoot: Instance?): boolean
	local root = victim:FindFirstChild("HumanoidRootPart")
	if victim:GetAttribute("Blocking") ~= true or root == nil or not root:IsA("BasePart") then
		return false
	end
	return attackerRoot ~= nil
		and attackerRoot:IsA("BasePart")
		and Blocking.faces(root.CFrame.LookVector, attackerRoot.Position - root.Position)
end

type Contact = {
	position: Vector3,
	normal: Vector3,
	material: Enum.Material?,
	victim: Model?, -- the body it landed on; nil for the world
	head: boolean,
}

-- A blow meeting something. The caller has settled that it lands.
local function contact(attacker: Model, def: Weapons.WeaponDef, kind: number, at: Contact)
	local root = attacker:FindFirstChild("HumanoidRootPart")
	local blow = MeleeFeel.blow(def.id, kind)
	local sweep = if root and root:IsA("BasePart")
		then root.CFrame:VectorToWorldSpace(blow.sweep)
		else -at.normal
	local mine = attacker == player.Character
	local victim = at.victim
	if victim == nil or not blocks(victim, root) then -- a blocked blow's clang is BlockController's
		VfxController.blow(at.position, at.normal, sweep, at.material, victim ~= nil, blow.hitStop)
		local surface = Effects.surfaceOf(at.material)
		local sound = MeleeFeel.soundFor(surface, victim ~= nil, at.head)
		if sound then
			SoundController.blow(def.id, sound, if mine then nil else at.position)
		else
			SoundController.impact(at.position, surface)
		end
	end
	if victim then
		HitStopController.freeze(attacker, blow.hitStop)
		HitStopController.freeze(victim, blow.hitStop)
		if mine then
			CameraController.shake(blow.trauma)
			CameraController.nudge(MeleeFeel.nudge(blow))
		end
	end
end

-- Your last M1 that only the server can call: on a player (its rules say who can be hurt), or on
-- a body that looked mid-roll here.
local waiting: { def: Weapons.WeaponDef, kind: number, at: Contact, since: number }? = nil

-- Your own M1, the frame it lands.
local function onFired(def: Weapons.WeaponDef, _endPoint: Vector3, result: RaycastResult?)
	local character = player.Character
	if not def.melee or result == nil or character == nil then
		return
	end
	local victim = bodyOf(result.Instance)
	local kind = PoseController.swingOf(character) or 1
	local at: Contact = {
		position = result.Position,
		normal = result.Normal,
		material = result.Material,
		victim = victim,
		head = isHead(result.Instance),
	}
	waiting = nil
	if victim and (Players:GetPlayerFromCharacter(victim) or not lands(victim)) then
		waiting = { def = def, kind = kind, at = at, since = os.clock() }
		return
	end
	contact(character, def, kind, at)
end

-- Your critical: the server finds who it hits, so it lands when the server says so.
local function onHitConfirm(hit: Types.HitConfirm)
	local character = player.Character
	if character == nil or not hit.landed then
		return
	end
	if not hit.critical then
		local blow = waiting
		if blow and blow.at.victim == hit.victim and os.clock() - blow.since < CONFIRM_WITHIN then
			waiting = nil
			contact(character, blow.def, blow.kind, blow.at)
		end
		return
	end
	local def = heldMelee(character)
	if def == nil or hit.victim == nil then
		return
	end
	local root = character:FindFirstChild("HumanoidRootPart")
	local toward = if root and root:IsA("BasePart") then root.Position - hit.position else Vector3.yAxis
	local normal = if toward.Magnitude > 0.1 then toward.Unit else Vector3.yAxis
	contact(character, def, MeleeFeel.CRITICAL, {
		position = hit.position + normal * 0.8, -- the server names the middle of the body
		normal = normal,
		victim = hit.victim,
		head = false,
	})
end

-- Anyone else's blow.
local function onRemoteBlow(shot: Types.ShotReplication)
	local def = Weapons.get(shot.weaponId)
	-- (the shooter is nil when they're streamed out here)
	if def == nil or not def.melee or (shot.shooter :: Model?) == nil then
		return
	end
	if shot.hitCharacter and shot.victim == nil then
		return -- it passed through, or its body isn't here
	end
	local probe = VfxController.probe(shot)
	if probe == nil and not shot.hitCharacter then
		return -- cut the air
	end
	if not shot.hitCharacter and probe and bodyOf(probe.Instance) then
		return -- the server turned that hit down
	end
	local toward = shot.origin - shot.endPoint
	contact(shot.shooter, def, PoseController.swingOf(shot.shooter) or 1, {
		position = if probe then probe.Position else shot.endPoint,
		normal = if probe then probe.Normal elseif toward.Magnitude > 0.1 then toward.Unit else Vector3.yAxis,
		material = if probe then probe.Material else nil,
		victim = shot.victim,
		head = shot.hitCharacter and probe ~= nil and isHead(probe.Instance),
	})
end

local function watch(instance: Instance)
	if not instance:IsA("Model") then
		return
	end
	local model = instance :: Model
	if watched[model] then
		return -- streamed out and back
	end
	watched[model] = true
	-- an enemy's tell before it strikes (Config/Melee TELLS): pale for a cut, red for a heavy blow
	model:GetAttributeChangedSignal("TellAt"):Connect(function()
		local kind = model:GetAttribute("TellKind")
		if model:GetAttribute("TellAt") ~= nil then
			glint(model, if kind == "Heavy" then MeleeConfig.TELLS.heavyColor else MeleeConfig.TELLS.cutColor)
		end
	end)
	model:GetAttributeChangedSignal("CritAt"):Connect(function()
		if model:GetAttribute("CritAt") ~= nil then
			glint(model)
			if model ~= player.Character then
				whoosh(model, heldMelee(model), MeleeFeel.CRITICAL)
			end
		end
	end)
	-- someone else's M1: their whoosh (yours starts with the swing, below)
	model:GetAttributeChangedSignal("SwingSeq"):Connect(function()
		local kind = model:GetAttribute("SwingKind")
		if model ~= player.Character and type(kind) == "number" then
			whoosh(model, heldMelee(model), kind)
		end
	end)
end

function MeleeController.start()
	local tag = CombatConfig.COMBATANT_TAG
	CollectionService:GetInstanceAddedSignal(tag):Connect(watch)
	for _, instance in CollectionService:GetTagged(tag) do
		watch(instance)
	end
	WeaponController.Swung:Connect(function(def: Weapons.WeaponDef, kind: number)
		if player.Character then
			whoosh(player.Character, def, kind)
		end
	end)
	WeaponController.Fired:Connect(onFired)
	Net.HitConfirm:onClient(onHitConfirm)
	Net.ShotFired:onClient(onRemoteBlow)
	local function profiledMelee(dt: number)
		for _, instance in CollectionService:GetTagged(tag) do
			local tool = instance:FindFirstChildOfClass("Tool")
			if tool == nil or blades[tool] then
				continue
			end
			local def = Weapons.get(tool.Name)
			if def and def.melee then
				local blade = bladeOf(tool)
				if blade then
					blades[tool] = blade
				end
			end
		end
		for tool, blade in blades do
			local model = tool.Parent
			local root = if model then model:FindFirstChild("HumanoidRootPart") else nil
			if root == nil or not root:IsA("BasePart") or not tool:IsDescendantOf(game) then
				if not tool:IsDescendantOf(game) then
					blades[tool] = nil
				end
				continue
			end
			local relative = root.CFrame:PointToObjectSpace(blade.tip.WorldPosition)
			local last = blade.last
			blade.last = relative
			local kind = if model and model:IsA("Model") then PoseController.swingOf(model) else nil
			blade.trail.Enabled = kind ~= nil
				and MeleeFeel.blow(tool.Name, kind).trail
				and last ~= nil
				and dt > 0
				and (relative - last).Magnitude / dt > TRAIL_SPEED
		end
	end
	RunService.RenderStepped:Connect(function(dt: number)
		debug.profilebegin("AG_Melee")
		profiledMelee(dt)
		debug.profileend()
	end)
end

return MeleeController
