--!strict
-- The body at work on a hold-F prompt: walk up to where the hands reach, turn to it, and play the
-- interaction's clip (Config/Clips INTERACT and searchClip; ClipController.playInteract) with the
-- right hand drawn onto the handle, the drawer or the item (IKControl) while the clip has it there
-- (Config/Interact MARKS). A search or a pack plays into its hold and stops if the hold is let go;
-- a pickup and a gate act on the clip's own marker (Grab, Contact), so the item leaves the ground
-- and the leaf moves when the hand gets there. An action asked for always goes, even if the clip is
-- cut short (another prompt, a step away, the thing gone); only death drops it. With no clip
-- uploaded the prompt works as before: no walk, and the action at once.

local Players = game:GetService("Players")
local ProximityPromptService = game:GetService("ProximityPromptService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Net = require(Shared.Net)
local Clips = require(Shared.Config.Clips)
local Interact = require(Shared.Config.Interact)
local Mover = require(Shared.Util.Mover)
local SearchReach = require(Shared.Util.SearchReach)
local ClipController = require(script.Parent.ClipController)
local MovementController = require(script.Parent.MovementController)
local MoverController = require(script.Parent.MoverController)

type Session = {
	token: number,
	prompt: ProximityPrompt?,
	clip: string,
	track: AnimationTrack?,
	handle: () -> Vector3?,
	triggered: boolean,
	heldAt: number,
	humanoid: Humanoid,
	root: BasePart,
	pending: (() -> ())?, -- the action, until it has gone
	startedAt: Vector3?, -- where the root was as the clip started
}

-- A hold this close to its HoldDuration counts as done: Roblox fires PromptButtonHoldEnded just
-- before PromptTriggered when a hold completes, so the end of a full hold isn't a let-go.
local HOLD_SLACK = 0.05
-- Humanoid:MoveTo stops and fires MoveToFinished this far short of its target (measured in a
-- playtest at WalkSpeed 12: 0.80-0.93 studs over walks of 2.9 to 13 studs).
local MOVE_TO_SHORT = 0.9

local player = Players.LocalPlayer
local current: Session? = nil
local tokens = 0
local ik: IKControl? = nil
local ikTarget: Attachment? = nil

local InteractController = { priority = 40 }

local function rig(): (Humanoid?, BasePart?)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if humanoid == nil or humanoid.Health <= 0 or root == nil or not root:IsA("BasePart") then
		return nil, nil
	end
	return humanoid, root
end

-- The right arm's reach for the handle, made once per character.
local function handIk(humanoid: Humanoid): IKControl?
	local character = humanoid.Parent
	if ik and ik.Parent == humanoid then
		local chain = ik.ChainRoot
		local effector = ik.EndEffector
		if chain and chain.Parent == character and effector and effector.Parent == character then
			return ik
		end
		ik:Destroy() -- an arm part was swapped (an outfit change)
		ik = nil
	end
	local upper = character and character:FindFirstChild("RightUpperArm")
	local hand = character and character:FindFirstChild("RightHand")
	if upper == nil or hand == nil then
		return nil
	end
	local target: Attachment = ikTarget or Instance.new("Attachment")
	if target.Parent == nil then
		target.Name = "AG_InteractTarget"
		target.Parent = Workspace.Terrain
		ikTarget = target
	end
	local control = Instance.new("IKControl")
	control.Name = "AG_InteractHand"
	control.Type = Enum.IKControlType.Position
	control.ChainRoot = upper
	control.EndEffector = hand
	control.Target = target
	control.Weight = 0
	control.Enabled = false
	control.Parent = humanoid
	ik = control
	return control
end

local function release()
	if ik and ik.Enabled then
		ik.Weight = 0
		ik.Enabled = false
	end
end

-- Ends a session: the hand off, the clip stopped if it was cut short, and its action sent if the
-- clip never got to it.
local function finish(session: Session, stopClip: boolean)
	if current ~= session then
		return
	end
	current = nil
	release()
	MovementController.holdFacing(Vector3.zAxis, 0)
	if stopClip then
		ClipController.stopInteract(session.clip)
	end
	local act = session.pending
	session.pending = nil
	if act then
		act()
	end
end

-- Walks up to `stand` (unless already within Interact.ARRIVED), giving up after
-- Interact.APPROACH_MAX or when the session is replaced. Returns whether this session is still the
-- one running.
local function approach(session: Session, humanoid: Humanoid, root: BasePart, stand: Vector3): boolean
	local target = Vector3.new(stand.X, root.Position.Y, stand.Z)
	local away = target - root.Position
	local start = Vector3.new(away.X, 0, away.Z)
	if start.Magnitude <= Interact.ARRIVED then
		return current == session
	end
	local startedAt = os.clock()
	local finished = false
	local connection = humanoid.MoveToFinished:Connect(function()
		finished = true
	end)
	-- MoveTo counts itself there MOVE_TO_SHORT early, so it is aimed that far past the stand
	humanoid:MoveTo(target + start.Unit * MOVE_TO_SHORT)
	-- wait for the stop itself (the humanoid halts in one frame), so the clip starts from standing
	while current == session and not finished and os.clock() - startedAt < Interact.APPROACH_MAX do
		task.wait()
	end
	connection:Disconnect()
	if current ~= session then
		return false -- a newer session owns the walk now: leave it alone
	end
	if not finished and humanoid.Parent then
		humanoid:MoveTo(root.Position) -- gave up short of it: stop here
	end
	return true
end

-- Where to stand for a thing at `at`: `distance` out from it toward the character.
local function standOff(at: Vector3, root: BasePart, distance: number, along: Vector3?): Vector3
	local away = root.Position - at
	local out = if along then along * (if away:Dot(along) < 0 then -1 else 1) else away
	local flat = Vector3.new(out.X, 0, out.Z)
	if flat.Magnitude < 1e-3 then
		return root.Position
	end
	return at + flat.Unit * distance
end

-- Runs one interaction: the walk, the turn, the clip over `seconds` (or at its own speed), the
-- hand on the handle, and `act` when the clip's action marker passes.
local function run(
	prompt: ProximityPrompt?,
	clip: string,
	stand: Vector3,
	handle: () -> Vector3?,
	seconds: number?,
	act: (() -> ())?,
	toward: Vector3?
): Session?
	local humanoid, root = rig()
	local marks = Interact.MARKS[clip]
	if humanoid == nil or root == nil or marks == nil or Clips.BODY[clip] == "" then
		if act then
			act() -- no clip yet: the prompt works as it always has
		end
		return nil
	end
	local previous = current
	if previous then
		finish(previous, true) -- its action, if it had one still to go, goes now
	end
	tokens += 1
	local session: Session = {
		token = tokens,
		prompt = prompt,
		clip = clip,
		track = nil,
		handle = handle,
		triggered = false,
		heldAt = os.clock(),
		humanoid = humanoid,
		root = root,
		pending = act,
		startedAt = nil,
	}
	current = session
	local startedAt = session.heldAt
	task.spawn(function()
		if not approach(session, humanoid, root, stand) then
			return
		end
		-- faced square to the thing (`toward`), or to the handle
		local point = toward or handle()
		MovementController.holdFacing((point or stand) - root.Position, marks.length * Interact.MAX_SPEEDUP)
		MovementController.suppressSprint(marks.length)
		local fit = if seconds
			then math.max(seconds - (os.clock() - startedAt), marks.length / Interact.MAX_SPEEDUP)
			else nil
		local track = ClipController.playInteract(clip, fit)
		session.track = track
		session.startedAt = root.Position
		if act then
			local function once()
				local pending = session.pending
				if pending and current == session then
					session.pending = nil
					pending()
				end
			end
			if track and marks.marker then
				local connection = track:GetMarkerReachedSignal(marks.marker):Connect(once)
				task.delay((marks.act or 0) * Interact.MAX_SPEEDUP + 0.2, function()
					connection:Disconnect()
					once() -- the marker never came (the clip still loading)
				end)
			else
				once()
			end
		end
		if track then
			-- an Ended from the track's last play (deferred signals) can arrive after this one began
			repeat
				track.Ended:Wait()
			until current ~= session or not track.IsPlaying
		end
		finish(session, false)
	end)
	return session
end

-- Each frame: the hand drawn onto the handle while the clip has it there.
local function stepHand()
	local session = current
	local track = session and session.track
	if session == nil or track == nil or not track.IsPlaying then
		release()
		return
	end
	local prompt = session.prompt
	local startedAt = session.startedAt
	local moved = startedAt and session.root.Position - startedAt
	if
		(prompt and prompt.Parent == nil) -- the thing is gone (someone else opened the pack)
		or (moved and Vector3.new(moved.X, 0, moved.Z).Magnitude > Interact.LEAVE)
	then
		finish(session, true)
		return
	end
	local marks = Interact.MARKS[session.clip]
	local point = session.handle()
	local control = if session.humanoid.Health > 0 then handIk(session.humanoid) else nil
	if control == nil or marks == nil or point == nil or ikTarget == nil then
		release()
		return
	end
	local t = track.TimePosition
	local ease = Interact.IK_EASE
	local weight = math.clamp(math.min((t - marks.from + ease) / ease, (marks.to + ease - t) / ease), 0, 1)
	ikTarget.WorldPosition = point
	control.Weight = weight
	control.Enabled = weight > 0
end

-- A searched thing: the clip by its shape, the stand out from its face, and the right hand on the
-- point of it the clip reaches for (Util/SearchReach; a tall door's edge on the right hand's side).
local function search(prompt: ProximityPrompt, spot: BasePart)
	local _, root = rig()
	local humanoid = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
	if root == nil or humanoid == nil then
		return
	end
	local feet = root.Position.Y - root.Size.Y / 2 - humanoid.HipHeight
	local clip = Clips.searchClip(spot.Position.Y - feet, spot.Size.Y)
	local reach = Interact.SEARCH[clip]
	local stand = standOff(spot.Position, root, reach.stand, spot.CFrame.LookVector)
	local function handle(): Vector3?
		return SearchReach.hand(spot.CFrame, spot.Size, feet, root.CFrame.RightVector, reach)
	end
	-- square to the face, not to the hand's point (a tall door's handle is off to the right)
	run(prompt, clip, stand, handle, prompt.HoldDuration, nil, spot.Position)
