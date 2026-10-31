--!strict
-- The art benchmark (M10): one crossing and the block north of it, modelled by
-- assets/blender/scripts/build_benchmark.py. It replaces the generated city inside
-- CLEAR and nowhere else, to set the quality bar before any map-wide change.

local Benchmark = {}

Benchmark.ENABLED = true
Benchmark.CENTER = Vector3.new(528, 0, 240) -- a Downtown crossing, clear of every site
-- Studs from CENTER, Roblox axes: both blocks north of the crossing and the two south corners.
Benchmark.CLEAR = table.freeze({ x0 = -158, x1 = 158, z0 = -106, z1 = 262 })

-- Generated pieces that stay inside CLEAR, hidden under the new surfaces or read as data.
Benchmark.KEEP = table.freeze({ Road = true, Bridge = true })

return table.freeze(Benchmark)
