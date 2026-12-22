--!strict
-- Server-authoritative gunplay (brief §4.3, milestone 2). Clients raycast locally
-- for responsiveness and report each round; the server checks equip state, fire
-- rate, ammo, origin, range and the claimed hit against its own world state
-- (position tolerance and line of sight), then applies damage and confirms.
-- Weapons are the player's equipped Primary/Sidearm items (InventoryService);
-- loaded rounds are tracked here per item, spare rounds are inventory ammo.
-- Clients only predict ammo and are corrected through AmmoState.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Signal = require(ReplicatedStorage.Packages.Signal)

local Shared = ReplicatedStorage.Shared
local Types = require(Shared.Types)
local Net = require(Shared.Net)
local Guard = require(Shared.Util.Guard)
local Ballistics = require(Shared.Util.Ballistics)
local GearStats = require(Shared.Util.GearStats)
local WeaponModel = require(Shared.Util.WeaponModel)
local Items = require(Shared.Config.Items)
local Weapons = require(Shared.Config.Weapons)
local Holster = require(Shared.Util.Holster)
local CombatConfig = require(Shared.Config.Combat)
local GlassConfig = require(Shared.Config.Glass)
local MeleeConfig = require(Shared.Config.Melee)
local SwingTiming = require(Shared.Util.SwingTiming)

local HitValidation = require(script.HitValidation)
local Upkeep = require(Shared.Config.Upkeep)
local rng = Random.new()
local Rewind = require(script.Rewind)
local CollisionGroups = require(script.Parent.Parent.Util.CollisionGroups)
local GlassService = require(script.Parent.GlassService)
local BlockService = require(script.Parent.BlockService)
local DodgeService = require(script.Parent.DodgeService)
local InventoryService = require(script.Parent.InventoryService)

type WeaponDef = Weapons.WeaponDef
export type Hit = { direction: Vector3, part: BasePart?, power: number }
type CombatState = {
	equipped: WeaponDef?,
	item: Types.ItemInstance?, -- the held weapon item
	slot: number, -- hotbar slot it was drawn from
	tool: Tool?,
	reloading: boolean,
	reloadToken: number, -- bumped to cancel a pending reload
	fireTokens: number,
	fireUpdatedAt: number,
	-- melee (Config/Melee): where the M1 combo is, and the critical attack's timers
	combo: number,
	lastSwingAt: number,
	meleeScale: number, -- the swing being applied's damage share
	swing: SwingTiming.Swing?, -- the last M1 announced (Net.Swing); its one hit is checked against it
	critReadyAt: number,
	critUntil: number,
	-- a gun being put away (its holster clip): kept in hand, unusable, until the token's delay ends
	holstering: boolean,
	holsterToken: number,
}

local MAX_COORDINATE = 100_000

local states: { [Player]: CombatState } = {}
-- Whether one player may hurt another (set by PvpService); nil blocks all PvP.
local playerDamageRule: ((attacker: Player, victim: Player) -> boolean)? = nil

local CombatService = {
	priority = 20,
	-- Fires (victim: Model, killer: Model?, weaponId: string, headshot: boolean).
	Killed = Signal.new(),
	-- Fires (victim: Model, attacker: Model?, damage: number) for every damaging hit.
	Damaged = Signal.new(),
	-- Fires (shooter: Model, origin: Vector3, endPoint: Vector3) for every round fired, for AI hearing.
	ShotHeard = Signal.new(),
	-- Fires (victim: Model, killer: Model?, players: { Player }) after Killed, with every
	-- player who damaged the victim: kill credit for loot and quests.
	Defeated = Signal.new(),
}

-- Players who have damaged each living target, for kill credit.
local contributors: { [Model]: { [Player]: boolean } } = setmetatable({}, { __mode = "k" }) :: any
-- The last round that hit each target, for how its body falls.
local lastHits: { [Model]: Hit } = setmetatable({}, { __mode = "k" }) :: any
-- How much NPC damage each player can still take right now (Config/Combat).
local npcBudget: { [Player]: { tokens: number, at: number } } = setmetatable({}, { __mode = "k" }) :: any

local function aliveCharacter(player: Player): (Model?, Humanoid?)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if character == nil or humanoid == nil or humanoid.Health <= 0 then
		return nil, nil
	end
	return character, humanoid
end

local function reloadTime(player: Player, state: CombatState, def: WeaponDef): number
	local stats = InventoryService.getStats(player)
	local item = state.item
	return if stats and item then GearStats.reloadTime(stats, item, def.reloadTime) else def.reloadTime
end

