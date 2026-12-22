--!strict
-- Plays creature animations on skinned meshes. Clips are baked from Blender
-- (Shared/Animations/<creature id>) as per-bone deformations in Blender
-- armature space. Each creature fits the mapping from that space into its
-- mesh's space from the rest bone positions, so playback doesn't depend on how
-- the importer oriented bones, and needs no uploaded animation assets.
-- Locomotion follows the creature's speed, unless the server holds a looped
-- pose (Pose attribute, e.g. the Skyharrow's Perch); one-shot clips (attack,
-- howl, hit, death) start when the server changes ActionClip/ActionAt.
-- Bone transforms are local to each client, so this runs only on clients.

local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local CombatConfig = require(Shared.Config.Combat)
local Creatures = require(Shared.Config.Creatures)
local HitStopController = require(script.Parent.HitStopController)

type Clip = { fps: number, frames: number, looped: boolean, data: { number } }
type ClipSet = { bones: { string }, rest: { [string]: Vector3 }, clips: { [string]: Clip } }
type Playback = { clip: Clip, time: number, rate: number }

type Rig = {
	model: Model,
	root: BasePart,
	clips: ClipSet,
	bones: { Bone },
	parents: { number? },
	restLocal: { CFrame },
	restWorld: { CFrame }, -- mesh space
	posed: { CFrame },
	map: CFrame, -- Blender armature space -> mesh space (rotation + translation)
	scale: number,
	current: Playback,
	previous: Playback?,
	fade: number, -- 0..1 progress of the crossfade from previous to current
	action: string?, -- one-shot clip name, nil while on locomotion
	dead: boolean,
	walkReference: number, -- studs/s the Walk clip is played at rate 1
	runReference: number,
}

local ANIMATE_DISTANCE = 250
local FADE_TIME = 0.15
local DEATH_CLIPS = { DeathSide = true, DeathForward = true }

local rigs: { [Model]: Rig } = {}

local CreatureAnimator = { priority = 85 }

local function sample(clip: Clip, time: number, boneIndex: number, boneCount: number): CFrame
	local position = time * clip.fps
	local last = clip.frames - 1
	local frameA: number, alpha: number
	if clip.looped then
		position %= last
		frameA = math.floor(position)
		alpha = position - frameA
	else
		position = math.clamp(position, 0, last)
		frameA = math.min(math.floor(position), last - 1)
		alpha = position - frameA
	end
	local function at(frame: number): CFrame
		local base = (frame * boneCount + boneIndex - 1) * 7
		local d = clip.data
		return CFrame.new(
			d[base + 1],
			d[base + 2],
			d[base + 3],
			d[base + 4],
			d[base + 5],
			d[base + 6],
			d[base + 7]
		)
	end
	return at(frameA):Lerp(at(math.min(frameA + 1, last)), alpha)
end

-- Fits mesh-space rest positions to Blender rest heads from three well-spread bones (any
-- skeleton): the first bone, the one farthest from it, and the one farthest off that line.
local function fitMapping(set: ClipSet, restWorld: { [string]: Vector3 }): (CFrame, number)
	local rest = set.rest
	local names = {}
	for _, name in set.bones do
		if name ~= "Root" and rest[name] and restWorld[name] then
			table.insert(names, name)
		end
	end
	local a = names[1]
	local b, far = a, 0
	for _, name in names do
		local distance = (rest[name] - rest[a]).Magnitude
		if distance > far then
			b, far = name, distance
		end
	end
	local axis = (rest[b] - rest[a]).Unit
	local c, off = a, 0
	for _, name in names do
		local v = rest[name] - rest[a]
		local distance = (v - axis * v:Dot(axis)).Magnitude
		if distance > off then
			c, off = name, distance
		end
	end
	local function basis(p1: Vector3, p2: Vector3, p3: Vector3): CFrame
		local forward = (p2 - p1).Unit
		local up = forward:Cross((p3 - p1).Unit).Unit
		local lateral = up:Cross(forward).Unit
		return CFrame.fromMatrix(Vector3.zero, forward, lateral, up)
	end
	local blender = basis(rest[a], rest[b], rest[c])
	local mesh = basis(restWorld[a], restWorld[b], restWorld[c])
	local rotation = mesh * blender:Inverse()
	local scale = (restWorld[b] - restWorld[a]).Magnitude / (rest[b] - rest[a]).Magnitude
	local translation = restWorld[a] - rotation:VectorToWorldSpace(rest[a] * scale)
	return CFrame.new(translation) * rotation, scale
end

