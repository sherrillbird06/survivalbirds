--!strict
-- Local weapon handling: hotbar equip requests, the fire loop (spread, recoil,
-- local raycast), reload, and predicted ammo that the server corrects through
-- AmmoState. Which weapon is held comes from the server-set "Weapon" attribute
-- on the character, so the client never decides that on its own.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Signal = require(ReplicatedStorage.Packages.Signal)

local Shared = ReplicatedStorage.Shared
local Types = require(Shared.Types)
local Net = require(Shared.Net)
local Weapons = require(Shared.Config.Weapons)
local MeleeConfig = require(Shared.Config.Melee)
local GlassConfig = require(Shared.Config.Glass)
local InputConfig = require(Shared.Config.Input)
local Upkeep = require(Shared.Config.Upkeep)
local Ballistics = require(Shared.Util.Ballistics)
local SwingTiming = require(Shared.Util.SwingTiming)
local CameraController = require(script.Parent.CameraController)
local InputController = require(script.Parent.InputController)
local MovementController = require(script.Parent.MovementController)
local Notices = require(script.Parent.HudController.Notices)

type WeaponDef = Weapons.WeaponDef
type Ammo = { mag: number, reserve: number, jammed: boolean?, condition: number? }

local RELOAD_TIMEOUT = 1.5 -- extra seconds before giving up on a reload the server never answered
local FIRE_FACING_SECONDS = 1.2
local SPRINT_BLOCK_SECONDS = 0.35

local player = Players.LocalPlayer
local rng = Random.new()

local equipped: WeaponDef? = nil
local ammo: { [string]: Ammo } = {}
local reloading = false
local reloadAnnounced = false
local reloadStartedAt = 0
local reloadDuration = 1 -- server-sent, includes gear reload speed
-- each gun's reload time as the server last gave it (gear reload speed in): a press starts the clip
-- on it at once, and the server's answer only confirms it (or turns it down: ReloadStopped)
local reloadTimes: { [string]: number } = {}
local reloadPending = false -- a press sent, the server's answer not yet in
-- the melee move under way (Config/Melee): 1-4 the M1 combo, 5 the critical attack
local swingKind: number? = nil
local swingStartedAt = 0
local swingDuration = 1
local swingWeapon = "" -- an M1's blade and its clip's length, for its phase (Util/SwingTiming)
local swingClip = 1
local combo = 0
local lastSwingAt = -math.huge
local critReadyAt = 0
local triggerHeld = false
local triggerReset = true -- semi-auto needs the trigger released between shots
local nextShotAt = 0
local bloom = 0
local checkMagazine: (def: WeaponDef) -> ()
-- the recoil pattern: shots in the current string, which side the muzzle is drifting to
local chain = 0
local lastShotAt = -math.huge
local driftSide = 1
local lastSprintAt = -math.huge
-- hold R to check the magazine by feel, tap to reload
local reloadHeldAt: number? = nil
local magChecked = false
local MAG_CHECK_HOLD = 0.35
local SPRINT_SETTLE = 0.45 -- seconds after a sprint before the aim has settled
local lastActivityAt = -math.huge

local shotParams = RaycastParams.new()
shotParams.FilterType = Enum.RaycastFilterType.Exclude
shotParams.CollisionGroup = GlassConfig.BULLETS -- rounds pass through glass; the server breaks it

local WeaponController = {
	priority = 50,
	-- Fires (def, endPoint, result) for every local shot, before the server answers.
	Fired = Signal.new(),
	DryFired = Signal.new(),
	Checked = Signal.new(), -- the magazine was checked by feel (hold R); ActionController shows it
	-- animation hooks: Jammed(def) the moment a pull jams; ReloadStarted(def, clearing, seconds)
	-- when R starts a reload (clearing = working a jam out instead); ReloadStopped(def) when the
	-- server turns a started reload down
	Jammed = Signal.new(),
	ReloadStarted = Signal.new(),
	ReloadStopped = Signal.new(),
	-- Fires (def?) when the held weapon changes.
	EquippedChanged = Signal.new(),
	-- Fires (def, kind) when a melee move starts: 1-4 the M1 combo, 5 the critical attack.
	Swung = Signal.new(),
}

