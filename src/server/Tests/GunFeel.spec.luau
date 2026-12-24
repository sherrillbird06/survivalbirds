--!strict
-- How heavy a gun feels (Util/GunFeel, SHEET: GUNPLAY (TARKOV WEIGHT)): the view punch and the kick
-- in the hands peak where the config says and settle before the next round, at any frame rate;
-- aiming takes each gun's own time; a heavy gun turns slowly while aimed; the breath sway grows as
-- stamina runs out.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local CameraConfig = require(ReplicatedStorage.Shared.Config.Camera)
local Weapons = require(ReplicatedStorage.Shared.Config.Weapons)
local Spring = require(ReplicatedStorage.Shared.Util.Spring)
local GunFeel = require(ReplicatedStorage.Shared.Util.GunFeel)
local Items = require(ReplicatedStorage.Shared.Config.Items)
local WeaponModel = require(ReplicatedStorage.Shared.Util.WeaponModel)

local GUNS = { "P9Sidearm", "R4Carbine", "K91Rifle" }

-- The highest a spring reaches after an impulse, stepped at `fps`.
local function peakAt(velocity: number, frequency: number, damping: number, fps: number): number
	local spring = Spring.new(0, frequency, damping)
	spring.velocity = velocity
	local most = 0
	for _ = 1, fps do
		most = math.max(most, spring:step(1 / fps))
	end
	return most
end

local function def(id: string): Weapons.WeaponDef
	return Weapons.get(id) :: Weapons.WeaponDef
end

