--!strict
-- A shot's tail: the reverb and echo of the space it's fired in, and how much of it reaches you
-- (docs/superpowers/plans/2026-12-10-gun-hit-feel.md, Task 4).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local ShotTail = require(ReplicatedStorage.Shared.Util.ShotTail)
local Audio = require(ReplicatedStorage.Shared.Config.Audio)

return function(t: Spec.T)
	t.test(
		"the Undercroft and roofed places are enclosed; city districts are streets; the rest is open",
		function()
			t.equal(ShotTail.space("Hub", nil, false), "Enclosed", "the Undercroft")
			t.equal(ShotTail.space("SouthEast", "Downtown", true), "Enclosed", "under a roof downtown")
			t.equal(ShotTail.space("SouthEast", "Port", false), "Street", "the port")
			t.equal(ShotTail.space("North", "Forest", false), "Open", "the forest")
			t.equal(ShotTail.space("Suburbs", nil, false), "Open", "no district")
		end
	)

	t.test("a far shot keeps its tail longer than its crack", function()
		local volume = Audio.TAIL.volume
		t.near(ShotTail.gain(0, 8, 900), volume, 1e-6, "your own shot")
		t.near(ShotTail.gain(8, 8, 900), volume, 1e-6, "within the crack's full-volume reach")
		t.near(ShotTail.gain(900, 8, 900), 0, 1e-6, "at the edge of hearing")
		t.near(ShotTail.gain(1200, 8, 900), 0, 1e-6, "past it")
		for _, distance in { 50, 200, 450 } do
			local crack = ShotTail.crack(distance, 8, 900)
			t.truthy(
				ShotTail.gain(distance, 8, 900) / volume > crack,
				`falls slower than the crack at {distance}`
			)
		end
	end)

	t.test("a distant fight stays distant: the tail adds length, not loudness", function()
		t.near(
			ShotTail.crack(450, 8, 900),
			8 / 450 * 0.5,
			1e-9,
			"the crack's share, as the emitters roll off"
		)
		t.truthy(ShotTail.gain(450, 8, 900) < 0.03, "a shot 450 studs off is a faint ring")
		t.truthy(ShotTail.gain(200, 8, 900) < ShotTail.gain(50, 8, 900), "farther is quieter")
	end)

	t.test("an enclosed space rings longest and the open is short and soft", function()
		local spaces = Audio.TAIL.spaces
		t.truthy(spaces.Enclosed.decay > spaces.Street.decay, "enclosed rings longer than a street")
		t.truthy(spaces.Street.decay > spaces.Open.decay, "a street rings longer than the open")
		t.truthy(spaces.Street.echoWet > spaces.Open.echoWet, "streets echo off the buildings")
		t.truthy(Audio.TAIL.pool >= 6, "enough players for full auto")
	end)

	t.test("the tail adds length, not volume", function()
		for _, name in { "Rifle_Fire", "Pistol_Fire", "Longrifle_Fire" } do
			t.truthy(Audio.TAIL.volume <= Audio.SOUNDS[name].volume, `no louder than {name}`)
		end
	end)
end
