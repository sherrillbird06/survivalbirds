--!strict
-- The hold-F interactions' body work (InteractController) and the things that move with them
-- (MoverController, GateService). Prompt hold times and reach stay where they were set (LootService,
-- LootController); only the gate's prompt is new here.

local Interact = {}

-- The walk to where the hands reach: a pickup and a pack stand this far from the thing, a gate this
-- far out from its leaf, a search as its clip has it (SEARCH). Further than ARRIVED away, the
-- character walks there first (Humanoid:MoveTo), giving up after APPROACH_MAX.
-- The pickup's and the pack's 1.4 put the thing under the hand as the clip has it (1.41 ahead at the
-- pickup's Grab; kneeling at 1.8, the pack's hand came 0.5 short of the bag's top).
Interact.STAND = table.freeze({ pickup = 1.4, pack = 1.4, gate = 2.0 })

-- A dead player's pack (LootService.dropPack: the bag stands upright, 1.64 tall, its hidden prompt
-- anchor 0.8 up, in its middle): the zip runs along the bag's top, the hand resting on it `top` over
-- the anchor, `across` either side of the middle, as the clip pulls it (piece2_clips.open_pack: 0.5 to
-- -0.55). The kneeling clip has the hand 1.8 over the ground, on that line; kneeling, the right arm
-- follows a pull of 0.25 either side within 0.27-0.35 (0.45 left it 0.5 short at the far end).
Interact.PACK = table.freeze({ top = 0.95, across = 0.25 })

-- A search by its clip: `stand` out from the searched face, and the point on it the right hand is
-- drawn to (Util/SearchReach): `right` of the face's middle toward the right hand (none: a tall
-- door's edge), `up` over the feet, `into` behind the face. Read off each clip's own hand in a
-- playtest (2026-12-18), so the IK only finishes the reach: from one stand for all (2.1) the hand
-- stopped 0.4-1.1 short (the arm reaches about 2.37 from the shoulder), and nearer than 2.1 the lean
-- into waist-high drawers pushed the body back off them.
export type SearchReach = { stand: number, right: number?, up: number, into: number }
Interact.SEARCH = table.freeze({
	SearchMid = table.freeze({ stand = 2.1, right = 0.5, up = 2.3, into = 0.05 }),
	SearchLow = table.freeze({ stand = 1.8, right = 0.6, up = 1.75, into = 0 }),
	SearchPull = table.freeze({ stand = 1.8, up = 3.1, into = 0 }),
} :: { [string]: SearchReach })
Interact.ARRIVED = 0.6
Interact.APPROACH_MAX = 1.2
-- Once the clip has started, moving further than this from where it started (a step away, a shove)
-- ends the interaction: the clip stops and an action already asked for (a pickup, a gate) still goes.
Interact.LEAVE = 1.0

-- A clip played into the hold that is left after the walk speeds up to this much to fit it; past
-- that it plays on after the hold completes, at this speed, so it never snaps through.
Interact.MAX_SPEEDUP = 1.4

-- The right hand is drawn onto the handle (IKControl) from the clip's Contact marker to Release
-- (or Grab), easing on over IK_EASE seconds.
Interact.IK_EASE = 0.08

-- A picket gate (TownSection.gate; build_town.py fences(): the leaf hangs open 55 degrees on its
-- post). Gates tagged GATE_TAG open and shut; the leaf turns about the post's middle, in the
-- model's own space. The swing takes the door clip's hand time (Contact to Release, 0.37 s).
Interact.GATE_TAG = "AG_Gate"
Interact.GATE = table.freeze({
	hinge = Vector3.new(0, 0, 0.25), -- the post's middle, model space
	shutTurn = -55, -- degrees about the hinge from how it hangs (open) to shut across the gap
	swing = 0.37,
	-- the collider across the gap while shut, model space
	colliderSize = Vector3.new(3.6, 4.1, 0.4),
	colliderAt = Vector3.new(2.05, 2.05, 0.2),
	reach = 8, -- the prompt's reach, as every other prompt
	reachSlack = 2, -- the server allows a step taken while the hand went out
	hold = 0,
	-- the server swings one gate no more often than this (two players can't flicker it)
	cooldown = 0.37,
	-- after asking for a swing, a client whose leaf still disagrees with the server's Open this long
	-- after the swing (a refused ask: someone in the gap, too far, rate-limited) turns it back
	settle = 0.5,
	-- the hand takes the leaf this far in from its free end, this high
	handleInset = 0.3,
	handleHeight = 2.9,
	-- the body stands this far to the handle's left, faced straight on: the door clips grip 0.65 right of
	-- the middle (piece2_clips.door), and squared to the handle the hand met it 0.85 off
	handSide = 0.6,
})

-- Each interaction clip's authored length and marker times (seconds at speed 1;
-- assets/blender/scripts/piece2_clips.py): the hand is on the thing from `from` to `to` (the IK
-- window), and `act` is when the thing gives (the gate takes the push, the item leaves the
-- ground). Read off the track's own time, so they hold at any playback speed.
export type Marks = { length: number, from: number, to: number, act: number?, marker: string? }
Interact.MARKS = table.freeze({
	SearchMid = table.freeze({ length = 1.0, from = 0.22, to = 0.85 }),
	SearchLow = table.freeze({ length = 1.0, from = 0.3, to = 0.85 }),
	SearchPull = table.freeze({ length = 1.0, from = 0.18, to = 0.6 }),
	Pickup = table.freeze({ length = 0.75, from = 0.1, to = 0.27, act = 0.27, marker = "Grab" }),
	OpenPack = table.freeze({ length = 0.6, from = 0.27, to = 0.51 }),
	-- a gate's hand rides the leaf from the Contact (the swing starts) until its free end swings out of
	-- reach, about half way through the swing (riding it to the Release left the hand 4 studs off)
	DoorOpen = table.freeze({ length = 0.7, from = 0.175, to = 0.36, act = 0.175, marker = "Contact" }),
	DoorClose = table.freeze({ length = 0.7, from = 0.175, to = 0.36, act = 0.175, marker = "Contact" }),
	-- a front door gives at the lever's press (Unlatch), not the touch; the hand leaves at the Release.
	-- A garage leaf gives once the legs are set (Give). Not on a prompt yet (docs/final-touch-up.md):
	-- check each `to` against the leaf's swing when one is wired, as the gate's was.
	HouseDoorPush = table.freeze({ length = 1.0, from = 0.18, to = 0.62, act = 0.3, marker = "Unlatch" }),
	HouseDoorPull = table.freeze({ length = 1.0, from = 0.18, to = 0.62, act = 0.3, marker = "Unlatch" }),
	GaragePush = table.freeze({ length = 1.3, from = 0.325, to = 0.988, act = 0.52, marker = "Give" }),
	GaragePull = table.freeze({ length = 1.5, from = 0.3, to = 1.2, act = 0.57, marker = "Give" }),
	-- a body: the hands on it from the collar (Contact) to the take (Grab), which is when the loot goes;
	-- the rise follows (MOVE_TAIL)
	LootBody = table.freeze({ length = 1.0, from = 0.25, to = 0.85, act = 0.85, marker = "Grab" }),
} :: { [string]: Marks })

return table.freeze(Interact)
