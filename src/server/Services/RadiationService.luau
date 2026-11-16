--!strict
-- The fallout (Config/Radiation). Once a second, for every living player: in clean air (the
-- Undercroft) the dose bleeds away; outside, a mask with a filter keeps it from climbing and burns
-- the filter down, putting in the next one from the pack when it runs out; with no mask or no
-- filter the dose climbs, and past SICK_AT it does damage. The character carries the state for
-- the HUD: RadDose (0..1), FilterLeft (seconds), Filters (spares), Masked, CleanAir.
-- Every respawn hands out a worn mask and a filter if you have none, so a fresh character
-- isn't trapped underground.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local Radiation = require(Shared.Config.Radiation)
local Items = require(Shared.Config.Items)
local Map = require(Shared.Config.Map)
local ItemRoll = require(Shared.Util.ItemRoll)

local DataService = require(script.Parent.DataService)
local InventoryService = require(script.Parent.InventoryService)
local ZoneService = require(script.Parent.ZoneService)

local doses: { [Player]: number } = {}

local RadiationService = { priority = 60 }

-- How hot the air is where the player stands (Config/Radiation LEVEL_SCALE).
local function levelAt(player: Player, root: BasePart): number
	for zoneId, level in Radiation.HOT_ZONES do
		if ZoneService.isIn(player, zoneId) then
			return level
		end
	end
	local district = Map.districtAt(root.Position.X, root.Position.Z)
	return if district then math.clamp(district.tier, 1, 3) else 1
end

local function inCleanAir(player: Player): boolean
	for _, zoneId in Radiation.CLEAN_ZONES do
		if ZoneService.isIn(player, zoneId) then
			return true
		end
	end
	return false
end

-- A worn mask and a filter for anyone who has neither, so nobody is stuck underground.
local function kitOut(player: Player)
	local profile = DataService.get(player)
	if profile == nil then
		return
	end
	local rolls = {}
	if InventoryService.getEquipped(player, "Mask") == nil then
		local hasMask = false
		for _, item in profile.inventory do
			local template = Items.get(item.itemId)
			if template and template.slot == "Mask" then
				hasMask = true
				break
			end
		end
		local mask = Items.get(Radiation.RESPAWN_MASK)
		if not hasMask and mask then
			table.insert(rolls, ItemRoll.equipment(mask, "Worn", 60, Random.new()))
		end
	end
	local filter = Items.get(Radiation.FILTER_ITEM)
	if filter and profile.filterSeconds <= 0 and InventoryService.countItem(player, filter.id) <= 0 then
		table.insert(rolls, ItemRoll.stack(filter, Radiation.RESPAWN_FILTERS))
	end
	if #rolls > 0 then
		InventoryService.grant(player, rolls, false)
	end
	-- put the mask on if it isn't
	if InventoryService.getEquipped(player, "Mask") == nil then
		for _, item in profile.inventory do
			local template = Items.get(item.itemId)
			if template and template.slot == "Mask" then
				InventoryService.equip(player, item.id)
				break
			end
		end
	end
end

local function step(player: Player)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local profile = DataService.get(player)
	if character == nil or humanoid == nil or humanoid.Health <= 0 or profile == nil then
		return
	end
	local dose = doses[player] or 0
	local clean = inCleanAir(player)
	local root = character:FindFirstChild("HumanoidRootPart") :: BasePart?
	local level = if clean or root == nil then 0 else levelAt(player, root)
	local scale = Radiation.LEVEL_SCALE[level] or 1
	local masked = InventoryService.getEquipped(player, "Mask") ~= nil
	local spares = InventoryService.countItem(player, Radiation.FILTER_ITEM)
	local protected = false
	if clean then
		dose = math.max(0, dose - Radiation.DECAY_SAFE)
	else
		if masked and profile.filterSeconds <= 0 and spares > 0 then
			-- the old one's spent: the next goes in
			if InventoryService.takeItem(player, Radiation.FILTER_ITEM, 1) > 0 then
				profile.filterSeconds = Radiation.FILTER_SECONDS
				spares -= 1
				InventoryService.notify(player, "NEW FILTER IN", "Info")
			end
		end
		protected = masked and profile.filterSeconds > 0
		if protected then
			profile.filterSeconds = math.max(0, profile.filterSeconds - scale)
			dose = math.max(0, dose - Radiation.DECAY_PROTECTED)
			if profile.filterSeconds <= 30 and profile.filterSeconds + scale > 30 then
				InventoryService.notify(
					player,
					if spares > 0 then "FILTER RUNNING OUT" else "LAST FILTER RUNNING OUT",
					"Warning"
				)
			end
		else
			dose = math.min(Radiation.MAX_DOSE, dose + Radiation.DOSE_PER_SECOND * scale)
		end
	end
	doses[player] = dose
	if dose > Radiation.SICK_AT and not clean then -- clean air stops the harm at once; the dose bleeds off after
		local share = (dose - Radiation.SICK_AT) / (Radiation.MAX_DOSE - Radiation.SICK_AT)
		humanoid:TakeDamage(Radiation.MAX_DAMAGE * share)
	end
	character:SetAttribute("RadDose", dose / Radiation.MAX_DOSE)
	character:SetAttribute("FilterLeft", profile.filterSeconds)
	character:SetAttribute("Filters", spares)
	character:SetAttribute("Masked", masked)
	character:SetAttribute("CleanAir", clean)
	character:SetAttribute("RadLevel", level)
end

function RadiationService.start()
	local function onPlayer(player: Player)
		player.CharacterAdded:Connect(function()
			doses[player] = 0
			task.delay(1, kitOut, player)
		end)
	end
	Players.PlayerAdded:Connect(onPlayer)
	for _, player in Players:GetPlayers() do
		onPlayer(player)
	end
	Players.PlayerRemoving:Connect(function(player: Player)
		doses[player] = nil
	end)
	task.spawn(function()
		while true do
			task.wait(1)
			for _, player in Players:GetPlayers() do
				local ok, problem: any = pcall(function()
					step(player)
				end)
				if not ok then
					warn(`[RadiationService] {problem}`)
				end
			end
		end
	end)
end

return RadiationService
