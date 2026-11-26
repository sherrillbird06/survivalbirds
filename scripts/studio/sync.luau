-- Studio step (Edit DataModel, via the command bar or execute_luau): brings the open place's
-- scripts up to date with the repo without a rojo rebuild. Serve the repo first:
--     python -m http.server 8767 --bind 127.0.0.1      (from the repo root)
-- then run this (loadstring it from http://127.0.0.1:8767/scripts/studio/sync.luau). It reads
-- sourcemap.json (run `rojo sourcemap default.project.json -o sourcemap.json` after adding files),
-- creates any script or folder the place is missing and sets every script's Source from its file.
-- Returns how many scripts it updated. Doesn't apply to a running playtest: stop, sync, start.

local Http = game:GetService("HttpService")
local ROOT = "http://127.0.0.1:8767/"

local function get(path: string): string
	return Http:GetAsync(ROOT .. string.gsub(path, "\\", "/"), true)
end

local SCRIPTS = { ModuleScript = true, Script = true, LocalScript = true }
local updated = 0

local function visit(node: any, parent: Instance?)
	local instance: Instance? = nil
	if parent == nil then
		instance = game
	elseif node.className and string.find(node.className, "Service$") and parent == game then
		instance = game:GetService(node.className)
	else
		instance = parent:FindFirstChild(node.name)
		if instance == nil and (SCRIPTS[node.className] or node.className == "Folder") then
			local made = Instance.new(node.className)
			made.Name = node.name
			made.Parent = parent
			instance = made
		end
	end
	if instance == nil then
		return
	end
	if SCRIPTS[node.className] and node.filePaths then
		for _, file in node.filePaths do
			if string.match(file, "%.luau?$") then
				local source = get(file)
				if (instance :: any).Source ~= source then
					(instance :: any).Source = source
					updated += 1
				end
				break
			end
		end
	end
	for _, child in node.children or {} do
		visit(child, instance)
	end
end

visit(Http:JSONDecode(get("sourcemap.json")), nil)
return updated
