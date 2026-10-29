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
- **Hit registration (M2):** hitscan with client-side raycasts reported per round; the server re-checks equip, RPM token bucket (burst 3), ammo, origin distance, range, ray consistency, hit position against its own world (size + speed × latency slack), and line of sight with all combatants excluded. Tolerances live in `Config/Combat.luau`. Full rewind lag compensation is deferred until PvP (M8) needs it.
- **Ammo authority:** the server owns mag/reserve; the client predicts and is corrected through `AmmoState` only on equip, reload and rejected shots, so auto fire never flickers. Ammo refills on respawn until it becomes an inventory item in M4.
- **PvP damage:** off (`PVP_ENABLED = false`) until rogue status and the contested zone exist (M8).
- **Weapon names:** original placeholders ("R-4 Carbine", "P9 Sidearm"); generic calibers only.
- **Third-person hold:** weapons are Tools, so the default R15 tool pose holds them forward; proper rifle/pistol holds and aim-pitch upper body come with the M3 animation pass.
- **ADS view:** a client-only viewmodel puts the Sight attachment on screen center; the red dot is a UI dot at center, iron sights need no overlay. Scope vignette and mil-dot arrive with the first scoped weapon.
- **Greybox weapons:** `Util/WeaponModel` builds part greyboxes from config, and automatically prefers `ReplicatedStorage.Assets.Weapons/<id>` (Blender export with Handle + Muzzle/Sight attachments) when present.
- **VFX/audio placeholders:** neon-part flash, tracer, puff and cylinder bullet holes (pooled, client-only); flipbooks, decals and sounds (`sounds` slots in weapon config) come in the polish pass.
- **Hit feedback:** hitmarkers only, server-confirmed via `HitConfirm`. No damage numbers and no headshot popup; the kill popup shows only for player kills (user direction, overrides brief §7.2 damage numbers).
- **Studio builds:** build to a fresh file name per session (`build/<name>-<tag>.rbxlx`): closing a Studio window saves its place back over the file it opened.
