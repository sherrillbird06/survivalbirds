--!strict
-- Inventory, stash and equipped items (brief §4.3, §10), stored in the player's
-- profile. The server is the only place items are created (each with a fresh
-- GUID) or destroyed; moves between inventory and stash move the same entry,
-- so nothing can be duplicated. Equipped gear sets armor and max health; ammo
-- is an inventory item that CombatService draws on for reloads. Gear found in
-- the Contested Zone is contaminated (Config/Pvp): capped in number, it can't
-- be equipped or stashed until extracted, which moves it clean to the stash.

local CollectionService = game:GetService("CollectionService")
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Signal = require(ReplicatedStorage.Packages.Signal)

local Shared = ReplicatedStorage.Shared
local Types = require(Shared.Types)
local Net = require(Shared.Net)
local Guard = require(Shared.Util.Guard)
local GearStats = require(Shared.Util.GearStats)
local WearSlots = require(Shared.Util.WearSlots)
local ItemRoll = require(Shared.Util.ItemRoll)
local Supplies = require(Shared.Util.Supplies)
local Kit = require(Shared.Util.Kit)
local Items = require(Shared.Config.Items)
local Upkeep = require(Shared.Config.Upkeep)
local Rarities = require(Shared.Config.Rarities)
local Wearables = require(Shared.Config.Wearables)
local Weapons = require(Shared.Config.Weapons)
local PvpConfig = require(Shared.Config.Pvp)
local DataService = require(script.Parent.DataService)

type Item = Types.ItemInstance

local BASE_HEALTH = 100
local STASH_TAG = "StashStation"
local AMMO_TAG = "AmmoStation"
local STATION_RANGE = 14 -- studs from a station to use it
-- a safehouse ammo box only tops you up to a magazine or so: rounds are scarce
local RESUPPLY: { [string]: number } = { Ammo556 = 30, Ammo9mm = 12, Ammo762 = 5 }
local KNIFE = "Knife"
-- the issued kit is old and tired: rolled at a low gear score
local ISSUED_LEVEL = 60

local stats: { [Player]: Types.PlayerStats } = {}

local InventoryService = {
	priority = 10,
	-- Fires (player) after any change to the inventory, equipped items or stats.
	Changed = Signal.new(),
	-- Fires (player, itemId, count) for items picked up in the world (announced grants).
	Collected = Signal.new(),
	-- a gun was cleaned or serviced (CombatService re-sends its state)
	Maintained = Signal.new(),
}

local function equippedMap(profile: Types.Profile): { [string]: string }
	return profile.characters[1].equipped
end

-- Puts an item on in every slot it fills, taking off whatever held those slots (WearSlots).
local function wear(profile: Types.Profile, item: Item, template: Items.ItemTemplate)
	profile.characters[1].equipped = WearSlots.occupy(equippedMap(profile), item.id, Items.slotsOf(template))
end

local function takeOff(profile: Types.Profile, instanceId: string)
	profile.characters[1].equipped = WearSlots.release(equippedMap(profile), instanceId)
end

local function findIn(list: { Item }, itemId: string): (Item?, number?)
	for index, item in list do
		if item.id == itemId then
			return item, index
		end
	end
	return nil, nil
end

local function isEquipped(profile: Types.Profile, itemId: string): boolean
	for _, equippedId in equippedMap(profile) do
		if equippedId == itemId then
			return true
		end
	end
	return false
end

local function contaminatedIn(list: { Item }): number
	local total = 0
	for _, item in list do
		if item.contaminated then
			total += 1
		end
	end
	return total
end

local function toRoll(item: Item, count: number?): ItemRoll.Roll
	return {
		itemId = item.itemId,
		rarity = item.rarity,
		level = item.level,
		rolls = item.rolls,
		talent = item.talent,
		count = count,
		contaminated = item.contaminated,
		loaded = item.loaded,
		condition = item.condition,
		jammed = item.jammed,
		issued = item.issued,
	}
end

local function nearTag(player: Player, tag: string): boolean
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if root == nil then
		return false
	end
	for _, station in CollectionService:GetTagged(tag) do
		if station:IsA("BasePart") and (station.Position - root.Position).Magnitude <= STATION_RANGE then
			return true
		end
	end
	return false
end

function InventoryService.notify(
	player: Player,
	text: string,
	kind: "Loot" | "Info" | "Warning" | "Quest",
	rarity: string?
)
	Net.Notify:fireClient(player, { text = text, kind = kind, rarity = rarity })
