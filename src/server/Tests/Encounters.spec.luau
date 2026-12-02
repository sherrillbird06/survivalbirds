--!strict
-- Encounters (testers, 2026-12-02: "there were no enemies to fight"): a group finds you once it's
-- been quiet near you a while, scavengers and ferals in clean air, harder the worse the air.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Encounters = require(ReplicatedStorage.Shared.Config.Encounters)
local Factions = require(ReplicatedStorage.Shared.Config.Factions)
local Creatures = require(ReplicatedStorage.Shared.Config.Creatures)
-- AiRoles.Role's members
local ROLES: { [string]: boolean } = {
	Rusher = true,
	Suppressor = true,
	Flanker = true,
	Sniper = true,
	Medic = true,
	Zealot = true,
	Horde = true,
}

return function(t: Spec.T)
	t.test("every level picks a group that exists", function()
		local rng = Random.new(7)
		for level = 0, 3 do
			for _, night in { false, true } do
				for _ = 1, 50 do
					local group = Encounters.pick(level, night, rng)
					if group.kind == "Squad" then
						t.truthy(group.faction and Factions.get(group.faction) ~= nil, `faction at {level}`)
						t.truthy(group.roles and #group.roles >= 2, `roles at {level}`)
						local roles: { string } = group.roles or {}
						for _, role in roles do
							t.truthy(ROLES[role], `{role} is a role`)
						end
					else
						t.equal(group.kind, "Pack")
						t.truthy(
							group.creature and Creatures.get(group.creature) ~= nil,
							`creature at {level}`
						)
					end
				end
			end
		end
	end)

	t.test("clean air is the easy end", function()
		local rng = Random.new(11)
		for _ = 1, 200 do
			for _, night in { false, true } do
				local group = Encounters.pick(0, night, rng)
				t.truthy(group.faction ~= "Militia" and group.faction ~= "Cultists", "no militia or cult")
				t.truthy(group.creature ~= "Stalker" and group.creature ~= "Brute", "no stalkers or brutes")
			end
		end
	end)

	t.test("worse air sends more of them", function()
		local rng = Random.new(3)
		local function meanSize(level: number): number
			local total, count = 0, 0
			for _ = 1, 200 do
				local group = Encounters.pick(level, false, rng)
				if group.kind == "Squad" and group.roles then
					total += #group.roles
					count += 1
				end
			end
			return total / math.max(count, 1)
		end
		t.truthy(meanSize(3) > meanSize(0), "deadly air's squads are bigger")
	end)

	t.test("the timings hold together", function()
		t.truthy(Encounters.QUIET_SECONDS.min < Encounters.QUIET_SECONDS.max)
		t.truthy(Encounters.RANGE.min < Encounters.RANGE.max)
		t.truthy(Encounters.RANGE.max < Encounters.NEAR, "a group spawns inside 'near'")
		t.truthy(Encounters.NEAR < Encounters.LEAVE)
	end)
end
