--!strict
-- SwingTiming: an M1's wind-up is long enough to see and step back from, held at the chamber, and the cut
-- itself keeps the clip's speed; the server takes the hit only once the wind-up is through.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Weapons = require(ReplicatedStorage.Shared.Config.Weapons)
local MeleeConfig = require(ReplicatedStorage.Shared.Config.Melee)
local SwingTiming = require(ReplicatedStorage.Shared.Util.SwingTiming)

local function blades(): { Weapons.WeaponDef }
	local out = {}
	for _, def in Weapons.all() do
		if def.melee then
			table.insert(out, def)
		end
	end
	return out
end

return function(t: Spec.T)
	t.test("every blade's M1 lands at least 0.35 s after the swing starts, the heavier later", function()
		local list = blades()
		t.truthy(#list >= 3, "the knife, the machete and the club")
		for _, def in list do
			t.truthy(SwingTiming.windup(def.id, 60 / def.rpm) >= 0.35, def.id)
		end
		local function w(id: string): number
			local def = Weapons.get(id) :: Weapons.WeaponDef
			return SwingTiming.windup(id, 60 / def.rpm)
		end
		t.truthy(w("Knife") < w("ScrapMachete") and w("ScrapMachete") < w("PipeClub"), "heavier is slower")
	end)

	t.test("the wind-up draws back, holds the chamber, then cuts through at the clip's own speed", function()
		local strike = MeleeConfig.STRIKE_AT
		for _, def in blades() do
			local clip = 60 / def.rpm
			local chamber = SwingTiming.CHAMBER[def.id]
			t.truthy(chamber ~= nil and chamber < strike, def.id .. " has a chamber before the strike")
			local s = SwingTiming.segments(def.id, clip)
			t.equal(#s, 4, def.id)
			t.equal(s[1].from, 0, def.id .. " draw")
			t.near(s[1].to, chamber, 1e-9, def.id .. " draw")
			t.truthy(
				s[1].seconds <= 2 * chamber * clip + 1e-9,
				def.id .. " draws back no slower than half speed"
			)
			t.truthy(s[1].seconds >= chamber * clip - 1e-9, def.id .. " draws back no faster than the clip")
			t.near(s[2].from, chamber, 1e-9, def.id .. " hold")
			t.near(s[2].to, chamber, 1e-9, def.id .. " hold")
			t.truthy(s[2].seconds >= SwingTiming.MIN_HOLD - 1e-9, def.id .. " holds the chamber")
			t.near(s[3].seconds, (strike - chamber) * clip, 1e-9, def.id .. " cut at the clip's speed")
			t.near(s[3].to, strike, 1e-9, def.id .. " cut ends on the strike")
			t.near(s[4].seconds, (1 - strike) * clip, 1e-9, def.id .. " follow-through keeps its length")
			t.near(s[1].seconds + s[2].seconds + s[3].seconds, SwingTiming.windup(def.id, clip), 1e-9, def.id)
			t.near(
				SwingTiming.duration(def.id, clip),
				SwingTiming.windup(def.id, clip) + (1 - strike) * clip,
				1e-9,
				def.id .. " duration"
			)
		end
	end)

	t.test("the swing's phase is on the strike when the hit lands and only runs forward", function()
		for _, def in blades() do
			local clip = 60 / def.rpm
			local windup = SwingTiming.windup(def.id, clip)
			local duration = SwingTiming.duration(def.id, clip)
			t.equal(SwingTiming.phase(def.id, clip, 0), 0, def.id)
			t.near(SwingTiming.phase(def.id, clip, windup) :: number, MeleeConfig.STRIKE_AT, 1e-6, def.id)
			local last = 0
			for i = 1, 200 do
				local p = SwingTiming.phase(def.id, clip, duration * i / 201) :: number
				t.truthy(p >= last - 1e-9 and p <= 1, def.id .. " forward")
				last = p
			end
			t.equal(SwingTiming.phase(def.id, clip, duration + 0.01), nil, def.id .. " over")
		end
	end)

	t.test("the server takes a swing's hit only once its wind-up is through", function()
		local def = Weapons.get("Knife") :: Weapons.WeaponDef
		local clip = 60 / def.rpm
		local windup = SwingTiming.windup("Knife", clip)
		t.equal(SwingTiming.hitInTime("Knife", clip, windup - 0.2), false, "too early: no wind-up seen")
		t.equal(SwingTiming.hitInTime("Knife", clip, windup - 0.05), true, "network slack")
		t.equal(SwingTiming.hitInTime("Knife", clip, windup + 0.15), true, "late on the wire")
		t.equal(SwingTiming.hitInTime("Knife", clip, SwingTiming.duration("Knife", clip) + 1), false, "stale")
	end)

	t.test("the combo still carries on after the longer swings", function()
		for _, def in blades() do
			local clip = 60 / def.rpm
			local window = SwingTiming.comboWindow(def.id, clip)
			local duration = SwingTiming.duration(def.id, clip)
			t.truthy(window > duration + 0.1, def.id .. " leaves time to swing again")
			t.near(
				window - duration,
				MeleeConfig.COMBO_WINDOW - clip,
				1e-9,
				def.id .. " the same grace as before"
			)
		end
	end)

	t.test("each announced swing lands one hit, and only once its wind-up is through", function()
		local def = Weapons.get("Knife") :: Weapons.WeaponDef
		local clip = 60 / def.rpm
		local windup = SwingTiming.windup("Knife", clip)
		t.equal(SwingTiming.claim(nil, "Knife", clip, 10), false, "no swing announced")
		local swing: SwingTiming.Swing = { at = 10, hit = false }
		t.equal(SwingTiming.claim(swing, "Knife", clip, 10 + windup - 0.2), false, "too early")
		t.equal(swing.hit, false, "an early hit doesn't use the swing up")
		t.equal(SwingTiming.claim(swing, "Knife", clip, 10 + windup), true, "on time")
		t.equal(swing.hit, true, "the swing has landed")
		t.equal(SwingTiming.claim(swing, "Knife", clip, 10 + windup + 0.05), false, "one hit per swing")
	end)
end