return function(t: Spec.T)
	t.test("each gun has its own personality, and a scrap gun is rougher than the gun it copies", function()
		local p9, r4, k91 = def("P9Sidearm"), def("R4Carbine"), def("K91Rifle")
		local function kick(gun: Weapons.WeaponDef, look: string?): Weapons.Kick
			return Weapons.feel(gun, look).kick :: Weapons.Kick
		end
		t.truthy(kick(p9).frequency > kick(k91).frequency * 2, "the P9 snaps back, the K-91 takes its time")
		t.truthy(kick(k91).back > kick(p9).back and kick(k91).back > kick(r4).back, "the K-91 shoves hardest")
		local copies: { [string]: Weapons.WeaponDef } = { ScrapPistol = p9, ScrapCarbine = r4 }
		for look, gun in copies do
			local rough, own = Weapons.feel(gun, look), Weapons.feel(gun)
			t.truthy((kick(gun, look).roll or 0) > (kick(gun).roll or 0), `{look} twists more`)
			local a, b = rough.handling :: Weapons.Handling, own.handling :: Weapons.Handling
			t.truthy(a.adsTime > b.adsTime and a.turnRate < b.turnRate, `{look} comes up and turns slower`)
			t.truthy(
				(rough.flash :: Weapons.Flash).size > (own.flash :: Weapons.Flash).size,
				`{look} flashes bigger`
			)
			t.truthy(
				GunFeel.settledShare(kick(gun, look).frequency, kick(gun, look).damping, 60 / gun.rpm) >= 0.8,
				`{look} settles before its next round`
			)
		end
		t.equal(Weapons.feel(r4, "NoSuchLook").kick, r4.kick, "an unknown look keeps the gun's own")
	end)

	t.test("the R-4 and P9 aim over the shoulder; the K-91 looks down its scope", function()
		for _, id in GUNS do
			local gun = def(id)
			local over = (gun.handling :: Weapons.Handling).overShoulder == true
			t.equal(over, gun.ads.sight ~= "Scope", id)
		end
		t.truthy(CameraConfig.AIM_OFFSET.Z < CameraConfig.SHOULDER_OFFSET.Z, "aiming closes in")
	end)

	t.test("an impulse peaks at the asked angle, the same at 60 and 240 fps", function()
		for _, tuning in { { 32, 0.6 }, { 40, 0.65 }, { 20, 0.6 }, { 30, 0.55 } } do
			local f, d = tuning[1], tuning[2]
			local v = GunFeel.impulseForPeak(1.3, f, d)
			local fast = peakAt(v, f, d, 240)
			local slow = peakAt(v, f, d, 60)
			t.near(fast, 1.3, 0.02, `peak at 240 fps (w{f})`)
			t.truthy(math.abs(slow - fast) <= 0.1 * fast, `60 fps within 10% of 240 (w{f}: {slow} vs {fast})`)
		end
	end)

	t.test("every gun's punch and kick have settled 80% before its next round", function()
		for _, id in GUNS do
			local gun = def(id)
			local interval = 60 / gun.rpm
			local punch, kick = gun.punch :: Weapons.Punch, gun.kick :: Weapons.Kick
			t.truthy(
				GunFeel.settledShare(punch.frequency, punch.damping, interval) >= 0.8,
				`{id} punch by {interval} s`
			)
			t.truthy(
				GunFeel.settledShare(kick.frequency, kick.damping, interval) >= 0.8,
				`{id} kick by {interval} s`
			)
		end
		-- and each by the time the sheet asks (gunplay-melee.md 1B)
		local by: { [string]: number } = { P9Sidearm = 0.12, R4Carbine = 0.07, K91Rifle = 0.25 }
		for id, seconds in by do
			local punch = def(id).punch :: Weapons.Punch
			t.truthy(
				GunFeel.settledShare(punch.frequency, punch.damping, seconds) >= 0.8,
				`{id} punch by {seconds} s`
			)
		end
	end)

	t.test("the punch is the sheet's table x1.3, and the kick is the sheet's range", function()
		local want: { [string]: { pitch: number, roll: number, fov: number } } = {
			P9Sidearm = { pitch = 0.65, roll = 1.04, fov = -1.3 },
			R4Carbine = { pitch = 0.26, roll = 0.39, fov = -0.52 },
			K91Rifle = { pitch = 1.56, roll = 2.6, fov = -3.25 },
		}
		for id, w in want do
			local punch = def(id).punch :: Weapons.Punch
			t.near(punch.pitch, w.pitch, 1e-9, `{id} pitch`)
			t.near(punch.roll, w.roll, 1e-9, `{id} roll`)
			t.near(punch.fov, w.fov, 1e-9, `{id} fov`)
		end
		local kicks: { [string]: { number } } =
			{ P9Sidearm = { 8, 12 }, R4Carbine = { 2, 4 }, K91Rifle = { 10, 14 } }
		for id, range in kicks do
			local pitch = (def(id).kick :: Weapons.Kick).pitch
			t.truthy(pitch >= range[1] and pitch <= range[2], `{id} kick {pitch} in {range[1]}-{range[2]}`)
		end
	end)

	t.test("aiming takes each gun's own time: pistol 0.18 s, R-4 0.32 s, K-91 0.45 s", function()
		local want: { [string]: number } = { P9Sidearm = 0.18, R4Carbine = 0.32, K91Rifle = 0.45 }
		for id, seconds in want do
			local handling = def(id).handling :: Weapons.Handling
			t.near(handling.adsTime, seconds, 1e-9, id)
			local spring = Spring.new(0, GunFeel.adsFrequency(seconds), 1)
			spring.target = 1
			for _ = 1, math.floor(seconds * 240 + 0.5) do
				spring:step(1 / 240)
			end
			t.near(spring.position, 0.95, 0.01, `{id} 95% aimed at {seconds} s`)
		end
	end)

	t.test("aimed, the view lags and never turns faster than the cap", function()
		-- a big flick: capped
		local moved = GunFeel.follow(0, 10, 1 / 60, 0.04, math.rad(260))
		t.near(moved, math.rad(260) / 60, 1e-9, "capped")
		-- a small move: eased in, not snapped
		local small = GunFeel.follow(0, 0.001, 1 / 60, 0.04, math.rad(260))
		t.truthy(small > 0 and small < 0.001, `eased ({small})`)
		-- no lag and no cap: it goes straight there
		t.equal(GunFeel.follow(0.5, 2, 1 / 60, 0, math.huge), 2)
		-- the same ground covered at 60 and 240 fps over a quarter second
		local function run(fps: number): number
			local at = 0
			for _ = 1, fps / 4 do
				at = GunFeel.follow(at, 0.2, 1 / fps, 0.04, math.rad(260))
			end
			return at
		end
		t.near(run(60), run(240), 0.01, "frame-rate independent")
		-- heavier guns turn slower
		local p9, r4, k91 =
			def("P9Sidearm").handling :: Weapons.Handling,
			def("R4Carbine").handling :: Weapons.Handling,
			def("K91Rifle").handling :: Weapons.Handling
		t.truthy(p9.turnRate > r4.turnRate and r4.turnRate > k91.turnRate, "turn rate falls with weight")
	end)

	t.test("the breath sway is small when rested and four times as wide when spent", function()
		local function widest(share: number): number
			local most = 0
			for i = 0, 400 do
				most = math.max(most, GunFeel.breath(i * 0.02, share, 0.1).Magnitude)
			end
			return most
		end
		local rested, spent = widest(1), widest(0)
		t.truthy(rested <= 0.1 + 1e-6 and rested > 0.05, `rested {rested}`)
		t.near(spent / rested, 4, 0.2, "spent / rested")
	end)

	t.test(
		"full auto fires rpm / 6 rounds in 10 s at 30, 60 and 144 fps, and an idle gap banks nothing",
		function()
			local function rounds(rpm: number, fps: number): number
				local interval, dt = 60 / rpm, 1 / fps
				local scheduled, fired = 0, 0
				for frame = 0, math.floor(10 * fps) - 1 do
					local now = frame * dt
					if now >= scheduled then
						fired += 1
						scheduled = GunFeel.nextShot(scheduled, now, interval)
					end
				end
				return fired
			end
			for _, id in GUNS do
				local rpm = def(id).rpm
				for _, fps in { 30, 60, 144 } do
					t.near(rounds(rpm, fps), rpm / 6, 1, `{id} at {fps} fps`)
				end
			end
			t.near(GunFeel.nextShot(0, 5, 0.1), 5.1, 1e-9, "after an idle gap the clock restarts from now")
			t.near(GunFeel.nextShot(1, 1.02, 0.1), 1.1, 1e-9, "a late frame keeps the clock")
		end
	)

	t.test("a diagonal turn is capped on its whole length, and a still spring gets no impulse", function()
		local cap = math.rad(170)
		local moved = GunFeel.followAim(Vector2.zero, Vector2.new(1, 1), 1 / 60, 0, cap)
		t.near(moved.Magnitude, cap / 60, 1e-6, "diagonal step")
		local eased = GunFeel.followAim(Vector2.zero, Vector2.new(0.001, 0), 1 / 60, 0.05, cap)
		t.truthy(eased.X > 0 and eased.X < 0.001, "a small turn still eases in")
		t.equal(GunFeel.impulseForPeak(1, 0, 0.5), 0, "frequency 0")
	end)

	t.test("the R-4's view never trails the mouse", function()
		t.equal((def("R4Carbine").handling :: Weapons.Handling).turnLag, 0)
	end)

	t.test("a flick past the cap leaves at most the given time of turning to make up", function()
		local cap = math.rad(260)
		local at = GunFeel.holdBack(Vector2.zero, Vector2.new(3, 0), cap, 0.05)
		t.near(at.X, cap * 0.05, 1e-6, "cut short")
		local small = Vector2.new(0.01, -0.01)
		t.equal(GunFeel.holdBack(Vector2.zero, small, cap, 0.05), small)
	end)

	-- A quarter-second swing at `speed` degrees a second, then still: the most the sights drift and
	-- what's left `after` seconds on.
	local function swing(fps: number, speed: number, after: number): (number, number)
		local d = (def("R4Carbine").handling :: Weapons.Handling).drift :: Weapons.Drift
		local spring = Spring.vector(Vector3.zero, d.frequency, d.damping)
		local most = 0
		for _ = 1, fps / 4 do
			GunFeel.stepDrift(spring, Vector2.new(speed / fps, 0), d.gain, 1 / fps)
			most = math.max(most, GunFeel.shown(spring.position, d.most).X)
		end
		for _ = 1, math.floor(after * fps + 0.5) do
			GunFeel.stepDrift(spring, Vector2.zero, d.gain, 1 / fps)
		end
		return most, GunFeel.shown(spring.position, d.most).Magnitude
	end

	t.test("the R-4's sights drift the way it swings, re-centre, and do the same at any fps", function()
		local slow, slowLeft = swing(60, 150, 0.35)
		local fast, fastLeft = swing(240, 150, 0.35)
		t.truthy(slow > 1 and slow < 2.5, `leads the swing ({slow} degrees)`)
		t.near(slow, fast, 0.02 * fast, "60 and 240 fps peak alike")
		t.truthy(slowLeft < 0.05 * slow and fastLeft < 0.05 * fast, "back on centre 0.35 s after")
		local tracking = swing(60, 20, 0)
		t.truthy(tracking < 0.4, `slow tracking moves them little ({tracking})`)
	end)

	t.test("the sights never drift past their limit, however hard the swing", function()
		local d = (def("R4Carbine").handling :: Weapons.Handling).drift :: Weapons.Drift
		t.truthy(GunFeel.shown(Vector3.new(50, -50, 0), d.most).Magnitude <= d.most + 1e-6, "limited")
		t.near(GunFeel.shown(Vector3.new(0.05, 0, 0), d.most).X, 0.05, 0.001, "small drift shown as it is")
		t.equal(GunFeel.shown(Vector3.zero, d.most), Vector2.zero)
		local still = Spring.vector(Vector3.zero, d.frequency, d.damping)
		GunFeel.stepDrift(still, Vector2.new(1, 0), d.gain, 0)
		t.equal(still.position, Vector3.zero, "a frame of no time changes nothing")
	end)

	t.test("one shot's aim recoil peaks alike at 30, 60 and 240 fps", function()
		local function peak(fps: number): number
			local tuning = CameraConfig.RECOIL_SPRING
			local recoil = Spring.vector(Vector3.zero, tuning.frequency, tuning.damping)
			local kick = Vector3.new(1, 0, 0)
			local most = 0
			for _ = 1, fps do
				kick = GunFeel.stepRecoil(recoil, kick, CameraConfig.RECOIL_RECOVERY, 1 / fps)
				most = math.max(most, recoil.position.X)
			end
			return most
		end
		local fast = peak(240)
		t.near(peak(60), fast, 0.02 * fast, "60 against 240")
		t.near(peak(30), fast, 0.03 * fast, "30 against 240")
	end)

	t.test("a slide opens fully, shuts before the next round, and rests outside a shot", function()
		for _, id in { "P9Sidearm", "R4Carbine" } do
			local gun = def(id)
			local c = gun.cycle :: Weapons.Cycle
			t.near(GunFeel.cycled(c.open, c.open, c.shut), 1, 1e-6, `{id} fully open`)
			t.equal(GunFeel.cycled(c.shut, c.open, c.shut), 0, `{id} shut again`)
			t.truthy(c.shut < 60 / gun.rpm, `{id} is ready for the next round`)
			t.truthy((gun.handling :: Weapons.Handling).overShoulder == true, `{id} plays no fire clip`)
		end
		t.equal(def("K91Rifle").cycle, nil, "the K-91's bolt is worked by its clip")
	end)

	t.test("your own body fades only when it covers the aim or the camera is up against it", function()
		local look = -Vector3.zAxis
		local aim = CameraConfig.AIM_OFFSET
		t.equal(GunFeel.bodyFade(Vector3.new(-aim.X, -aim.Y, -aim.Z), look), 0, "aiming in the open")
		local beside = GunFeel.bodyFade(Vector3.new(-0.3, -0.3, -2.3), look)
		t.truthy(beside > 0.5 and beside < 1, "a wall at the shoulder: see-through")
		t.equal(GunFeel.bodyFade(Vector3.new(-0.5, 0, -1), look), 1, "up against the head: gone")
		t.equal(GunFeel.bodyFade(Vector3.new(0, 0, 3), look), 0, "behind the camera")
		local edge = Vector3.new(-1.5, 0, -1.5) -- 2.1 studs off
		t.equal(GunFeel.bodyFade(edge, look, false), 0, "at the edge, still shown")
		t.equal(GunFeel.bodyFade(edge, look, true), 1, "at the edge, still hidden")
	end)

	t.test("a held gun's look counts only for the gun said to be in hand", function()
		local body = Instance.new("Folder")
		t.equal(WeaponModel.lookOf(nil, "P9Sidearm"), nil, "nobody")
		body:SetAttribute("Weapon", "P9Sidearm")
		body:SetAttribute("WeaponModel", "ScrapPistol")
		t.equal(WeaponModel.lookOf(body, "P9Sidearm"), "ScrapPistol")
		t.equal(WeaponModel.lookOf(body, "R4Carbine"), nil, "another gun")
		body:SetAttribute("WeaponModel", 3)
		t.equal(WeaponModel.lookOf(body, "P9Sidearm"), nil, "not a look")
		body:Destroy()
	end)

	t.test("every gun built from scrap in Config/Items has its own rough feel", function()
		local found = 0
		for _, item in Items.weapons() do
			local gun = if item.weaponId then Weapons.get(item.weaponId) else nil
			if item.crafted and item.model and gun and not gun.melee then
				found += 1
				t.truthy(Weapons.feel(gun, item.model).kick ~= gun.kick, item.id)
			end
		end
		t.equal(found, 2, "the scrap pistol and carbine")
	end)
end
