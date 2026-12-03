--!strict
-- Hints: the loading screen's rotating tips (Config/Hints).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Hints = require(ReplicatedStorage.Shared.Config.Hints)

return function(t: Spec.T)
	t.test("there are enough hints to rotate through", function()
		t.truthy(#Hints.LIST >= 12, `{#Hints.LIST} hints`)
	end)

	t.test("every hint is short enough to fit on two lines", function()
		for _, hint in Hints.LIST do
			t.truthy(#hint >= 20 and #hint <= Hints.MAX_LENGTH, hint)
			t.equal(hint, string.gsub(hint, "^%s*(.-)%s*$", "%1"), "no stray spaces")
			t.truthy(string.match(hint, "[%.!%?]$") ~= nil, `ends a sentence: {hint}`)
		end
	end)

	t.test("no hint is listed twice", function()
		local seen: { [string]: boolean } = {}
		for _, hint in Hints.LIST do
			t.truthy(not seen[hint], `duplicate: {hint}`)
			seen[hint] = true
		end
	end)

	t.test("the next hint is never the one just shown", function()
		local rng = Random.new(3)
		local at = 1
		for _ = 1, 200 do
			local nextAt = Hints.nextIndex(at, function(lo: number, hi: number): number
				return rng:NextInteger(lo, hi)
			end)
			t.truthy(nextAt ~= at and nextAt >= 1 and nextAt <= #Hints.LIST, `{at} -> {nextAt}`)
			at = nextAt
		end
	end)
end
