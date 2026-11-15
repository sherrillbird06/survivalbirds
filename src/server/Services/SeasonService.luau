--!strict
-- Seasonal manhunt (brief §4.2; Config/Season). Every quest event is also
-- matched against the Scout objectives of each unlocked week the player
-- hasn't finished, in any order. A finished scout pays out and, in a
-- High-Value Target week, opens the hunt for that week's named enemy; killing
-- it pays the bigger reward. Progress is stored in profile.quests.season and
-- sent to the owner for the manhunt board.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local Game = require(Shared.Config.Game)
local Types = require(Shared.Types)
local Net = require(Shared.Net)
local ItemRoll = require(Shared.Util.ItemRoll)
local QuestMatch = require(Shared.Util.QuestMatch)
local Items = require(Shared.Config.Items)
local Season = require(Shared.Config.Season)
local NamedEnemies = require(Shared.Config.NamedEnemies)
local DataService = require(script.Parent.DataService)
local InventoryService = require(script.Parent.InventoryService)
local QuestService = require(script.Parent.QuestService)

local REWARD_LEVEL = 115

local rng = Random.new()
local weekOverride: number? = nil

local SeasonService = { priority = 82 }

-- The latest unlocked week (QA can pretend another one is).
function SeasonService.currentWeek(): number
	return weekOverride or Season.weekAt(os.time())
end

function SeasonService.setWeekOverride(week: number?)
	weekOverride = if week then math.clamp(math.floor(week), 1, #Season.WEEKS) else nil
	for _, player in Players:GetPlayers() do
		SeasonService.send(player)
	end
end

function SeasonService.send(player: Player)
	local profile = DataService.get(player)
	if profile then
		Net.SeasonSnapshot:fireClient(player, {
			week = SeasonService.currentWeek(),
			progress = profile.quests.season.progress,
		})
	end
end

local function pay(player: Player, reward: Season.Reward)
	local profile = DataService.get(player)
	if profile == nil then
		return
	end
	profile.currency.scrip += reward.scrip
	QuestService.awardXp(player, reward.xp)
	if reward.rarity then
		local options = Items.ofKind("Gear")
		local roll =
			ItemRoll.equipment(options[rng:NextInteger(1, #options)], reward.rarity, REWARD_LEVEL, rng)
		local overflow = InventoryService.grant(player, { roll }, true, false)
		if #overflow > 0 then
			InventoryService.toStash(player, overflow)
		end
	end
	DataService.replicate(player)
end

local function scoutDone(progress: Types.QuestProgress, week: number): boolean
	for index, objective in Season.WEEKS[week].objectives do
		if (progress[Season.objectiveKey(week, index)] or 0) < QuestMatch.required(objective) then
			return false
		end
	end
	return true
end

local function onEvent(player: Player, event: Types.QuestEvent)
	local profile = DataService.get(player)
	if profile == nil then
		return
	end
	local progress = profile.quests.season.progress
	local changed = false
	for number = 1, SeasonService.currentWeek() do
		local week = Season.WEEKS[number]
		if not progress[Season.scoutKey(number)] then
			for index, objective in week.objectives do
				local key = Season.objectiveKey(number, index)
				local need = QuestMatch.required(objective)
				local have = progress[key] or 0
				if have < need and QuestMatch.matches(objective, event) then
					progress[key] = math.min(need, have + (event.count or 1))
					changed = true
				end
			end
			if changed and scoutDone(progress, number) then
				progress[Season.scoutKey(number)] = 1
				InventoryService.notify(player, `{string.upper(week.scout)} COMPLETE`, "Quest")
				pay(player, week.reward)
				local named = if week.hvt then NamedEnemies.get(week.hvt) else nil
				if named then
					InventoryService.notify(
						player,
						`HIGH-VALUE TARGET: {string.upper(named.displayName)}`,
						"Warning"
					)
				end
			end
		elseif
			week.hvt
			and not progress[Season.hvtKey(number)]
			and event.type == "EnemyKilled"
			and event.fields.named == week.hvt
		then
			progress[Season.hvtKey(number)] = 1
			changed = true
			InventoryService.notify(player, "HIGH-VALUE TARGET ELIMINATED", "Quest")
			pay(player, week.hvtReward or week.reward)
		end
	end
	if changed then
		SeasonService.send(player)
	end
end

function SeasonService.start()
	if not Game.QUESTS then
		return -- no Manhunt board without quests
	end
	QuestService.Event:Connect(onEvent)
	DataService.ProfileLoaded:Connect(function(player: Player)
		local profile = DataService.get(player)
		if profile == nil then
			return
		end
		local season = profile.quests.season
		local week = SeasonService.currentWeek()
		if week > season.week then
			season.week = week
			InventoryService.notify(player, `MANHUNT: WEEK {week} UNLOCKED`, "Quest")
		end
		SeasonService.send(player)
	end)
	for _, player in Players:GetPlayers() do
		SeasonService.send(player)
	end
end

return SeasonService