end

local function pack(prompt: ProximityPrompt, anchor: BasePart)
	local _, root = rig()
	if root == nil then
		return
	end
	local stand = standOff(anchor.Position, root, Interact.STAND.pack, nil)
	local clip = Clips.INTERACT.pack
	local marks = Interact.MARKS[clip]
	local session: Session? = nil
	-- the hand runs along the zip as the clip pulls it (its Contact to Release, read off the track)
	session = run(prompt, clip, stand, function()
		local track = session and session.track
		local progress = if track and marks
			then (track.TimePosition - marks.from) / (marks.to - marks.from)
			else 0
		return SearchReach.zip(anchor.Position, root.CFrame.RightVector, progress)
	end, prompt.HoldDuration, nil)
end

local function gate(prompt: ProximityPrompt, model: Model)
	local _, root = rig()
	local at = MoverController.gateHandle(model)
	if root == nil or at == nil then
		return
	end
	local open = not MoverController.gateOpen(model)
	local square = standOff(at, root, Interact.STAND.gate, model:GetPivot().LookVector)
	local stand, toward = Mover.handStand(square, at, Interact.GATE.handSide)
	-- pushed or pulled by where its handle goes from here: away from the body it is pushed, toward it
	-- pulled to, whichever way it is opening or shutting
	local after = MoverController.gateHandle(model, if open then 0 else Interact.GATE.shutTurn)
	local pushes = after ~= nil and Mover.pushes(stand, at, after)
	run(
		prompt,
		Clips.INTERACT[if pushes then "push" else "pull"],
		stand,
		function()
			return MoverController.gateHandle(model)
		end,
		nil,
		function()
			MoverController.swingGate(model, open)
			Net.GateSwing:fireServer({ gate = model, open = open })
		end,
		toward
	)