function WeaponController.getEquipped(): WeaponDef?
	return equipped
end

-- Predicted (mag, reserve) for the held weapon.
function WeaponController.getAmmo(): (number, number)
	local def = equipped
	local current = def and ammo[def.id]
	if def == nil or current == nil then
		return 0, 0
	end
	return current.mag, current.reserve
end

-- 0..1 while reloading, nil otherwise.
function WeaponController.getReloadProgress(): number?
	local def = equipped
	if not reloading or def == nil then
		return nil
	end
	return math.clamp((os.clock() - reloadStartedAt) / reloadDuration, 0, 1)
end

-- os.clock() of the last shot, reload or equip (the HUD fades the ammo panel after it).
function WeaponController.getLastActivity(): number
	return lastActivityAt
end

local function currentSpread(def: WeaponDef): number
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local moving = humanoid ~= nil and humanoid.MoveDirection.Magnitude > 0.1
	local state = MovementController.getState()
	local crouched = state == "Crouch" or state == "Prone" or state == "Slide"
	-- what moving costs, beyond the walking penalty: running full tilt, just having stopped
	-- sprinting, being in the air
	local extra = 0
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if root and root:IsA("BasePart") then
		local speed = Vector3.new(root.AssemblyLinearVelocity.X, 0, root.AssemblyLinearVelocity.Z).Magnitude
		extra += def.spread.moving * math.clamp((speed - 12) / 10, 0, 1) * 0.6
	end
	local settling = 1 - math.clamp((os.clock() - lastSprintAt) / SPRINT_SETTLE, 0, 1)
	extra += def.spread.moving * settling
	if humanoid and humanoid.FloorMaterial == Enum.Material.Air then
		extra += def.spread.moving * 1.5
	end
	return Ballistics.spread(def, CameraController.getAimAlpha(), moving, crouched, bloom + extra)
end

-- The melee move under way and how far through its clip (0..1), or nil. An M1's phase follows
-- its wind-up (Util/SwingTiming); the critical attack runs straight through.
function WeaponController.getSwing(): (number?, number?)
	local kind = swingKind
	if kind == nil then
		return nil, nil
	end
	local elapsed = os.clock() - swingStartedAt
	local phase: number?
	if kind == 5 then
		phase = if elapsed < swingDuration then elapsed / swingDuration else nil
	else
		phase = SwingTiming.phase(swingWeapon, swingClip, elapsed)
	end
	if phase == nil then
		swingKind = nil
		return nil, nil
	end
	return kind, phase
end

-- Current cone half-angle in degrees (0 with nothing held), for the crosshair.
function WeaponController.getSpread(): number
	local def = equipped
	return if def then currentSpread(def) else 0
end

local function setEquipped(weaponId: string?)
	local def = if weaponId then Weapons.get(weaponId) else nil
	if def == equipped then
		return
	end
	equipped = def
	reloading = false
	reloadPending = false
	bloom = 0
	if def then
		reloadDuration = def.reloadTime
		if ammo[def.id] == nil then
			ammo[def.id] = { mag = 0, reserve = 0 } -- until the server's AmmoState for this draw arrives
		end
	end
	CameraController.setAimEnabled(def ~= nil and not def.melee, if def then def.ads.fovScale else nil)
	lastActivityAt = os.clock()
	WeaponController.EquippedChanged:Fire(def)
end

local function reload()
	local def = equipped
	if def == nil or def.melee or reloading or MovementController.getState() == "Vault" then
		return
	end
	local current = ammo[def.id]
	-- a jammed gun: R works the action to clear it, whatever's in the magazine
	if not current.jammed and (current.mag >= def.magSize or current.reserve <= 0) then
		return
	end
	reloading = true
	reloadStartedAt = os.clock()
	lastActivityAt = reloadStartedAt
	Net.Reload:fireServer(def.id)
	-- the hands move on the press, not a round trip later
	local clearing = current.jammed == true
	reloadDuration = if clearing then Upkeep.CLEAR_TIME else reloadTimes[def.id] or def.reloadTime
	reloadAnnounced = true
	reloadPending = true
	WeaponController.ReloadStarted:Fire(def, clearing, reloadDuration)
end