end

function InventoryService.getStats(player: Player): Types.PlayerStats?
	return stats[player]
end

function InventoryService.getEquipped(player: Player, slot: string): Item?
	local profile = DataService.get(player)
	if profile == nil then
		return nil
	end
	local itemId = equippedMap(profile)[slot]
	return if itemId then (findIn(profile.inventory, itemId)) else nil
end

local function maxWeight(player: Player): number
	local current = stats[player]
	return if current then current.carry else Items.BASE_CARRY
end

local function sendSnapshot(player: Player)
	local profile = DataService.get(player)
	local current = stats[player]
	if profile == nil or current == nil then
		return
	end
	Net.InventorySnapshot:fireClient(player, {
		inventory = profile.inventory,
		stash = profile.stash,
		equipped = equippedMap(profile),
		seen = profile.seen or {},
		weight = GearStats.weight(profile.inventory),
		maxWeight = current.carry,
		stats = current,
		atStash = nearTag(player, STASH_TAG),
	})
	InventoryService.Changed:Fire(player)
end

-- Recomputes gear stats and applies armor and max health to the character.
local function refreshStats(player: Player, refill: boolean)
	local profile = DataService.get(player)
	if profile == nil or player.Parent == nil then
		return -- not after they've gone (a combat-log's strip runs then): stats[player] is cleared
	end
	-- everything worn, a one-piece counted once however many slots it fills
	local gear = {}
	for _, slot in Items.WEAR_SLOTS do
		local item = InventoryService.getEquipped(player, slot)
		if item and not table.find(gear, item) then
			table.insert(gear, item)
		end
	end
	local computed = GearStats.compute(gear)
	stats[player] = computed

	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if character and humanoid and humanoid.Health > 0 then
		local maxHealth = BASE_HEALTH + computed.health
		local ratio = humanoid.Health / humanoid.MaxHealth
		humanoid.MaxHealth = maxHealth
		humanoid.Health = if refill then maxHealth else math.min(maxHealth, ratio * maxHealth)
		-- Armor keeps its fill ratio across gear swaps (so swapping can't refill it),
		-- except at a stash, where the safehouse tops it up.
		local armor = character:GetAttribute("Armor")
		local oldMax = character:GetAttribute("MaxArmor")
		local current = if refill or nearTag(player, STASH_TAG)
			then computed.armor
			elseif type(armor) == "number" and type(oldMax) == "number" then GearStats.armorAfterChange(
				armor,
				oldMax,
				computed.armor
			)
			else 0
		character:SetAttribute("MaxArmor", computed.armor)
		character:SetAttribute("Armor", current)
		character:SetAttribute("Concealment", computed.concealment) -- read by watchers (Config/Stealth)
	end
end

-- Adds rolled items. Stackables merge into existing stacks. Returns the rolls that didn't fit.
-- Announced grants toast; they also count as world pickups (Collected) unless `pickup` is false.
function InventoryService.grant(
	player: Player,
	rolls: { ItemRoll.Roll },
	announce: boolean,
	pickup: boolean?
): { ItemRoll.Roll }
	local profile = DataService.get(player)
	if profile == nil then
		return rolls
	end
	local overflow = {}
	local collected: { [string]: number } = {}
	local weight = GearStats.weight(profile.inventory)
	local limit = maxWeight(player)
	local contaminated = contaminatedIn(profile.inventory)
	local bagFull = false
	for _, roll in rolls do
		local template = Items.get(roll.itemId)
		if template then
			local count = roll.count or 1
			local added = template.weight * count
			if roll.contaminated and contaminated >= PvpConfig.CONTAMINATED.limit then
				table.insert(overflow, roll)
				bagFull = true
			elseif weight + added > limit + 1e-6 then
				table.insert(overflow, roll)
			else
				weight += added
				if roll.contaminated then
					contaminated += 1
				end
				-- owned at least once: the pack stops tagging it NEW once it's been looked at
				profile.seen = profile.seen or {}
				profile.seen[roll.itemId] = true
				local stacked = false
				if template.maxStack and not roll.contaminated then
					for _, item in profile.inventory do
						if
							ItemRoll.canMerge(item, roll)
							and (item.count or 0) + count <= template.maxStack
						then
							item.count = (item.count or 0) + count
							stacked = true
							break
						end
					end
				end
				if not stacked then
					local entry: Item = {
						id = HttpService:GenerateGUID(false),
						itemId = roll.itemId,
						rarity = roll.rarity,
						level = roll.level,
						rolls = roll.rolls,
						talent = roll.talent,
						count = roll.count,
						contaminated = roll.contaminated,
						loaded = roll.loaded,
						condition = roll.condition,
						jammed = roll.jammed,
						issued = roll.issued,
					}
					table.insert(profile.inventory, entry)
				end
				if announce then
					local rarity = Rarities.get(roll.rarity)
					local label = if template.maxStack
						then `+{count} {template.displayName}`
						else `{string.upper(rarity.displayName)} {template.displayName}`
					InventoryService.notify(player, label, "Loot", roll.rarity)
					if pickup ~= false then
						collected[template.id] = (collected[template.id] or 0) + count
					end
				end
			end
		end
	end
	if #overflow > 0 and announce then
		InventoryService.notify(
			player,
			if bagFull then "CONTAMINATED BAG FULL" else "INVENTORY FULL",
			"Warning"
		)
	end
	sendSnapshot(player)
	for itemId, count in collected do
		InventoryService.Collected:Fire(player, itemId, count)
	end
	return overflow
end

-- Puts rolled items straight into the stash (quest rewards that didn't fit), ignoring capacity.
-- Issued kit never goes in a stash: such rolls are skipped.
function InventoryService.toStash(player: Player, rolls: { ItemRoll.Roll })
	local profile = DataService.get(player)
	if profile == nil then
		return
	end
	for _, roll in rolls do
		if roll.issued then
			continue
		end
		table.insert(profile.stash, {
			id = HttpService:GenerateGUID(false),
			itemId = roll.itemId,
			rarity = roll.rarity,
			level = roll.level,
			rolls = roll.rolls,
			talent = roll.talent,
			count = roll.count,
		})
	end
	sendSnapshot(player)
end

-- Contaminated items carried (Config/Pvp).
function InventoryService.countContaminated(player: Player): number
	local profile = DataService.get(player)
	return if profile then contaminatedIn(profile.inventory) else 0
end

-- Removes carried, unequipped items: `share` says how many units of each to
-- take (0 keeps it). Returns what was taken, as rolls for dropping.
-- With `everything`, what is equipped falls too, not only what is carried.
-- The knife and the issued kit never come out: they can't be looted (removeIssued takes the kit).
function InventoryService.strip(
	player: Player,
	share: (item: Item, template: Items.ItemTemplate) -> number,
	everything: boolean?
): { ItemRoll.Roll }
	local profile = DataService.get(player)
	if profile == nil then
		return {}
	end
	local taken = {}
	for index = #profile.inventory, 1, -1 do
		local item = profile.inventory[index]
		local template = Items.get(item.itemId)
		local worn = isEquipped(profile, item.id)
		local keeps = item.itemId == KNIFE or item.issued == true
		if template and worn and everything and not keeps and template.slot then
			takeOff(profile, item.id)
			worn = false
		end
		if template and not worn and not keeps then
			local have = item.count or 1
			local units = math.clamp(math.floor(share(item, template)), 0, have)
			if units > 0 then
				table.insert(taken, toRoll(item, if template.maxStack then units else item.count))
				if units >= have then
					table.remove(profile.inventory, index)
				else
					item.count = have - units
				end
			end
		end
	end
	if #taken > 0 then
		if everything then
			refreshStats(player, false)
		end
		sendSnapshot(player)
	end
	return taken
end

-- A death: every piece of issued kit is gone, worn or carried. Returns how many went.
function InventoryService.removeIssued(player: Player): number
	local profile = DataService.get(player)
	if profile == nil then
		return 0
	end
	local removed = 0
	for index = #profile.inventory, 1, -1 do
		local item = profile.inventory[index]
		if item.issued then
			takeOff(profile, item.id)
			table.remove(profile.inventory, index)
			removed += 1
		end
	end
	profile.kitDue = true -- a fresh kit at the next spawn
	if removed > 0 then
		refreshStats(player, false)
		sendSnapshot(player)
	end
	return removed
end

-- Extraction: every contaminated item carried moves to the stash, clean.
-- Returns how many moved.
function InventoryService.extract(player: Player): number
	local profile = DataService.get(player)
	if profile == nil then
		return 0
	end
	local moved = 0
	for index = #profile.inventory, 1, -1 do
		local item = profile.inventory[index]
		if item.contaminated then
			item.contaminated = nil
			table.remove(profile.inventory, index)
			table.insert(profile.stash, item)
			moved += 1
		end
	end
	if moved > 0 then
		sendSnapshot(player)
	end
	return moved
end

-- Units of one item template carried (stacks summed).
-- A copy of one item instance as it would be handed to someone else (a trade): the same rolls.
function InventoryService.describe(player: Player, instanceId: string, count: number): ItemRoll.Roll?
	local profile = DataService.get(player)
	local item = if profile then findIn(profile.inventory, instanceId) else nil
	if item == nil then
		return nil
	end
	local have = item.count or 1
	return toRoll(item, if item.count then math.clamp(count, 1, have) else nil)
end

-- Weight free in the pack.
function InventoryService.freeWeight(player: Player): number
	local profile = DataService.get(player)
	if profile == nil then
		return 0
	end
	return maxWeight(player) - GearStats.weight(profile.inventory)
end

-- Whether an item instance is in one of the slots (worn, or in hand).
function InventoryService.isWorn(player: Player, instanceId: string): boolean
	local profile = DataService.get(player)
	return profile ~= nil and isEquipped(profile, instanceId)
end

-- Re-sends the pack and recomputes stats after an outside change to the profile.
function InventoryService.refresh(player: Player)
	refreshStats(player, false)
	sendSnapshot(player)
end

-- The workbench service: every gun carried cleaned.
function InventoryService.service(player: Player)
	local profile = DataService.get(player)
	if profile == nil then
		return
	end
	for _, item in profile.inventory do
		local template = Items.get(item.itemId)
		if template and template.kind == "Weapon" then
			-- as good as it can be made: new, or a makeshift gun's best (Config/Upkeep ceiling)
			local condition = Upkeep.serviced(item.condition or 1, Upkeep.ceiling(template))
			item.condition = if condition < 1 then condition else nil
			item.jammed = nil
		end
	end
	InventoryService.Maintained:Fire(player)
	sendSnapshot(player)
end

-- Puts an item from the pack on, in every slot it fills (QA, the issued kit).
function InventoryService.equip(player: Player, itemId: string)
	local profile = DataService.get(player)
	if profile == nil then
		return
	end
	local item = findIn(profile.inventory, itemId)
	local template = item and Items.get(item.itemId)
	if item == nil or template == nil or template.slot == nil or item.contaminated then
		return
	end
	wear(profile, item, template)
	refreshStats(player, false)
	sendSnapshot(player)
end

-- Takes `count` (all of it if not a stack) of one item instance out of the pack (sold to a
-- trader, handed over in a trade). Returns how many went.
function InventoryService.removeInstance(player: Player, instanceId: string, count: number): number
	local profile = DataService.get(player)
	if profile == nil then
		return 0
	end
	local item, index = findIn(profile.inventory, instanceId)
	if item == nil or index == nil then
		return 0
	end
	local have = item.count or 1
	local taken = math.clamp(count, 1, have)
	if item.count and taken < have then
		item.count = have - taken
	else
		table.remove(profile.inventory, index)
		local equipped = equippedMap(profile)
		for slot, held in equipped do
			if held == instanceId then
				equipped[slot] = nil
			end
		end
	end
	refreshStats(player, false)
	sendSnapshot(player)
	return taken
end

-- Units of an item template carried. By default issued kit doesn't count (a quest or a recipe
-- can't take it, Util/Supplies); "any" counts it too (the mask's spare filters).
function InventoryService.countItem(player: Player, itemId: string, mode: Supplies.Mode?): number
	local profile = DataService.get(player)
	local items: { Types.ItemInstance } = if profile then profile.inventory else {}
	return Supplies.count(items, itemId, mode or "found")
end

-- Takes up to `amount` units of an item template from the inventory; returns how many. By default
-- never issued kit; "issuedFirst" burns issued stacks before found ones (Util/Supplies).
function InventoryService.takeItem(
	player: Player,
	itemId: string,
	amount: number,
	mode: Supplies.Mode?
): number
	local profile = DataService.get(player)
	if profile == nil then
		return 0
	end
	local plan = Supplies.plan(
		profile.inventory,
		itemId,
		amount,
		mode or "found",
		function(id: string): boolean
			return isEquipped(profile, id)
		end
	)
	local taken = 0
	local emptied: { number } = {}
	for _, take in plan do
		local item = profile.inventory[take.index]
		item.count = (item.count or 1) - take.units
		taken += take.units
		if item.count <= 0 then
			table.insert(emptied, take.index)
		end
	end
	table.sort(emptied, function(a: number, b: number): boolean
		return a > b
	end)
	for _, index in emptied do
		table.remove(profile.inventory, index)
	end
	if taken > 0 then
		sendSnapshot(player)
	end
	return taken
end

function InventoryService.countAmmo(player: Player, caliber: string): number
	local profile = DataService.get(player)
	if profile == nil then
		return 0
	end
	local total = 0
	for _, item in profile.inventory do
		local template = Items.get(item.itemId)
		if template and template.caliber == caliber then
			total += item.count or 0
		end
	end
	return total
end

-- Removes up to `amount` rounds of `caliber`; returns how many were taken.
function InventoryService.consumeAmmo(player: Player, caliber: string, amount: number): number
	local profile = DataService.get(player)
	if profile == nil then
		return 0
	end
	local taken = 0
	for index = #profile.inventory, 1, -1 do
		local item = profile.inventory[index]
		local template = Items.get(item.itemId)
		if taken < amount and template and template.caliber == caliber then
			local use = math.min(item.count or 0, amount - taken)
			item.count = (item.count or 0) - use
			taken += use
			if (item.count or 0) <= 0 then
				table.remove(profile.inventory, index)
			end
		end
	end
	if taken > 0 then
		sendSnapshot(player)
	end
	return taken
end

local function useConsumable(player: Player, item: Item, template: Items.ItemTemplate): boolean
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if character == nil or humanoid == nil or humanoid.Health <= 0 then
		return false
	end
	local amount = template.amount or 0
	if template.use == "Heal" then
		if humanoid.Health >= humanoid.MaxHealth then
			InventoryService.notify(player, "HEALTH FULL", "Info")
			return false
		end
		humanoid.Health = math.min(humanoid.MaxHealth, humanoid.Health + amount)
	elseif template.use == "Armor" then
		local armor = character:GetAttribute("Armor")
		local maxArmor = character:GetAttribute("MaxArmor")
		if type(armor) ~= "number" or type(maxArmor) ~= "number" or armor >= maxArmor then
			InventoryService.notify(
				player,
				if maxArmor == 0 then "NO ARMOR EQUIPPED" else "ARMOR FULL",
				"Info"
			)
			return false
		end
		character:SetAttribute("Armor", math.min(maxArmor, armor + amount))
	elseif template.use == "Clean" then
		-- the gun in your hands, or failing that the one on your back, then in your holster
		local drawn = character:GetAttribute("Weapon")
		local target: Item? = nil
		for _, slot in { "Primary", "Sidearm" } do
			local gun = InventoryService.getEquipped(player, slot)
			local gunTemplate = gun and Items.get(gun.itemId)
			if gun and gunTemplate and (target == nil or gunTemplate.weaponId == drawn) then
				target = gun
			end
		end
		if target == nil then
			InventoryService.notify(player, "NO GUN TO CLEAN", "Info")
			return false
		end
		local targetTemplate = Items.get(target.itemId)
		local ceiling = if targetTemplate then Upkeep.ceiling(targetTemplate) else 1
		if (target.condition or 1) >= ceiling - 0.01 and not target.jammed then
			InventoryService.notify(player, "IT'S CLEAN ALREADY", "Info")
			return false
		end
		target.condition = Upkeep.cleaned(target.condition or 1, amount, ceiling)
		target.jammed = nil
		InventoryService.Maintained:Fire(player)
	else
		return false
	end
	item.count = (item.count or 1) - 1
	return true
end

local function moveStack(from: { Item }, index: number, to: { Item })
	local item = table.remove(from, index) :: Item
	local template = Items.get(item.itemId)
	if template and template.maxStack then
		for _, existing in to do
			if
				ItemRoll.canMerge(existing, item)
				and (existing.count or 0) + (item.count or 0) <= template.maxStack
			then
				existing.count = (existing.count or 0) + (item.count or 0)
				return
			end
		end
	end
	table.insert(to, item)
end

local function handleAction(player: Player, request: Types.InventoryAction)
	local profile = DataService.get(player)
	if profile == nil then
		return
	end
	local equipped = equippedMap(profile)
	local item, index = findIn(profile.inventory, request.itemId)
	local action = request.action

	if action == "Take" then
		local stored, stashIndex = findIn(profile.stash, request.itemId)
		if stored and stashIndex and nearTag(player, STASH_TAG) then
			local template = Items.get(stored.itemId)
			local added = if template then template.weight * (stored.count or 1) else 0
			if GearStats.weight(profile.inventory) + added > maxWeight(player) + 1e-6 then
				InventoryService.notify(player, "TOO HEAVY TO CARRY", "Warning")
			else
				moveStack(profile.stash, stashIndex, profile.inventory)
			end
		end
		sendSnapshot(player)
		return
	end

	if item == nil or index == nil then
		return
	end
	local template = Items.get(item.itemId)
	if template == nil then
		return
	end

	if item.contaminated and (action == "Equip" or action == "Store") then
		InventoryService.notify(player, "CONTAMINATED: EXTRACT IT FIRST", "Warning")
	elseif action == "Equip" and template.slot then
		wear(profile, item, template)
		refreshStats(player, false)
	elseif action == "Unequip" and WearSlots.isWorn(equipped, item.id) then
		takeOff(profile, item.id)
		refreshStats(player, false)
	elseif item.issued and (action == "Store" or action == "Discard") then
		InventoryService.notify(
			player,
			if action == "Store" then "ISSUED KIT CAN'T BE STORED" else "ISSUED KIT CAN'T BE DROPPED",
			"Warning"
		)
	elseif action == "Store" then
		if not nearTag(player, STASH_TAG) then
			InventoryService.notify(player, "GO TO A STASH", "Info")
		elseif isEquipped(profile, item.id) then
			InventoryService.notify(player, "UNEQUIP IT FIRST", "Info")
		elseif #profile.stash >= Items.STASH_CAPACITY then
			InventoryService.notify(player, "STASH FULL", "Warning")
		else
			moveStack(profile.inventory, index, profile.stash)
		end
	elseif action == "Discard" then
		if isEquipped(profile, item.id) then
			InventoryService.notify(player, "UNEQUIP IT FIRST", "Info")
		else
			table.remove(profile.inventory, index)
		end
	elseif action == "Use" and template.use then
		if useConsumable(player, item, template) and (item.count or 0) <= 0 then
			table.remove(profile.inventory, index)
		end
	end
	sendSnapshot(player)
end

local function validateAction(payload: unknown): Types.InventoryAction?
	local raw = Guard.table(payload, 2)
	if raw == nil then
		return nil
	end
	local action = Guard.oneOf(raw.action, { "Equip", "Unequip", "Store", "Take", "Discard", "Use" })
	local itemId = Guard.string(raw.itemId, 64)
	if action == nil or itemId == nil then
		return nil
	end
	return { action = action :: any, itemId = itemId }
end

-- The issued kit (Config/Wearables): every piece you have no issued one of is handed out again,
-- the P9 with a full magazine, and the pieces meant to be worn go on where their slots are free.
-- Runs on joining and on every respawn, so it's back after a death and never doubled. `extra` (the
-- knife) is granted with it, in one go, so the pack's first snapshot has the whole starting kit.
local function ensureIssuedKit(player: Player, profile: Types.Profile, extra: { ItemRoll.Roll })
	local function issuedOf(itemId: string): Item?
		for _, item in profile.inventory do
			if item.issued and item.itemId == itemId then
				return item
			end
		end
		return nil
	end
	local rng = Random.new()
	local rolls = table.clone(extra)
	local due = Kit.toGrant(profile.inventory, profile.kitDue ~= false, Wearables.KIT)
	for _, entry in due do
		local template = Items.get(entry.item)
		if template then
			local roll = if template.maxStack
				then ItemRoll.stack(template, entry.count or 1)
				else ItemRoll.equipment(template, entry.rarity or "Worn", ISSUED_LEVEL, rng)
			roll.issued = true
			local weapon = if template.weaponId then Weapons.get(template.weaponId) else nil
			if weapon and not weapon.melee then
				roll.loaded = weapon.magSize
			end
			table.insert(rolls, roll)
		end
	end
	if #rolls > 0 then
		local overflow = InventoryService.grant(player, rolls, false)
		local short = false
		for _, roll in overflow do
			short = short or roll.issued == true
		end
		-- still due if some of it didn't fit: the rest goes out at the next spawn
		profile.kitDue = short
		if short then
			InventoryService.notify(player, "NO ROOM FOR ALL YOUR ISSUED KIT", "Warning")
		end
	end
	-- put on what was just handed out, where the slots are free (what you took off stays off)
	for _, entry in due do
		local item = if entry.wear then issuedOf(entry.item) else nil
		local template = item and Items.get(item.itemId)
		if item and template and not WearSlots.isWorn(equippedMap(profile), item.id) then
			local free = true
			for _, slot in Items.slotsOf(template) do
				if equippedMap(profile)[slot] ~= nil then
					free = false
				end
			end
			if free then
				wear(profile, item, template)
			end
		end
	end
