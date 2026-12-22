--!strict
-- FieldManual: the main menu's tutorial (Config/FieldManual).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local FieldManual = require(ReplicatedStorage.Shared.Config.FieldManual)

return function(t: Spec.T)
	t.test("every manual line is one short plain sentence", function()
		for _, section in FieldManual.SECTIONS do
			for _, line in section.lines do
				local body = string.sub(line, 1, -2)
				t.truthy(
					string.sub(line, -1) == "." and string.find(body, "[%.!%?]") == nil,
					`one sentence: {line}`
				)
				t.truthy(string.find(line, "[:;%-]") == nil, `no colon or dash: {line}`)
				t.truthy(
					string.find(line, "–") == nil and string.find(line, "—") == nil,
					`no long dash: {line}`
				)
				t.truthy(#string.split(line, " ") <= 16, `16 words max: {line}`)
			end
		end
	end)

	t.test("no line is listed twice and no section is empty", function()
		local seen: { [string]: boolean } = {}
		for _, section in FieldManual.SECTIONS do
			t.truthy(section.title ~= "" and #section.lines > 0, section.title)
			for _, line in section.lines do
				t.truthy(not seen[line], `duplicate: {line}`)
				seen[line] = true
			end
		end
	end)

	t.test("no line mentions a removed feature", function()
		for _, section in FieldManual.SECTIONS do
			for _, line in section.lines do
				for _, word in { "parry", "block", "guard", "posture", "helicopter", "music" } do
					t.truthy(string.find(string.lower(line), word, 1, true) == nil, `{word}: {line}`)
				end
			end
		end
	end)
end
