--!strict
-- A clip's sounds play from its own markers, so the whoosh lands with the cut and the draw with
-- the hand on the grip (docs/superpowers/plans/2026-12-10-animations.md, Task 1).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Audio = require(ReplicatedStorage.Shared.Config.Audio)
local Clips = require(ReplicatedStorage.Shared.Config.Clips)
local ClipSounds = require(ReplicatedStorage.Shared.Util.ClipSounds)

return function(t: Spec.T)
	t.test("every marker sound is a sound the game has", function()
		for marker, sound in Clips.MARKER_SOUNDS do
			t.truthy(Audio.SOUNDS[sound] ~= nil, `{marker} plays {sound}`)
		end
	end)

	t.test("markers voice the swing, the draw and the bolt", function()
		t.equal(ClipSounds.soundFor("Strike"), "Swing")
		t.equal(ClipSounds.soundFor("Grab"), "Draw")
		t.equal(ClipSounds.soundFor("BoltCycle"), "Bolt_Cycle")
	end)

	t.test("the shot, the mask and the tell sound on their own events", function()
		t.equal(ClipSounds.soundFor("Fire"), nil)
		t.equal(ClipSounds.soundFor("Swap"), nil)
		t.equal(ClipSounds.soundFor("Tell"), nil)
	end)

	t.test("only a weapon whose clips carry the markers stands its event sound down", function()
		t.equal(ClipSounds.voiced("Knife", "Swing"), true)
		t.equal(ClipSounds.voiced("Nope", "Swing"), false)
		-- the guns' uploaded clips carry Grab and Seat (the draw), the K91's its bolt and reload
		for _, gun in { "R4Carbine", "P9Sidearm", "K91Rifle" } do
			t.equal(ClipSounds.voiced(gun, "Draw"), true, `{gun} draw`)
		end
		t.equal(ClipSounds.voiced("K91Rifle", "Bolt"), true)
		t.equal(ClipSounds.voiced("K91Rifle", "Reload"), true)
		t.equal(ClipSounds.voiced("R4Carbine", "Reload"), false)
		for weaponId, voices in Clips.VOICED do
			local set = Clips.WEAPONS[weaponId]
			t.truthy(set ~= nil and next(set) ~= nil, `{weaponId} has clips to voice`)
			for what in voices do
				t.truthy(
					what == "Swing"
						or what == "Draw"
						or what == "Bolt"
						or what == "Holster"
						or what == "Reload",
					`{weaponId}: {what} is an event sound`
				)
			end
		end
	end)
end
