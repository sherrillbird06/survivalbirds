--!strict
-- Server-authoritative gunplay (brief §4.3, milestone 2). Clients raycast locally
-- for responsiveness and report each round; the server checks equip state, fire
-- rate, ammo, origin, range and the claimed hit against its own world state
-- (position tolerance and line of sight), then applies damage and confirms.
-- Ammo lives here; clients only predict it and are corrected through AmmoState.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Signal = require(ReplicatedStorage.Packages.Signal)

local Shared = ReplicatedStorage.Shared
local Types = require(Shared.Types)
local Net = require(Shared.Net)
local Guard = require(Shared.Util.Guard)
local Ballistics = require(Shared.Util.Ballistics)
local WeaponModel = require(Shared.Util.WeaponModel)
local Weapons = require(Shared.Config.Weapons)
local CombatConfig = require(Shared.Config.Combat)

local HitValidation = require(script.HitValidation)

type WeaponDef = Weapons.WeaponDef
type Ammo = { mag: number, reserve: number }
type CombatState = {
	ammo: { [string]: Ammo },
	equipped: WeaponDef?,
	tool: Tool?,
	reloading: boolean,
	reloadToken: number, -- bumped to cancel a pending reload
	fireTokens: number,
	fireUpdatedAt: number,
}

local MAX_COORDINATE = 100_000

local states: { [Player]: CombatState } = {}

local CombatService = {
	-- Fires (victim: Model, killer: Player, weaponId: string, headshot: boolean).
	Killed = Signal.new(),
}

local function fullAmmo(): { [string]: Ammo }
	local ammo: { [string]: Ammo } = {}
	for _, weaponId in Weapons.STARTER_LOADOUT do
		local def = Weapons.get(weaponId)
		if def then
			ammo[weaponId] = { mag = def.magSize, reserve = def.reserveMax }
		end
	end
	return ammo
end

local function aliveCharacter(player: Player): (Model?, Humanoid?)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if character == nil or humanoid == nil or humanoid.Health <= 0 then
		return nil, nil
	end
	return character, humanoid
end

local function sendAmmo(player: Player, state: CombatState)
	local def = state.equipped
	if def == nil then
		return
	end
	local ammo = state.ammo[def.id]
	Net.AmmoState:fireClient(player, {
		weaponId = def.id,
		mag = ammo.mag,
		reserve = ammo.reserve,
		reloading = state.reloading,
	})
end

local function holster(player: Player, state: CombatState)
	state.reloadToken += 1
	state.reloading = false
	if state.tool then
		state.tool:Destroy()
		state.tool = nil
	end
	state.equipped = nil
	if player.Character then
		player.Character:SetAttribute("Weapon", nil)
	end
end

local function equip(player: Player, slot: number)
	local state = states[player]
	local character, humanoid = aliveCharacter(player)
	if state == nil or character == nil or humanoid == nil then
		return
	end
	local previous = state.equipped
	holster(player, state)

	local weaponId = Weapons.STARTER_LOADOUT[slot]
	local def = if weaponId then Weapons.get(weaponId) else nil
	if def == nil or previous == def then
		return -- holster slot, empty slot, or pressing the held slot again
	end

	local tool = WeaponModel.buildTool(def)
	humanoid:EquipTool(tool)
	state.tool = tool
	state.equipped = def
	character:SetAttribute("Weapon", def.id)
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

local function applyHit(
	player: Player,
	def: WeaponDef,
	shot: Types.ShotPayload,
	victim: Model,
	part: BasePart
)
	local humanoid = victim:FindFirstChildOfClass("Humanoid")
	if humanoid == nil or humanoid.Health <= 0 then
		return
	end
	if Players:GetPlayerFromCharacter(victim) and not CombatConfig.PVP_ENABLED then
		return
	end

	local headshot = HitValidation.isHeadshot(part)
	local damage = Ballistics.damageAt(def, (shot.endPoint - shot.origin).Magnitude, headshot)
	humanoid:TakeDamage(damage)
	local killed = humanoid.Health <= 0

	Net.HitConfirm:fireClient(player, {
		position = shot.endPoint,
		damage = damage,
		headshot = headshot,
		killed = killed,
		targetName = if humanoid.DisplayName ~= "" then humanoid.DisplayName else victim.Name,
		targetIsPlayer = Players:GetPlayerFromCharacter(victim) ~= nil,
	})
	if killed then
		CombatService.Killed:Fire(victim, player, def.id, headshot)
	end
