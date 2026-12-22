--!strict
-- The block (Util/Blocking): cuts a hit from in front, does nothing for one from behind.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Spec = require(script.Parent.Spec)
local Block = require(ReplicatedStorage.Shared.Config.Block)
local Blocking = require(ReplicatedStorage.Shared.Util.Blocking)
local Clips = require(ReplicatedStorage.Shared.Config.Clips)

local LOOK = Vector3.new(0, 0, -1)

return function(t: Spec.T)
	t.test("a block covers the front, not the sides behind or the back", function()
		t.equal(Blocking.faces(LOOK, Vector3.new(0, 0, -4)), true)
		t.equal(Blocking.faces(LOOK, Vector3.new(3, 0, -3)), true, "off to one side")
		t.equal(Blocking.faces(LOOK, Vector3.new(3, 0, 1)), false, "past the shoulder")
		t.equal(Blocking.faces(LOOK, Vector3.new(0, 0, 4)), false)
	end)

	t.test("height doesn't matter, nor an attacker on top of you", function()
		t.equal(Blocking.faces(LOOK, Vector3.new(0, 9, -1)), true)
		t.equal(Blocking.faces(LOOK, Vector3.new(0, 5, 0)), true)
	end)

	t.test("a blocked hit is cut down, never stopped or made worse", function()
		t.equal(Blocking.through(40, false), 40)
		t.near(Blocking.through(40, true), 40 * Block.TAKES, 1e-6)
		t.truthy(Block.TAKES > 0 and Block.TAKES < 1)
	end)

	t.test("every melee weapon has its block pose, and it holds", function()
		for _, id in { "Knife", "ScrapMachete", "PipeClub" } do
			local set = Clips.get(id)
			t.truthy(set ~= nil and set.Block ~= nil, id)
		end
		t.truthy(Clips.LOOPED.Block == true)
	end)
end
