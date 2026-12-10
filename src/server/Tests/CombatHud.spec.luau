--!strict
-- CombatHud: the armed layer's fade, the arcs' lit ticks and the ammo text
-- (docs/superpowers/plans/2026-12-10-combat-hud.md, Task 1).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local CombatHud = require(ReplicatedStorage.Shared.Util.CombatHud)

return function(t: Spec.T)
	t.test("drawing fades the layer in over 0.2 s, holstering out over 0.6 s", function()
		t.near(CombatHud.alpha(true, 0, 0), 0, 1e-6, "just drawn")
		t.near(CombatHud.alpha(true, 0.1, 0), 0.5, 1e-6, "halfway in")
		t.near(CombatHud.alpha(true, 1, 1), 1, 1e-6, "drawn and busy")
		t.near(CombatHud.alpha(false, 0, 0), 1, 1e-6, "just holstered")
		t.near(CombatHud.alpha(false, 0.3, 0), 0.5, 1e-6, "halfway out")
		t.near(CombatHud.alpha(false, 0.6, 0), 0, 1e-6, "gone")
		t.near(CombatHud.alpha(false, 30, 30), 0, 1e-6, "stays gone")
	end)

	t.test("armed but idle for 6 s dims the layer to 40%, easing over half a second", function()
		t.near(CombatHud.alpha(true, 10, 5.9), 1, 1e-6, "not idle yet")
		local easing = CombatHud.alpha(true, 10, 6.25)
		t.truthy(easing > 0.4 + 1e-3 and easing < 1 - 1e-3, `easing {easing}`)
		t.near(CombatHud.alpha(true, 10, 7), 0.4, 1e-6, "idle")
		t.near(CombatHud.alpha(true, 0.1, 7), 0.2, 1e-6, "drawing still fades in, toward the dim")
	end)

	t.test("ticks light whole and the next one partly", function()
		local function same(value: number, whole: number, part: number)
			local w, p = CombatHud.ticks(value, 24)
			t.equal(w, whole, `whole ticks at {value}`)
			t.near(p, part, 1e-6, `partial tick at {value}`)
		end
		same(1, 24, 0)
		same(0, 0, 0)
		same(0.5, 12, 0)
		same(0.51, 12, 0.24)
		same(1.5, 24, 0)
		same(-0.2, 0, 0)
	end)

	t.test("ammo reads as the magazine and the reserve", function()
		local mag, reserve = CombatHud.ammoText(24, 90)
		t.equal(mag, "24", "magazine")
		t.equal(reserve, "/ 90", "reserve")
		mag, reserve = CombatHud.ammoText(0, 0)
		t.equal(mag, "0", "empty magazine")
		t.equal(reserve, "/ 0", "empty reserve")
	end)
end
