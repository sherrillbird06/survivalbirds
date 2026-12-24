--!strict
-- Personal loot (brief §4.3). Every player who damaged an enemy gets their own
-- roll from its loot table when it dies, dropped around the body and sent only
-- to them, so nobody steals anybody's drop. Searchable crates (tag "LootCrate")
-- are shared and finite (Config/Loot): the first to search takes it, then it refills after a while. Drops live only on the server
-- until picked up; the client just draws markers.
--
-- PvP (brief §6): kills and crates inside the Contested Zone add a roll from
-- the "Contested" table, and gear dropped there is contaminated. Public drops
-- (what a dead player loses) show to everyone and anyone can take them.
--
-- A living player can put crafting materials down for others, and nothing else (Util/DropRules).

local CollectionService = game:GetService("CollectionService")
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local Types = require(Shared.Types)
local Net = require(Shared.Net)
local Guard = require(Shared.Util.Guard)
local DropRules = require(Shared.Util.DropRules)
local ItemRoll = require(Shared.Util.ItemRoll)
local Items = require(Shared.Config.Items)
local Rarities = require(Shared.Config.Rarities)
local LootTables = require(Shared.Config.LootTables)
local Wearables = require(Shared.Config.Wearables)
local Factions = require(Shared.Config.Factions)
local Creatures = require(Shared.Config.Creatures)
local NamedEnemies = require(Shared.Config.NamedEnemies)
local CombatConfig = require(Shared.Config.Combat)
local PvpConfig = require(Shared.Config.Pvp)
local LootConfig = require(Shared.Config.Loot)
local Map = require(Shared.Config.Map)
local Theme = require(Shared.Config.Theme)
local Radiation = require(Shared.Config.Radiation)
local Weapons = require(Shared.Config.Weapons)
local Look = require(Shared.Util.Look)
local GearLooks = require(Shared.Config.GearLooks)
local TestMode = require(script.Parent.Parent.Config.TestMode)
local CombatService = require(script.Parent.CombatService)
local InventoryService = require(script.Parent.InventoryService)
local ZoneService = require(script.Parent.ZoneService)
local RadiationService = require(script.Parent.RadiationService)

-- `owner` nil: a public drop anyone can pick up. `handed`: a living player put it down. `tester`:
-- whether it came off a tester; testers and everyone else can't take each other's (Config/TestMode).
type Drop = {
	id: string,
	owner: Player?,
	position: Vector3,
	roll: ItemRoll.Roll,
	payload: Types.LootDrop,
	handed: boolean?,
	tester: boolean,
}

local DROP_LIFETIME = 120
local PICKUP_RANGE = 10 -- studs, server side (the client prompt is shorter)
local SCATTER = 3.5 -- studs drops spread around the body
local CRATE_TAG = "LootCrate"
local CRATE_TABLE = "Crate"
local CONTESTED_TABLE = "Contested"

local rng = Random.new()
local drops: { [string]: Drop } = {}
-- containers searched: when each fills again, and who emptied it
local containers: { [Instance]: { readyAt: number, by: Player } } = setmetatable({}, { __mode = "k" }) :: any

local groundParams = RaycastParams.new()
groundParams.FilterType = Enum.RaycastFilterType.Exclude

local LootService = { priority = 30 }

local function lootTableOf(victim: Model): string?
	local namedId = victim:GetAttribute("Named")
	if type(namedId) == "string" then
		local named = NamedEnemies.get(namedId)
		return if named then named.lootTable else nil
	end
	local creatureId = victim:GetAttribute("Creature")
	if type(creatureId) == "string" then
		local def = Creatures.get(creatureId)
		return if def then def.lootTable else nil
	end
	local factionId = victim:GetAttribute("Faction")
	if type(factionId) == "string" then
		local faction = Factions.get(factionId)
		return if faction then faction.lootTable else nil
	end
	return nil -- players, dummies
end

local function contested(position: Vector3): boolean
	return ZoneService.contains(PvpConfig.CONTESTED_ZONE, position)
end

-- Rolls for one player from `tableId` at the air's odds where it fell, plus the Contested roll
-- inside the zone.
local function rollFor(tableId: string, position: Vector3): { ItemRoll.Roll }
	local air = LootConfig.forLevel(RadiationService.airAt(position))
	local rolls = ItemRoll.loot(tableId, rng, air.level, air.bias)
	if contested(position) then
		for _, roll in ItemRoll.loot(CONTESTED_TABLE, rng) do
			table.insert(rolls, roll)
		end
	end
	return rolls
end

