--!strict
-- Blocking and parrying hand-to-hand hits (Config/Guard). A player raises their guard with
-- the knife out or bare-handed (Net.Guard); the first moments of the guard are a parry. Every
-- hit goes through GuardService.resolve from CombatService.damage, which turns it aside, cuts
-- it down and wears the guard, or lets it through. State shows on the character as attributes
-- so every client can pose and draw it: Blocking, Posture (0..1 worn) and StunnedUntil
-- (server time).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Signal = require(ReplicatedStorage.Packages.Signal)

local Shared = ReplicatedStorage.Shared
local Net = require(Shared.Net)
local Guard = require(Shared.Config.Guard)
local Weapons = require(Shared.Config.Weapons)
local Melee = require(Shared.Config.Melee)

type State = {
	blocking: boolean,
	pressedAt: number, -- when the guard last went up (os.clock)
	parryUntil: number, -- the parry window's end
	posture: number, -- worn, 0..POSTURE_MAX
	wornAt: number, -- when a hit last wore it
	stunnedUntil: number,
	dodgeUntil: number, -- hand-to-hand hits pass through until then (the roll)
	dodgedAt: number,
}

local states: { [Model]: State } = setmetatable({}, { __mode = "k" }) :: any

local GuardService = {
	priority = 18,
	-- Fires (defender: Model, attacker: Model?) when a hit is parried, so the attacker can reel.
	Parried = Signal.new(),
}

local function stateOf(model: Model): State
	local state = states[model]
	if state == nil then
		state = {
			blocking = false,
			pressedAt = -math.huge,
			parryUntil = 0,
			posture = 0,
			wornAt = 0,
			stunnedUntil = 0,
			dodgeUntil = 0,
			dodgedAt = -math.huge,
		}
		states[model] = state
	end
	return state
end

local function publish(model: Model, state: State)
	model:SetAttribute("Blocking", if state.blocking then true else nil)
	model:SetAttribute("Posture", if state.posture > 0 then state.posture / Guard.POSTURE_MAX else nil)
end

local function event(model: Model, kind: string)
	local root = model:FindFirstChild("HumanoidRootPart") :: BasePart?
	if root then
		Net.GuardEvent:fireAll({
			model = model,
			kind = kind,
			position = root.Position + root.CFrame.LookVector * 1.2 + Vector3.yAxis * 1.4,
		})
	end
end

