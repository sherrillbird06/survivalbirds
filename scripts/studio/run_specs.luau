-- Studio step (Edit DataModel): runs every *.spec module under ServerScriptService.Server.Tests
-- (src/server/Tests) and posts the summary to the local receiver, where tools/spec_result.py reads
-- it. The specs cover pure logic, so they run fine outside a playtest. Sync the place first
-- (scripts/studio/sync.luau). Returns the summary.

local Http = game:GetService("HttpService")
local RECEIVER = "http://127.0.0.1:8766/specs.txt"

-- `require` caches by instance for as long as Studio is open, so specs would keep testing the code
-- from their first run. Swap in fresh copies of the shared modules and the specs before each run.
local function fresh(folder: Instance): Instance
	local copy = folder:Clone()
	copy.Parent = folder.Parent
	folder:Destroy()
	return copy
end
fresh(game.ReplicatedStorage.Shared)
local tests = fresh(game.ServerScriptService.Server.Tests)
local Spec = require(tests:FindFirstChild("Spec") :: ModuleScript) :: any
local result = Spec.run(tests)
local lines = { `{result.passed} passed, {result.failed} failed` }
for _, failure in result.failures do
	table.insert(lines, failure)
end
local summary = table.concat(lines, "\n")

-- the receiver takes base64
local ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
local function base64(text: string): string
	local out = {}
	for i = 1, #text, 3 do
		local a, b, c = string.byte(text, i, i + 2)
		local n = a * 65536 + (b or 0) * 256 + (c or 0)
		for k = 3, 0, -1 do
			local index = math.floor(n / 64 ^ k) % 64
			table.insert(out, string.sub(ALPHABET, index + 1, index + 1))
		end
	end
	local pad = (3 - #text % 3) % 3
	local encoded = table.concat(out)
	return string.sub(encoded, 1, #encoded - pad) .. string.rep("=", pad)
end
pcall(function()
	Http:PostAsync(RECEIVER, base64(summary), Enum.HttpContentType.TextPlain)
end)
return summary
