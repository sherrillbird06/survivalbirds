--!strict
-- Two-phase bootstrap shared by server and client. Requires every ModuleScript
-- directly inside `folder`, calls init() in priority order (lower first, must not
-- yield, except MapService, which holds the rest up on purpose while it builds the
-- map), then start() for each on its own thread. Modules talk to each other by
-- requiring their siblings, never through _G.

export type Module = {
	priority: number?,
	init: (() -> ())?,
	start: (() -> ())?,
}

type Entry = { name: string, module: Module }

local DEFAULT_PRIORITY = 100

local Loader = {}

function Loader.load(folder: Instance, label: string)
	local entries: { Entry } = {}
	for _, child in folder:GetChildren() do
		if child:IsA("ModuleScript") then
			local module = (require :: any)(child) :: Module
			table.insert(entries, { name = child.Name, module = module })
		end
	end

	table.sort(entries, function(a: Entry, b: Entry): boolean
		local pa = a.module.priority or DEFAULT_PRIORITY
		local pb = b.module.priority or DEFAULT_PRIORITY
		if pa ~= pb then
			return pa < pb
		end
		return a.name < b.name
	end)

	for _, entry in entries do
		local init = entry.module.init
		if init then
			local ok, err = pcall(init :: () -> ...any)
			if not ok then
				error(`[{label}] {entry.name}.init failed: {err}`, 0)
			end
		end
	end

	for _, entry in entries do
		local start = entry.module.start
		if start then
			task.spawn(start)
		end
	end

	print(`[{label}] started {#entries} modules`)
end

return Loader
