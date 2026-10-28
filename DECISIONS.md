# Decisions

Cheap-to-change defaults chosen without asking. One line each; revisit freely.

- **Title:** "AFTERGROWTH" is a working title; it lives in `Config/Game.luau` and the Rojo project name.
- **Springs:** own closed-form damped spring (`Util/Spring.luau`, ~120 lines, typed) instead of a Wally spring package — exact for any frame time, no dependency.
- **Remotes:** one payload per remote, validated by a single function built from `Util/Guard`; every client→server remote has a token-bucket rate limit (default 4/s).
- **Autosave:** ProfileStore's own cycle set to 90 s via `SetConstant("AUTO_SAVE_PERIOD")`; ProfileStore also handles BindToClose and the Studio mock store.
- **Schema rollback safety:** a profile saved by a newer schema version kicks the player instead of loading, so older servers never drop fields.
- **Movement authority:** character physics stay client-owned (Roblox network ownership); the server records only the validated stance. Speed/teleport sanity checks come with the PvP layer (M8).
- **Facing:** the character strafes (faces the camera) while aiming or leaning and turns toward movement otherwise, as in The Division.
- **Lean:** camera-side peek plus roll for now; a replicated upper-body lean comes with the M3 animation pass.
- **Animations:** movement states play IDs from `Config/Movement.ANIMATIONS` once uploaded (M3, Moon Animator). Until then crouch/prone/slide change speed and camera height only.
- **Vault/mantle:** raycast ledge detection plus a rigid AlignPosition path in the Physics humanoid state, so the move replicates through normal physics ownership.
- **Keybinds:** see README; Q/E are lean in gameplay and tab switching inside menus (menus sink input at a higher CAS priority).
- **Dev range:** `DevRangeService` builds a test range in Studio only, and only when `Workspace.Map` is absent; delete it once the M6 greybox lands.
- **Lighting/streaming:** Future lighting; StreamingEnabled with min radius 128, target 768, `MinimumRadiusPause` integrity. Tune after the M6 streaming test.
- **Type checking:** CI runs `luau-lsp analyze` in strict mode on top of Selene, so type errors fail the build.
