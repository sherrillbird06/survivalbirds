# The Undercroft station: design

Date: 2026-12-04. Owner's references: `docs/references/2026-12-04-undercroft/` (1 platform under an
iron-and-glass canopy before a brick station building; 2 metro station, ribbed concrete ceiling,
fluorescent strips, yellow-clad columns, tiled walls, tracks in a trench, chain-link fence; 3 a
platform edge with a wide yellow line looking down a tiled tunnel, a station clock on a post, a
DANGER sign). Design delegated by the owner ("do whatever you think is best"; "yes" to the
rebuild): every call below is mine, marked where it matters.

## Intent

The Undercroft is the first thing every player sees and the place they come back to between every
run. Today it's a warm brown tiled vault lit by bulbs on wires: muddy, dim, all one colour. The owner
wants it to look like the references: a lit metro station, cool fluorescent pools on concrete and
tile, ochre columns, tunnels running off into the dark, and an old brick-and-iron station front.

## Goals

1. **The hall (refs 2, 3).** A flat concrete ceiling on deep cross-beams over the column lines with
   lighter ribs between (coffers); rows of fluorescent strip fixtures between the beams; columns clad
   in ochre-yellow panels on a dark plinth; walls in cream tile over a dark dado band, the HAVEN CROSS
   enamel boards kept; the platform edge a wide yellow safety strip with tactile studs; ballast,
   sleepers and rails kept.
2. **The tunnels (ref 3).** Both ends of the track bed open into a tiled tunnel: a rounded crown, a
   ribbed tile lining, strip lights receding, cable runs. Each is 48 studs long and walkable. The
   west one ends at the barricade (moved down the tunnel, NO WAY THROUGH kept), the east one at a
   collapse of fallen lining.
3. **The market (ref 1).** My call: survivors carried the old surface station's front down here.
   Along the north wall a single-storey brick station building: arched bays on brick piers, round-headed
   windows with timber glazing bars and stone sills, a corbelled cornice. Each trader's stall sits in
   an arched bay (Supplier, Gunsmith, Fence, Repairs, at today's x); boarded or lamp-lit windows
   between. In front, a cast-iron canopy: fluted columns with ornate brackets carrying beams and a
   ridged roof of corrugated sheet and dirty glazing over the market platform, warm pendant lamps
   under it. Warm market against the cool hall, like the references' yellow under white light.
4. **The south platform (refs 2, 3).** Station furniture: benches, litter bins, a station clock on a
   post (it keeps the world's time: my call, a small client touch), a DANGER sign, chain-link fence
   panels round the stash lockers, wardrobe and workbench (the lock-up). The lived-in dressing stays
   (fire drums, bedrolls, the medic's corner, the kitchen, laundry, the warden's desk, the drawings,
   the tarp tent), re-placed where the new layout needs it.
5. **Light.** About 30 fluorescent fixtures in the hall and tunnels (cool white, SurfaceLights
   pointing down, no shadows), two dead and two flickering (client side). Warm light stays at the
   market, the stalls, the fires, the train and the stairwell. Under `Sky.UNDER` (ambient 10,8,6) the
   station reads bright under the strips and dark between them, like ref 2.

## Non-goals

- No gameplay change: traders, job givers, the spawn, the train board, the stairwell, prompts, the
  safe zone and the platforms' colliders stay where they are. New colliders only close the tunnels.
- Haven (the surface hatch) is untouched. No new NPCs, sounds or systems beyond the clock and flicker.
- The overworld fullness pass is a separate design, after this one.

## Anti-goals

- Today's look again: one brown everywhere, dim, no contrast.
- Blocky or low-poly ironwork and arches: the city benchmark street is the bar.
- A pitch-black station: the references are lit.
- A frame-rate cost players feel: at most 2 ms more GPU time than today from the same viewpoint, at
  most 60 light instances in the hub.

## Constraints

- The hall stays 180 x 56 x 26 at `Hub.ORIGIN`, the bed 16 wide and 4 deep (Config/Hub).
- The kit is built by `assets/blender/scripts/build_hub.py`, exported as FBX, uploaded to the owner's
  inventory as an Open Cloud model (as today: inventory upload, not the Marketplace), inserted and
  dressed by `scripts/studio/import_hub.luau` into `ReplicatedStorage.Assets.Hub`, serialized to
  `assets/roblox/Hub.rbxm`. Roblox materials per mesh name (LOOK), nothing in the kit collides.
- HubService's greybox stays the colliders (hidden when the kit is present).
- `Sky.UNDER` keeps the sky's light out underground; the station is lit only by its own lights.
- Light budget: 20 hall + 10 tunnel fixtures, 8 pendants, 4 stall lamps, 3 fires, the train's and
  the stairwell's: 47.
- Ships as the next release (0.19.0): the Hub place gets the new kit and code; the surface places get the
  code (their copy of HubService only builds the hatch).

## Approaches

1. **Rebuild in the Blender hub kit (chosen).** Arches, round-headed windows, iron brackets and tile
   linings need modelled geometry to reach the benchmark street's standard, and the pipeline exists.
   Cost: a kit rebuild, an upload and an import.
2. **Parts placed by HubService.** Quick, but arches and ironwork come out blocky; fails the bar.
3. **Creator Store station models.** Mismatched styles, unknown licences, nothing fits the hall.

## Layout (my calls)

Hall frame: x along the hall (-90..90), z across (north +), y up from the platform tops.

- Column lines as today: x = -80 + 16k (k = 0..10), z = ±10.6. Cross-beams on those lines, 3 deep;
  ribs every 4 between.
- Fluorescent rows: over the bed (z = 0) and the south platform (z = -15), at the bay middles
  x = -72 + 16k (k = 0..9): 20 in the hall. Over the north platform the canopy takes over.
  Tunnels: 5 each, every 9 studs.
- Market: the brick front's face at z = 27.6. Arched bays 18 wide centred on the stalls
  (x = -54, -18, 18, 54). Canopy columns at z = 16, x = -72, -36, 0, 36, 72 (clear of the stalls,
  the givers, the board and the hall's columns); the roof from y = 15 at the front wall down to
  y = 12.5 at z = 12. Eight warm pendant lamps under it. The stall pieces keep their counters,
  shelves and goods; their tin roofs and side walls give way where the arch takes their place.
- South platform: the clock post at (40, 0, -12), benches between the column lines at z = -20,
  the DANGER sign on the south wall by the east tunnel, the lock-up fence round x = -10..22,
  z = -28..-21 with an opening toward the platform.
- Tunnels: x = -138..-90 and 90..138, 20 wide, from the bed floor (y = -4) to a crown at y = 12.
  Barricade at x = -134, collapse at x = 134. The hall's end walls get matching openings.

## Testing

- A pure layout module (`Shared/Util/HubLayout`, from Config/Hub) gives HubService every position:
  columns, fixtures, canopy columns, tunnel colliders. Specs check that every trader stands in its
  bay in front of the brick face, that canopy columns clear the stalls, givers, board, spawn and hall
  columns, that fixtures sit between beams inside the hall or a tunnel, that both tunnels are closed
  at their far ends, and that the light count is within budget.
- In play: captures from fixed viewpoints set beside the three references; render times against
  today's from the same viewpoint; walking both tunnels to their ends; a trader, a job giver, the
  stash, the board and the stairwell still answering.

## Left to the builder

Exact mesh detail, colours within the references' range, the flicker rhythm, where the dead tubes
are, how the lived-in pieces are rearranged to fit, the sign wording beyond HAVEN CROSS, NO WAY
THROUGH and DANGER.
