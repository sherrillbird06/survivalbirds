--!strict
-- Stealth: what clothing's concealment does to being spotted.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Stealth = require(ReplicatedStorage.Shared.Config.Stealth)

local function body(concealment: number): Stealth.Body
	return { stance = "Stand", speed = 8, lit = false, concealment = concealment }
end

return function(t: Spec.T)
	t.test("concealment slows sight gain", function()
		local plain = Stealth.sightGain(body(0), 40, 80, 1, false)
		local hidden = Stealth.sightGain(body(0.5), 40, 80, 1, false)
		t.truthy(plain > 0, "seen at all")
		t.near(hidden, plain * 0.5, 1e-9)
	end)

	t.test("concealment never blocks close notice", function()
		local sight = 1.3
		local close = Stealth.CLOSE * 0.5
		t.near(Stealth.sightGain(body(0.5), close, 80, sight, false), Stealth.CLOSE_GAIN * sight, 1e-9)
	end)
end