local function groundAt(position: Vector3): Vector3
	groundParams.FilterDescendantsInstances = CollectionService:GetTagged(CombatConfig.COMBATANT_TAG)
	local result = Workspace:Raycast(position + Vector3.yAxis * 4, Vector3.yAxis * -30, groundParams)
	return if result then result.Position else position
end

local function removeDrop(id: string)
	local drop = drops[id]
	if drop == nil then
		return
	end
	drops[id] = nil
	if drop.owner then
		Net.LootRemoved:fireClient(drop.owner, id)
	else
		Net.LootRemoved:fireAll(id)
	end
end

local function dropFor(
	owner: Player?,
	roll: ItemRoll.Roll,
	center: Vector3,
	lifetime: number,
	handed: boolean?,
	tester: boolean?
)
	local template = Items.get(roll.itemId)
	if template == nil then
		return
	end
	local angle = rng:NextNumber() * math.pi * 2
	local radius = rng:NextNumber(0.5, SCATTER)
	local position = groundAt(center + Vector3.new(math.cos(angle) * radius, 0, math.sin(angle) * radius))
	if template.maxStack == nil and not roll.contaminated and contested(position) then
		roll = table.clone(roll)
		roll.contaminated = true -- gear found in the Contested Zone must be taken home first
	end
	local id = HttpService:GenerateGUID(false)
	local payload: Types.LootDrop = {
		id = id,
		itemId = roll.itemId,
		position = position,
		label = template.displayName,
		rarity = roll.rarity,
		count = roll.count or 1,
		contaminated = roll.contaminated,
		public = owner == nil,
	}
	drops[id] = {
		id = id,
		owner = owner,
		position = position,
		roll = roll,
		payload = payload,
		handed = handed,
		tester = tester == true,
	}
	if owner then
		Net.LootDropped:fireClient(owner, payload)
	else
		Net.LootDropped:fireAll(payload)
	end
	task.delay(lifetime, removeDrop, id)
end

-- Drops rolled items for one player around a point (kills, crates, QA).
function LootService.drop(owner: Player, rolls: { ItemRoll.Roll }, center: Vector3)
	for _, roll in rolls do
		dropFor(owner, roll, center, DROP_LIFETIME)
	end
end

-- Drops items anyone can pick up (what a dead player loses).
function LootService.dropPublic(
	rolls: { ItemRoll.Roll },
	center: Vector3,
	lifetime: number?,
	tester: boolean?
)
	for _, roll in rolls do
		dropFor(nil, roll, center, lifetime or PvpConfig.CONTAMINATED.dropLifetime, nil, tester)
	end
end

-- What a dead player leaves (testers, 2026-12-02: "your pack should stay, not your body"): their
-- pack on the ground where they fell (Config/GearLooks packStyle: olive if theirs was better than
-- Standard), holding everything they lost. Opening it spills it all around it as ordinary
-- pickups. It goes after `lifetime`, opened or not.
local function buildPack(
	owner: string,
	style: string,
	rolls: { ItemRoll.Roll },
	at: Vector3,
	lifetime: number,
	tester: boolean
)
	local ground = groundAt(at)
	local yaw = rng:NextNumber() * math.pi * 2
	-- set down upright, its shoulder strap off
	local model = Look.gearProp(
		"backpack",
		style,
		CFrame.new(ground) * CFrame.Angles(0, yaw, 0),
		GearLooks.PACK_LEAVES_OFF
	)
	if model == nil then
		return false
	end
	-- set it down on the ground
	local lowest = math.huge
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			local cf, half = part.CFrame, part.Size / 2
			lowest = math.min(
				lowest,
				cf.Y
					- (
						math.abs(cf.RightVector.Y) * half.X
						+ math.abs(cf.UpVector.Y) * half.Y
						+ math.abs(cf.LookVector.Y) * half.Z
					)
			)
			part.CanCollide = false
			part.CanTouch = false
			part.CanQuery = false
		end
	end
	if lowest < math.huge then
		for _, part in model:GetDescendants() do
			if part:IsA("BasePart") then
				part.CFrame += Vector3.yAxis * (ground.Y - lowest)
			end
		end
	end
	local anchor = Instance.new("Part")
	anchor.Name = "PackPrompt"
	anchor.Anchored = true
	anchor.CanCollide = false
	anchor.CanTouch = false
	anchor.CanQuery = false
	anchor.Transparency = 1
	anchor.Size = Vector3.new(1, 1, 1)
	anchor.CFrame = CFrame.new(ground + Vector3.yAxis * 0.8)
	anchor.Parent = model
	local prompt = Instance.new("ProximityPrompt")
	prompt.Style = Enum.ProximityPromptStyle.Custom -- drawn by HudController/Prompts
	prompt.ActionText = "Open"
	prompt.ObjectText = `{string.upper(owner)}'S PACK`
	prompt.KeyboardKeyCode = Enum.KeyCode.F
	prompt.GamepadKeyCode = Enum.KeyCode.DPadUp
	prompt.HoldDuration = 0.6
	prompt.MaxActivationDistance = 8
	prompt.RequiresLineOfSight = false
	prompt.Parent = anchor
	local endsAt = os.clock() + lifetime
	local opened = false
	prompt.Triggered:Connect(function(player: Player)
		if opened then
			return
		end
		if TestMode.isTester(player) ~= tester then
			InventoryService.notify(player, "TESTERS AND PLAYERS CAN'T SHARE LOOT", "Warning")
			return
		end
		opened = true
		LootService.dropPublic(rolls, ground, math.max(30, endsAt - os.clock()), tester)
		model:Destroy()
	end)
	model.Name = "DeathPack"
	model.Parent = Workspace
	task.delay(lifetime, function()
		if model.Parent then
			model:Destroy()
		end
	end)
	return true
