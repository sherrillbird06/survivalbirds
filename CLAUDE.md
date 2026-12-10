# AFTERGROWTH: project rules

AFTERGROWTH is a Roblox survival-extraction game, an original homage to Metro Exodus and The Last of
Us. Colours, type, look and feel are in **docs/STYLE.md**; read it before any UI, look, sound or
animation work. Further notes are in docs/PROJECT_NOTES.md.

## Code

- Luau strict, synced with Rojo:
  - `src/server` → ServerScriptService.Server;
  - `src/client` → controllers;
  - `src/shared` → ReplicatedStorage.Shared (Config tables, pure Util modules).
- Pure logic goes in `shared/Util` and is specced in `src/server/Tests/*.spec.luau` (Spec.T).
  Services and controllers stay thin.
- Gate: `bash scripts/check.sh` must print "All checks passed". It runs stylua, selene and
  luau-lsp; the tools are in the rbxt bin folder on PATH.
- After adding files, run `rojo sourcemap default.project.json -o sourcemap.json`.
- Specs run in Studio's Edit DataModel through `scripts/studio/run_specs.luau`, after
  `scripts/studio/sync.luau`, with `Map.AREA = "Hub"` set while they run.
- Studio QA: `ServerStorage.AG_DevQA:Invoke(command, ...)`. The commands are listed at the top of
  `Services/DevQaService.luau`.
- Never commit a line-endings-only change to default.project.json.

## Workflow

- **New features and creative work:** superpowers brainstorming, then a design doc in
  `docs/superpowers/specs`, then a plan in `docs/superpowers/plans`, then executing-plans with a
  ledger in `.superpowers/sdd`.
- **Process:** test-driven development, systematic debugging for bugs, and
  verification-before-completion before claiming anything is done.
- **Roblox work:**
  - the roblox-dev skills for their areas (ui, performance, security, datastores, testing,
    strict typing);
  - in Studio, `list_roblox_skills` and `get_best_practices` first, and prefer what they list
    (StyleSheet UI, PreferredInput prompts, Audio API, Animation Graphs).
- Project skills in `.claude/skills` (sources in its SOURCES.md): roblox-luau, roblox-ui (safe areas,
  CanvasGroup blur, gamepad focus), roblox-animation-vfx and game-feel (shake, hit-stop, tiers).
- **Animation and models:** Blender, through the Blender MCP. Characters animate in Blender, not the
  default animator. Uploads go to the owner's inventory through Open Cloud.
- **References:** watch videos with watch-video, and keep notes on them in memory.

## Standing rules

- Never publish to the Marketplace or spend Robux without the owner's approval. Publishing to the
  game's own places as part of a release is fine.
- Never ask for, store or paste API keys. If a scope isn't granted, say so; don't work around it.
- No Creator Store models. Never copy another game's art, icons or exact UI.
- Push or merge only with the owner's go-ahead.
- Show the owner only finished, in-game-ready work, judged in game lighting.