local function canFire(def: WeaponDef): boolean
	local current = ammo[def.id]
	local state = MovementController.getState()
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	-- reeling from a parry or a broken guard: nothing; behind a raised guard: no swings
	local stunnedUntil = if character then character:GetAttribute("StunnedUntil") else nil
	if type(stunnedUntil) == "number" and Workspace:GetServerTimeNow() < stunnedUntil then
		return false
	end
	if def.melee and character and character:GetAttribute("Blocking") == true then
		return false
	end
	if character and character:GetAttribute("Holstering") ~= nil then
		return false -- being put away (CombatService keeps it in hand for its holster clip)
	end
	return (def.melee or (not reloading and current ~= nil and current.mag > 0 and not current.jammed))
		and state ~= "Roll"
		and state ~= "Vault"
		and state ~= "Sprint"
		and humanoid ~= nil
		and humanoid.Health > 0
end

-- Checking the magazine by feel (hold R): a small magazine you can count; a big one you weigh.
checkMagazine = function(def: WeaponDef)
	local current = ammo[def.id]
	if current == nil or def.melee then
		return
	end
	local mag, reserve = current.mag, current.reserve
	local text: string
	if mag <= 0 then
		text = "EMPTY"
	elseif def.magSize <= 12 then
		text = if mag == 1 then "ONE ROUND LEFT" else `{mag} ROUNDS LEFT`
	else
		local share = mag / def.magSize
		text = if share >= 0.9
			then "MAG FULL"
			elseif share >= 0.6 then "MAG FEELS MOSTLY FULL"
			elseif share >= 0.35 then "ABOUT HALF A MAG"
			elseif share > 0.12 then "MAG FEELS LIGHT"
			else "LAST FEW ROUNDS"
	end
	local spares = reserve / math.max(1, def.magSize)
	local spare = if reserve <= 0
		then "NO SPARE ROUNDS"
		elseif spares < 1 then "A FEW SPARE"
		else `~{math.floor(spares + 0.5)} SPARE MAG{if spares >= 1.5 then "S" else ""}`
	local feel = Upkeep.describeGun(current.condition or 1)
	if current.jammed then
		text = "JAMMED · TAP R TO CLEAR"
	end
	Notices.push(`{text} · {spare} · {feel}`, if mag <= 0 or current.jammed then "Warning" else "Info")
	WeaponController.Checked:Fire(def)
end

local function fire(def: WeaponDef)
	local camera = Workspace.CurrentCamera
	local character = player.Character
	if camera == nil or character == nil then
		return
	end
	shotParams.FilterDescendantsInstances = { character, camera }

	-- Find what is under the crosshair, starting level with the eye so anything
	-- between the shoulder camera and the character is ignored.
	local eye = CameraController.getEyePosition()
	local view = camera.CFrame
	local look = view.LookVector
	local probeStart = view.Position + look * math.max(0, (eye - view.Position):Dot(look))
	local probe = Workspace:Raycast(probeStart, look * def.range, shotParams)
	local aimPoint = if probe then probe.Position else probeStart + look * def.range
	local toAim = aimPoint - eye
	local aimDirection = if toAim.Magnitude > 1 then toAim.Unit else look

	-- The real shot leaves the eye (which the server can check) with spread applied.
	local direction = Ballistics.cone(aimDirection, currentSpread(def), rng)
	local result = Workspace:Raycast(eye, direction * def.range, shotParams)
	-- A blade cuts through a space, not along a line: if the line under the crosshair misses,
	-- sweep a fat ball along the way you face and take whoever it meets
	if def.melee and (result == nil or result.Instance:FindFirstAncestorOfClass("Model") == nil) then
		local root = character:FindFirstChild("HumanoidRootPart")
		local facing = if root and root:IsA("BasePart") then root.CFrame.LookVector else look
		local flat = Vector3.new(facing.X, 0, facing.Z)
		local sweepDir = if flat.Magnitude > 1e-3 then flat.Unit else look
		local swept = Workspace:Spherecast(eye - Vector3.yAxis * 0.6, 1.3, sweepDir * def.range, shotParams)
		if swept then
			result = swept
			direction = sweepDir
		end
	end
	local endPoint = if result then result.Position else eye + direction * def.range

	local current = ammo[def.id]
	if not def.melee then
		current.mag -= 1
	end
	bloom = math.min(def.spread.maxBloom, bloom + def.spread.perShot)
	-- the recoil pattern: a string of shots climbs harder each time and wanders to one side; a
	-- fresh first shot kicks less, so taps and short bursts stay on target
	local r = def.recoil
	local now = os.clock()
	if now - lastShotAt > (r.reset or 0.3) then
		chain = 0
		if rng:NextNumber() < 0.5 then
			driftSide = -driftSide
		end
	end
	chain += 1
	lastShotAt = now
	if rng:NextNumber() < 0.12 then
		driftSide = -driftSide -- the muzzle wanders back the other way now and then
	end
	local climb = math.min(r.climbMax or 1, 1 + (r.climb or 0) * (chain - 1))
	local first = if chain == 1 then (r.firstShot or 1) else 1
	local recoilScale = (1 + (r.adsMultiplier - 1) * CameraController.getAimAlpha()) * climb * first
	CameraController.recoil(
		math.rad(r.pitch) * recoilScale,
		math.rad(rng:NextNumber(-1, 1) * r.yaw + (r.drift or 0) * driftSide) * recoilScale,
		r.keep
	)
	MovementController.holdAimFacing(FIRE_FACING_SECONDS)
	lastActivityAt = os.clock()

	Net.Fire:fireServer({
		weaponId = def.id,
		origin = eye,
		direction = direction,
		endPoint = endPoint,
		hitPart = if result then result.Instance :: BasePart else nil,
	})
	WeaponController.Fired:Fire(def, endPoint, result)

	if not def.melee and current.mag <= 0 then
		reload()
	end
