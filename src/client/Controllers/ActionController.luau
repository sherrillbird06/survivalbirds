--!strict
-- Starts the hand-keyed actions (Config/Actions) on your own character and tells the server, so
-- everyone sees them (MovementService sets ActId / ActAt; PoseController plays them on every rig).
--   B                 wipe the mask's glass. Grime builds up on it while you wear the mask outside
--                     (dust, damp, your breath); a wipe clears it as the hand crosses the glass.
--   a fresh filter    the spent canister twisted off, a new one from the belt screwed on
--   a medkit          the injector jabbed into the thigh (a jump in health)
--   drawing           a hand to your back, holster or sheath for what comes out of it

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage.Shared
local Net = require(Shared.Net)
local Actions = require(Shared.Config.Actions)
local Masks = require(Shared.Config.Masks)
local Melee = require(Shared.Config.Melee)
local Weapons = require(Shared.Config.Weapons)
local InputController = require(script.Parent.InputController)
local WeaponController = require(script.Parent.WeaponController)

local GRIME_SECONDS = 150 -- from a clean glass to as dirty as it gets, worn outside
local WIPE_CLEARS_AT = 0.55 -- seconds into the wipe when the palm has crossed the glass

local player = Players.LocalPlayer
local current: { id: string, started: number }? = nil
local grime = 0
local wipedAt = -math.huge

local ActionController = { priority = 60 }

-- The action under way and how far into it, for the pose layer.
function ActionController.current(): { id: string, t: number }?
	-- Studio only: hold a clip at one moment to look at it (attributes on the player)
	if RunService:IsStudio() then
		local frozen = player:GetAttribute("ActFreezeId")
		local at = player:GetAttribute("ActFreezeT")
		if type(frozen) == "string" and type(at) == "number" then
			return { id = frozen, t = at }
		end
	end
	if current == nil then
		return nil
	end
	local clip = Actions.get(current.id)
	local t = os.clock() - current.started
	if clip == nil or t > clip.duration then
		current = nil
		return nil
	end
	return { id = current.id, t = t }
end

-- How dirty the mask's glass is, 0..1 (HudController/Radiation draws it).
function ActionController.grime(): number
	return grime
end

-- Starts an action unless one is under way (a draw can cut into anything).
function ActionController.play(id: string, interrupt: boolean?): boolean
	if Actions.get(id) == nil then
		return false
	end
	if current and not interrupt and ActionController.current() then
		return false
	end
	current = { id = id, started = os.clock() }
	Net.Act:fireServer(id)
	return true
end

local function alive(): (Model?, Humanoid?)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if character == nil or humanoid == nil or humanoid.Health <= 0 then
		return nil, nil
	end
	return character, humanoid
end

-- Whether the mask you have on has glass to dirty and wipe (not the IMP Savan's shroud).
local function glassOn(character: Model): boolean
	local model = character:GetAttribute("MaskModel")
	return Masks.hasGlass(if type(model) == "string" then model else nil)
end

function ActionController.start()
	InputController.on("WipeMask", function(pressed: boolean): boolean?
		local character = alive()
		if pressed and character and character:GetAttribute("Masked") == true and glassOn(character) then
			if ActionController.play("WipeMask") then
				wipedAt = os.clock()
			end
		end
		return true
	end)

	WeaponController.EquippedChanged:Connect(function(def: Weapons.WeaponDef?)
		if def == nil then
			return
		end
		-- drawn from where it rides: a blade from its sheath on the hip, the club off the back like a rifle
		local fromBack = if def.melee
			then Melee.setFor(def.id).sling.part == "UpperTorso"
			else def.class ~= "Pistol"
		local id = if fromBack then "DrawBack" elseif def.melee then "DrawSheath" else "DrawHip"
		ActionController.play(id, true)
	end)

	WeaponController.Checked:Connect(function()
		ActionController.play("CheckMag", true)
	end)

	local lastFilter = -1
	local lastHealth = -1
	player.CharacterAdded:Connect(function()
		current = nil
		grime = 0
		lastFilter = -1
		lastHealth = -1
	end)
	local function profiledAction(dt: number)
		local character, humanoid = alive()
		if character == nil or humanoid == nil then
			return
		end
		-- a fresh filter going in
		local left = character:GetAttribute("FilterLeft")
		local seconds = if type(left) == "number" then left else 0
		if lastFilter >= 0 and seconds > lastFilter + 5 then
			ActionController.play("FilterSwap", true)
		end
		lastFilter = seconds
		-- a medkit's worth of health at once
		if lastHealth >= 0 and humanoid.Health >= lastHealth + 15 then
			ActionController.play("Medkit", true)
		end
		lastHealth = humanoid.Health
		-- grime on the glass while the mask is in use; the wipe takes it off
		local inUse = character:GetAttribute("Masked") == true
			and character:GetAttribute("SafeAir") ~= true
			and glassOn(character)
		if inUse then
			grime = math.min(1, grime + dt / GRIME_SECONDS)
		end
		local sinceWipe = os.clock() - wipedAt
		if sinceWipe >= WIPE_CLEARS_AT and sinceWipe < WIPE_CLEARS_AT + 0.4 then
			grime = math.max(0, grime - dt * 4)
		end
	end
	RunService.Heartbeat:Connect(function(dt: number)
		debug.profilebegin("AG_Action")
		profiledAction(dt)
		debug.profileend()
	end)
end

return ActionController