local function build(model: Model): Rig?
	local creatureId = model:GetAttribute("Creature")
	local animations = Shared:FindFirstChild("Animations")
	local module = animations and type(creatureId) == "string" and animations:FindFirstChild(creatureId)
	local root = model:FindFirstChild("HumanoidRootPart") :: BasePart?
	if module == nil or root == nil or not module:IsA("ModuleScript") then
		return nil
	end
	local set = (require :: any)(module) :: ClipSet

	local bonesByName: { [string]: Bone } = {}
	for _, descendant in model:GetDescendants() do
		if descendant:IsA("Bone") then
			bonesByName[descendant.Name] = descendant
		end
	end

	local bones, parents, restLocal, restWorld = {}, {}, {}, {}
	local indexOf: { [string]: number } = {}
	local restByName: { [string]: Vector3 } = {}
	for index, name in set.bones do
		local bone = bonesByName[name]
		if not bone then
			return nil -- greybox body, or an import that doesn't match the clips
		end
		local parent = bone.Parent
		local parentIndex = if parent and parent:IsA("Bone") then indexOf[parent.Name] else nil
		bones[index] = bone
		parents[index] = parentIndex
		restLocal[index] = bone.CFrame
		restWorld[index] = (if parentIndex then restWorld[parentIndex] else CFrame.identity) * bone.CFrame
		indexOf[name] = index
		restByName[name] = restWorld[index].Position
	end

	local map, scale = fitMapping(set, restByName)
	local idle = set.clips.Idle
	local def = Creatures.get(creatureId :: string)
	return {
		model = model,
		root = root,
		clips = set,
		bones = bones,
		parents = parents,
		restLocal = restLocal,
		restWorld = restWorld,
		posed = table.clone(restWorld),
		map = map,
		scale = scale,
		current = { clip = idle, time = 0, rate = 1 },
		previous = nil,
		fade = 1,
		action = nil,
		dead = false,
		walkReference = if def then def.walkSpeed else 9,
		runReference = if def then def.runSpeed * 0.9 else 22,
	}
end

local function play(rig: Rig, name: string, rate: number, restart: boolean)
	local clip = rig.clips.clips[name]
	if clip == nil then
		return
	end
	if rig.current.clip == clip and not restart then
		rig.current.rate = rate
		return
	end
	rig.previous = rig.current
	rig.current = { clip = clip, time = 0, rate = rate }
	rig.fade = 0
end

local function startAction(rig: Rig)
	local name = rig.model:GetAttribute("ActionClip")
	if type(name) ~= "string" or rig.clips.clips[name] == nil or rig.dead then
		return
	end
	rig.action = name
	rig.dead = DEATH_CLIPS[name] == true
	play(rig, name, 1, true)
end

local function chooseLocomotion(rig: Rig)
	local pose = rig.model:GetAttribute("Pose")
	if type(pose) == "string" and rig.clips.clips[pose] then
		play(rig, pose, 1, false)
		return
	end
	local velocity = rig.root.AssemblyLinearVelocity
	local speed = Vector3.new(velocity.X, 0, velocity.Z).Magnitude
	local runThreshold = (rig.walkReference + rig.runReference) / 2
	if speed < 1 then
		play(rig, "Idle", 1, false)
	elseif speed < runThreshold then
		play(rig, "Walk", math.max(0.6, speed / rig.walkReference), false)
	else
		play(rig, "Run", speed / rig.runReference, false)
	end
end

local function step(rig: Rig, dt: number)
	local current = rig.current
	current.time += dt * current.rate
	if rig.action then
		local clip = current.clip
		local finished = not clip.looped and current.time * clip.fps >= clip.frames - 1
		if finished and not rig.dead then
			rig.action = nil
		end
	end
	if rig.action == nil then
		chooseLocomotion(rig)
	end

	local previous = rig.previous
	if previous then
		previous.time += dt * previous.rate
		rig.fade = math.min(1, rig.fade + dt / FADE_TIME)
		if rig.fade >= 1 then
			rig.previous = nil
			previous = nil
		end
	end

	local count = #rig.bones
	local inverseMap = rig.map:Inverse()
	for index, bone in rig.bones do
		local delta = sample(rig.current.clip, rig.current.time, index, count)
		if previous then
			delta = sample(previous.clip, previous.time, index, count):Lerp(delta, rig.fade)
		end
		local scaled = CFrame.new(delta.Position * rig.scale) * delta.Rotation
		local world = rig.map * scaled * inverseMap * rig.restWorld[index]
		local parentIndex = rig.parents[index]
		local parentPosed = if parentIndex then rig.posed[parentIndex] else CFrame.identity
		rig.posed[index] = world
		bone.Transform = (parentPosed * rig.restLocal[index]):Inverse() * world
	end
end

local function track(instance: Instance)
	if not instance:IsA("Model") or rigs[instance] or instance:GetAttribute("Creature") == nil then
		return
	end
	task.spawn(function()
		instance:WaitForChild("HumanoidRootPart", 10)
		task.wait() -- the rest of the model arrives in the same replication batch
		local rig = build(instance)
		if rig and instance.Parent then
			rigs[instance] = rig
			instance:GetAttributeChangedSignal("ActionAt"):Connect(function()
				startAction(rig)
			end)
		end
	end)
end

function CreatureAnimator.start()
	local tag = CombatConfig.CREATURE_RIG_TAG
	CollectionService:GetInstanceAddedSignal(tag):Connect(track)
	CollectionService:GetInstanceRemovedSignal(tag):Connect(function(instance: Instance)
		if instance:IsA("Model") then
			rigs[instance] = nil
		end
	end)
	for _, instance in CollectionService:GetTagged(tag) do
		track(instance)
	end

	local function profiledCreatureAnimator(dt: number)
		local camera = Workspace.CurrentCamera
		local origin = if camera then camera.CFrame.Position else Vector3.zero
		for model, rig in rigs do
			if model.Parent == nil then
				rigs[model] = nil
			elseif (rig.root.Position - origin).Magnitude <= ANIMATE_DISTANCE then
				step(rig, if HitStopController.frozen(model) then dt * HitStopController.HOLD_SPEED else dt)
			end
		end
	end
	RunService.PreSimulation:Connect(function(dt: number)
		debug.profilebegin("AG_CreatureAnimator")
		profiledCreatureAnimator(dt)
		debug.profileend()
	end)
end

return CreatureAnimator