end

-- An M1: the next swing of the combo (or the first, if the last was too long ago). The server
-- hears it start, so everyone sees the wind-up; the blade connects once the wind-up is through
-- (Util/SwingTiming), when the hit is cast and sent.
local function swing(def: WeaponDef, now: number)
	local moves = MeleeConfig.setFor(def.id).combo
	local clip = 60 / def.rpm
	combo = if now - lastSwingAt <= SwingTiming.comboWindow(def.id, clip) then combo % #moves + 1 else 1
	lastSwingAt = now
	local move = moves[combo]
	swingKind = combo
	swingStartedAt = now
	swingWeapon = def.id
	swingClip = clip
	swingDuration = SwingTiming.duration(def.id, clip)
	nextShotAt = now + swingDuration + move.recovery
	lastActivityAt = now
	MovementController.holdAimFacing(FIRE_FACING_SECONDS)
	Net.Swing:fireServer(true)
	WeaponController.Swung:Fire(def, combo)
	task.delay(SwingTiming.windup(def.id, clip), function()
		if equipped == def and canFire(def) then
			fire(def)
		end
	end)
end

-- R with a blade out: the critical attack, wound up and then brought down (the server times
-- the hit itself).
local function crit()
	local def = equipped
	local now = os.clock()
	if def == nil or not def.melee or now < critReadyAt or now < nextShotAt or not canFire(def) then
		return
	end
	local move = MeleeConfig.setFor(def.id).crit
	critReadyAt = now + move.cooldown
	swingKind = 5
	swingStartedAt = now
	swingDuration = move.duration
	nextShotAt = now + move.duration
	combo = 0
	lastActivityAt = now
	MovementController.holdAimFacing(move.duration + 0.3)
	Net.Crit:fireServer(true)
	WeaponController.Swung:Fire(def, 5)
end

