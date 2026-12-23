--!strict
-- The Undercroft's traders (Config/Traders): an NPC behind each counter (a part tagged
-- "TraderStation" with a TraderId, placed by HubService); talking to one opens their shop on the
-- client (Net.OpenTrader). Buying and selling come back as Net.TraderAction and are settled here:
-- you have to be at the counter, have the scrip, and have room to carry it; what you sell has to
-- be in your pack and not in your hands. New characters get a little scrip to start.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local Net = require(Shared.Net)
local Types = require(Shared.Types)
local Guard = require(Shared.Util.Guard)
local Look = require(Shared.Util.Look)
local ItemRoll = require(Shared.Util.ItemRoll)
local Items = require(Shared.Config.Items)
local Traders = require(Shared.Config.Traders)
local AppearanceConfig = require(Shared.Config.Appearance)

local TestMode = require(script.Parent.Parent.Config.TestMode)
local DataService = require(script.Parent.DataService)
local InventoryService = require(script.Parent.InventoryService)

local TAG = "TraderStation"

local stations: { [string]: BasePart } = {}

local TraderService = { priority = 40 }

local function atCounter(player: Player, traderId: string): boolean
	local station: BasePart? = stations[traderId]
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if station == nil or root == nil then
		return false
	end
	return (root.Position - station.Position).Magnitude <= Traders.REACH
end

local function notify(player: Player, text: string, kind: string)
	InventoryService.notify(player, text, kind :: any)
end

-- What each trader has left of each offer on this server, and when it last sold. Testers buy from
-- shelves of their own ("test:" ids), so free guns sold for scrip can't empty the players' (TestMode).
local stock: { [string]: { [number]: { left: number, soldAt: number } } } = {}

local function shelfOf(player: Player, trader: Traders.Trader): string
	return if TestMode.isTester(player) then `test:{trader.id}` else trader.id
end

local function left(shelf: string, index: number, offer: Traders.Offer): number
	local byOffer = stock[shelf]
	if byOffer == nil then
		byOffer = {}
		stock[shelf] = byOffer
	end
	local entry = byOffer[index]
	if entry == nil or os.clock() - entry.soldAt >= Traders.RESTOCK_SECONDS then
		entry = { left = offer.stock, soldAt = os.clock() }
		byOffer[index] = entry
	end
	return entry.left
end

local function buy(player: Player, trader: Traders.Trader, index: number)
	local offer = trader.sells[index]
	local profile = DataService.get(player)
	local template = offer and Items.get(offer.item)
	if offer == nil or profile == nil or template == nil then
		return
	end
	local shelf = shelfOf(player, trader)
	if left(shelf, index, offer) <= 0 then
		local entry = stock[shelf][index]
		local minutes = math.max(1, math.ceil((Traders.RESTOCK_SECONDS - (os.clock() - entry.soldAt)) / 60))
		notify(player, `SOLD OUT · MORE IN ABOUT {minutes} MIN`, "Warning")
		return
	end
	if profile.currency.scrip < offer.price then
		notify(player, "NOT ENOUGH SCRIP", "Warning")
		return
	end
	local roll = if template.maxStack
		then ItemRoll.stack(template, offer.count or 1)
		else ItemRoll.equipment(template, offer.rarity or "Standard", 100, Random.new())
	local overflow = InventoryService.grant(player, { roll }, false)
	if #overflow > 0 then
		notify(player, "TOO HEAVY TO CARRY", "Warning")
		return
	end
	profile.currency.scrip -= offer.price
	local entry = stock[shelf][index]
	entry.left -= 1
	entry.soldAt = os.clock()
	DataService.replicate(player)
	notify(
		player,
		`BOUGHT {string.upper(template.displayName)}{if (offer.count or 1) > 1 then ` x{offer.count}` else ""}`,
		"Info"
	)
end

local function sell(player: Player, trader: Traders.Trader, instanceId: string, count: number)
	local profile = DataService.get(player)
	if profile == nil or not trader.buys then
		return
	end
	local item: Types.ItemInstance? = nil
	for _, entry in profile.inventory do
		if entry.id == instanceId then
			item = entry
			break
		end
	end
	local template = item and Items.get(item.itemId)
	if item == nil or template == nil then
		return
	end
	if item.issued then
		notify(player, "ISSUED KIT CAN'T BE SOLD", "Warning")
		return
	end
	for _, held in profile.characters[1].equipped do
		if held == item.id then
			notify(player, "TAKE IT OFF FIRST", "Warning")
			return
		end
	end
	local have = item.count or 1
	local amount = if template.maxStack then math.clamp(count, 1, have) else 1
	local price = Traders.sellPrice(template.id, template.kind, item.rarity, amount)
	if price == nil then
		notify(player, "THEY WON'T TAKE THAT", "Warning")
		return
	end
	if InventoryService.removeInstance(player, item.id, amount) <= 0 then
		return
	end
	profile.currency.scrip += price
	DataService.replicate(player)
	notify(player, `SOLD FOR {price} SCRIP`, "Info")
