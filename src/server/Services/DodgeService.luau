--!strict
-- The dodge (Config/Dodge): a roll (Net.Dodge) opens a moment where hand-to-hand hits pass
-- through the player. CombatService.damage asks DodgeService.passes about every hit. Everyone
-- sees the roll's wind ring from the DodgeAt attribute (DodgeController).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Net = require(Shared.Net)
local Dodge = require(Shared.Config.Dodge)
local Weapons = require(Shared.Config.Weapons)

local dodgedAt: { [Model]: number } = setmetatable({}, { __mode = "k" }) :: any

local DodgeService = { priority = 18 }

-- Whether this hit is hand to hand (the only kind a roll slips).
function DodgeService.isMelee(weaponId: string): boolean
	if Dodge.MELEE_IDS[weaponId] then
		return true
	end
	local def = Weapons.get(weaponId)
	if def and def.melee then
		return true
	end
	for _, suffix in Dodge.MELEE_SUFFIXES do
		if string.sub(weaponId, -#suffix) == suffix then
			return true
		end
	end
	return false
end

-- Whether a hit on `victim` right now passes through them, mid-roll.
function DodgeService.passes(victim: Model, weaponId: string): boolean
	local at = dodgedAt[victim]
	return at ~= nil and os.clock() < at + Dodge.DODGE_IFRAMES and DodgeService.isMelee(weaponId)
end

local function onDodge(player: Player)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if character == nil or humanoid == nil or humanoid.Health <= 0 then
		return
	end
	local now = os.clock()
	local last = dodgedAt[character]
	if last and now - last < Dodge.DODGE_COOLDOWN then
		return
	end
	dodgedAt[character] = now
	character:SetAttribute("DodgeAt", Workspace:GetServerTimeNow())
end

function DodgeService.init()
	Net.Dodge:onServer(function(payload: unknown): boolean?
		return if payload == true then true else nil
	end, onDodge)
end

return DodgeService
