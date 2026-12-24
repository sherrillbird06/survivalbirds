--!strict
-- Layered gunshots (Config/Audio GUNS, Util/GunSound): the ranges their distance versions switch
-- at, how late and how loud a far shot is, and that every set has the variants it needs.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Audio = require(ReplicatedStorage.Shared.Config.Audio)
local Combat = require(ReplicatedStorage.Shared.Config.Combat)
local Items = require(ReplicatedStorage.Shared.Config.Items)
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

	t.test(
		"a hit past 40 studs answers with the far thwack, shorter and quieter than the close thud",
		function()
			t.equal(GunSound.farHit(12), false, "close")
			t.equal(GunSound.farHit(40), false, "at the line")
			t.truthy(GunSound.farHit(41), "past it")
			local far, near = Audio.SOUNDS.Hit_Far, Audio.SOUNDS.Hit_Flesh
			t.truthy(#far.ids > 0 and far.volume < near.volume and (far.speed or 1) > 1, "short and quiet")
		end
	)

	t.test("every layered gun is a gun, with its variants named", function()
		for id, gun in Audio.GUNS do
			local def = Weapons.get(gun.weapon)
			t.truthy(def ~= nil and not def.melee, `{id} is a gun`)
			local item = Items.get(id)
			local worn = item ~= nil and item.model == id and item.weaponId == gun.weapon
			t.truthy(id == gun.weapon or worn, `{id} is a weapon, or an item's own look`)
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

	t.test("every gun has its own report, and the pistol is never the rifle", function()
		local seen: { [string]: string } = {}
		for id, gun in Audio.GUNS do
			for _, layer in { "Mech", "Snap", "Body" } do
				for _, file in gun.layers[layer].files do
					t.equal(seen[file], nil, `{file} is {id}'s alone`)
					seen[file] = id
				end
			end
		end
		t.equal(Audio.GUNS.ScrapPistol.layers.Far.files[1], Audio.GUNS.P9Sidearm.layers.Far.files[1])
		t.equal(Audio.GUNS.ScrapCarbine.layers.Far.files[1], Audio.GUNS.R4Carbine.layers.Far.files[1])
	end)

	t.test("a full pool gives up its quietest voice, never one of the same shot", function()
		local function slot(id: string, busyUntil: number, since: number, loud: number): GunSound.Slot
			return { id = id, busyUntil = busyUntil, since = since, loud = loud }
		end
		t.equal(GunSound.voice({ slot("a", 9, 1, 1), slot("b", 0, 0, 1) }, "c", 5, 5, 1), 2, "a free one")
		t.equal(
			GunSound.voice({ slot("a", 0, 0, 1), slot("c", 0, 0, 1) }, "c", 5, 5, 1),
			2,
			"holding it already"
		)
		t.equal(GunSound.voice({ slot("a", 9, 1, 1), slot("b", 9, 1, 0.2) }, "c", 5, 5, 1), 2, "the quietest")
		t.equal(GunSound.voice({ slot("a", 9, 1, 1), slot("b", 8, 1, 1) }, "c", 5, 5, 1), 2, "done soonest")
		t.equal(GunSound.voice({ slot("a", 9, 1, 1), slot("b", 9, 5, 0.2) }, "c", 5, 5, 1), 1, "not its own")
		t.equal(GunSound.voice({ slot("a", 9, 1, 1) }, "c", 5, 5, 0.5), nil, "too quiet to take one")
	end)

	t.test("on full auto every shot's report is played, and rings into the next", function()
		local def = Weapons.get("R4Carbine")
		local gap = 60 / (if def then def.rpm else 750)
		local pool: { GunSound.Slot } = {}
		for index = 1, Audio.GUN.own - Audio.GUN.slap.voices do
			pool[index] = { id = "", busyUntil = 0, since = 0, loud = 0 }
		end
		for shot = 1, 30 do
			local now = shot * gap
			for _, layer in { "Mech", "Snap", "Body", "Sub", "Tail" } do
				local index = GunSound.voice(pool, layer, now, now, math.huge)
				t.truthy(index ~= nil, `{layer} of shot {shot}`)
				if index then
					local cut = pool[index]
					if cut.busyUntil > now and cut.id == "Body" then
						t.truthy(now - cut.since > 1.5 * gap, `shot {shot} cuts no report still loud`)
					end
					pool[index] = {
						id = layer,
						busyUntil = now + Audio.GUN.hold[layer],
						since = now,
						loud = Audio.GUN.weight[layer],
					}
				end
			end
		end
	end)

	t.test("a far burst is heard as it arrives, not cut on its way", function()
		local pool: { GunSound.Slot } = {}
		for index = 1, Audio.GUN.world do
			pool[index] = { id = "", busyUntil = 0, since = 0, loud = 0 }
		end
		local wait = GunSound.delay(700)
		local played = 0
		for shot = 1, 40 do
			local now = shot * 0.08
			local index = GunSound.voice(pool, "Far", now, now + wait, 0.09)
			if index then
				local cut = pool[index]
				if cut.busyUntil > now then
					t.truthy(now - cut.since >= Audio.GUN.settle - 1e-6, `shot {shot} cuts one already heard`)
				end
				pool[index] = { id = "Far", busyUntil = now + wait + 2.6, since = now + wait, loud = 0.09 }
				played += 1
			end
		end
		t.truthy(played >= 16, `{played} of 40 heard`)
		-- a shot close by still takes one that's on its way
		t.truthy(GunSound.voice(pool, "Body", 3.3, 3.3, 0.6) ~= nil, "a near shot gets in")
	end)

	t.test("on full auto only a few cases are heard, a bolt gun's every one", function()
		local casing = Audio.GUN.casing
		local def = Weapons.get("R4Carbine")
		local gap = 60 / (if def then def.rpm else 750)
		local last: number? = nil
		local heard = 0
		for shot = 1, 30 do
			-- every other case falls as late as it can, the rest as early
			local land = shot * gap + casing.fall + (if shot % 2 == 0 then casing.spread else -casing.spread)
			if GunSound.caseDue(last, land) then
				t.truthy(last == nil or math.abs(land - (last :: number)) >= casing.gap, `shot {shot} spaced`)
				last = land
				heard += 1
			end
		end
		t.truthy(heard >= 4 and heard <= 8, `{heard} of 30 cases heard`)
		t.truthy(GunSound.caseDue(10, 11.2), "a bolt gun's next case")
		t.truthy(GunSound.caseDue(10, 9), "one landing well before the last")
		t.truthy(casing.volume <= 0.2, "well under the shot and the hands")
	end)

	t.test("your own cases on full auto never keep out someone else's shot", function()
		local pool: { GunSound.Slot } = {}
		for index = 1, Audio.GUN.world do
			pool[index] = { id = "", busyUntil = 0, since = 0, loud = 0 }
		end
		local gun = Audio.GUN
		for shot = 1, 40 do
			local now = shot * 0.08
			local start = now + gun.casing.fall
			local index = GunSound.voice(pool, "Case", now, start, gun.weight.Casing)
			if index then
				local busyUntil = start + gun.hold.Casing / 1.2
				pool[index] = { id = "Case", busyUntil = busyUntil, since = start, loud = gun.weight.Casing }
			end
			for _, distance in { 10, 200, 450, 900 } do
				local loud = GunSound.loudness(distance) * gun.weight.Snap
				local at = now + GunSound.delay(distance)
				t.truthy(GunSound.voice(pool, "Shot", now, at, loud) ~= nil, `{distance} studs, shot {shot}`)
			end
		end
	end)
end