end

local function onAction(player: Player, request: Types.TraderAction)
	local trader = Traders.get(request.traderId)
	if trader == nil or not atCounter(player, trader.id) then
		return
	end
	if request.action == "Buy" then
		buy(player, trader, request.index or 0)
	elseif request.action == "Sell" and request.itemId then
		sell(player, trader, request.itemId, request.count or 1)
	end
end

local function validate(payload: unknown): Types.TraderAction?
	local raw = Guard.table(payload, 6)
	if raw == nil then
		return nil
	end
	local traderId = Guard.string(raw.traderId, 32)
	local action = Guard.oneOf(raw.action, { "Buy", "Sell" })
	if traderId == nil or action == nil then
		return nil
	end
	return {
		traderId = traderId,
		action = action :: any,
		index = if raw.index ~= nil then Guard.integer(raw.index, 1, 50) else nil,
		itemId = if raw.itemId ~= nil then Guard.string(raw.itemId, 64) else nil,
		count = if raw.count ~= nil then Guard.integer(raw.count, 1, 1000) else nil,
	}
end

-- The trader in person: dressed like everyone else, standing behind the counter.
local function standUp(station: BasePart, trader: Traders.Trader)
	local rig = Players:CreateHumanoidModelFromDescription(
		Instance.new("HumanoidDescription"),
		Enum.HumanoidRigType.R15
	)
	rig.Name = trader.name
	local animate = rig:FindFirstChild("Animate")
	if animate then
		animate:Destroy()
	end
	local humanoid = rig:FindFirstChildOfClass("Humanoid") :: Humanoid
	humanoid.DisplayName = `{trader.name}\n{trader.title}`
	humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.Viewer
	humanoid.NameDisplayDistance = 40
	humanoid.HealthDisplayType = Enum.HumanoidHealthDisplayType.AlwaysOff
	local root = rig:FindFirstChild("HumanoidRootPart") :: BasePart
	for _, part in rig:GetDescendants() do
		if part:IsA("BasePart") then
			part.Anchored = true
		end
	end
	rig:PivotTo(station.CFrame * CFrame.new(0, humanoid.HipHeight + root.Size.Y / 2, 0))
	rig.Parent = station.Parent
	local look = table.clone(AppearanceConfig.DEFAULT)
	for key, value in trader.look do
		look[key] = value :: any
	end
	task.spawn(Look.apply, rig, look)

	local prompt = Instance.new("ProximityPrompt")
	prompt.Style = Enum.ProximityPromptStyle.Custom -- drawn by HudController/Prompts
	prompt.ActionText = "Trade"
	prompt.ObjectText = `{trader.name}, {trader.title}`
	prompt.KeyboardKeyCode = Enum.KeyCode.F
	prompt.GamepadKeyCode = Enum.KeyCode.DPadUp
	prompt.HoldDuration = 0
	prompt.MaxActivationDistance = 10
	prompt.RequiresLineOfSight = false
	prompt.Parent = root
	prompt.Triggered:Connect(function(player: Player)
		Net.OpenTrader:fireClient(player, trader.id)
	end)
end

local function addStation(instance: Instance)
	local traderId = instance:GetAttribute("TraderId")
	local trader = Traders.get(traderId)
	if not instance:IsA("BasePart") or trader == nil or stations[trader.id] then
		return
	end
	stations[trader.id] = instance
	standUp(instance, trader)
end

function TraderService.init()
	Net.TraderAction:onServer(validate, onAction)
end

function TraderService.start()
	CollectionService:GetInstanceAddedSignal(TAG):Connect(addStation)
	for _, instance in CollectionService:GetTagged(TAG) do
		addStation(instance)
	end
	-- a little scrip for a new character, once
	DataService.ProfileLoaded:Connect(function(player: Player)
		local profile = DataService.get(player)
		if profile and not profile.grants.startingScrip then
			profile.grants.startingScrip = true
			profile.currency.scrip += Traders.STARTING_SCRIP
			DataService.replicate(player)
		end
	end)
end

return TraderService
