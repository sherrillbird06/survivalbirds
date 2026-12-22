--!strict
-- Hints: the loading screen's tips and the Field Manual (Config/Hints).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Hints = require(ReplicatedStorage.Shared.Config.Hints)

return function(t: Spec.T)
	t.test("every tip is one short sentence in the voice", function()
		for _, tip in Hints.LIST do
			local body = string.sub(tip, 1, -2)
			t.truthy(
				string.sub(tip, -1) == "." and string.find(body, "[%.!%?]") == nil,
				`one sentence: {tip}`
			)
			t.truthy(string.find(tip, "[:;%-]") == nil, `no colon or dash: {tip}`)
			t.truthy(string.find(tip, "–") == nil and string.find(tip, "—") == nil, `no long dash: {tip}`)
			t.truthy(#string.split(tip, " ") <= 16, `16 words max: {tip}`)
			t.truthy(string.find(tip, " to ", 1, true) ~= nil, `do X to do Y: {tip}`)
		end
	end)

	t.test("no tip is listed twice", function()
		local seen: { [string]: boolean } = {}
		for _, tip in Hints.LIST do
			t.truthy(not seen[tip], `duplicate: {tip}`)
			seen[tip] = true
		end
	end)

	t.test("the Field Manual holds the same tips as the loading screen, grouped", function()
		local at = 0
		for _, group in Hints.GROUPS do
			t.truthy(group.title ~= "" and #group.tips > 0, group.title)
			for _, tip in group.tips do
				at += 1
				t.equal(Hints.LIST[at], tip)
			end
		end
		t.equal(#Hints.LIST, at)
		t.truthy(at >= 12, `{at} tips`)
	end)
end
