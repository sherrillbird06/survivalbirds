--!strict
-- A small spec runner for pure logic (no TestEZ). A spec is a ModuleScript named "<Name>.spec"
-- under this folder that returns `function(t: Spec.T)`; `t.test` registers a case and the
-- assertions error on failure. Run them with scripts/studio/run_specs.luau (Edit DataModel) or the
-- QA hook's "tests" command (in a playtest).

export type T = {
	test: (name: string, fn: () -> ()) -> (),
	equal: (actual: any, expected: any, label: string?) -> (),
	near: (actual: number, expected: number, tolerance: number, label: string?) -> (),
	truthy: (value: any, label: string?) -> (),
}

export type Result = { passed: number, failed: number, failures: { string } }

local Spec = {}

local function show(value: any): string
	if type(value) == "string" then
		return string.format("%q", value)
	end
	return tostring(value)
end

local function prefix(label: string?): string
	return if label then label .. ": " else ""
end

local function equal(actual: any, expected: any, label: string?)
	if actual ~= expected then
		error(`{prefix(label)}expected {show(expected)}, got {show(actual)}`, 2)
	end
end

local function near(actual: number, expected: number, tolerance: number, label: string?)
	if math.abs(actual - expected) > tolerance then
		error(`{prefix(label)}expected {expected} (±{tolerance}), got {actual}`, 2)
	end
end

local function truthy(value: any, label: string?)
	if not value then
		error(`{prefix(label)}expected a truthy value, got {show(value)}`, 2)
	end
end

-- Runs every *.spec module under `folder`.
function Spec.run(folder: Instance): Result
	local result: Result = { passed = 0, failed = 0, failures = {} }
	for _, module in folder:GetDescendants() do
		if module:IsA("ModuleScript") and string.match(module.Name, "%.spec$") then
			local cases: { { name: string, fn: () -> () } } = {}
			local t: T = {
				test = function(name: string, fn: () -> ())
					table.insert(cases, { name = name, fn = fn })
				end,
				equal = equal,
				near = near,
				truthy = truthy,
			}
			local loaded, body = pcall(require, module)
			if not loaded or type(body) ~= "function" then
				result.failed += 1
				table.insert(result.failures, `{module.Name}: failed to load: {tostring(body)}`)
				continue
			end
			local registered, problem = pcall(body, t)
			if not registered then
				result.failed += 1
				table.insert(result.failures, `{module.Name}: {tostring(problem)}`)
				continue
			end
			for _, case in cases do
				local ok, err = pcall(case.fn :: () -> any)
				if ok then
					result.passed += 1
				else
					result.failed += 1
					table.insert(result.failures, `{module.Name} > {case.name}: {tostring(err)}`)
				end
			end
		end
	end
	return result
end

return Spec
