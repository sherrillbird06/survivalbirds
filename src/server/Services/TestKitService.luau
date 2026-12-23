--!strict
-- The testers' weapon menu, server side (Config/TestMode). A tester names a weapon; it goes in their
-- pack if it isn't there, into its slot, clean, with a full magazine and all the spare rounds it
-- carries. Asking again fills it back up. Everyone else is refused here, whatever their client does.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage.Shared
local Net = require(Shared.Net)
local Types = require(Shared.Types)
local Guard = require(Shared.Util.Guard)
local ItemRoll = require(Shared.Util.ItemRoll)
local Areas = require(Shared.Config.Areas)
local Items = require(Shared.Config.Items)
local Weapons = require(Shared.Config.Weapons)
local TestMode = require(script.Parent.Parent.Config.TestMode)
local DataService = require(script.Parent.DataService)
local InventoryService = require(script.Parent.InventoryService)

local NOTICE_DELAY = 5 -- after the arrival notices

local rng = Random.new()

local TestKitService = { priority = 46 }

local function carried(player: Player, itemId: string): Types.ItemInstance?
	local profile = DataService.get(player)
	if profile then
		for _, item in profile.inventory do
			if item.itemId == itemId and not item.contaminated then
				return item
			end
		end
	end
	return nil
end

local function give(player: Player, itemId: string)
	if not TestMode.isTester(player) or DataService.get(player) == nil then
		return
	end
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if humanoid == nil or humanoid.Health <= 0 then
		return
	end
	local template = Items.get(itemId)
	local def = if template and template.weaponId then Weapons.get(template.weaponId) else nil
	if template == nil or def == nil then
		return
	end

	-- the gun and its rounds go in together or not at all
	local rolls = {}
	if carried(player, itemId) == nil then
		table.insert(rolls, ItemRoll.equipment(template, "Standard", 100, rng))
	end
	local ammo = if def.melee then nil else Items.ammoFor(def.caliber)
	if ammo then
		local short = def.reserveMax - InventoryService.countAmmo(player, def.caliber)
		if short > 0 then
			table.insert(rolls, ItemRoll.stack(ammo, short))
		end
	end
	local weight = 0
	for _, roll in rolls do
		local rolled = Items.get(roll.itemId)
		weight += if rolled then rolled.weight * (roll.count or 1) else 0
	end
	if weight > InventoryService.freeWeight(player) + 1e-6 then
		InventoryService.notify(player, "NO ROOM · DROP SOMETHING FIRST", "Warning")
		return
	end
	if #rolls > 0 then
		InventoryService.grant(player, rolls, false)
	end

	local item = carried(player, itemId)
	if item == nil then
		return
	end
	item.jammed = nil
	if not def.melee then
		item.condition = template.maxCondition -- nil is new; a makeshift gun's best is lower
		item.loaded = def.magSize
	end
	InventoryService.equip(player, item.id)
end

function TestKitService.init()
	Net.TestKit:onServer(function(payload: unknown): string?
		local itemId = Guard.string(payload, 40)
		local template = if itemId then Items.get(itemId) else nil
		return if template and table.find(Items.weapons(), template) then template.id else nil
	end, give)
end

function TestKitService.start()
	if not TestMode.ENABLED then
		return
	end
	if not RunService:IsStudio() and game.GameId ~= Areas.UNIVERSE_ID then
		warn("[TestMode] The switch is on but does nothing: this isn't the Aftergrowth test game.")
		return
	end
	warn("[TestMode] ON: testers get the weapon menu and a separate save. Turn it off before a release.")
	local function onPlayer(player: Player)
		if not TestMode.isTester(player) then
			return
		end
		player:SetAttribute("TestKit", true) -- only tells their client to offer the menu
		player.CharacterAdded:Once(function()
			task.wait(NOTICE_DELAY)
			if player.Parent == Players then
				InventoryService.notify(player, "TEST MODE · P OR HOLD D-PAD DOWN FOR WEAPONS", "Info")
			end
		end)
	end
	Players.PlayerAdded:Connect(onPlayer)
	for _, player in Players:GetPlayers() do
		onPlayer(player)
	end
end

return TestKitService
