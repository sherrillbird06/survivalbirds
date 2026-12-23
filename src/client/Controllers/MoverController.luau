--!strict
-- Swings what opens and shuts on this client: the tagged gates (Config/Interact GATE_TAG). The
-- server owns each gate's Open attribute and its collider (GateService); here the leaf turns about
-- its post to match, eased over the hand's time on it. The player whose hand is on the leaf starts
-- the swing at once (swingGate, from InteractController at the clip's Contact marker) and the
-- server's answer carries on from wherever the leaf is; if the server refused, the leaf turns back
-- to its state once the swing is through. A gate streamed in takes its state at once.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage.Shared
local Interact = require(Shared.Config.Interact)
local Mover = require(Shared.Util.Mover)

local GATE = Interact.GATE

-- Where the hand takes the leaf, in the model's space as built (hanging open 55 degrees): the leaf's
-- free end, along that line from the post.
local HUNG_HANDLE = (function(): Vector3
	local leafEnd = Vector3.new(GATE.colliderAt.X + GATE.colliderSize.X / 2 - GATE.handleInset, 0, 0)
	local open = math.rad(-GATE.shutTurn)
	local reach = leafEnd.X - GATE.hinge.X
	return GATE.hinge + Vector3.new(reach * math.cos(open), GATE.handleHeight, -reach * math.sin(open))
end)()

type Swing = {
	model: Model,
	base: CFrame, -- as built, hanging open (the server never moves it)
	turn: number, -- degrees from base, now
	from: number,
	to: number,
	startedAt: number,
	connections: { RBXScriptConnection },
}

local swings: { [Model]: Swing } = {}
local moving: { [Model]: Swing } = {}

local MoverController = {}

local function targetOf(model: Model): number
	return if model:GetAttribute("Open") == false then GATE.shutTurn else 0
end

local function place(swing: Swing)
	swing.model:PivotTo(Mover.turned(swing.base, GATE.hinge, swing.turn))
end

local function swingTo(swing: Swing, turn: number)
	if math.abs(swing.to - turn) < 1e-3 and moving[swing.model] then
		return -- already on its way there
	end
	swing.from = swing.turn
	swing.to = turn
	swing.startedAt = os.clock()
	moving[swing.model] = swing
end

local function attach(instance: Instance)
	if not instance:IsA("Model") or swings[instance] then
		return
	end
	local model = instance
	local swing: Swing = {
		model = model,
		base = model:GetPivot(),
		turn = 0,
		from = 0,
		to = 0,
		startedAt = 0,
		connections = {},
	}
	swing.turn = targetOf(model)
	swing.to = swing.turn
	place(swing)
	table.insert(
		swing.connections,
		model:GetAttributeChangedSignal("Open"):Connect(function()
			swingTo(swing, targetOf(model))
		end)
	)
	swings[model] = swing
end

local function detach(instance: Instance)
	local swing = if instance:IsA("Model") then swings[instance] else nil
	if swing then
		for _, connection in swing.connections do
			connection:Disconnect()
		end
		swings[swing.model] = nil
		moving[swing.model] = nil
	end
end

local function step()
	local now = os.clock()
	for model, swing in moving do
		local alpha = (now - swing.startedAt) / GATE.swing
		swing.turn = Mover.between(swing.from, swing.to, alpha)
		place(swing)
		if alpha >= 1 then
			moving[model] = nil
		end
	end
end

-- Starts this client's leaf toward open or shut now (the local hand reached it); the server's
-- Open attribute settles it.
function MoverController.swingGate(model: Model, open: boolean)
	local swing = swings[model]
	if swing == nil then
		return
	end
	swingTo(swing, if open then 0 else GATE.shutTurn)
	task.delay(GATE.swing + GATE.settle, function()
		if swings[model] == swing then
			swingTo(swing, targetOf(model)) -- the server's word, if it refused the ask
		end
	end)
end

-- Whether a gate shows open on this client.
function MoverController.gateOpen(model: Model): boolean
	return model:GetAttribute("Open") ~= false
end

-- Where a hand takes the gate: the leaf's free end, at waist height, where it is now (or where it
-- would be at `turn`).
function MoverController.gateHandle(model: Model, turn: number?): Vector3?
	local swing = swings[model]
	if swing == nil then
		return nil
	end
	return Mover.turned(swing.base, GATE.hinge, turn or swing.turn) * HUNG_HANDLE
end

function MoverController.start()
	CollectionService:GetInstanceAddedSignal(Interact.GATE_TAG):Connect(attach)
	CollectionService:GetInstanceRemovedSignal(Interact.GATE_TAG):Connect(detach)
	for _, gate in CollectionService:GetTagged(Interact.GATE_TAG) do
		attach(gate)
	end
	RunService.RenderStepped:Connect(function()
		if next(moving) == nil then
			return
		end
		debug.profilebegin("AG_Mover")
		step()
		debug.profileend()
	end)
end

return MoverController
