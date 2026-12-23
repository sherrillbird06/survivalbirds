--!strict
-- The tester kit's one switch. It stays false in every commit (Tests/TestMode.spec checks), so it
-- can't reach players by accident; turned on, it still only works for TESTERS on live servers, and
-- for everyone in Studio. Lives on the server: clients never see the list, and never decide.
--
-- A tester gets the weapon menu (TestKitService: P, or hold D-pad down) and more encounters. They
-- load a separate save (STORE_NAME), so their real one is never opened, and nothing passes between
-- a tester and a normal player directly: no trades, no picking up each other's drops, no damage.
-- What they share is the world: fight the same enemy and both get their own loot and quest credit.
-- Turn it on in every place at once: a place without it loads a tester's real save.

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local SCALE_MAX = 10
local ALONE = 350 -- studs: a normal player this close to a tester keeps the normal rate (Encounters.NEAR)

local TestMode = {
	ENABLED = false :: boolean, -- THE SWITCH

	-- Roblox user ids that get it on live servers.
	TESTERS = table.freeze({
		1790650327, -- bob
	}) :: { number },

	-- Around a tester: encounters come this many times sooner, and the map's own spawns stay empty
	-- this many times less often. 1 is the normal game; kept between 1 and 10.
	ENCOUNTER_MULTIPLIER = 3,

	STORE_NAME = "PlayerProfile_Test",
}

function TestMode.allows(userId: number, inStudio: boolean, enabled: boolean): boolean
	return enabled and (inStudio or table.find(TestMode.TESTERS, userId) ~= nil)
end

function TestMode.isTester(player: Player): boolean
	return TestMode.allows(player.UserId, RunService:IsStudio(), TestMode.ENABLED)
end

-- One is a tester and the other isn't: nothing may pass between them.
function TestMode.mixed(a: Player, b: Player): boolean
	return TestMode.isTester(a) ~= TestMode.isTester(b)
end

function TestMode.cleanScale(value: number): number
	return if value ~= value then 1 else math.clamp(value, 1, SCALE_MAX)
end

-- Whether any of `others` is close enough to `at` to share its fights.
function TestMode.shared(at: Vector3, others: { Vector3 }): boolean
	for _, other in others do
		if (other - at).Magnitude < ALONE then
			return true
		end
	end
	return false
end

local function positionOf(player: Player): Vector3?
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root.Position else nil
end

-- How much more often this player meets something: 1 for anyone who isn't a tester, and for a tester
-- with a normal player near, who'd get the extra enemies too.
function TestMode.encounterScale(player: Player): number
	local at = positionOf(player)
	if at == nil or not TestMode.isTester(player) then
		return 1
	end
	local normal = {}
	for _, other in Players:GetPlayers() do
		local position = positionOf(other)
		if position and not TestMode.isTester(other) then
			table.insert(normal, position)
		end
	end
	return if TestMode.shared(at, normal) then 1 else TestMode.cleanScale(TestMode.ENCOUNTER_MULTIPLIER)
end

return table.freeze(TestMode)
