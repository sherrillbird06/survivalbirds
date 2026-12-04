# Clothing, Loading Screens, Makeshift Melee Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans. Steps use checkbox (`- [ ]`) syntax.

**Goal:** Realistic flat clothing (PBR on the body parts), loading screens with hints, and two makeshift melee weapons with their own animations and holsters.

**Architecture:** Clothes bake in Blender onto the blocky R15 body meshes' own UV layout (Roblox's five-texture body composite: torso, each arm, each leg; exported to `assets/clothing/r15/uv_*.json`) and are worn as SurfaceAppearances on the body parts (`Util/Look`). The loading screen is one ReplicatedFirst client module that also serves as the teleport GUI. Melee weapons extend `Config/Weapons`/`Config/Melee` with per-weapon move sets and slung mounts.

**Tech Stack:** Blender 5.2 + weapon_lib, Luau (strict), Rojo, Studio specs.

**Spec:** docs/superpowers/specs/2026-12-03-clothing-loading-melee-design.md

## Global Constraints

- No 3D clothing pieces added; clothes stay on the body parts.
- Show the owner only finished, in-game results.
- Every new pure rule gets a spec; `bash scripts/check.sh` clean.
- Uploads go to the owner's account through Studio (upload_image / Import 3D); never publish to the Marketplace.

## Review Focus

1. A Top worn without Bottom (and vice versa): the uncovered parts show skin or the base layer, never a stale texture.
2. Switching garments repeatedly: old SurfaceAppearances removed, no stacking.
3. A long coat over trousers: the coat's lower-torso region wins on the LowerTorso.
4. The loading screen never blocks forever if an asset fails (a timeout ends it).
5. Melee weapons slung while another weapon is drawn: both visible in the right places.

---

### Task 1: Clothing pipeline
- Blender: `assets/clothing/bake_body_pbr.py` loads the R15 meshes (positions converted Roblox→Blender: x→-x, y→z, z→y), builds a garment (from `bake_clothing.py`'s builders, extended), bakes selected-to-active onto the body meshes: colour, tangent normal, roughness, per atlas (Torso, LeftArm, RightArm, LeftLeg, RightLeg) at 1024, graded like the gear, alpha 0 where no cloth.
- Luau: `Config/ClothingMaps` (style id → per-atlas map ids, which atlases it covers), `Util/Look` wears them as SurfaceAppearances (Overlay) on the covered parts and drops the classic Shirt/Pants for them.
- Spec: ClothingMaps' parts-to-atlas mapping and coverage (a top covers UpperTorso + arms; trousers LowerTorso + legs; a long coat UpperTorso + LowerTorso + arms).
- Pilot: Telogreika + cargo trousers, judged in game beside the gear.

### Task 2: All garments
- The starter clothes, then each faction's signature garment, then the rest of the 29 items' looks.

### Task 3: Loading screens
- `Config/Hints` (list) + spec (non-empty, short enough to fit, no duplicates); `ReplicatedFirst` loader: logo, place name, progress from ContentProvider, rotating hint, timeout; TravelController's teleport GUI uses the same screen.

### Task 4: Makeshift melee
- Items/Weapons/Crafting for ScrapMachete and PipeClub; models in the weapon kit; per-weapon move sets (combo + critical) and draw/holster clips; slung mounts (left hip sheath, back loop); specs for defs, recipes and move sets.

### Task 5: Ship
- Review, version, changelog, bake, publish, push.
