--!strict
-- What a melee hit feels like (Util/MeleeFeel): each weapon's own hit-stop, the clock that holds
-- the two bodies, the camera's nudge along the swing, and its own sounds.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Audio = require(ReplicatedStorage.Shared.Config.Audio)
local Melee = require(ReplicatedStorage.Shared.Config.Melee)
local Weapons = require(ReplicatedStorage.Shared.Config.Weapons)
local MeleeFeel = require(ReplicatedStorage.Shared.Util.MeleeFeel)
local SwingTiming = require(ReplicatedStorage.Shared.Util.SwingTiming)

local BLADES = { "Knife", "ScrapMachete", "PipeClub" }
local KINDS = { "Swing", "Flesh", "Head", "Wood", "Hard", "Metal" }

return function(t: Spec.T)
	t.test("each weapon stops for its own time, a finishing or heavy swing longest", function()
		local want: { [string]: { number } } = {
			Knife = { 0.033, 0.033, 0.033, 0.083 },
			ScrapMachete = { 0.05, 0.05, 0.05, 0.083 },
			PipeClub = { 0.067, 0.067, 0.1 },
		}
		for id, stops in want do
			t.equal(#Melee.setFor(id).combo, #stops, id)
			for kind, seconds in stops do
				t.near(MeleeFeel.blow(id, kind).hitStop, seconds, 1e-9, `{id} swing {kind}`)
			end
			local crit = MeleeFeel.blow(id, MeleeFeel.CRITICAL).hitStop
			t.truthy(crit >= 0.083 and crit <= 0.1, `{id} critical ({crit})`)
		end
	end)

	t.test("a hold ends on time and the time held is counted once", function()
		local clock = MeleeFeel.newClock()
		t.equal(MeleeFeel.frozen(clock, 10), false, "nothing held yet")
		t.equal(MeleeFeel.lost(clock, 10), 0)
		MeleeFeel.hold(clock, 10, 0.05)
		t.equal(MeleeFeel.frozen(clock, 10.04), true)
		t.near(MeleeFeel.lost(clock, 10.02), 0.02, 1e-9, "part way")
		t.equal(MeleeFeel.frozen(clock, 10.051), false)
		t.near(MeleeFeel.lost(clock, 12), 0.05, 1e-9, "over")
		MeleeFeel.hold(clock, 20, 0.1)
		t.near(MeleeFeel.lost(clock, 21), 0.15, 1e-9, "a second one adds on")
	end)

	t.test("overlapping holds run to the later end", function()
		local clock = MeleeFeel.newClock()
		MeleeFeel.hold(clock, 10, 0.1)
		MeleeFeel.hold(clock, 10.02, 0.033)
		t.equal(MeleeFeel.frozen(clock, 10.09), true, "a light hit doesn't cut a heavy one short")
		t.near(MeleeFeel.lost(clock, 11), 0.1, 1e-9)
		MeleeFeel.hold(clock, 20, 0.05)
		MeleeFeel.hold(clock, 20.03, 0.05)
		t.near(MeleeFeel.lost(clock, 21), 0.18, 1e-9)
	end)

	t.test("the camera goes with the swing, half a degree to one, and is back in 0.12 s", function()
		for _, id in BLADES do
			for kind in Melee.setFor(id).combo do
				local size = MeleeFeel.nudge(MeleeFeel.blow(id, kind)).Magnitude
				t.truthy(size >= 0.5 - 1e-6 and size <= 1 + 1e-6, `{id} {kind}: {size}`)
			end
		end
		t.truthy(MeleeFeel.nudge(MeleeFeel.blow("Knife", 1)).X < 0, "the forehand goes left")
		t.truthy(MeleeFeel.nudge(MeleeFeel.blow("Knife", 2)).X > 0, "the backhand goes right")
		t.truthy(MeleeFeel.nudge(MeleeFeel.blow("PipeClub", 3)).Y < -0.9, "the slam goes down")
		t.equal(MeleeFeel.nudgeLeft(0), 1)
		t.equal(MeleeFeel.nudgeLeft(0.12), 0)
	end)

	t.test("a heavier hit throws more, inside the limits", function()
		t.equal(MeleeFeel.sparks(0.033), 4)
		t.equal(MeleeFeel.sparks(0.1), 10)
		t.equal(MeleeFeel.drops(0.033), 4)
		t.equal(MeleeFeel.drops(0.1), 8)
	end)

	t.test("only the pipe's slam and the criticals leave a trail", function()
		for _, id in BLADES do
			for kind in Melee.setFor(id).combo do
				t.equal(MeleeFeel.blow(id, kind).trail, id == "PipeClub" and kind == 3, `{id} {kind}`)
			end
			t.equal(MeleeFeel.blow(id, MeleeFeel.CRITICAL).trail, true, id)
		end
	end)

	t.test("each weapon has its own files for every sound, three or more of each", function()
		local seen: { [string]: boolean } = {}
		for _, id in BLADES do
			for _, kind in KINDS do
				local sound = Audio.MELEE[id][kind]
				t.truthy(sound ~= nil, `{id} {kind}`)
				local files = sound.files
				t.truthy(#files >= 3, `{id} {kind} has {#files}`)
				for _, file in files do
					t.equal(seen[file], nil, `{file} is used once`)
					seen[file] = true
				end
				local standIn = sound.standIn
				t.truthy(standIn ~= nil and Audio.SOUNDS[standIn.name] ~= nil, `{id} {kind} stand-in`)
			end
		end
		for _, kind in KINDS do
			local function speed(id: string): number
				local standIn = Audio.MELEE[id][kind].standIn
				return if standIn then standIn.speed else 0
			end
			t.truthy(
				speed("Knife") > speed("ScrapMachete") and speed("ScrapMachete") > speed("PipeClub"),
				`{kind}: the stand-ins differ too, lower as the weapon gets heavier`
			)
		end
	end)

	t.test("a hold lasts the nearest whole number of frames", function()
		local function frames(seconds: number, rate: number): number
			local clock, count = MeleeFeel.newClock(), 0
			MeleeFeel.hold(clock, 10, MeleeFeel.framed(seconds, 1 / rate))
			repeat
				count += 1
			until not MeleeFeel.frozen(clock, 10 + count / rate)
			return count
		end
		t.equal(frames(0.033, 60), 2)
		t.equal(frames(0.05, 60), 3)
		t.equal(frames(0.067, 60), 4)
		t.equal(frames(0.083, 60), 5)
		t.equal(frames(0.1, 60), 6)
		t.equal(frames(0.1, 144), 14)
		t.equal(frames(0.033, 20), 1, "never none")
	end)

	t.test("a hit sounds of what it struck", function()
		t.equal(MeleeFeel.soundFor(nil, true, false), "Flesh")
		t.equal(MeleeFeel.soundFor(nil, true, true), "Head")
		t.equal(MeleeFeel.soundFor("Metal", false, false), "Metal")
		t.equal(MeleeFeel.soundFor("Concrete", false, false), "Hard")
		t.equal(MeleeFeel.soundFor("Wood", false, false), "Wood")
		t.equal(MeleeFeel.soundFor("Dirt", false, false), nil)
	end)

	t.test("the whoosh starts with the cut, before the hit", function()
		for _, id in BLADES do
			local def = Weapons.get(id) :: Weapons.WeaponDef
			local clip = 60 / def.rpm
			local at = MeleeFeel.whooshAt(id, clip, 1)
			local lead = SwingTiming.windup(id, clip) - at
			t.truthy(lead > 0.03 and lead < 0.2, `{id}: {lead} s before the hit`)
		end
	end)

	t.test("never the same variant twice running", function()
		for last = 1, 3 do
			for i = 0, 20 do
				local pick = MeleeFeel.variant(3, last, i / 20)
				t.truthy(pick >= 1 and pick <= 3 and pick ~= last, `{last} then {pick}`)
			end
		end
		t.equal(MeleeFeel.variant(1, 1, 0.5), 1, "the only one there is")
	end)
end
