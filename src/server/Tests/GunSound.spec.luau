--!strict
-- Layered gunshots (Config/Audio GUNS, Util/GunSound): the ranges their distance versions switch
-- at, how late and how loud a far shot is, and that every set has the variants it needs.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Audio = require(ReplicatedStorage.Shared.Config.Audio)
local Combat = require(ReplicatedStorage.Shared.Config.Combat)
local GunSound = require(ReplicatedStorage.Shared.Util.GunSound)
local MeleeFeel = require(ReplicatedStorage.Shared.Util.MeleeFeel)
local Weapons = require(ReplicatedStorage.Shared.Config.Weapons)

return function(t: Spec.T)
	t.test("close to about 100 studs, mid to about 500, then the far boom", function()
		for _, case in
			{ { 0, 1, 0, 0 }, { 75, 1, 0, 0 }, { 130, 0, 1, 0 }, { 380, 0, 1, 0 }, { 650, 0, 0, 1 } }
		do
			local close, mid, far = GunSound.versions(case[1])
			t.near(close, case[2], 1e-6, `close at {case[1]}`)
			t.near(mid, case[3], 1e-6, `mid at {case[1]}`)
			t.near(far, case[4], 1e-6, `far at {case[1]}`)
		end
		local close, mid = GunSound.versions(100)
		t.near(close, mid, 1e-6, "hands over at 100")
		local _, mid2, far = GunSound.versions(500)
		t.near(mid2, far, 1e-6, "and at 500")
		for distance = 0, 1200, 10 do
			local a, b, c = GunSound.versions(distance)
			t.near(a * a + b * b + c * c, 1, 1e-6, `no dip at {distance}`)
		end
	end)

	t.test("a shot carries past 1,000 studs, always quieter farther off", function()
		t.near(GunSound.loudness(0), 1, 1e-6, "at the muzzle")
		t.truthy(GunSound.loudness(1000) > 0.02, "still there at 1,000")
		t.near(GunSound.loudness(Combat.SHOT_REPLICATION_RANGE), 0, 1e-6, "gone where the server stops")
		for distance = 10, 1200, 10 do
			t.truthy(GunSound.loudness(distance) <= GunSound.loudness(distance - 10), `at {distance}`)
		end
	end)

	t.test("past 150 studs the shot arrives at the speed of sound", function()
		t.equal(GunSound.delay(0), 0)
		t.equal(GunSound.delay(150), 0)
		t.near(GunSound.delay(300), 0.265, 0.005, "0.27 s at 300")
	end)

	t.test("a wall 10 to 35 studs from the shooter slaps the shot back", function()
		t.equal(GunSound.slap({}), nil, "open ground")
		t.equal(GunSound.slap({ 5, 60 }), nil, "too close to tell apart, too far")
		t.near(GunSound.slap({ 30, 20, 4 }) or 0, 40 / 1130, 1e-6, "the nearest that counts")
	end)

	t.test("every layered gun is a gun, with its variants named", function()
		for id, gun in Audio.GUNS do
			local def = Weapons.get(id)
			t.truthy(def ~= nil and not def.melee, `{id} is a gun`)
			for layer, sound in gun.layers do
				t.truthy(#sound.files >= 3, `{id} {layer} has 3+ variants`)
				t.truthy(#sound.ids == 0 or #sound.ids == #sound.files, `{id} {layer} imported whole`)
			end
			t.truthy(#gun.layers.Body.files >= 4, `{id} has 4+ reports`)
		end
		for floor, sound in Audio.CASINGS do
			t.truthy(#sound.files >= 3, `a casing on {floor} has 3+ variants`)
		end
	end)

	t.test("at most 24 gunshot voices, and every layer holds its own long enough", function()
		t.truthy(Audio.GUN.own + Audio.GUN.world + Audio.TAIL.pool <= 24, "own, world and tail")
		t.truthy(Audio.GUN.own - Audio.GUN.slap.voices >= 5, "a whole shot of your own fits")
		for layer in Audio.GUNS.K91Rifle.layers do
			t.truthy(Audio.GUN.hold[layer] ~= nil, `{layer} has a hold`)
		end
	end)

	t.test("no two shots running use the same mix", function()
		local rng = Random.new(7)
		local last: { [string]: number } = {}
		for shot = 1, 200 do
			for layer, sound in Audio.GUNS.K91Rifle.layers do
				local pick = MeleeFeel.variant(#sound.files, last[layer], rng:NextNumber())
				t.truthy(pick ~= last[layer], `{layer} on shot {shot}`)
				last[layer] = pick
			end
		end
	end)
end