-- Whether this hit is hand to hand (the only kind a guard stops).
function GuardService.isMelee(weaponId: string): boolean
	if Guard.MELEE_IDS[weaponId] then
		return true
	end
	local def = Weapons.get(weaponId)
	if def and def.melee then
		return true
	end
	for _, suffix in Guard.MELEE_SUFFIXES do
		if string.sub(weaponId, -#suffix) == suffix then
			return true
		end
	end
	return false
end

-- Reels a combatant: no attacks and slow until it wears off. Overlapping stuns don't stack.
function GuardService.stun(model: Model, seconds: number)
	local state = stateOf(model)
	local now = os.clock()
	state.stunnedUntil = math.max(state.stunnedUntil, now + seconds)
	state.blocking = false
	model:SetAttribute("StunnedUntil", Workspace:GetServerTimeNow() + (state.stunnedUntil - now))
	publish(model, state)
end

function GuardService.isStunned(model: Model): boolean
	local state = states[model]
	return state ~= nil and os.clock() < state.stunnedUntil
end

function GuardService.isBlocking(model: Model): boolean
	local state = states[model]
	return state ~= nil and state.blocking
end

-- Runs every hit through the victim's guard. Returns what reaches them and what happened:
-- "Parried" (nothing does), "Blocked", "Broken" (the guard gave), or nil (it wasn't stopped).
function GuardService.resolve(
	victim: Model,
	attacker: Model?,
	amount: number,
	weaponId: string
): (number, string?)
	local state = states[victim]
	if state == nil or not GuardService.isMelee(weaponId) then
		return amount, nil
	end
	local now = os.clock()
	-- mid-roll: the cut passes through
	if now < state.dodgeUntil then
		event(victim, "Dodged")
		return 0, "Dodged"
	end
	if not state.blocking then
		return amount, nil
	end
	-- a heavy blow (the red tell) goes straight through a guard
	if attacker and attacker:GetAttribute("Unblockable") == true then
		return amount, nil
	end
	if now < state.stunnedUntil then
		return amount, nil
	end
	-- only from in front
	local root = victim:FindFirstChild("HumanoidRootPart") :: BasePart?
	local from = if attacker then attacker:FindFirstChild("HumanoidRootPart") :: BasePart? else nil
	if root and from then
		local toAttacker = (from.Position - root.Position) * Vector3.new(1, 0, 1)
		if toAttacker.Magnitude > 0.1 and root.CFrame.LookVector:Dot(toAttacker.Unit) < Guard.FRONT_DOT then
			return amount, nil
		end
	end
	-- a critical attack can't be parried, and a guard pays heavily for blocking one
	local crit = attacker ~= nil and attacker:GetAttribute("CritHit") == true
	if now <= state.parryUntil and not crit then
		state.parryUntil = 0
		state.posture = math.max(0, state.posture - Guard.PARRY_POSTURE)
		publish(victim, state)
		if attacker then
			GuardService.stun(attacker, Guard.PARRY_STUN)
		end
		event(victim, "Parried")
		GuardService.Parried:Fire(victim, attacker)
		return 0, "Parried"
	end
	local weapon = if attacker then attacker:GetAttribute("Weapon") else nil
	local critPosture = Melee.setFor(if type(weapon) == "string" then weapon else nil).crit.posture
	state.posture += amount * Guard.POSTURE_PER_DAMAGE * (if crit then critPosture else 1)
	state.wornAt = now
	if state.posture >= Guard.POSTURE_MAX then
		state.posture = 0
		GuardService.stun(victim, Guard.BREAK_STUN)
		event(victim, "Broken")
		return amount * Guard.BREAK_TAKES, "Broken"
	end
	publish(victim, state)
	event(victim, "Blocked")
	return amount * Guard.BLOCK_TAKES, "Blocked"
end

-- A player may guard with the knife out or with nothing in hand; never behind a gun.
local function canGuard(character: Model): boolean
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	if humanoid == nil or humanoid.Health <= 0 then
		return false
	end
	local tool = character:FindFirstChildOfClass("Tool")
	if tool == nil then
		return true
	end
	local def = Weapons.get(tool.Name)
	return def ~= nil and def.melee == true
end

-- The roll (MovementController): a moment where hand-to-hand hits pass through. Everyone sees
-- the dodge's wind ring from DodgeAt.
local function onDodge(player: Player)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if character == nil or humanoid == nil or humanoid.Health <= 0 then
		return
	end
	local state = stateOf(character)
	local now = os.clock()
	if now < state.stunnedUntil or now - state.dodgedAt < Guard.DODGE_COOLDOWN then
		return
	end
	state.dodgedAt = now
	state.dodgeUntil = now + Guard.DODGE_IFRAMES
	state.blocking = false
	state.parryUntil = 0
	publish(character, state)
	character:SetAttribute("DodgeAt", Workspace:GetServerTimeNow())
end

-- Raises (true) or lowers (false) a rig's guard; the first moments of a raise parry. Players
-- reach it through Net.Guard; the QA hook raises an enemy's to test parrying (DevQaService).
function GuardService.setGuard(model: Model, raised: boolean)
	local state = stateOf(model)
	local now = os.clock()
	if raised then
		if state.blocking or now < state.stunnedUntil or not canGuard(model) then
			return
		end
		state.blocking = true
		if now - state.pressedAt >= Guard.PARRY_COOLDOWN then
			state.parryUntil = now + Guard.PARRY_WINDOW
		end
		state.pressedAt = now
	else
		state.blocking = false
		state.parryUntil = 0
	end
	publish(model, state)
end

local function onGuard(player: Player, raised: boolean)
	local character = player.Character
	if character then
		GuardService.setGuard(character, raised)
	end
end

function GuardService.init()
	Net.Guard:onServer(function(payload: unknown): boolean?
		return if type(payload) == "boolean" then payload else nil
	end, onGuard)
	Net.Dodge:onServer(function(payload: unknown): boolean?
		return if payload == true then true else nil
	end, onDodge)
end

function GuardService.start()
	-- posture comes back once the guard has been left alone; a gun drawn drops the guard
	local function profiledGuard(dt: number)
		local now = os.clock()
		for model, state in states do
			if model.Parent == nil then
				states[model] = nil
				continue
			end
			local changed = false
			if state.blocking and Players:GetPlayerFromCharacter(model) and not canGuard(model) then
				state.blocking = false
				state.parryUntil = 0
				changed = true
			end
			if state.posture > 0 and now - state.wornAt >= Guard.REGEN_DELAY then
				state.posture = math.max(0, state.posture - Guard.REGEN_PER_SECOND * dt)
				changed = true
			end
			if state.stunnedUntil > 0 and now >= state.stunnedUntil then
				state.stunnedUntil = 0
				model:SetAttribute("StunnedUntil", nil)
			end
			if changed then
				publish(model, state)
			end
		end
	end
	RunService.Heartbeat:Connect(function(dt: number)
		debug.profilebegin("AG_Guard")
		profiledGuard(dt)
		debug.profileend()
	end)
end

return GuardService
