--!strict
-- Local weapon handling: hotbar equip requests, the fire loop (spread, recoil,
-- local raycast), reload, and predicted ammo that the server corrects through
-- AmmoState. Which weapon is held comes from the server-set "Weapon" attribute
-- on the character, so the client never decides that on its own. Each round also punches the view
-- (CameraController.punch), rumbles a gamepad, and is stopped by anything between the muzzle and
-- the aim point that the shoulder camera could see past (SHEET: GUNPLAY (TARKOV WEIGHT)).

local HapticService = game:GetService("HapticService")

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Signal = require(ReplicatedStorage.Packages.Signal)

local Shared = ReplicatedStorage.Shared
local Types = require(Shared.Types)
local Net = require(Shared.Net)
local Weapons = require(Shared.Config.Weapons)
local WeaponModel = require(Shared.Util.WeaponModel)
local MeleeConfig = require(Shared.Config.Melee)
local GlassConfig = require(Shared.Config.Glass)
local InputConfig = require(Shared.Config.Input)
local Upkeep = require(Shared.Config.Upkeep)
local Ballistics = require(Shared.Util.Ballistics)
local GunFeel = require(Shared.Util.GunFeel)
local SwingTiming = require(Shared.Util.SwingTiming)
local CameraController = require(script.Parent.CameraController)
local HitStopController = require(script.Parent.HitStopController)
local InputController = require(script.Parent.InputController)
local MovementController = require(script.Parent.MovementController)
local ProfileController = require(script.Parent.ProfileController)
local Notices = require(script.Parent.HudController.Notices)

type WeaponDef = Weapons.WeaponDef
type Ammo = { mag: number, reserve: number, jammed: boolean?, condition: number? }

local RELOAD_TIMEOUT = 1.5 -- extra seconds before giving up on a reload the server never answered
local FIRE_FACING_SECONDS = 1.2
local SPRINT_BLOCK_SECONDS = 0.35
-- How far past the muzzle a shot is checked for something the gun itself can't clear (a wall corner
-- the shoulder camera sees around). Capped, so cover only partly in the way never eats a shot
-- (gunplay-melee.md G3: about 7 m).
local MUZZLE_CHECK = 23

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
local swingHeld = 0 -- HitStopController.lost as it started: time held still isn't time swung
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
	local elapsed = os.clock() - swingStartedAt - (HitStopController.lost(player.Character) - swingHeld)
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

-- Hands the camera the held gun's weight. The item's look can land after the draw, so it is told
-- again then (a scrap gun handles its own way).
local function weigh()
	local def = equipped
	CameraController.setAimEnabled(
		def ~= nil and not def.melee,
		if def then def.ads.fovScale else nil,
		if def then Weapons.feel(def, WeaponModel.lookOf(player.Character, def.id)).handling else nil
	)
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
	weigh()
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
	if def.melee and character and character:GetAttribute("Blocking") == true then
		return false -- no swinging from behind a block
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

-- Where the gun in hand's muzzle is (its Muzzle attachment, Util/WeaponModel), if it has one.
local function muzzlePosition(character: Model): Vector3?
	local tool = character:FindFirstChildOfClass("Tool")
	local handle = tool and tool:FindFirstChild("Handle")
	local muzzle = handle and handle:FindFirstChild("Muzzle")
	return if muzzle and muzzle:IsA("Attachment") then muzzle.WorldPosition else nil
end

