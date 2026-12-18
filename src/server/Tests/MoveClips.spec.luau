--!strict
-- Slice piece 2's body clips are wired end to end: every movement state either names the Body clip
-- that plays over it or is drawn by the pose layer on purpose; every interaction clip has its
-- marks, its regions and an id slot; a search picks its clip by the searched thing's shape.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Clips = require(ReplicatedStorage.Shared.Config.Clips)
local Movement = require(ReplicatedStorage.Shared.Config.Movement)
local Interact = require(ReplicatedStorage.Shared.Config.Interact)

return function(t: Spec.T)
	t.test("each movement state's clip is a Body clip played over its move at Action4", function()
		for state, clip in Movement.ANIMATIONS do
			if clip == "" then
				t.truthy(state == "Crouch" or state == "Prone", `{state} is drawn by Util/Pose on purpose`)
			else
				t.truthy(Clips.BODY[clip] ~= nil, `{state}: {clip} has an id slot`)
				t.equal(Clips.forMove(state, false), clip, state)
				t.equal(Clips.PRIORITY_OF[clip], Enum.AnimationPriority.Action4, clip)
				t.truthy(Clips.OWNS[clip] ~= nil, `{clip} owns its regions`)
			end
		end
	end)

	t.test("every interaction clip has marks inside its length, an id slot and its regions", function()
		for _, clip in Clips.INTERACT do
			t.truthy(Interact.MARKS[clip] ~= nil, `{clip} has marks`)
		end
		for clip, marks in Interact.MARKS do
			t.truthy(Clips.BODY[clip] ~= nil, `{clip} has an id slot`)
			t.truthy(Clips.OWNS[clip] ~= nil, `{clip} owns its regions`)
			t.equal(Clips.PRIORITY_OF[clip], Enum.AnimationPriority.Action, clip)
			t.truthy(
				0 <= marks.from and marks.from < marks.to and marks.to <= marks.length,
				`{clip} hand window`
			)
			if marks.act then
				t.truthy(marks.act <= marks.length and marks.marker ~= nil, `{clip} acts on a marker`)
			end
		end
	end)

	t.test("a search clip by shape: tall doors pulled, low things crouched to, the rest reached", function()
		t.equal(Clips.searchClip(2.8, 5.6), "SearchPull", "a fridge")
		t.equal(Clips.searchClip(3.3, 6.6), "SearchPull", "a wardrobe")
		t.equal(Clips.searchClip(0.9, 1.8), "SearchLow", "boxes")
		t.equal(Clips.searchClip(1.2, 2.3), "SearchLow", "a base unit")
		t.equal(Clips.searchClip(3.0, 3.0), "SearchMid", "shelves")
		t.equal(Clips.searchClip(6.8, 2.2), "SearchMid", "a wall cupboard")
	end)

	t.test("hits and the guard's beats come in at the hit fade, the hits under the moves", function()
		t.truthy(Clips.HIT_FADE >= 0.04 and Clips.HIT_FADE <= 0.1, "fast enough to read on the frame")
		t.equal(Clips.PRIORITY_OF.HitLight, Enum.AnimationPriority.Action3)
		t.equal(Clips.PRIORITY_OF.HitHeavy, Enum.AnimationPriority.Action3)
		t.truthy(
			Clips.HIT_HEAVY_POWER > 0.12 and Clips.HIT_HEAVY_POWER < 1,
			"between the lightest and the hardest blow"
		)
	end)
end
