--!strict
-- Player-to-player trading, only in the Undercroft (owner's call, 2026-11-16). One player asks
-- (Net.TradeAction "Request"), the other accepts; both then put items from their packs and scrip
-- on the table. Any change takes both "ready"s down, so nobody gets switched on. When both are
-- ready the server checks everything is still there, not worn, and fits, then swaps it all at
-- once. Leaving the Undercroft, dying or leaving the game calls it off. State goes to both sides
-- as Net.TradeEvent.
--
-- Only crafting materials change hands (owner, 2026-12-22), by the rule drops use (Util/DropRules):
-- checked when a thing is offered and again at the swap.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local Net = require(Shared.Net)
local Types = require(Shared.Types)
local Guard = require(Shared.Util.Guard)
local DropRules = require(Shared.Util.DropRules)
local Items = require(Shared.Config.Items)

local DataService = require(script.Parent.DataService)
local InventoryService = require(script.Parent.InventoryService)
local ZoneService = require(script.Parent.ZoneService)
local LootService = require(script.Parent.LootService)

local ZONE = "Undercroft"
local REQUEST_SECONDS = 20
local MAX_LINES = 12 -- different items one side can put up

type Side = { player: Player, items: { [string]: number }, scrip: number, ready: boolean }
type Session = { a: Side, b: Side, swapping: boolean? }

local sessions: { [Player]: Session } = {}
local requests: { [Player]: { from: Player, at: number } } = {} -- target -> who asked

local TradeService = { priority = 45 }

local function inHub(player: Player): boolean
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	return humanoid ~= nil and humanoid.Health > 0 and ZoneService.isIn(player, ZONE)
end

local function sides(session: Session, player: Player): (Side, Side)
	if session.a.player == player then
		return session.a, session.b
	end
	return session.b, session.a
end

local function describe(side: Side): { Types.TradeLine }
	local lines = {}
	for instanceId, count in side.items do
		local roll = InventoryService.describe(side.player, instanceId, count)
		local template = roll and Items.get(roll.itemId)
		if roll and template then
			table.insert(lines, {
				id = instanceId,
				name = template.displayName,
				rarity = roll.rarity,
				level = roll.level,
				count = roll.count or 1,
			})
		end
	end
	return lines
end

local function send(session: Session)
	for _, side in { session.a, session.b } do
		local mine, theirs = sides(session, side.player)
		Net.TradeEvent:fireClient(side.player, {
			kind = "State",
			partner = theirs.player.DisplayName,
			mine = describe(mine),
			theirs = describe(theirs),
			myScrip = mine.scrip,
			theirScrip = theirs.scrip,
			myReady = mine.ready,
			theirReady = theirs.ready,
		})
	end
end

local function finish(session: Session, kind: string, reason: string?)
	for _, side in { session.a, session.b } do
		sessions[side.player] = nil
		Net.TradeEvent:fireClient(side.player, { kind = kind, reason = reason })
	end
end

-- Everything still there, not worn, the scrip in hand and room to carry what's coming.
local function valid(from: Side, to: Side): string?
	local profile = DataService.get(from.player)
	if profile == nil or profile.currency.scrip < from.scrip then
		return `{from.player.DisplayName} doesn't have that much scrip`
	end
	local weight = 0
	for instanceId, count in from.items do
		local roll = InventoryService.describe(from.player, instanceId, count)
		local template = roll and Items.get(roll.itemId)
		if roll == nil or template == nil then
			return "an item on the table is gone"
		end
		-- a stack that shrank since it was put up (used, sold, stashed) doesn't quietly trade short
		if (roll.count or 1) < count then
			return `{from.player.DisplayName}'s {template.displayName} changed`
		end
		if InventoryService.isWorn(from.player, instanceId) then
			return `{from.player.DisplayName} is still wearing {template.displayName}`
		end
		if roll.contaminated then
			return "contaminated gear can't change hands"
		end
		if DropRules.tradeRefusal(roll, false) then
			return "only crafting materials can be traded"
		end
		weight += template.weight * (roll.count or 1)
	end
	if weight > InventoryService.freeWeight(to.player) + 1e-6 then
		return `{to.player.DisplayName} can't carry all that`
	end
	return nil
end

local function complete(session: Session)
	local problem = valid(session.a, session.b) or valid(session.b, session.a)
	if problem then
		session.a.ready, session.b.ready = false, false
		for _, side in { session.a, session.b } do
			InventoryService.notify(side.player, string.upper(problem), "Warning")
		end
		send(session)
		return
	end
	-- take everything off both tables first, then hand it over
	session.swapping = true -- its own inventory changes aren't a reason to call the ready off
	local moving: { { to: Player, rolls: { any } } } = {}
	for _, pair in { { session.a, session.b }, { session.b, session.a } } do
		local from, to = pair[1], pair[2]
		local rolls = {}
		for instanceId, count in from.items do
			local roll = InventoryService.describe(from.player, instanceId, count)
			if roll and InventoryService.removeInstance(from.player, instanceId, roll.count or 1) > 0 then
				table.insert(rolls, roll)
			end
		end
		table.insert(moving, { to = to.player, rolls = rolls })
		local fromProfile = DataService.get(from.player)
		local toProfile = DataService.get(to.player)
		if fromProfile and toProfile and from.scrip > 0 then
			fromProfile.currency.scrip -= from.scrip
			toProfile.currency.scrip += from.scrip
		end
	end
	for _, move in moving do
		if #move.rolls > 0 then
			-- anything that doesn't fit lands at their feet rather than vanishing
			local overflow = InventoryService.grant(move.to, move.rolls, true)
			local root = move.to.Character and move.to.Character:FindFirstChild("HumanoidRootPart")
			if #overflow > 0 and root and root:IsA("BasePart") then
				LootService.drop(move.to, overflow, root.Position)
			end
		end
		DataService.replicate(move.to)
	end
	finish(session, "Done", nil)
end

local function onAction(player: Player, request: Types.TradeAction)
	local action = request.action
	if action == "Request" then
		local target = if request.target then Players:GetPlayerByUserId(request.target) else nil
		if target == nil or target == player or sessions[player] or sessions[target] then
			return
		end
		if not inHub(player) or not inHub(target) then
			InventoryService.notify(player, "TRADE ONLY IN THE UNDERCROFT", "Warning")
			return
		end
		requests[target] = { from = player, at = os.clock() }
		Net.TradeEvent:fireClient(target, { kind = "Request", partner = player.DisplayName })
		InventoryService.notify(player, `ASKED {string.upper(target.DisplayName)} TO TRADE`, "Info")
		return
	end
	if action == "Accept" or action == "Decline" then
		local asked = requests[player]
		requests[player] = nil
		if asked == nil or os.clock() - asked.at > REQUEST_SECONDS or asked.from.Parent ~= Players then
			return
		end
		if action == "Decline" then
			InventoryService.notify(asked.from, `{string.upper(player.DisplayName)} DECLINED`, "Info")
			return
		end
		if sessions[player] or sessions[asked.from] or not inHub(player) or not inHub(asked.from) then
			return
		end
		local session: Session = {
			a = { player = asked.from, items = {}, scrip = 0, ready = false },
			b = { player = player, items = {}, scrip = 0, ready = false },
		}
		sessions[asked.from] = session
		sessions[player] = session
		send(session)
		return
	end

	local session = sessions[player]
	if session == nil then
		return
	end
	local mine, theirs = sides(session, player)
	if action == "Cancel" then
		finish(session, "Cancelled", `{player.DisplayName} called it off`)
		return
	elseif action == "Ready" then
		mine.ready = request.ready == true
		if mine.ready and theirs.ready then
			complete(session)
			return
		end
	elseif action == "Offer" and request.itemId then
		local count = 0
		for _ in mine.items do
			count += 1
		end
		local roll = InventoryService.describe(player, request.itemId, request.count or 1)
		if roll == nil or count >= MAX_LINES then
			return
		end
		local refusal = DropRules.tradeRefusal(roll, InventoryService.isWorn(player, request.itemId))
		if refusal then
			InventoryService.notify(player, refusal, "Warning")
			return
		end
		mine.items[request.itemId] = roll.count or 1
		mine.ready, theirs.ready = false, false
	elseif action == "Remove" and request.itemId then
		mine.items[request.itemId] = nil
		mine.ready, theirs.ready = false, false
	elseif action == "Scrip" then
		local profile = DataService.get(player)
		local amount = math.clamp(request.count or 0, 0, if profile then profile.currency.scrip else 0)
		mine.scrip = amount
		mine.ready, theirs.ready = false, false
	end
	send(session)
end

local function validate(payload: unknown): Types.TradeAction?
	local raw = Guard.table(payload, 6)
	if raw == nil then
		return nil
	end
	local action = Guard.oneOf(
		raw.action,
		{ "Request", "Accept", "Decline", "Cancel", "Ready", "Offer", "Remove", "Scrip" }
	)
	if action == nil then
		return nil
	end
	return {
		action = action :: any,
		-- any non-zero user id: Studio's local test players have negative ones (-1, -2); the
		-- player still has to be in the server (GetPlayerByUserId)
		target = if raw.target ~= nil and raw.target ~= 0
			then Guard.integer(raw.target, -1e12, 1e12)
			else nil,
		itemId = if raw.itemId ~= nil then Guard.string(raw.itemId, 64) else nil,
		count = if raw.count ~= nil then Guard.integer(raw.count, 0, 1e7) else nil,
		ready = if raw.ready ~= nil then Guard.boolean(raw.ready) else nil,
	}
end

function TradeService.init()
	Net.TradeAction:onServer(validate, onAction)
end

function TradeService.start()
	-- leaving the Undercroft, dying or leaving the game calls a trade off
	ZoneService.Left:Connect(function(player: Player, zoneId: string)
		local session = sessions[player]
		if zoneId == ZONE and session then
			finish(session, "Cancelled", `{player.DisplayName} left the Undercroft`)
		end
	end)
	-- anything in either pack changing mid-trade (an item used, sold, stashed, worn) takes both
	-- "ready"s down and shows the table as it really is now
	InventoryService.Changed:Connect(function(player: Player)
		local session = sessions[player]
		if session == nil or session.swapping then
			return
		end
		local mine = sides(session, player)
		-- what's on the table follows what's really in the pack: gone items come off, a stack
		-- that shrank shows what's left
		local changed = false
		for instanceId, count in mine.items do
			local roll = InventoryService.describe(player, instanceId, count)
			local left = if roll then roll.count or 1 else 0
			if left <= 0 then
				mine.items[instanceId] = nil
				changed = true
			elseif left < count then
				mine.items[instanceId] = left
				changed = true
			end
		end
		if changed or session.a.ready or session.b.ready then
			session.a.ready, session.b.ready = false, false
			send(session)
		end
	end)
	Players.PlayerRemoving:Connect(function(player: Player)
		requests[player] = nil
		local session = sessions[player]
		if session then
			finish(session, "Cancelled", `{player.DisplayName} left`)
		end
	end)
end

return TradeService