local function sendAmmo(player: Player, state: CombatState)
	local def = state.equipped
	local item = state.item
	if def == nil or item == nil then
		return
	end
	Net.AmmoState:fireClient(player, {
		weaponId = def.id,
		mag = item.loaded or 0,
		reserve = InventoryService.countAmmo(player, def.caliber),
		reloading = state.reloading,
		reloadTime = if item.jammed then Upkeep.CLEAR_TIME else reloadTime(player, state, def),
		jammed = item.jammed,
		condition = item.condition or 1,
	})
end

-- Where a weapon rides on the body when it isn't in hand, from each class's mount point.
local SLUNG: { [string]: { part: string, offset: CFrame } } = {
	Rifle = {
		part = "UpperTorso",
		offset = CFrame.new(0.3, -0.4, 0.68)
			* CFrame.Angles(0, 0, math.rad(38))
			* CFrame.Angles(math.rad(90), 0, 0),
	},
	Pistol = {
		part = "RightUpperLeg",
		offset = CFrame.new(0.62, -0.05, 0.05) * CFrame.Angles(math.rad(-90), 0, 0),
	},
	-- a melee weapon rides where its set says (Config/Melee: the knife and the machete on the left
	-- hip, the club across the back), in its holster
}

-- Shows every equipped weapon that isn't the one in hand on the body, and a melee weapon's holster
-- whether it's in hand or not. Everyone sees it,
-- since this runs on the server; the first-person view hides it with the rest of the body.
local function updateSlung(player: Player, state: CombatState)
	local character = player.Character
	if character == nil then
		return
	end
	-- only rebuilt when what's worn or in hand changed (this runs on every pack change)
	local key = if state.item then state.item.id else "-"
	for _, slotName in Items.HOTBAR_SLOTS do
		local item = InventoryService.getEquipped(player, slotName)
		key ..= "|" .. (if item then item.id else "")
	end
	local old = character:FindFirstChild("SlungWeapons")
	if old and old:GetAttribute("Key") == key then
		return
	end
	if old then
		old:Destroy()
	end
	local holder = Instance.new("Folder")
	holder.Name = "SlungWeapons"
	holder:SetAttribute("Key", key)
	for _, slotName in Items.HOTBAR_SLOTS do
		local item = InventoryService.getEquipped(player, slotName)
		local template = if item then Items.get(item.itemId) else nil
		local def = if template and template.weaponId then Weapons.get(template.weaponId) else nil
		local mount = if def
			then (if def.melee then MeleeConfig.setFor(def.id).sling else SLUNG[def.class])
			else nil
		local body = if mount then character:FindFirstChild(mount.part) else nil
		if def and mount and body and body:IsA("BasePart") then
			local look = if template then template.model else nil
			if state.item == nil or state.item.id ~= (item :: any).id then
				local model = WeaponModel.build(def, false, look)
				WeaponModel.sling(model, body, mount.offset) -- placed before it's joined (WeaponModel)
				model.Parent = holder
			end
			local holster = if def.melee then WeaponModel.buildHolster(def.id, look) else nil
			if holster then
				WeaponModel.sling(holster, body, mount.offset)
				holster.Parent = holder
			end
		end
	end
	holder.Parent = character
end

local function holster(player: Player, state: CombatState)
	state.reloadToken += 1
	state.reloading = false
	state.holsterToken += 1 -- whatever was being put away is put away now
	state.holstering = false
	state.swing = nil
	if player.Character then
		player.Character:SetAttribute("Reloading", nil)
		player.Character:SetAttribute("Clearing", nil)
		player.Character:SetAttribute("Holstering", nil)
	end
	if state.tool then
		state.tool:Destroy()
		state.tool = nil
	end
	state.equipped = nil
	state.item = nil
	if player.Character then
		player.Character:SetAttribute("Weapon", nil)
		player.Character:SetAttribute("WeaponModel", nil)
	end
end

