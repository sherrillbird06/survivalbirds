--!strict
-- The gates that open and shut: models tagged Config/Interact GATE_TAG (the slice street's picket
-- gates, tagged where the street is built; every other gate keeps hanging open). The server owns
-- each one's state (the Open attribute) and the collider across its gap; clients swing the leaf
-- (MoverController) and play the hand on it (InteractController), which asks for the swing as the
-- hand reaches the leaf (Net.GateSwing).

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Net = require(Shared.Net)
local Guard = require(Shared.Util.Guard)
local Interact = require(Shared.Config.Interact)
local Types = require(Shared.Types)

local GATE = Interact.GATE

type Gate = { model: Model, collider: BasePart, prompt: ProximityPrompt, swungAt: number }

local gates: { [Model]: Gate } = {}
local overlap = OverlapParams.new()
overlap.FilterType = Enum.RaycastFilterType.Exclude

local GateService = {}

local function isOpen(model: Model): boolean
	return model:GetAttribute("Open") ~= false
end

local function show(gate: Gate)
	local open = isOpen(gate.model)
	gate.prompt.ActionText = if open then "Shut" else "Open"
	gate.collider.CanCollide = not open
end

local function attach(instance: Instance)
	if not instance:IsA("Model") or gates[instance] then
		return
	end
	local model = instance
	-- streamed whole, so a client never turns half a leaf (MoverController pivots the model)
	model.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
	-- the leaf is only seen: the collider decides who passes, the same for everyone, while each
	-- client swings its own copy of the leaf
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			part.CanCollide = false
			part.CanTouch = false
			part.CanQuery = false
		end
	end
	local base = model:GetPivot()
	local collider = Instance.new("Part")
	collider.Name = "GateCollider"
	collider.Anchored = true
	collider.CanTouch = false
	collider.CanQuery = false -- pickets don't stop a round
	collider.CastShadow = false
	collider.Transparency = 1
	collider.Size = GATE.colliderSize
	collider.CFrame = base * CFrame.new(GATE.colliderAt)
	local prompt = Instance.new("ProximityPrompt")
	prompt.Style = Enum.ProximityPromptStyle.Custom -- drawn by HudController/Prompts
	prompt.ObjectText = "Gate"
	prompt.KeyboardKeyCode = Enum.KeyCode.F
	prompt.GamepadKeyCode = Enum.KeyCode.DPadUp -- X is dive roll
	prompt.HoldDuration = GATE.hold
	prompt.MaxActivationDistance = GATE.reach
	prompt.RequiresLineOfSight = false
	prompt:SetAttribute("Interact", "gate")
	prompt.Parent = collider
	-- which gate the prompt works (InteractController); the collider stays outside the model so a
	-- client swinging its leaf never carries the collider with it
	local link = Instance.new("ObjectValue")
	link.Name = "Gate"
	link.Value = model
	link.Parent = collider
	collider.Parent = model.Parent
	if model:GetAttribute("Open") == nil then
		model:SetAttribute("Open", true) -- built hanging open
	end
	local gate: Gate =
		{ model = model, collider = collider :: BasePart, prompt = prompt, swungAt = -math.huge }
	gates[model] = gate
	show(gate)
end

local function detach(instance: Instance)
	local gate = if instance:IsA("Model") then gates[instance] else nil
	if gate then
		gates[gate.model] = nil
		gate.collider:Destroy()
	end
end

-- Whether anyone stands in the gap (a gate never shuts on a body).
local function blocked(gate: Gate): boolean
	overlap.FilterDescendantsInstances = { gate.model }
	for _, part in Workspace:GetPartBoundsInBox(gate.collider.CFrame, gate.collider.Size, overlap) do
		local model = part:FindFirstAncestorOfClass("Model")
		if model and model:FindFirstChildOfClass("Humanoid") then
			return true
		end
	end
	return false
end

local function onSwing(player: Player, payload: Types.GateSwing)
	local gate = gates[payload.gate]
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if gate == nil or humanoid == nil or humanoid.Health <= 0 or root == nil or not root:IsA("BasePart") then
		return
	end
	if (root.Position - gate.collider.Position).Magnitude > GATE.reach + GATE.reachSlack then
		return
	end
	local now = os.clock()
	if now - gate.swungAt < GATE.cooldown then
		return -- still swinging from the last ask
	end
	if payload.open == isOpen(gate.model) or (not payload.open and blocked(gate)) then
		return
	end
	gate.swungAt = now
	gate.model:SetAttribute("Open", payload.open)
	show(gate)
end

function GateService.init()
	Net.GateSwing:onServer(function(payload: unknown): Types.GateSwing?
		local fields = Guard.table(payload, 2)
		if fields == nil then
			return nil
		end
		local gate = Guard.instance(fields.gate, "Model")
		local open = Guard.boolean(fields.open)
		if gate == nil or not gate:IsA("Model") or open == nil then
			return nil
		end
		return { gate = gate, open = open }
	end, onSwing)
end

function GateService.start()
	CollectionService:GetInstanceAddedSignal(Interact.GATE_TAG):Connect(attach)
	CollectionService:GetInstanceRemovedSignal(Interact.GATE_TAG):Connect(detach)
	for _, gate in CollectionService:GetTagged(Interact.GATE_TAG) do
		attach(gate)
	end
end

return GateService