local function step(dt: number)
	local def = equipped
	bloom = math.max(0, bloom - (if def then def.spread.recovery else 10) * dt)
	if def == nil then
		return
	end
	local now = os.clock()
	if MovementController.getState() == "Sprint" then
		lastSprintAt = now
	end
	if reloading and now > reloadStartedAt + reloadDuration + RELOAD_TIMEOUT then
		reloading = false
	end
	-- held R long enough: check the magazine instead of reloading
	if reloadHeldAt and not magChecked and now - reloadHeldAt >= MAG_CHECK_HOLD then
		magChecked = true
		checkMagazine(def)
	end
	if not triggerHeld then
		return
	end
	if MovementController.getState() == "Sprint" then
		MovementController.suppressSprint(SPRINT_BLOCK_SECONDS)
	end
	local loaded = ammo[def.id]
	if triggerReset and not def.melee and loaded and loaded.mag <= 0 and not reloading then
		triggerReset = false
		lastActivityAt = now
		WeaponController.DryFired:Fire()
		reload()
	end
	-- jammed: the trigger's dead; each pull clicks and says so (R clears it, no auto-clear)
	if triggerReset and not def.melee and loaded and loaded.jammed and not reloading then
		triggerReset = false
		lastActivityAt = now
		WeaponController.DryFired:Fire()
		Notices.push("JAMMED · TAP R TO CLEAR", "Warning")
	end
	if now >= nextShotAt and (def.fireMode == "Auto" or triggerReset) and canFire(def) then
		triggerReset = false
		if def.melee then
			swing(def, now)
		else
			fire(def)
			nextShotAt = now + 60 / def.rpm
		end
	end
end

local function onCharacterAdded(character: Model)
	ammo = {} -- the server resends ammo on every draw
	setEquipped(nil)
	character:GetAttributeChangedSignal("Weapon"):Connect(function()
		local weaponId = character:GetAttribute("Weapon")
		setEquipped(if type(weaponId) == "string" then weaponId else nil)
	end)
end

function WeaponController.init()
	InputController.on("Fire", function(pressed: boolean): boolean?
		triggerHeld = pressed
		if not pressed then
			triggerReset = true
		end
		return true
	end)
	-- R: tap to reload (or, with a blade, the critical attack); hold to check the magazine
	InputController.on("Reload", function(pressed: boolean): boolean?
		local def = equipped
		if def and def.melee then
			if pressed then
				crit()
			end
			return true
		end
		if pressed then
			reloadHeldAt = os.clock()
			magChecked = false
		else
			local tapped = reloadHeldAt ~= nil and not magChecked
			reloadHeldAt = nil
			if tapped then
				reload()
			end
		end
		return true
	end)
	InputController.on("Hotbar", function(pressed: boolean, keyCode: Enum.KeyCode): boolean?
		local slot = InputConfig.HOTBAR_SLOTS[keyCode]
		if pressed and slot then
			Net.Equip:fireServer(slot)
		end
		return true
	end)

	Net.AmmoState:onClient(function(state: Types.AmmoState)
		local before = ammo[state.weaponId]
		ammo[state.weaponId] =
			{ mag = state.mag, reserve = state.reserve, jammed = state.jammed, condition = state.condition }
		if not state.jammed then
			reloadTimes[state.weaponId] = state.reloadTime
		end
		-- it just jammed on this pull
		if state.jammed and not (before and before.jammed) then
			local def = Weapons.get(state.weaponId)
			if def then
				WeaponController.Jammed:Fire(def)
			end
			WeaponController.DryFired:Fire()
			Notices.push("JAMMED · TAP R TO CLEAR", "Warning")
		elseif before and before.jammed and not state.jammed and not state.reloading then
			Notices.push("CLEARED", "Info")
		end
		local def = equipped
		if def and def.id == state.weaponId then
			reloadDuration = state.reloadTime
			if state.reloading and not reloading then
				reloadStartedAt = os.clock()
			end
			-- the server's word on a reload starting (and how long): animations key off this
			if state.reloading and not reloadAnnounced then
				reloadAnnounced = true
				WeaponController.ReloadStarted:Fire(def, state.jammed == true, state.reloadTime)
			elseif not state.reloading then
				if reloadPending then
					WeaponController.ReloadStopped:Fire(def) -- the press was turned down
				end
				reloadAnnounced = false
			end
			reloadPending = false
			reloading = state.reloading
		end
	end)
end

function WeaponController.start()
	player.CharacterAdded:Connect(onCharacterAdded)
	if player.Character then
		task.spawn(onCharacterAdded, player.Character)
	end
	RunService:BindToRenderStep("AG_Weapon", Enum.RenderPriority.Camera.Value + 2, function(dt: number)
		debug.profilebegin("AG_Weapon")
		step(dt)
		debug.profileend()
	end)
end

return WeaponController