local function equip(player: Player, slot: number)
	local state = states[player]
	local character, humanoid = aliveCharacter(player)
	if state == nil or character == nil or humanoid == nil then
		return
	end
	local previous = state.item
	local slotName = Items.HOTBAR_SLOTS[slot]
	local item = if slotName then InventoryService.getEquipped(player, slotName) else nil
	local template = if item then Items.get(item.itemId) else nil
	local def = if template and template.weaponId then Weapons.get(template.weaponId) else nil
	local toEmptyHands = item == nil or def == nil or (previous ~= nil and previous.id == item.id)

	-- putting a gun away to empty hands plays its holster clip: the gun stays in hand, unusable,
	-- until it's back where it rides (Util/Holster). Pressing to put it away again changes nothing.
	if toEmptyHands and state.holstering then
		return
	end
	local delay = Holster.delay(if state.equipped then state.equipped.id else nil, toEmptyHands)
	if delay > 0 then
		state.reloadToken += 1
		state.reloading = false
		character:SetAttribute("Reloading", nil)
		character:SetAttribute("Clearing", nil)
		state.holsterToken += 1
		state.holstering = true
		local token = state.holsterToken
		character:SetAttribute("Holstering", delay)
		task.delay(delay, function()
			if state.holsterToken == token then
				holster(player, state)
				updateSlung(player, state)
			end
		end)
		return
	end

	holster(player, state)
	if toEmptyHands or item == nil or def == nil then
		updateSlung(player, state)
		return -- holster slot, empty slot, or pressing the held slot again
	end
	if item.loaded == nil and not def.melee then
		-- first draw of this weapon: load a magazine from inventory ammo
		item.loaded = InventoryService.consumeAmmo(player, def.caliber, def.magSize)
	end

	local tool = WeaponModel.buildTool(def, if template then template.model else nil)
	WeaponModel.placeInHand(character, tool) -- in the hand before it's joined (WeaponModel)
	humanoid:EquipTool(tool)
	WeaponModel.motorGrip(character, tool) -- so authored clips can move the magazine, bolt and slide
	state.tool = tool
	state.equipped = def
	state.item = item
	state.slot = slot
	character:SetAttribute("Weapon", def.id)
	-- the item's own look, for the aim view (ViewmodelController); nil shows the gun's
	character:SetAttribute("WeaponModel", if template then template.model else nil)
	updateSlung(player, state)
	sendAmmo(player, state)
end

-- Token bucket at the weapon's RPM; FIRE_BURST absorbs network jitter.
local function takeFireToken(state: CombatState, def: WeaponDef): boolean
	local now = os.clock()
	state.fireTokens =
		math.min(CombatConfig.FIRE_BURST, state.fireTokens + (now - state.fireUpdatedAt) * def.rpm / 60)
	state.fireUpdatedAt = now
	if state.fireTokens < 1 then
		return false
	end
	state.fireTokens -= 1
	return true
end

local function reject(player: Player, reason: string)
	warn(`[Combat] rejected shot from {player.Name} ({player.UserId}): {reason}`)
end

