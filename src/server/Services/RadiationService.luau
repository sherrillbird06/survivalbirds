--!strict
-- The fallout (Config/Radiation). Once a second, for every living player: in clean air (the
-- Undercroft, a shelter, a clean district) the dose bleeds away; in irradiated air, a mask with a filter keeps it from climbing and burns
-- the filter down, putting in the next one from the pack when it runs out; with no mask or no
-- filter the dose climbs (slower in clothing with radiation resistance), and past SICK_AT it does
-- damage. The character carries the state for the HUD: RadDose (0..1), FilterLeft (seconds),
-- Filters (spares), Masked, CleanAir (underground), SafeAir (no radiation here), RadLevel.
-- The issued kit (Config/Wearables) gives every respawn a mask and a filter, so a fresh character
-- isn't trapped underground.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Radiation = require(Shared.Config.Radiation)
local Weather = require(Shared.Util.Weather)

local DataService = require(script.Parent.DataService)
local InventoryService = require(script.Parent.InventoryService)
local ZoneService = require(script.Parent.ZoneService)

local doses: { [Player]: number } = {}

local RadiationService = { priority = 60 }

local ROOF_CHECK = 60 -- studs up a ray looks for a roof

-- Out of the weather: by a way up, or under something solid (a roof, a bridge).
local function covered(root: BasePart): boolean
	if Radiation.byWayUp(root.Position) then
		return true
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { root.Parent :: Instance }
	params.RespectCanCollide = true
	return Workspace:Raycast(root.Position + Vector3.new(0, 3, 0), Vector3.new(0, ROOF_CHECK, 0), params)
		~= nil
end

-- How hot the air is where the player stands (Config/Radiation LEVEL_SCALE): the vault's own,
-- clean in a shelter, else the district's, a level hotter out in a fallout storm.
local function levelAt(player: Player, root: BasePart): number
	for zoneId, level in Radiation.HOT_ZONES do
		if ZoneService.isIn(player, zoneId) then
			return level
		end
	end
	for _, zoneId in Radiation.SHELTERED_ZONES do
		if ZoneService.isIn(player, zoneId) then
			return 0
		end
	end
	local level = Radiation.levelAt(root.Position)
	local state = Weather.effective(Weather.current())
	if state == "Fallout" then
		return Radiation.withWeather(level, state, covered(root))
	end
	return level
end

-- The air loot rolls by at a position (Config/Loot): a shelter's is clean (they're zones, which
-- only the server knows), else the district's (Radiation.lootLevelAt: never a way up's clean yard).
function RadiationService.airAt(position: Vector3): number
	for _, zoneId in Radiation.SHELTERED_ZONES do
		if ZoneService.contains(zoneId, position) then
			return 0
		end
	end
	return Radiation.lootLevelAt(position)
end

local function inCleanAir(player: Player): boolean
	for _, zoneId in Radiation.CLEAN_ZONES do
		if ZoneService.isIn(player, zoneId) then
			return true
		end
	end
	return false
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
	local safe = clean or level == 0
	local masked = InventoryService.getEquipped(player, "Mask") ~= nil
	local spares = InventoryService.countItem(player, Radiation.FILTER_ITEM, "any")
	local protected = false
	if safe then
		dose = math.max(0, dose - Radiation.DECAY_SAFE)
	else
		if masked and profile.filterSeconds <= 0 and spares > 0 then
			-- the old one's spent: the next goes in
			if InventoryService.takeItem(player, Radiation.FILTER_ITEM, 1, "issuedFirst") > 0 then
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
			-- what you wear keeps out a share of it (radResist, capped: Config/Wearables)
			local stats = InventoryService.getStats(player)
			local resist = if stats then stats.radResist else 0
			dose = math.min(Radiation.MAX_DOSE, dose + Radiation.DOSE_PER_SECOND * scale * (1 - resist))
		end
	end
	doses[player] = dose
	if dose > Radiation.SICK_AT and not safe then -- clean air stops the harm at once; the dose bleeds off after
		local share = (dose - Radiation.SICK_AT) / (Radiation.MAX_DOSE - Radiation.SICK_AT)
		humanoid:TakeDamage(Radiation.MAX_DAMAGE * share)
	end
	character:SetAttribute("RadDose", dose / Radiation.MAX_DOSE)
	character:SetAttribute("FilterLeft", profile.filterSeconds)
	character:SetAttribute("Filters", spares)
	character:SetAttribute("Masked", masked)
	character:SetAttribute("CleanAir", clean)
	character:SetAttribute("SafeAir", safe)
	character:SetAttribute("RadLevel", level)
end

function RadiationService.start()
	local function onPlayer(player: Player)
		player.CharacterAdded:Connect(function()
			doses[player] = 0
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