end

-- Everyone always has a knife in their pack: given on joining and again on every respawn. It
-- goes in the pack, not the sheath; sheathing it is up to you. The roll for one, if it's missing.
local function knifeRoll(profile: Types.Profile): { ItemRoll.Roll }
	local template = Items.get(KNIFE)
	if template == nil or template.slot == nil then
		return {}
	end
	local function find(): Item?
		for _, item in profile.inventory do
			if item.itemId == KNIFE then
				return item
			end
		end
		return nil
	end
	return if find() == nil then { ItemRoll.equipment(template, "Standard", 100, Random.new()) } else {}
end

local function promptOn(
	station: Instance,
	actionText: string,
	objectText: string,
	onTriggered: (Player) -> ()
)
	if not station:IsA("BasePart") then
		return
	end
	local prompt = Instance.new("ProximityPrompt")
	prompt.Style = Enum.ProximityPromptStyle.Custom -- drawn by HudController/Prompts
	prompt.ActionText = actionText
	prompt.ObjectText = objectText
	prompt.KeyboardKeyCode = Enum.KeyCode.F
	prompt.GamepadKeyCode = Enum.KeyCode.DPadUp -- X is dive roll
	prompt.HoldDuration = 0
	prompt.MaxActivationDistance = 7
	prompt.RequiresLineOfSight = false
	prompt.Parent = station
	prompt.Triggered:Connect(onTriggered)