-- Hit zones (a creature's carapace or weak spot, DamageScale on the part) and
-- whole-body modifiers (DamageTaken on the model, e.g. a crawler caught in light).
function CombatService.hitScale(part: Instance, victim: Model): number
	local zone = part:GetAttribute("DamageScale")
	local body = victim:GetAttribute("DamageTaken")
	return (if type(zone) == "number" then zone else 1) * (if type(body) == "number" then body else 1)
end

-- Whether a player is in the middle of a swing or a critical: no blocking until it's through.
local function midMove(model: Model): boolean
	local owner = Players:GetPlayerFromCharacter(model)
	local state = if owner then states[owner] else nil
	if state == nil then
		return false
	end
	local now = os.clock()
	local def, swing = state.equipped, state.swing
	return now < state.critUntil
		or (def ~= nil and swing ~= nil and now - swing.at < SwingTiming.duration(def.id, 60 / def.rpm))
end

-- Applies damage from any source. Returns whether this hit killed the victim.
function CombatService.damage(
	victim: Model,
	amount: number,
	attacker: Model?,
	weaponId: string,
	headshot: boolean,
	hitPart: BasePart?, -- what it struck, when it was a round
	travel: Vector3? -- which way it was going; toward the victim if not given
): boolean
	local humanoid = victim:FindFirstChildOfClass("Humanoid")
	if humanoid == nil or humanoid.Health <= 0 or victim:FindFirstChildOfClass("ForceField") then
		return false -- dead, or spawn-protected (TakeDamage would ignore it, so armor must too)
	end
	if DodgeService.passes(victim, weaponId) then
		amount = 0 -- mid-roll: the cut passes through
	elseif not midMove(victim) then
		amount = BlockService.through(victim, attacker, amount, weaponId)
	end
	-- gear armor (players) soaks damage before health
	local armor = victim:GetAttribute("Armor")
	local toHealth = amount
	if type(armor) == "number" and armor > 0 then
		local absorbed = math.min(armor, amount)
		victim:SetAttribute("Armor", armor - absorbed)
		toHealth -= absorbed
	end
	local root = victim:FindFirstChild("HumanoidRootPart") :: BasePart?
	local attackerRoot = if attacker then attacker:FindFirstChild("HumanoidRootPart") :: BasePart? else nil
	local direction = travel
	if
		direction == nil
		and root
		and attackerRoot
		and (root.Position - attackerRoot.Position).Magnitude > 0.1
	then
		direction = (root.Position - attackerRoot.Position).Unit
	end
	local power = math.clamp(amount / (humanoid.MaxHealth * CombatConfig.FULL_POWER_SHARE), 0.12, 1)
	if direction then
		lastHits[victim] = { direction = direction, part = hitPart, power = power }
		-- every client flinches the body the same way (PoseController)
		local seq = victim:GetAttribute("HitSeq")
		victim:SetAttribute("HitDir", direction)
		victim:SetAttribute("HitPower", power)
		victim:SetAttribute("HitHead", headshot == true)
		victim:SetAttribute("HitSeq", (if type(seq) == "number" then seq else 0) + 1)
	end
	local victimPlayer = Players:GetPlayerFromCharacter(victim)
	if victimPlayer then
		Net.DamageTaken:fireClient(victimPlayer, {
			power = power,
			from = if attackerRoot
				then attackerRoot.Position
				elseif root and direction then root.Position - direction * 30
				else nil,
		})
	end
	if toHealth > 0 then
		humanoid:TakeDamage(toHealth)
	end
	local killed = humanoid.Health <= 0
	local attackerPlayer = if attacker then Players:GetPlayerFromCharacter(attacker) else nil
	if attackerPlayer then
		local set = contributors[victim]
		if set == nil then
			set = {}
			contributors[victim] = set
		end
		set[attackerPlayer] = true
	end
	CombatService.Damaged:Fire(victim, attacker, amount)
	if killed then
		CombatService.Killed:Fire(victim, attacker, weaponId, headshot)
		local credited = {}
		local set: { [Player]: boolean } = contributors[victim] or {}
		for player in set do
			if player.Parent == Players then
				table.insert(credited, player)
			end
		end
		contributors[victim] = nil
		CombatService.Defeated:Fire(victim, attacker, credited)
	end
	return killed
end

-- The last round that hit `victim`, if any.
function CombatService.lastHit(victim: Model): Hit?
	return lastHits[victim]
end

-- PvpService installs the player-vs-player rules (safe zones, rogue status, Contested Zone).
function CombatService.setPlayerDamageRule(rule: (attacker: Player, victim: Player) -> boolean)
	playerDamageRule = rule
end

-- True when nothing solid (combatants excluded) lies between the two points.
function CombatService.lineOfSight(from: Vector3, to: Vector3): boolean
	return HitValidation.clearLine(from, to)
end

-- A kill with a refill talent tops the magazine up from inventory ammo, no reload needed.
local function refillOnKill(player: Player, state: CombatState, def: WeaponDef)
	local stats = InventoryService.getStats(player)
	local item = state.item
	local fraction = if stats and item then GearStats.refillOnKill(stats, item) else 0
	if item == nil or fraction <= 0 then
		return
	end
	local mag = item.loaded or 0
	local wanted = math.min(math.ceil(def.magSize * fraction), def.magSize - mag)
	if wanted > 0 then
		item.loaded = mag + InventoryService.consumeAmmo(player, def.caliber, wanted)
	end
end

-- Whether a hit reaches the body at all: not mid-roll, not just spawned.
local function lands(victim: Model, weaponId: string): boolean
	return victim:FindFirstChildOfClass("ForceField") == nil and not DodgeService.passes(victim, weaponId)
end

-- Returns whether it landed.
local function applyHit(
	player: Player,
	state: CombatState,
	def: WeaponDef,
	shot: Types.ShotPayload,
	victim: Model,
	part: BasePart
): boolean
	local humanoid = victim:FindFirstChildOfClass("Humanoid")
	if humanoid == nil or humanoid.Health <= 0 then
		return false
	end
	local victimPlayer = Players:GetPlayerFromCharacter(victim)
	local victimIsPlayer = victimPlayer ~= nil
	if victimPlayer then
		local rule = playerDamageRule
		if not (CombatConfig.PVP_ENABLED and rule and rule(player, victimPlayer)) then
			return false
		end
	end

	local headshot = HitValidation.isHeadshot(part)
	local damage = Ballistics.damageAt(def, (shot.endPoint - shot.origin).Magnitude, headshot)
	local stats = InventoryService.getStats(player)
	local item = state.item
	if stats and item then
		local stance = if player.Character then player.Character:GetAttribute("Stance") else nil
		damage *= GearStats.damageMultiplier(stats, item, {
			headshot = headshot,
			creature = victim:GetAttribute("Creature") ~= nil,
			crouched = stance == "Crouch" or stance == "Prone",
		})
	end
	damage *= CombatService.hitScale(part, victim)
	if def.melee then
		damage *= state.meleeScale -- the combo's later swings hit harder
	end
	local landed = lands(victim, def.id)
	local killed =
		CombatService.damage(victim, damage, player.Character, def.id, headshot, part, shot.direction)
	if killed then
		refillOnKill(player, state, def)
		sendAmmo(player, state)
	end

	Net.HitConfirm:fireClient(player, {
		position = shot.endPoint,
		damage = damage,
		headshot = headshot,
		killed = killed,
		targetName = if humanoid.DisplayName ~= "" then humanoid.DisplayName else victim.Name,
		targetIsPlayer = victimIsPlayer,
		victim = victim,
		landed = landed,
		critical = false,
	})
	return landed
end

-- Tracers for nearby players, only the sound of it (no shooter, no exact place) for farther ones,
-- never the shooting player, who drew and heard their own; and hearing for AI.
local function replicateShot(
	shooter: Model,
	weaponId: string,
	origin: Vector3,
	endPoint: Vector3,
	hitCharacter: boolean,
	victim: Model?
)
	local payload: Types.ShotReplication = {
		shooter = shooter,
		weaponId = weaponId,
		origin = origin,
		endPoint = endPoint,
		hitCharacter = hitCharacter,
		victim = victim,
	}
	local shooterPlayer = Players:GetPlayerFromCharacter(shooter)
	local def = Weapons.get(weaponId)
	local heard: Types.ShotReplication? = nil
	if not (def and def.melee) then
		local grid = CombatConfig.SHOT_HEARD_GRID
		local rough = (origin / grid + Vector3.one * 0.5):Floor() * grid
		heard = { weaponId = weaponId, origin = rough, endPoint = rough, hitCharacter = false }
	end
	for _, other in Players:GetPlayers() do
		local character = other.Character
		local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
		if other ~= shooterPlayer and root then
			local distance = (root.Position - origin).Magnitude
			if distance <= CombatConfig.SHOT_SIGHT_RANGE then
				Net.ShotFired:fireClient(other, payload)
			elseif heard and distance <= CombatConfig.SHOT_REPLICATION_RANGE then
				Net.ShotFired:fireClient(other, heard)
			end
		end
	end
	CombatService.ShotHeard:Fire(shooter, origin, endPoint)
end

local npcParams = RaycastParams.new()
npcParams.FilterType = Enum.RaycastFilterType.Exclude
npcParams.CollisionGroup = GlassConfig.BULLETS

-- An NPC fires one round. The server is the authority here, so it raycasts itself;
-- `canDamage` lets the caller skip allies. Returns what the round hit.
function CombatService.fireFromNpc(
	shooter: Model,
	def: WeaponDef,
	origin: Vector3,
	direction: Vector3,
	damageScale: number,
	canDamage: (victim: Model) -> boolean
): RaycastResult?
	npcParams.FilterDescendantsInstances = { shooter }
	local result = Workspace:Raycast(origin, direction.Unit * def.range, npcParams)
	local endPoint = if result then result.Position else origin + direction.Unit * def.range
	local hitCharacter = false
	if result then
		local victim = HitValidation.findCombatant(result.Instance)
		if victim and victim ~= shooter then
			hitCharacter = true
			if canDamage(victim) then
				local victimPlayer = Players:GetPlayerFromCharacter(victim)
				-- no lucky headshots on players: dying should come from a fight you could read
				local headshot = victimPlayer == nil and HitValidation.isHeadshot(result.Instance)
				local damage = Ballistics.damageAt(def, result.Distance, headshot)
					* damageScale
					* CombatService.hitScale(result.Instance, victim)
				if victimPlayer then
					local budget = npcBudget[victimPlayer]
					local now = os.clock()
					if budget == nil then
						budget = { tokens = CombatConfig.NPC_DAMAGE_BURST, at = now }
						npcBudget[victimPlayer] = budget
					end
					budget.tokens = math.min(
						CombatConfig.NPC_DAMAGE_BURST,
						budget.tokens + (now - budget.at) * CombatConfig.NPC_DAMAGE_PER_SECOND
					)
					budget.at = now
					damage = math.min(damage, budget.tokens)
					budget.tokens -= damage
				end
				if damage >= 1 then
					CombatService.damage(
						victim,
						damage,
						shooter,
						def.id,
						headshot,
						result.Instance,
						direction.Unit
					)
				end
			end
		end
	end
	GlassService.shot(origin, endPoint)
	replicateShot(shooter, def.id, origin, endPoint, hitCharacter)
	return result
end

local function onFire(player: Player, shot: Types.ShotPayload)
	local state = states[player]
	local character = aliveCharacter(player)
	local def = state and state.equipped
	local item = state and state.item
	if state == nil or character == nil or def == nil or item == nil or def.id ~= shot.weaponId then
		return -- in flight across a weapon swap or death; nothing to correct
	end
	if state.holstering then
		return -- being put away
	end
	if def.melee and BlockService.isBlocking(character) then
		return -- no swinging from behind a block
	end
	local mag = item.loaded or 0
	if not def.melee and (state.reloading or mag <= 0) then
		sendAmmo(player, state)
		return
	end
	if not def.melee and item.jammed then
		sendAmmo(player, state) -- the trigger's dead until R clears it
		return
	end
	if not takeFireToken(state, def) then
		reject(player, "fire rate")
		sendAmmo(player, state)
		return
	end
	if not def.melee then
		-- a worn gun can jam: this pull does nothing and R has to clear it (Config/Upkeep)
		local condition = item.condition or 1
		if rng:NextNumber() < Upkeep.jamChance(condition) then
			item.jammed = true
			sendAmmo(player, state)
			return
		end
		item.condition = math.max(0, condition - (Upkeep.WEAR[def.id] or 0.001))
		item.loaded = mag - 1
	else
		-- a blade's hit is the blow of the swing announced before it (onSwing), and only once
		-- that swing's wind-up is through: no hit without a wind-up everyone could see
		local now = os.clock()
		if now < state.critUntil then
			return -- mid critical attack
		end
		local landed, why = SwingTiming.claim(state.swing, def.id, 60 / def.rpm, now)
		if not landed then
			reject(player, why or "swing")
			return
		end
	end

	local root = character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if root == nil then
		return
	end
	local originError = HitValidation.checkOrigin(root, shot.origin)
	if originError then
		reject(player, originError)
		return
	end
	if (shot.endPoint - shot.origin).Magnitude > def.range + 5 then
		reject(player, "beyond weapon range")
		return
	end
	if
		Ballistics.distanceFromRay(shot.origin, shot.direction, shot.endPoint) > CombatConfig.RAY_TOLERANCE
	then
		reject(player, "end point off the shot ray")
		return
	end

	local hitCharacter = false
	local struck: Model? = nil
	local part = shot.hitPart
	local victim = if part then HitValidation.findCombatant(part) else nil
	-- a blade only reaches so far, and only in front of you: measured from where the server has
	-- you, not where the client says the swing began
	if def.melee and part and victim then
		local victimRoot = victim:FindFirstChild("HumanoidRootPart")
		local at = if victimRoot and victimRoot:IsA("BasePart") then victimRoot.Position else part.Position
		local offset = at - root.Position
		local reach = def.range + 2.5 + root.AssemblyLinearVelocity.Magnitude * 0.15
		local flat = Vector3.new(offset.X, 0, offset.Z)
		local facing = Vector3.new(root.CFrame.LookVector.X, 0, root.CFrame.LookVector.Z)
		local inFront = flat.Magnitude < 2.5 or (facing.Magnitude > 1e-3 and flat.Unit:Dot(facing.Unit) > 0.1)
		if offset.Magnitude > reach or not inFront then
			reject(player, "blade out of reach")
			victim = nil
		end
	end
	if part and victim and victim ~= character then
		hitCharacter = true
		local seenAt = Rewind.partAt(victim, part, os.clock() - Rewind.delayFor(player))
		local hitError = HitValidation.checkHit(shot, part, seenAt)
		if hitError then
			reject(player, hitError)
		elseif applyHit(player, state, def, shot, victim, part) then
			struck = victim
		end
	end
	if not def.melee then
		GlassService.shot(shot.origin, shot.endPoint)
	end
	replicateShot(character, def.id, shot.origin, shot.endPoint, hitCharacter, struck)
end

-- An M1 starting (Net.Swing): the combo is counted here rather than taken from the client (a
-- swing soon after the last carries it on, with slack for the network, otherwise it starts over),
-- and the swing is stamped on the character so every client draws its wind-up (PoseController).
-- Its hit arrives later through onFire, which checks it against this swing (Util/SwingTiming).
local function onSwing(player: Player)
	local state = states[player]
	local character = aliveCharacter(player)
	local def = state and state.equipped
	if state == nil or character == nil or def == nil or not def.melee or state.holstering then
		return
	end
	local now = os.clock()
	if now < state.critUntil or BlockService.isBlocking(character) then
		return
	end
	local clip = 60 / def.rpm
	-- a swing can't start while the last is still under way (a little slack for the network)
	local last = state.swing
	if last and now - last.at < SwingTiming.duration(def.id, clip) * 0.75 then
		return
	end
	local moves = MeleeConfig.setFor(def.id).combo
	local window = SwingTiming.comboWindow(def.id, clip) + 0.25
	state.combo = if now - state.lastSwingAt <= window then state.combo % #moves + 1 else 1
	state.lastSwingAt = now
	state.meleeScale = moves[state.combo].damage
	state.swing = { at = now, hit = false }
	local seq = character:GetAttribute("SwingSeq")
	character:SetAttribute("SwingKind", state.combo)
	character:SetAttribute("SwingAt", Workspace:GetServerTimeNow())
	character:SetAttribute("SwingSeq", (if type(seq) == "number" then seq else 0) + 1)
end

-- The critical attack (Config/Melee): wound up for a moment where everyone can see it, then
-- brought down on whoever is closest in front within reach.
local function onCrit(player: Player)
	local state = states[player]
	local character, humanoid = aliveCharacter(player)
	local def = state and state.equipped
	local now = os.clock()
	if
		state == nil
		or character == nil
		or humanoid == nil
		or def == nil
		or not def.melee
		or state.holstering
	then
		return
	end
	if now < state.critReadyAt or BlockService.isBlocking(character) then
		return
	end
	local move = MeleeConfig.setFor(def.id).crit
	state.critReadyAt = now + move.cooldown - 0.2 -- a little slack for the network
	state.critUntil = now + move.duration
	state.combo = 0
	character:SetAttribute("CritAt", Workspace:GetServerTimeNow())
	task.delay(move.windup + 0.06, function()
		local root = character:FindFirstChild("HumanoidRootPart") :: BasePart?
		if
			root == nil
			or humanoid.Health <= 0
			or state.equipped ~= def
			or BlockService.isBlocking(character)
		then
			return
		end
		local facing = root.CFrame.LookVector * Vector3.new(1, 0, 1)
		facing = if facing.Magnitude > 0.01 then facing.Unit else Vector3.zAxis
		local best: Model?, bestDistance = nil, math.huge
		for _, tagged in CollectionService:GetTagged(CombatConfig.COMBATANT_TAG) do
			if tagged == character or not tagged:IsA("Model") then
				continue
			end
			local model = tagged :: Model
			local theirs = model:FindFirstChild("HumanoidRootPart") :: BasePart?
			local their = model:FindFirstChildOfClass("Humanoid")
			if theirs == nil or their == nil or their.Health <= 0 then
				continue
			end
			local offset = (theirs.Position - root.Position) * Vector3.new(1, 0, 1)
			local distance = offset.Magnitude
			if distance > move.reach or distance >= bestDistance then
				continue
			end
			if distance > 0.5 and facing:Dot(offset.Unit) < move.cone then
				continue
			end
			if not HitValidation.clearLine(root.Position, theirs.Position) then
				continue
			end
			local victimPlayer = Players:GetPlayerFromCharacter(model)
			if victimPlayer then
				local rule = playerDamageRule
				if not (CombatConfig.PVP_ENABLED and rule and rule(player, victimPlayer)) then
					continue
				end
			end
			best, bestDistance = model, distance
		end
		if best == nil then
			return
		end
		local target = best
		local targetRoot = target:FindFirstChild("HumanoidRootPart") :: BasePart
		local targetHumanoid = target:FindFirstChildOfClass("Humanoid") :: Humanoid
		local damage = def.damage * move.damage
		local landed = lands(target, def.id)
		local killed = CombatService.damage(target, damage, character, def.id, false, targetRoot, facing)
		Net.HitConfirm:fireClient(player, {
			position = targetRoot.Position,
			damage = damage,
			headshot = false,
			killed = killed,
			targetName = if targetHumanoid.DisplayName ~= "" then targetHumanoid.DisplayName else target.Name,
			targetIsPlayer = Players:GetPlayerFromCharacter(target) ~= nil,
			victim = target,
			landed = landed,
			critical = true,
		})
		replicateShot(
			character,
			def.id,
			root.Position + Vector3.yAxis,
			targetRoot.Position,
			true,
			if landed then target else nil
		)
	end)
end

local function onReload(player: Player, weaponId: string)
	local state = states[player]
	local def = state and state.equipped
	local item = state and state.item
	if
		state == nil
		or def == nil
		or item == nil
		or def.id ~= weaponId
		or state.reloading
		or def.melee
		or state.holstering
	then
		return
	end
	-- a jammed gun: R works the action to clear it instead of reloading
	if item.jammed then
		state.reloading = true
		state.reloadToken += 1
		local clearToken = state.reloadToken
		-- "Clearing" on the character: other clients play the clear, not a reload
		if player.Character then
			player.Character:SetAttribute("Clearing", true)
		end
		sendAmmo(player, state)
		task.delay(Upkeep.CLEAR_TIME, function()
			if player.Character then
				player.Character:SetAttribute("Clearing", nil)
			end
			if states[player] ~= state or state.reloadToken ~= clearToken then
				return
			end
			item.jammed = nil
			state.reloading = false
			sendAmmo(player, state)
		end)
		return
	end
	if (item.loaded or 0) >= def.magSize or InventoryService.countAmmo(player, def.caliber) <= 0 then
		sendAmmo(player, state)
		return
	end

	state.reloading = true
	state.reloadToken += 1
	local token = state.reloadToken
	if player.Character then
		player.Character:SetAttribute("Reloading", true)
	end
	sendAmmo(player, state)

	task.delay(reloadTime(player, state, def), function()
		if states[player] ~= state or state.reloadToken ~= token then
			return -- cancelled by a swap, death or leaving
		end
		local mag = item.loaded or 0
		item.loaded = mag + InventoryService.consumeAmmo(player, def.caliber, def.magSize - mag)
		state.reloading = false
		if player.Character then
			player.Character:SetAttribute("Reloading", nil)
		end
		sendAmmo(player, state)
	end)
end

local function validateShot(payload: unknown): Types.ShotPayload?
	local raw = Guard.table(payload, 5)
	if raw == nil then
		return nil
	end
	local weaponId = Guard.string(raw.weaponId, 40)
	local origin = Guard.vector3(raw.origin, MAX_COORDINATE)
	local direction = Guard.direction(raw.direction)
	local endPoint = Guard.vector3(raw.endPoint, MAX_COORDINATE)
	if weaponId == nil or origin == nil or direction == nil or endPoint == nil then
		return nil
	end
	local hitPart: BasePart? = nil
	if raw.hitPart ~= nil then
		local instance = Guard.instance(raw.hitPart, "BasePart")
		if instance == nil then
			return nil
		end
		hitPart = instance :: BasePart
	end
	return {
		weaponId = weaponId,
		origin = origin,
		direction = direction,
		endPoint = endPoint,
		hitPart = hitPart,
	}
end

local function onPlayerAdded(player: Player)
	local state: CombatState = {
		equipped = nil,
		item = nil,
		slot = 0,
		tool = nil,
		reloading = false,
		reloadToken = 0,
		fireTokens = CombatConfig.FIRE_BURST,
		fireUpdatedAt = os.clock(),
		combo = 0,
		lastSwingAt = -math.huge,
		meleeScale = 1,
		swing = nil,
		critReadyAt = 0,
		critUntil = 0,
		holstering = false,
		holsterToken = 0,
	}
	states[player] = state

	local function onCharacterAdded(character: Model)
		holster(player, state)
		CollectionService:AddTag(character, CombatConfig.COMBATANT_TAG)
		CollisionGroups.character(character)
		local humanoid = character:WaitForChild("Humanoid") :: Humanoid
		humanoid.Died:Connect(function()
			holster(player, state)
		end)
		character:WaitForChild("UpperTorso", 5)
		character:WaitForChild("RightUpperLeg", 5)
		updateSlung(player, state)
	end
	player.CharacterAdded:Connect(onCharacterAdded)
	if player.Character then
		task.spawn(onCharacterAdded, player.Character)
	end
end

function CombatService.init()
	Net.Equip:onServer(function(payload: unknown): number?
		return Guard.integer(payload, 0, 9)
	end, equip)
	Net.Fire:onServer(validateShot, onFire)
	Net.Crit:onServer(function(payload: unknown): boolean?
		return if payload == true then true else nil
	end, onCrit)
	Net.Swing:onServer(function(payload: unknown): boolean?
		return if payload == true then true else nil
	end, onSwing)
	Net.Reload:onServer(function(payload: unknown): string?
		return Guard.string(payload, 40)
	end, onReload)
end

function CombatService.start()
	Rewind.start()
	Players.PlayerAdded:Connect(onPlayerAdded)
	for _, player in Players:GetPlayers() do
		onPlayerAdded(player)
	end
	Players.PlayerRemoving:Connect(function(player: Player)
		states[player] = nil
	end)
	-- Holster a weapon that was unequipped, stored or dropped; otherwise refresh
	-- the spare-round count after ammo was picked up or used.
	-- a cleaned or serviced gun: its new state to its holder
	InventoryService.Maintained:Connect(function(player: Player)
		local state = states[player]
		if state then
			sendAmmo(player, state)
		end
	end)
	InventoryService.Changed:Connect(function(player: Player)
		local state = states[player]
		local item = state and state.item
		if state == nil then
			return
		end
		if item == nil then
			updateSlung(player, state) -- something went on or came off the back, holster or sheath
			return
		end
		local slotName = Items.HOTBAR_SLOTS[state.slot]
		local current = if slotName then InventoryService.getEquipped(player, slotName) else nil
		if current == nil or current.id ~= item.id then
			holster(player, state)
			updateSlung(player, state)
		else
			sendAmmo(player, state)
			updateSlung(player, state)
		end
	end)
end

return CombatService
