# Final touch-up

These are things to fix in one polish pass later, after the slice. Each one names where it is and why it
matters. Nothing here blocks the work that comes next.

## Log house v2 (whole house, Tomsk log terrace)

**State.** The house was built at full detail, got one fix pass after the independent review, and was then
committed on the owner's word ("No re review just commit", 2026-12-17). The only review score is from
before the fix pass: 10/24, a fail (21 needed, no line at 0). The fix pass has not been re-scored.

- **Files:**
  - `assets/blender/scripts/build_log_house_whole.py` and `assets/blender/scripts/loghouse_v2/whole.py`
  - Renders: `assets/blender/previews/loghouse_v2_whole/`
  - Export: `assets/export/loghouse_v2_whole/`
- **Reference:** `docs/references/suburbs/4-two-storey-log-row-tomsk.jpg`. Read it against
  SHEET: LOG TERRACE HOUSE in `docs/reference-pack.md`.

### What the fix pass changed (check these first)

- **Carving:** the fretwork has bigger holes (frieze 21% → 32% open, crest 12% → 23%, apron unchanged at
  32%). The rope-twist columns now have 18 rings per stud instead of 4, so they no longer read lumpy.
- **Window spacing:** every window has its own surround. The front and back middle bays carry no window
  above the doors, and the outer bays moved 0.8 studs outward, so the door casings no longer overlap the
  surrounds. That leaves 22 windows, down from 28.
- **Porch:** the canopies are gone, because the photo has none and they hid the crests. Unit 1's top step
  is cracked and sunk instead.
- **Logs:** the logs are warmer brown-black. The tow (the fibre packed between the logs) sits 0.05-0.1 back
  from the wall face, is fuller, and is paler than the logs.
- **Out of true:** every window rolls 0.35-1.1° in the wall and leans out at the top. Unit 1's windows move
  1.4 times as much.
- **Unit 1:** the surround paint is a stronger faded blue (0.66, 0.77, 0.84). The fallen apron and boards
  lie in the soil under its window.
- **Doorways:** the hall behind each door is now near-black, so it no longer reads as a lit grey slab.
- **Roof rust:** rust runs off in streaks down the slope instead of outlining every sheet.
- **Trim:** the trim flakes twice as much (16% bare). Moss grows in patches on flat tops.
- **Trim colour bug, fixed:** the colour grade averaged the empty texture pixels too, which pushed the trim
  green. The grade now averages only the pixels the house uses.

### Still to do

The first review's differences come first, worst first.

1. **The carving pattern itself.**
   - The frieze is still a field of small "Y" and "X" holes. The photo has a pierced lattice with
     larger openings, a taller crest, and a lattice apron with drops.
   - Redraw the frieze, crest and apron SVGs from the photo crop, about 40% open, instead of growing
     the current holes. The webs are already at 1.3 cm, so the holes can't grow further.
   - The X blocks on the posts read as plastic. They need wear, chipped paint and a softer bevel.
2. **Logs from a distance (C6, C7).**
   - Up close the logs vary. At 30 studs the courses read as even stripes.
   - Raise the bend and diameter variation per course, and let a few courses visibly sag or bulge, as on
     the photo.
   - Check that the tow reads at 30 studs.
3. **Flat CG parts.**
   - The door leaves have no panels, hardware or wear. Give them a panelled leaf (the photo's door) with
     a latch and a worn kick zone.
   - The boards over the windows read smooth with smeared grain. Use a real plank texture and give each
     board its own nail holes and split ends.
   - The glass reads as a flat, even grey. Add some sky reflection and a hint of the inner winter frame.
   - The texture on the corner boards and pilasters is blurry and stretched in the C4 close-up. The trim
     texture set is about 40 pixels per stud, against a target of about 128. Give the casings their own
     texture set, or a bigger share of the 4096 map.
4. **Straightness.**
   - The cornice, the fascia, the pilasters and the party-wall pilaster are ruler-straight.
   - Sag the cornice and fascia line mid-unit. Lean the pilasters slightly. Settle unit 1's whole front a
     little more than unit 0's.
5. **Abandonment.**
   - There are no plants yet. This needs a Blender-built grass and weed clump asset: geometry stems with
     leaf cards cut tight, never cards alone. Place it by cause, at the plinth, under downpipes and in
     the gutters.
   - The roof has only one hole. Add a missing sheet or a dent on unit 1's back slope.
   - Missing carving: a few cornice brackets fallen, one more fretwork bay gone.

**Noticed during the build, not fixed:**

6. **Twist column end.** The rope twist meets its collars with a hard step. Blend it into the collar.
7. **C4 surround outline overlap.** It is 0.772 against a pass mark of 0.8, unchanged since the test piece.
   It depends on the carving redraw in item 1.
8. **Same grading bug on other materials.** The plinth and roof materials still grade without the
   used-pixel mask. They look right, but switch them to the same masked grade the trim now uses, so a
   future change can't tint them the way the trim was.
9. **Ridge height.** The ridge is at 36.6 studs, against the old house's 30.25, because of the deeper eave
   and the photo's pitch. Check that the street silhouette and the colliders above the eave line suit it
   when the house goes into the Suburbs.
10. **Studio import is still to do.**
    - It was blocked: no asset upload permission, network off, and the Suburbs place wasn't open.
    - When it can run: the FBX and placements.json are in `assets/export/loghouse_v2_whole`. There are 22
      windows as linked copies of 4 surround masters.
    - Then the reach specs, check_reach, and screenshots under the game's lighting at 5, 25 and 100 studs.
11. **Check gate.** In the worktree the gate stops at rojo: Wally `Packages/` isn't installed there. Run
    `wally install`, then the gate. This job changed no Luau.
12. **Triangles, for the one optimisation pass after the slice.**
    - The whole house is about 397,000 triangles as placed, and every mesh part is under 19,000.
    - The carved surround masters are now 11,551 (full), 11,034 (broken crest) and 9,529 (no apron);
      the plain one is 1,628. The finer twists and bigger holes added most of that. The 3,000-per-surround cut was skipped on the owner's word; it waits for that pass, and
      only if the frame rate needs it.
    - The 150,000-triangle trim is kept behind a switch (`setup_layout(budget=True)` in `whole.py`).