end

function LootService.dropPack(
	from: Player,
	style: string,
	rolls: { ItemRoll.Roll },
	at: Vector3,
	lifetime: number
)
	if #rolls == 0 then
		return
	end
	local tester = TestMode.isTester(from)
	-- what they lost is already off them: whatever goes wrong with the pack, it still falls
	local ok, built = pcall(buildPack, from.DisplayName, style, rolls, at, lifetime, tester)
	if not ok or not built then
		if not ok then
			warn(`[LootService] the pack wouldn't build: {built}`)
		end
		LootService.dropPublic(rolls, at, lifetime, tester) -- loose on the ground, as it always was
	end
end

-- What an NPC had on (its Wearing attribute, NpcFactory: slot -> { item, rarity }) that comes off
-- it: each piece with Wearables.NPC_WEAR_DROP, at the rarity it was worn (a gas mask's rarity is
-- which mask it is, so the one that drops is the one you saw), else at the loot table's odds.
local function wornRolls(victim: Model, tableId: string): { ItemRoll.Roll }
	local raw = victim:GetAttribute("Wearing")
	if type(raw) ~= "string" then
		return {}
	end
	local ok, picks = pcall(function()
		return HttpService:JSONDecode(raw)
	end)
	if not ok or type(picks) ~= "table" then
		return {}
	end
	local lootTable = LootTables.get(tableId)
	local bias = if lootTable then lootTable.rarityBias else 0
	local level = if lootTable then lootTable.level else 100
	local rolls = {}
	local seen: { [string]: boolean } = {}
	for _, worn in picks do
		local itemId = if type(worn) == "table" then worn.item else worn
		if type(itemId) == "string" and not seen[itemId] then
			seen[itemId] = true -- a one-piece is listed under every slot it fills
			local template = Items.get(itemId)
			local wearable = template and (template.kind == "Clothing" or template.kind == "Gear")
			if template and wearable and rng:NextNumber() < Wearables.NPC_WEAR_DROP then
				local rarity = if type(worn) == "table" and type(worn.rarity) == "string"
					then Rarities.get(worn.rarity).id
					else ItemRoll.rarity(rng, bias)
				table.insert(rolls, ItemRoll.equipment(template, rarity, level, rng))
			end
		end
	end
	return rolls
end

-- Every player credited with the kill gets their own roll.
local function onDefeated(victim: Model, _: Model?, players: { Player })
	local tableId = lootTableOf(victim)
	local root = victim:FindFirstChild("HumanoidRootPart") :: BasePart?
	if tableId == nil or root == nil then
		return
	end
	local center = root.Position
	for _, player in players do
		for _, roll in rollFor(tableId, center) do
			dropFor(player, roll, center, DROP_LIFETIME)
		end
		for _, roll in wornRolls(victim, tableId) do
			dropFor(player, roll, center, DROP_LIFETIME)
		end
	end
end

-- The player's root while they're alive: the dead neither take nor leave loot, so a body can't
-- pick back up what the death cost it.
local function livingRoot(player: Player): BasePart?
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if character == nil or humanoid == nil or humanoid.Health <= 0 then
		return nil
	end
	return character:FindFirstChild("HumanoidRootPart") :: BasePart?
end