end

-- A loot pickup (LootController): the hand goes down for it and `take` asks for it as the hand
-- closes (the clip's Grab marker).
function InteractController.pickup(part: BasePart, take: () -> ())
	local _, root = rig()
	if root == nil then
		take()
		return
	end
	local stand = standOff(part.Position, root, Interact.STAND.pickup, nil)
	run(nil, Clips.INTERACT.pickup, stand, function()
		return if part.Parent then part.Position else nil
	end, nil, take)
end

local function kindOf(prompt: ProximityPrompt): string?
	local parent = prompt.Parent
	if prompt:GetAttribute("Interact") == "gate" then
		return "gate"
	elseif prompt.ActionText == "Search" and parent and parent:IsA("BasePart") then
		return "search"
	elseif parent and parent:IsA("BasePart") and parent.Parent and parent.Parent.Name == "DeathPack" then
		return "pack"
	end
	return nil
end

function InteractController.start()
	ProximityPromptService.PromptButtonHoldBegan:Connect(function(prompt: ProximityPrompt)
		local kind = kindOf(prompt)
		local parent = prompt.Parent
		if parent == nil or not parent:IsA("BasePart") then
			return
		end
		if kind == "search" then
			search(prompt, parent)
		elseif kind == "pack" then
			pack(prompt, parent)
		end
	end)
	ProximityPromptService.PromptButtonHoldEnded:Connect(function(prompt: ProximityPrompt)
		local session = current
		if
			session
			and session.prompt == prompt
			and not session.triggered
			and os.clock() - session.heldAt < prompt.HoldDuration - HOLD_SLACK
		then
			finish(session, true) -- let go before the hold was through
		end
	end)
	ProximityPromptService.PromptTriggered:Connect(function(prompt: ProximityPrompt)
		local session = current
		if session and session.prompt == prompt then
			session.triggered = true
		end
		if kindOf(prompt) == "gate" then
			local link = prompt.Parent and prompt.Parent:FindFirstChild("Gate")
			local model = if link and link:IsA("ObjectValue") then link.Value else nil
			if model and model:IsA("Model") then
				gate(prompt, model)
			end
		end
	end)
	RunService.RenderStepped:Connect(function()
		if current == nil and (ik == nil or not ik.Enabled) then
			return
		end
		debug.profilebegin("AG_Interact")
		stepHand()
		debug.profileend()
	end)
	player.CharacterAdded:Connect(function()
		local session = current
		if session then
			session.pending = nil -- died: nothing more is asked for
			finish(session, false)
		end
		ik = nil
	end)
end

return InteractController