-- A round's rumble on the gamepad in use, when the setting allows it: the motor for `seconds`,
-- then the tail (a rifle's long shove), then off.
local rumbleRun = 0
local rumbling: { pad: Enum.UserInputType, motor: Enum.VibrationMotor }? = nil

local function rumble(def: WeaponDef)
	local shake = def.rumble
	if shake == nil or not ProfileController.settings().vibration then
		return
	end
	local pad = UserInputService:GetLastInputType()
	if string.sub(pad.Name, 1, 7) ~= "Gamepad" then
		return
	end
	local motor = if shake.large then Enum.VibrationMotor.Large else Enum.VibrationMotor.Small
	if not HapticService:IsMotorSupported(pad, motor) then
		return
	end
	rumbleRun += 1
	local run = rumbleRun
	local last = rumbling
	if last and (last.pad ~= pad or last.motor ~= motor) then
		HapticService:SetMotor(last.pad, last.motor, 0) -- the last round's motor would buzz on
	end
	rumbling = { pad = pad, motor = motor }
	HapticService:SetMotor(pad, motor, shake.strength)
	task.delay(shake.seconds, function()
		if run ~= rumbleRun then
			return -- the next round's rumble took over
		end
		local tail, tailSeconds = shake.tail, shake.tailSeconds
		if tail and tailSeconds then
			HapticService:SetMotor(pad, motor, tail)
			task.delay(tailSeconds, function()
				if run == rumbleRun then
					HapticService:SetMotor(pad, motor, 0)
				end
			end)
		else
			HapticService:SetMotor(pad, motor, 0)
		end
	end)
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
	local view = CameraController.getAimCFrame() -- not the punched picture: the punch never moves the aim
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
	-- the gun must clear what the camera sees past: anything between the muzzle and the aim point,
	-- close in, takes the round instead
	local muzzle = if def.melee then nil else muzzlePosition(character)
	if muzzle then
		local toEnd = endPoint - muzzle
		local reach = math.min(toEnd.Magnitude, MUZZLE_CHECK)
		local blocked = if reach > 0.05
			then Workspace:Raycast(muzzle, toEnd.Unit * reach, shotParams)
			else nil
		local struck = result and result.Instance
		-- only cover blocks the round: a body the gun meets first is left to the eye's ray, or the
		-- server's line-of-sight check would refuse it and a head hit could turn into a torso hit
		local body = blocked and blocked.Instance:FindFirstAncestorWhichIsA("Model")
		local isBody = body ~= nil
			and (
				body:FindFirstChildOfClass("Humanoid") ~= nil
				or body:FindFirstChildOfClass("AnimationController") ~= nil
			)
		if
			blocked
			and not isBody
			and blocked.Instance ~= struck
			and (blocked.Position - endPoint).Magnitude > 0.5
		then
			result = blocked
			endPoint = blocked.Position
			local toWall = endPoint - eye
			direction = if toWall.Magnitude > 1e-3 then toWall.Unit else direction
		end
	end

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
	if not def.melee then -- a blade moves the camera only when it lands (MeleeController)
		CameraController.recoil(
			math.rad(r.pitch) * recoilScale,
			math.rad(rng:NextNumber(-1, 1) * r.yaw + (r.drift or 0) * driftSide) * recoilScale,
			r.keep
		)
		local punch = def.punch
		if punch then
			local scoped = def.ads.sight == "Scope"
				and CameraController.getSightsAlpha() > CameraController.FIRST_PERSON_THRESHOLD
			CameraController.punch(punch, scoped)
		end
		rumble(def)
	end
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
	swingHeld = HitStopController.lost(player.Character)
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
	swingHeld = HitStopController.lost(player.Character)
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
	local breath, most = MovementController.getStamina()
	CameraController.setStaminaShare(if most > 0 then breath / most else 1)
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
			nextShotAt = GunFeel.nextShot(nextShotAt, now, 60 / def.rpm)
		end
	end
end

local function onCharacterAdded(character: Model)
	ammo = {} -- the server resends ammo on every draw
	setEquipped(nil)
	character:GetAttributeChangedSignal("WeaponModel"):Connect(weigh)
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

-- Studio only, for the recoil captures: set the player's "QaFire" attribute to a round count (and
-- "QaAim" true to aim first) and the held gun fires that many as fast as it can, trigger held for
-- an automatic, pulled each time for the rest. Where each round ended up is written to "QaImpacts"
-- ("x,y,z;x,y,z;..."), and "QaFire" goes back to 0 when it's done. Also measured: "QaAdsTime", the
-- seconds from pressing aim to 95% aimed, and "QaPunch", the view punch's pitch (degrees) every
-- frame for 0.4 s after the first round ("t:deg;...").
local qaRunning = false
local function startQaFire()
	local wanted = player:GetAttribute("QaFire")
	local def = equipped
	if qaRunning or type(wanted) ~= "number" or wanted <= 0 or def == nil or def.melee then
		return
	end
	qaRunning = true
	local impacts: { string } = {}
	local connection = WeaponController.Fired:Connect(function(_: WeaponDef, endPoint: Vector3)
		table.insert(impacts, string.format("%.3f,%.3f,%.3f", endPoint.X, endPoint.Y, endPoint.Z))
	end)
	task.spawn(function()
		if player:GetAttribute("QaAim") == true then
			local pressedAt = os.clock()
			InputController.press("Aim", true)
			while CameraController.getAimAlpha() < 0.95 and os.clock() - pressedAt < 2 do
				task.wait()
			end
			player:SetAttribute("QaAdsTime", os.clock() - pressedAt)
			task.wait(0.6)
		end
		local camera = Workspace.CurrentCamera
		local samples: { string } = {}
		local firstAt: number? = nil
		local sampler = RunService.RenderStepped:Connect(function()
			if firstAt == nil and #impacts > 0 then
				firstAt = os.clock()
			end
			if firstAt and camera and os.clock() - firstAt <= 0.4 then
				local aimed = CameraController.getAimCFrame()
				local seen = camera.CFrame
				local up = math.deg(math.asin(seen.LookVector.Y) - math.asin(aimed.LookVector.Y))
				table.insert(samples, string.format("%.4f:%.3f", os.clock() - firstAt, up))
			end
		end)
		local deadline = os.clock() + 30
		while #impacts < wanted and os.clock() < deadline and equipped == def do
			InputController.press("Fire", true)
			if def.fireMode == "Auto" then
				task.wait()
			else
				task.wait(60 / def.rpm * 0.5)
				InputController.press("Fire", false)
				task.wait(60 / def.rpm * 0.5 + 0.02)
			end
		end
		InputController.press("Fire", false)
		connection:Disconnect()
		task.wait(0.45)
		sampler:Disconnect()
		player:SetAttribute("QaPunch", table.concat(samples, ";"))
		player:SetAttribute("QaImpacts", table.concat(impacts, ";"))
		task.wait(0.5)
		InputController.press("Aim", false)
		qaRunning = false
		player:SetAttribute("QaFire", 0)
	end)
end

function WeaponController.start()
	if RunService:IsStudio() then
		player:GetAttributeChangedSignal("QaFire"):Connect(startQaFire)
	end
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