local function onPickup(player: Player, id: string)
	local drop = drops[id]
	local root = livingRoot(player)
	if drop == nil or (drop.owner ~= nil and drop.owner ~= player) or root == nil then
		return
	end
	if (root.Position - drop.position).Magnitude > PICKUP_RANGE then
		return
	end
	if drop.owner == nil and drop.tester ~= TestMode.isTester(player) then
		InventoryService.notify(player, "TESTERS AND PLAYERS CAN'T SHARE LOOT", "Warning")
		return
	end
	-- what a player put down isn't a find: dropping and taking it again can't fill a Collect quest
	local overflow = InventoryService.grant(player, { drop.roll }, true, not drop.handed)
	if #overflow == 0 then
		removeDrop(id)
	end
end

-- A player puts a whole stack down for anyone to take. The item is looked up in their own pack
-- and leaves it before it lands, so nothing the client says can name, copy or change it.
local function onDropItem(player: Player, instanceId: string)
	local root = livingRoot(player)
	local roll = InventoryService.describe(player, instanceId, math.huge)
	if root == nil or roll == nil then
		return
	end
	local refusal = DropRules.refusal(roll, InventoryService.isWorn(player, instanceId))
	if refusal then
		InventoryService.notify(player, refusal, "Warning")
		return
	end
	if InventoryService.removeInstance(player, instanceId, roll.count or 1) > 0 then
		dropFor(nil, roll, root.Position, DROP_LIFETIME, true, TestMode.isTester(player))
	end
end

