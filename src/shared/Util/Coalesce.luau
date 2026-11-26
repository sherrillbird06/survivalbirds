--!strict
-- One job per key at a time: asking again while it runs (or within `settle` seconds of the ask)
-- runs it once more afterwards instead of once per ask. AppearanceService redresses through this,
-- so a burst of equips is one or two rebuilds, and a slow dress can't finish after a newer one.

local Coalesce = {}

function Coalesce.wrap<K>(job: (key: K) -> (), settle: number): (key: K) -> ()
	local busy: { [any]: boolean } = {}
	local again: { [any]: boolean } = {}
	return function(key: K)
		if busy[key] then
			again[key] = true
			return
		end
		busy[key] = true
		task.spawn(function()
			repeat
				again[key] = nil
				if settle > 0 then
					task.wait(settle)
				end
				local ok, problem = pcall(function(): any
					job(key)
					return nil
				end)
				if not ok then
					warn(`[Coalesce] {problem}`)
				end
			until not again[key]
			busy[key] = nil
		end)
	end
end

return Coalesce
