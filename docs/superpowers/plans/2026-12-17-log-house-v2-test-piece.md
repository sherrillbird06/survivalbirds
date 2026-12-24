# Log house v2: test piece (Part 1) Implementation Plan

> **For agentic workers:** executed inline (Native) by the builder session, as docs/log-house-prompt.md
> Part 1 asks; the owner's prompt fixes the steps and the STOP. Steps use checkbox syntax.

**Goal:** One test piece of the job-1 log terrace (an outside wall corner about 8 x 8 studs, one
storey, boarded corner, one window with frame, glass and full carved surround, the plinth with wet
bottom courses, one eave corner with roof iron), built and textured to SHEET: BLENDER BUILD QUALITY
and SHEET: LOG TERRACE HOUSE, proved by lit renders, measured checks, an outside reviewer and Studio
screenshots.

**Architecture:** a new bpy script `assets/blender/scripts/build_log_house_v2.py` (geometry, seeded
per-log table, carving from `assets/blender/carving/surround_*.svg`, materials from CC0 scans plus
procedural layers baked to image maps, cameras, render and export). `tools/log_house_checks.py` runs
the image checks (B1, B6, C4, outline IoU) and makes the comparison sheets. Studio import of the
FBX/maps into a scratch spot away from the street.

**Tech Stack:** Blender 5.2.2 (background mode, Cycles), Python 3 + Pillow + numpy for checks,
Roblox Studio MCP for the import and screenshots.

**Spec:** docs/reference-pack.md, SHEET: BLENDER BUILD QUALITY and SHEET: LOG TERRACE HOUSE;
docs/log-house-prompt.md Part 1.

## Global Constraints

- Layout numbers from build_town.py's House, unchanged: g0 1.6, storey 10.4, window opening 3.6 x
  6.2 with the sill 2.6 above the floor, roof pitch 0.62 rad.
- 1 Blender unit = 1 stud; export as build_houses.py: FBX, apply_unit_scale, axis_forward -Z,
  axis_up Y, mesh_smooth_type FACE. Each MeshPart under 19,000 triangles (export fails above).
- Every visible MeshPart has Color, Normal (OpenGL), Roughness and Metalness maps. Non-metal albedo
  30-240 sRGB. B1: every 64 x 64 block of every colour map has luminance SD at least 6.
- Renders: Cycles, at least 128 samples, denoised, AgX, overcast CC0 HDRI plus one sun. The script
  asserts this before rendering.
- No flat colour, no raw primitive, no mirrored copies, no zigzag carving, no Workbench evidence.

## Review Focus

- A log atlas strip used at a different length than baked stretches the grain: UVs keep 128 px/stud.
- The SVG carving can import with flipped or open curves: the script asserts every carving mesh is
  closed and its outline IoU against the photo crop is at least 0.8.
- Bakes can pick up light: colour bakes use only the colour pass; B6 checks the range.
- Glass behind the frame can z-fight with the dark room box: 0.3+ studs of depth between them.
- Studio import may scale the FBX by 0.01 or 100: check one known size (the window opening 3.6).

---

### Task 1: Measure the photo and fix the numbers
- [ ] Course count per storey, log diameter range, corner type, window size and count, surround
      parts, roof, eave, paint colours, written as the report's table.

### Task 2: Textures
- [ ] Download rough_wood, rusty_metal_02 and worn_mossy_plasterwall (2k, OpenGL normals) into
      assets/blender/textures/source/; record each in docs/CREDITS.md.

### Task 3: Per-log table generator
- [ ] Seeded `log_table(seed, n, length, storey_base)` that returns one row per log: diameter,
      taper, bend, twist, noise, cracks (count, start, length, angle), atlas strip; printed.

### Task 4: Geometry
- [ ] Logs (lofted rings, 14 sides near the player), tow strips, boarded corner, window (double
      frames, glazing bars, per-pane state, dark room with a curtain), carved surround from SVG
      plus turned and twisted posts, plinth, eave corner with fascia, rafters and seamed roof iron.

### Task 5: Materials, wear by cause and bakes
- [ ] Log atlas 4096 (16 strips + end grain), surrounds 2048, roof 2048, plinth 1024, glass 512;
      masks from AO, height, facing and curvature; bake Color/Normal/Roughness, Metalness 0/1.

### Task 6: Cameras, renders, checks
- [ ] C1-C5 fixed cameras, Cycles render; checks B1, B6, triangles, texel density, C4 numbers,
      outline IoU, comparison sheets.

### Task 7: Reviewer loop (C5)
- [ ] New subagent each round with only the photos, sheets and tests; fix the top differences; keep
      the best; at most 4 rounds.

### Task 8: Studio and commit
- [ ] Import into a scratch spot, screenshots at 5, 25, 100 studs under the game's lighting; check
      gate if Luau changed; roblox-reviewer and verification-before-completion; commit, no push.