-- A gun found on top in bad air (Config/Loot weaponChance): any firearm, at that air's odds.
local function gunRoll(baseLevel: number, baseBias: number, air: LootConfig.Level): ItemRoll.Roll?
	local guns = {}
	for _, template in Items.ofKind("Weapon") do
		local def = if template.weaponId then Weapons.get(template.weaponId) else nil
		if def and not def.melee then
			table.insert(guns, template)
		end
	end
	if #guns == 0 then
		return nil
	end
	local template = guns[rng:NextInteger(1, #guns)]
	return ItemRoll.equipment(
		template,
		ItemRoll.rarity(rng, math.min(1, baseBias + air.bias)),
		baseLevel + air.level,
		rng
	)
end

-- What a container holds, by what it is, the district it stands in and the air there (Config/Loot):
-- the table, the air's extra gear score and rarity, its chance of being empty, and a gun or a
-- filter on top.
local function containerRoll(crate: BasePart): ({ ItemRoll.Roll }, string)
	local tableId = crate:GetAttribute("LootTable")
	local base = if type(tableId) == "string" then tableId else CRATE_TABLE
	local district = Map.districtAt(crate.Position.X, crate.Position.Z)
	local air = LootConfig.forLevel(RadiationService.airAt(crate.Position))
	local local_ = if district then LootConfig.DISTRICTS[district.id] else nil
	local pool = if local_ and local_.swap then local_.swap[base] or base else base
	local emptyChance = air.emptyChance
	if pool == "Bunker" then
		emptyChance = 0 -- a vault locker is never bare when it's been restocked
	end
	if rng:NextNumber() < emptyChance then
		return {}, pool
	end
	local rolls = ItemRoll.loot(pool, rng, air.level, air.bias)
	-- the Contested Zone has its own extra roll below; the vault its own table
	local walled = contested(crate.Position)
	if pool ~= "Bunker" and not walled and rng:NextNumber() < air.extraRoll then
		for _, roll in ItemRoll.loot(pool, rng, air.level, air.bias) do
			table.insert(rolls, roll)
		end
	end
	if walled then
		for _, roll in ItemRoll.loot(CONTESTED_TABLE, rng) do
			table.insert(rolls, roll)
		end
	end
	if pool ~= "Bunker" then
		local poolTable = LootTables.get(pool)
		if rng:NextNumber() < air.weaponChance then
			local gun = gunRoll(
				if poolTable then poolTable.level else 100,
				if poolTable then poolTable.rarityBias else 0,
				air
			)
			if gun then
				table.insert(rolls, gun)
			end
		end
		local filter = Items.get(Radiation.FILTER_ITEM)
		if filter and rng:NextNumber() < air.filterChance then
			table.insert(rolls, ItemRoll.stack(filter, 1))
		end
	end
	return rolls, pool
end

-- A searched container gets a chalk cross on its front, the way scavengers mark what they've
-- been through, so everyone can see it's been done from across the room. It goes when the
-- container fills again.
local CHALK = "AG_Chalk"
local CHALK_COLOR = Color3.fromRGB(226, 222, 208)

local function unmark(crate: Instance)
	local old = crate:FindFirstChild(CHALK)
	if old then
		old:Destroy()
	end
end

local function mark(crate: BasePart)
	unmark(crate)
	local gui = Instance.new("SurfaceGui")
	gui.Name = CHALK
	gui.Face = Enum.NormalId.Front
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = 40
	gui.LightInfluence = 1
	gui.MaxDistance = 120
	local scrawl = Instance.new("TextLabel")
	scrawl.BackgroundTransparency = 1
	scrawl.AnchorPoint = Vector2.new(0.5, 0.5)
	scrawl.Position = UDim2.fromScale(0.5 + rng:NextNumber(-0.12, 0.12), 0.45 + rng:NextNumber(-0.1, 0.1))
	scrawl.Size = UDim2.fromScale(0.5, 0.5)
	scrawl.SizeConstraint = Enum.SizeConstraint.RelativeYY
	scrawl.Rotation = rng:NextNumber(-14, 14)
	scrawl.Text = "X"
	scrawl.FontFace = Theme.FONT_BOLD
	scrawl.TextScaled = true
	scrawl.TextColor3 = CHALK_COLOR
	scrawl.TextTransparency = 0.18
	scrawl.Parent = gui
	gui.Parent = crate
end

-- Searching a container: it's shared and finite. Whoever searches first takes what's in it (as
-- their own drop at its front), and it stays empty for everyone until it refills.
function LootService.search(crate: BasePart, player: Player)
	local now = os.clock()
	local state = containers[crate]
	if state and now < state.readyAt then
		InventoryService.notify(
			player,
			if state.by == player then "ALREADY SEARCHED" else "EMPTY · SOMEONE GOT HERE FIRST",
			"Info"
		)
		return
	end
	local rolls, pool = containerRoll(crate)
	local refill = if LootConfig.NO_RESPAWN[pool]
		then math.huge
		else rng:NextNumber(LootConfig.RESPAWN.min, LootConfig.RESPAWN.max)
	containers[crate] = { readyAt = now + refill, by = player }
	mark(crate)
	if refill < math.huge then
		task.delay(refill, function()
			local current = containers[crate]
			if current == nil or os.clock() >= current.readyAt then
				unmark(crate)
			end
		end)
	end
	if #rolls == 0 then
		InventoryService.notify(player, "NOTHING USEFUL", "Info")
		return
	end
	local front = crate.Position + crate.CFrame.LookVector * (crate.Size.Z / 2 + 1.5)
	for _, roll in rolls do
		dropFor(player, roll, front, DROP_LIFETIME)
	end
end

-- A container fills again (BunkerService, when a card opens Vault 7).
function LootService.restock(crate: Instance)
	containers[crate] = nil
	unmark(crate)
end

local function setupCrate(instance: Instance)
	if not instance:IsA("BasePart") then
		return
	end
	local crate = instance
	local prompt = Instance.new("ProximityPrompt")
	prompt.Style = Enum.ProximityPromptStyle.Custom -- drawn by HudController/Prompts
	-- a container can name itself (a house's drawers, a fridge) and ask for line of sight, so its
	-- prompt doesn't show through the wall from the next room
	local label = crate:GetAttribute("ObjectText")
	prompt.ActionText = "Search"
	prompt.ObjectText = if type(label) == "string" then label else "Supply Crate"
	prompt.KeyboardKeyCode = Enum.KeyCode.F
	prompt.GamepadKeyCode = Enum.KeyCode.DPadUp -- X is dive roll
	prompt.HoldDuration = 1
	prompt.MaxActivationDistance = 8
	prompt.RequiresLineOfSight = crate:GetAttribute("NeedsSight") == true
	prompt.Parent = crate
	prompt.Triggered:Connect(function(player: Player)
		LootService.search(crate, player)
	end)
end

function LootService.init()
	Net.LootPickup:onServer(function(payload: unknown): string?
		return Guard.string(payload, 64)
	end, onPickup)
	Net.DropItem:onServer(DropRules.request, onDropItem)
end

function LootService.start()
	CombatService.Defeated:Connect(onDefeated)

	CollectionService:GetInstanceAddedSignal(CRATE_TAG):Connect(setupCrate)
	for _, crate in CollectionService:GetTagged(CRATE_TAG) do
		setupCrate(crate)
	end

	Players.PlayerAdded:Connect(function(player: Player)
		for _, drop in drops do
			if drop.owner == nil then
				Net.LootDropped:fireClient(player, drop.payload) -- public drops already on the ground
			end
		end
	end)
	Players.PlayerRemoving:Connect(function(player: Player)
		for id, drop in drops do
			if drop.owner == player then
				drops[id] = nil
			end
		end
	end)
end

return LootService
