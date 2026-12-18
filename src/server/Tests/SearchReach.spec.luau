--!strict
-- SearchReach: where a search's right hand goes on the searched face (the IK target), so the hand
-- lands where the clip already reaches: the edge of a tall door nearer the right hand, a height
-- over the feet kept inside the face, and a little behind the face for a reach into it.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local SearchReach = require(ReplicatedStorage.Shared.Util.SearchReach)
local Interact = require(ReplicatedStorage.Shared.Config.Interact)

-- a face 2 wide at x 10, z -20, facing +Z (into the room, toward a body standing at z -18 facing -Z)
local function face(centreY: number): CFrame
	return CFrame.lookAt(Vector3.new(10, centreY, -20), Vector3.new(10, centreY, -19))
end
local BODY_RIGHT = Vector3.xAxis -- facing -Z, the body's right is +X

return function(t: Spec.T)
	t.test(
		"a tall door's handle is its edge on the right hand's side, 0.35 in, at the clip's height",
		function()
			local reach = Interact.SEARCH.SearchPull
			local at = SearchReach.hand(face(2.6), Vector3.new(2, 5.2, 0.2), 0, BODY_RIGHT, reach)
			t.near(at.X, 10.65, 1e-4, "the edge nearer the right hand")
			t.near(at.Y, reach.up, 1e-4, "at the clip's hand height over the feet")
			t.near(at.Z, -20 + reach.into, 1e-4)
			local left = SearchReach.hand(face(2.6), Vector3.new(2, 5.2, 0.2), 0, -BODY_RIGHT, reach)
			t.near(left.X, 9.35, 1e-4, "a body turned the other way takes the other edge")
		end
	)

	t.test("the hand stays inside the face's top and bottom", function()
		local reach = Interact.SEARCH.SearchLow
		local low = SearchReach.hand(face(0.5), Vector3.new(2, 1, 0.2), 0, BODY_RIGHT, reach)
		t.near(low.Y, 0.9, 1e-4, "kept 0.1 under the top of a face lower than the clip's reach")
		local high = SearchReach.hand(face(5), Vector3.new(2, 2, 0.2), 0, BODY_RIGHT, reach)
		t.near(high.Y, 4.1, 1e-4, "and 0.1 over the bottom of one higher")
	end)

	t.test("a reach into drawers goes behind the face, toward the right hand, never past the side", function()
		local reach = Interact.SEARCH.SearchMid
		local at = SearchReach.hand(face(2.75), Vector3.new(2, 3.2, 0.2), 0, BODY_RIGHT, reach)
		t.near(at.Z, -20 - reach.into, 1e-4, "behind the face (the face looks +Z)")
		t.near(at.X, 10 + (reach.right :: number), 1e-4)
		local narrow = SearchReach.hand(face(2.75), Vector3.new(0.6, 3.2, 0.2), 0, BODY_RIGHT, reach)
		t.truthy(narrow.X <= 10.3 + 1e-4, `inside a narrow face ({narrow.X})`)
	end)

	t.test("a pack's zip runs across its top, right hand's side to left, over the hand window", function()
		local anchor = Vector3.new(5, 0.8, -3)
		local top = anchor.Y + Interact.PACK.top
		local first = SearchReach.zip(anchor, BODY_RIGHT, 0)
		t.near(first.Y, top, 1e-4, "on the bag's top")
		t.near(first.X, 5 + Interact.PACK.across, 1e-4, "from the right hand's side")
		local last = SearchReach.zip(anchor, BODY_RIGHT, 1)
		t.near(last.X, 5 - Interact.PACK.across, 1e-4, "to the left")
		t.near(SearchReach.zip(anchor, BODY_RIGHT, 0.5).X, 5, 1e-4, "through the middle")
		t.near(SearchReach.zip(anchor, BODY_RIGHT, -1).X, first.X, 1e-4, "held at the ends")
		t.near(SearchReach.zip(anchor, BODY_RIGHT, 2).X, last.X, 1e-4)
		t.near(SearchReach.zip(anchor, BODY_RIGHT, 0.3).Z, -3, 1e-4, "on the zip's line")
	end)

	t.test("every search clip has a stand and a reach", function()
		for _, clip in { "SearchMid", "SearchLow", "SearchPull" } do
			local reach = Interact.SEARCH[clip]
			t.truthy(reach ~= nil and reach.stand > 1 and reach.stand < 3, `{clip} stands out from the face`)
			t.truthy(Interact.MARKS[clip] ~= nil, `{clip} has its hand window`)
		end
	end)
end
