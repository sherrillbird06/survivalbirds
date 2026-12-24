# Log house v2, Part 2: the whole house (plan)

> For agentic workers: run inline (executing-plans). Steps use checkbox syntax.

**Goal:** The job-1 house (a TownTerrace pair) rebuilt as a two-storey Tomsk log terrace in Blender:
every wall, both storeys, every corner, window, surround, door, porch, roof, chimney and base. It
uses the approved test piece's scripts and materials, and keeps the job-1 layout, stairs, doorways,
floor heights and colliders exactly.

**Owner's go-ahead (2026-12-17):** "Build the whole house". Round 3 of the test piece was stopped
mid-build at that point; its code (3.0 x 6.6 window, a 2.8 eave on a row of brackets, rope-twist
columns, redrawn crown and apron) is carried into the whole house.

**Spec:** docs/log-house-prompt.md Part 2, reference-pack SHEET: LOG TERRACE HOUSE and SHEET: BLENDER
BUILD QUALITY.

## Global constraints (from the sheets)
- Layout from build_houses.py TYPES["TownTerrace"] and build_town.py House:
  - two units of 17 x 22 (w 8.5, d 11) on a blind party wall at x = 0;
  - g0 1.6, storey 10.4, top 22.4, pitch 0.62;
  - front (S): bays at 0.25 / 0.5 / 0.75 of each unit; the ground-floor middle bay is the door
    (4.2 x 8.0);
  - back (N): the door is the first bay (3.8 x 7.8);
  - gables (E/W outer): bays at 0.3 / 0.7 of 22.
- Front door the only way in; windows closed by colliders. No change to stairs, doors, floors or
  colliders.
- At most 150,000 triangles, every MeshPart under 20,000 (the export fails at 19,000), at most 30
  shell MeshParts, at most 6 SurfaceAppearances. One surround MeshId, instanced, with 2-3 damage
  variants.
- The units are never mirror copies: they differ in at least 6 listed attributes.
- Wear table (item, where, cause), including the roof hole over the bedroom and its stain.

## Review focus
- Log meshes: the full perimeter is about 2,900 log-studs. At the test piece's density that is
  about 180k triangles, so the hidden back and far walls drop to 8 sides.
- Openings must land exactly on House.openings(); a log course cut wrong leaves gaps.
- The party wall is blind and the roofs meet at x = 0 (no overlap, no gap).
- The Studio import needs uploaded meshes. Open Cloud asset:write is not granted, so say so and
  don't work around it.

## Tasks
- [ ] 1. Verify the round-3 code builds and renders (test piece). Commit the test piece (scripts,
      .blend, exports, CREDITS, previews).
- [ ] 2. whole_layout.py: openings per face per unit from the House rules (pure Python, checked by
      a table print against House.openings()).
- [ ] 3. Walls: log courses per face with openings, boarded corners, the party wall, gables in
      vertical boards; LOD sides by face.
- [ ] 4. Windows: one surround and frame set, instanced at every window. Variants per unit
      (paint, damage); glass states per pane.
- [ ] 5. Doors: front door with a carved surround and plank door; back door. Porch: concrete
      steps with a pipe railing, per the photo set.
- [ ] 6. Roof: iron over both units with ridge sag, the eave with brackets on the front, verges,
      the chimney on the party wall, the roof hole over the bedroom, and its stain inside.
- [ ] 7. Base: plinth, soil and wet courses all round.
- [ ] 8. Textures: reuse the six sets, adding only what is new (door, chimney).
- [ ] 9. Unit-difference list and wear table in the report.
- [ ] 10. Renders C1-C5 of the whole house, C4 numbers, sheets; independent reviewer rounds (max 4).
- [ ] 11. Studio: import at the job-1 lot, captures at 5 / 25 / 100, Shift+F2 numbers, frame time at
      spot A (-3460, -62), reach specs, check gate. Commit, don't push. STOP and report.
