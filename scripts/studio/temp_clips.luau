-- Studio step (any DataModel, via execute_luau): registers clips the Blender scripts exported
-- (assets/animations/<name>.json) as temporary local animations, for a playtest before they are
-- uploaded. Nothing is saved or uploaded. Needs the repo served on 8767 (use "localhost": Studio
-- refuses 127.0.0.1). Set the names first, then run it in Edit (to read the ids) and again in
-- the playtest's Server and Client (each DataModel keeps its own registrations):
--     _G.AG_CLIPS = { "Body_Roll", "Npc_Cut" }
-- Returns "name=id" lines; the id goes straight into an Animation's AnimationId.

local HttpService = game:GetService("HttpService")
local KeyframeSequenceProvider = game:GetService("KeyframeSequenceProvider")

local ROOT = "http://localhost:8767/"
_G.AG_CLIP_BUILDER = true
local source = string.gsub(
	HttpService:GetAsync(ROOT .. "scripts/studio/build_clips.luau", true),
	"127%.0%.0%.1",
	"localhost"
)
local build = (loadstring(source) :: any)()
_G.AG_CLIP_BUILDER = nil

local lines = {}
for _, name in _G.AG_CLIPS or {} do
	local data =
		HttpService:JSONDecode(HttpService:GetAsync(ROOT .. "assets/animations/" .. name .. ".json", true))
	local sequence = build(data)
	local id = KeyframeSequenceProvider:RegisterKeyframeSequence(sequence)
	table.insert(lines, `{name}={id}`)
end
return table.concat(lines, "\n")