end

local function resupply(player: Player)
	local profile = DataService.get(player)
	if profile == nil then
		return
	end
	local rolls = {}
	for itemId, target in RESUPPLY do
		local template = Items.get(itemId)
		local have = if template and template.caliber
			then InventoryService.countAmmo(player, template.caliber)
			else 0
		if template and have < target then
			table.insert(rolls, ItemRoll.stack(template, target - have))
		end
	end
	if #rolls == 0 then
		InventoryService.notify(player, "AMMO FULL", "Info")
		return
	end
	InventoryService.grant(player, rolls, true)
end

function InventoryService.init()
	Net.InventoryAction:onServer(validateAction, handleAction)
end

function InventoryService.start()
	local function onProfile(player: Player, profile: Types.Profile)
		refreshStats(player, true)
		ensureIssuedKit(player, profile, knifeRoll(profile))
		refreshStats(player, true)
		sendSnapshot(player)
	end
	DataService.ProfileLoaded:Connect(onProfile)
	for _, player in Players:GetPlayers() do
		local profile = DataService.get(player)
		if profile then
			onProfile(player, profile)
		end
	end

	local function onPlayer(player: Player)
		player.CharacterAdded:Connect(function(character: Model)
			character:WaitForChild("Humanoid")
			local profile = DataService.get(player)
			if profile then
				ensureIssuedKit(player, profile, knifeRoll(profile))
			end
			refreshStats(player, true) -- full health and armor on respawn
			sendSnapshot(player)
		end)
	end
	Players.PlayerAdded:Connect(onPlayer)
	for _, player in Players:GetPlayers() do
		onPlayer(player)
	end
	Players.PlayerRemoving:Connect(function(player: Player)
		stats[player] = nil
	end)

	local function stashStation(station: Instance)
		promptOn(station, "Open Stash", "Stash", function(player: Player)
			sendSnapshot(player)
			Net.OpenInventory:fireClient(player, "Stash")
		end)
	end
	CollectionService:GetInstanceAddedSignal(STASH_TAG):Connect(stashStation)
	for _, station in CollectionService:GetTagged(STASH_TAG) do
		stashStation(station)
	end

	local function ammoStation(station: Instance)
		promptOn(station, "Resupply", "Ammo", resupply)
	end
	CollectionService:GetInstanceAddedSignal(AMMO_TAG):Connect(ammoStation)
	for _, station in CollectionService:GetTagged(AMMO_TAG) do
		ammoStation(station)
	end
end

return InventoryService
