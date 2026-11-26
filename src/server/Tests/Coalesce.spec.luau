--!strict
-- Coalesce: a job asked for again while it's running runs once more afterwards, not once per ask,
-- and never two at once for the same key.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Spec = require(script.Parent.Spec)
local Coalesce = require(ReplicatedStorage.Shared.Util.Coalesce)

return function(t: Spec.T)
	t.test("asks during a run collapse into one rerun", function()
		local runs, running, overlapped = 0, 0, false
		local ask = Coalesce.wrap(function(_: string)
			running += 1
			overlapped = overlapped or running > 1
			runs += 1
			task.wait(0.05)
			running -= 1
		end, 0)
		for _ = 1, 6 do
			ask("p")
		end
		task.wait(0.4)
		t.equal(runs, 2, "the first ask, then one rerun for the five that came during it")
		t.equal(overlapped, false, "never two at once")
	end)

	t.test("different keys run independently", function()
		local seen: { [string]: number } = {}
		local ask = Coalesce.wrap(function(key: string)
			seen[key] = (seen[key] or 0) + 1
		end, 0)
		ask("a")
		ask("b")
		task.wait(0.05)
		t.equal(seen.a, 1)
		t.equal(seen.b, 1)
	end)
end