end

local function replicateShot(shooter: Player, def: WeaponDef, shot: Types.ShotPayload, hitCharacter: boolean)
	local payload: Types.ShotReplication = {
		shooter = shooter,
		weaponId = def.id,
		origin = shot.origin,
		endPoint = shot.endPoint,
		hitCharacter = hitCharacter,
	}
	for _, other in Players:GetPlayers() do
		local character = other.Character
		local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
		if
			other ~= shooter
			and root
			and (root.Position - shot.origin).Magnitude <= CombatConfig.SHOT_REPLICATION_RANGE
		then
			Net.ShotFired:fireClient(other, payload)
		end
	end
end

local function onFire(player: Player, shot: Types.ShotPayload)
	local state = states[player]
	local character = aliveCharacter(player)
	local def = state and state.equipped
	if state == nil or character == nil or def == nil or def.id ~= shot.weaponId then
		return -- in flight across a weapon swap or death; nothing to correct
	end
	local ammo = state.ammo[def.id]
	if state.reloading or ammo.mag <= 0 then
		sendAmmo(player, state)
		return
	end
	if not takeFireToken(state, def) then
		reject(player, "fire rate")
		sendAmmo(player, state)
		return
	end
	ammo.mag -= 1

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
	local part = shot.hitPart
	local victim = if part then HitValidation.findCombatant(part) else nil
	if part and victim and victim ~= character then
		hitCharacter = true
		local hitError = HitValidation.checkHit(shot, part)
		if hitError then
			reject(player, hitError)
		else
			applyHit(player, def, shot, victim, part)
		end
	end
	replicateShot(player, def, shot, hitCharacter)
end

local function onReload(player: Player, weaponId: string)
	local state = states[player]
	local def = state and state.equipped
	if state == nil or def == nil or def.id ~= weaponId or state.reloading then
		return
	end
	local ammo = state.ammo[def.id]
	if ammo.mag >= def.magSize or ammo.reserve <= 0 then
		sendAmmo(player, state)
		return
	end

	state.reloading = true
	state.reloadToken += 1
	local token = state.reloadToken
	sendAmmo(player, state)

	task.delay(def.reloadTime, function()
		if states[player] ~= state or state.reloadToken ~= token then
			return -- cancelled by a swap, death or leaving
		end
		local moved = math.min(def.magSize - ammo.mag, ammo.reserve)
		ammo.mag += moved
		ammo.reserve -= moved
		state.reloading = false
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
		ammo = fullAmmo(),
		equipped = nil,
		tool = nil,
		reloading = false,
		reloadToken = 0,
		fireTokens = CombatConfig.FIRE_BURST,
		fireUpdatedAt = os.clock(),
	}
	states[player] = state

	local function onCharacterAdded(character: Model)
		holster(player, state)
		state.ammo = fullAmmo() -- ammo becomes an inventory item in M4; until then it refills on spawn
		CollectionService:AddTag(character, CombatConfig.COMBATANT_TAG)
		local humanoid = character:WaitForChild("Humanoid") :: Humanoid
		humanoid.Died:Connect(function()
			holster(player, state)
		end)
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
	Net.Reload:onServer(function(payload: unknown): string?
		return Guard.string(payload, 40)
	end, onReload)
end

function CombatService.start()
	Players.PlayerAdded:Connect(onPlayerAdded)
	for _, player in Players:GetPlayers() do
		onPlayerAdded(player)
	end
	Players.PlayerRemoving:Connect(function(player: Player)
		states[player] = nil
	end)
end

return CombatService
