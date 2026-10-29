--!strict
-- Runtime checks for untrusted remote payloads. Each returns the value with a
-- narrowed type, or nil when it fails. Remote validators are built from these.

local Guard = {}

-- Finite number in [min, max]. Rejects NaN and ±inf.
function Guard.number(value: unknown, min: number, max: number): number?
	if type(value) ~= "number" then
		return nil
	end
	if value ~= value or value < min or value > max then
		return nil
	end
	return value
end

function Guard.integer(value: unknown, min: number, max: number): number?
	local n = Guard.number(value, min, max)
	if n == nil or n % 1 ~= 0 then
		return nil
	end
	return n
end

function Guard.boolean(value: unknown): boolean?
	if type(value) ~= "boolean" then
		return nil
	end
	return value
end

function Guard.string(value: unknown, maxLength: number): string?
	if type(value) ~= "string" or #value > maxLength or not utf8.len(value) then
		return nil
	end
	return value
end

-- String that must be one of `options` (for string-literal unions like Types.Stance).
function Guard.oneOf<T>(value: unknown, options: { T }): T?
	if type(value) ~= "string" then
		return nil
	end
	for _, option in options do
		if (option :: any) == value then
			return option
		end
	end
	return nil
end

-- Vector3 with finite components and magnitude <= maxMagnitude.
function Guard.vector3(value: unknown, maxMagnitude: number): Vector3?
	if typeof(value) ~= "Vector3" then
		return nil
	end
	local vector = value :: Vector3
	local magnitude = vector.Magnitude
	if magnitude ~= magnitude or magnitude > maxMagnitude then
		return nil -- NaN or too large (inf fails the comparison too)
	end
	return vector
end

-- A direction: roughly unit length on the wire, returned normalized.
function Guard.direction(value: unknown): Vector3?
	local vector = Guard.vector3(value, 1.5)
	if vector == nil or vector.Magnitude < 0.5 then
		return nil
	end
	return vector.Unit
end

-- Instance reference of the given class (remotes can carry instances the receiver can see).
function Guard.instance(value: unknown, className: string): Instance?
	if typeof(value) ~= "Instance" then
		return nil
	end
	local instance = value :: Instance
	return if instance:IsA(className) then instance else nil
end

-- Plain table with at most `maxKeys` entries; callers still check every field.
function Guard.table(value: unknown, maxKeys: number): { [unknown]: unknown }?
	if type(value) ~= "table" then
		return nil
	end
	local count = 0
	for _ in value :: { [unknown]: unknown } do
		count += 1
		if count > maxKeys then
			return nil
		end
	end
	return value :: { [unknown]: unknown }
end

return Guard
