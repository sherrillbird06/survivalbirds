--!strict
-- Blocking hand-to-hand hits (Config/Block, Util/Blocking). A player holds the block (Net.Block)
-- with a melee weapon out or bare-handed; CombatService.damage passes every hit through
-- BlockService.through, which cuts down the ones from in front. Clients pose it from the Blocking
-- attribute and sound a blocked hit from BlockedAt.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Net = require(Shared.Net)
local Weapons = require(Shared.Config.Weapons)
local Blocking = require(Shared.Util.Blocking)
local DodgeService = require(script.Parent.DodgeService)

local BlockService = { priority = 18 }

-- Never behind a gun, and never dead.
local function canBlock(character: Model): boolean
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

function BlockService.isBlocking(model: Model): boolean
	return model:GetAttribute("Blocking") == true and canBlock(model)
end

-- The damage a hit does to `victim` once their block, if it's up and faces the attacker, has cut it.
function BlockService.through(victim: Model, attacker: Model?, amount: number, weaponId: string): number
	if not BlockService.isBlocking(victim) or not DodgeService.isMelee(weaponId) then
		return amount
	end
	local root = victim:FindFirstChild("HumanoidRootPart") :: BasePart?
	local from = if attacker then attacker:FindFirstChild("HumanoidRootPart") :: BasePart? else nil
	if
		root == nil
		or from == nil
		or not Blocking.faces(root.CFrame.LookVector, from.Position - root.Position)
	then
		return amount
	end
	victim:SetAttribute("BlockedAt", Workspace:GetServerTimeNow())
	return Blocking.through(amount, true)
end

local function onBlock(player: Player, raised: boolean)
	local character = player.Character
	if character then
		character:SetAttribute("Blocking", if raised and canBlock(character) then true else nil)
	end
end

function BlockService.init()
	Net.Block:onServer(function(payload: unknown): boolean?
		return if type(payload) == "boolean" then payload else nil
	end, onBlock)
end

return BlockService
