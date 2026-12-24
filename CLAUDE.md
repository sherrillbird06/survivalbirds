# AFTERGROWTH: project rules

AFTERGROWTH is a Roblox survival-extraction game, an original homage to Metro Exodus and The Last of
Us. Colours, type, look and feel are in **docs/STYLE.md**; read it before any UI, look, sound or
animation work. Further notes are in docs/PROJECT_NOTES.md.

**This file wins.** It carries the owner's latest decisions. Where another doc in the repo disagrees
with it, follow this file. Where two other docs disagree and this file says nothing, stop and ask the
owner which is current. Never pick one yourself.

## NEW RULES: the finish pass (owner, 2026-12-21 and 2026-12-22). Read these first.

These are the owner's latest decisions. Where an older line anywhere in this file or the repo disagrees,
this section wins. The work order is docs/finish-queue.md (one job per fresh session, each ending in
STOP); the standards are the "### Finish pass (added 2026-12-21)" sheets in docs/reference-pack.md; the
research behind them is in docs/research/finish/.

**Quality and how work is done**
- **The bar:** visual and model quality that rivals Deepwoken, CALAMITY (Sushi Deluxe Studios) and Clover
  RPG (Thousandfold). Take their finish only, never their setting. Art direction: SHEET: ART DIRECTION.
- **NO NEW ANIMATION WORK** until the owner says the look has reached that bar. Use existing clips.
  Code-driven motion (springs, tweens, a train moving) is not animation; ask if unsure.
- **Sculpt everything that can be sculpted in Blender** (by script, SHEET: SCULPT PIPELINE). Studio parts
  only for invisible colliders, triggers and layout boxes.
- **References first:** every job opens its listed references before building (videos with the
  watch-video skill), saves them in docs/references/<folder>/ with a sources.md, and writes 3-5 lines on
  what it took from each. No job skips this.
- Test piece first, STOP for the owner's yes, then the rest. The owner judges from captures; no scored
  look reviews. The code check (roblox-reviewer) runs before every commit.
- The owner imports every model, texture, image and sound himself: hand him the files and steps.
- PC and console first; mobile only stays playable. The only performance rule: a smooth 60 fps on a
  mid-range PC.
- Model and effort: Opus 5.5 high for building, sculpting and Undercroft jobs; Opus 5.5 medium for
  systems and fixes; Sonnet 5.5 medium for small text, font and tip jobs; never xhigh or max.
- **All names are placeholders** (the game, the Undercroft, factions, NPCs). Keep current names in code
  until the owner picks new ones; never rename on your own.

**The world**
- The disaster happened **5 years ago**. Overgrowth is weeds and young trees (mostly 2-9 studs, at most
  14), not forest; no closed canopy over streets.
- **One big connected map** (plan first: job W0), with a **train station in every zone**.
- Four human factions (names are placeholders): **bandits, the military remnant (the strongest),
  cultists, scavengers**, plus mutants: radiation-changed animals, ghouls, mutated humans.
  **Mutants spawn at night**, and loot is better at night. **A zone boss in every area.**
- Radiation is slow damage you manage.
- **PvP everywhere** outside the station. **Parties of up to 4.** Players can already be in a zone when
  you arrive.
- **The Undercroft** is one huge station, the last true safe place for settlers: 15-20 players, 3-4 minutes
  to cross at a sprint, grand Soviet marble mixed with plain concrete and a scavenged settler layer, **a
  warm light in the dark**. Fully safe, except a later takeover event (losing costs only the reward). A
  peaceful faction runs it. NPC roles kept and redone (Mara Voss and Dr. Ilya Brandt come back), plus
  wandering NPCs with variable fetch quests paying money, gear or ammo. A private room per player for
  cosmetic collectibles. Some settlers live in parked train cars. The hermetic gate opens at dawn and
  shuts at dusk each day, with a sound and an announcement. SHEET: UNDERCROFT REBUILD and the sheets after it.

**Raids, death and progression**
- **The train is the fast travel**: pick a stop on the map, ride (the loading screen is a train ride).
- **Raids have no timer.** To leave, reach a train station out in the world and wait for the train; the
  game announces each arrival. **Trains only: no helicopter.**
- **Death loses everything** except a small secure pouch. A schematic or new piece of clothing found on a
  raid counts only once you bring it home alive (only then can it be transmogged).
- Players can drop only crafting materials for each other.
- Progression: better gear, plus a perk system that changes how you play (later, ARC Raiders as the idea).
  Later: a territory war where players push a faction back and hold an area for a day (Helldivers 2 as
  the idea).
- Workbench: upgrade gear and craft from schematics (filters too). **Ammo can never be crafted.**

**Combat and gear**
- **Gunplay like Escape from Tarkov:** heavy, slow, weighty. Ammo types with armour penetration and weapon
  mods: yes. P9 = Makarov PM, 9 rounds, 9x18. R-4 = AKS-74U. K-91 = Mosin.
- **Melee is simple swings.** Parry, block, posture and guard break are removed.
- The base kit is Soviet and Russian. **Weapons from other cultures are rare loot** (a katana is a
  legendary melee weapon).
- **Worn gear has stats, plus transmog** (looks separate from stats). Sculpted 3D clothing is allowed
  (this replaces the 2026-12-03 "no 3D clothing" rule).
- **Faces stay as they are.** No new face work.

**Screens, text and sound**
- **HUD minimal, like Tarkov.**
- **In-game text voice:** plain and simple, "do X to do Y". One short sentence, nothing that reads as
  AI-written. Holds for tips, prompts, quests, NPC lines and menus.
- Fonts: PT Sans for UI, Jura for numbers and the HUD, image lettering for the logo and titles. Not
  Montserrat (old Gotham), Oswald, Roboto Condensed, Special Elite or Permanent Marker. Signs are baked
  textures.
- **Quiet ambience, no music**, except one settler playing a guitar in the Undercroft.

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

## Skills and plugins to use (owner's ask, 2026-12-16)

Use every skill below at its step. If one isn't installed, say so in the report; never skip one
silently. Marked "if installed": Superpowers and GameGene.

- **Every job, start:** writing-plans (Superpowers) for a short plan before any change; in Studio,
  `list_roblox_skills` and `get_best_practices`.
- **Every job, all Luau:** luau-strict-typing; roblox-architecture for where new code lives.
- **Every job, before every commit:** the roblox-dev review skill (roblox-reviewer agent), then
  verification-before-completion (Superpowers). Fix what they find or say why not.
- **Job 1, upstairs:** roblox-testing for the reach specs; systematic-debugging (Superpowers) for
  why the upstairs is blocked.
- **Job 2, frame time:** roblox-performance first, before any profiling; then the MicroProfiler steps
  in the JOB 2 sheet.
- **Job 3, the slice:** roblox-ui and the project's roblox-animation-vfx and game-feel skills for
  VFX, HUD and feel; roblox-architecture and new-system for any loop system; roblox-security for
  every remote in the loot and fight; roblox-datastores for anything saved (stash);
  game-design-consult (GameGene, if installed) for loop pacing such as search time; watch-video for
  any video reference.
- **Bugs anywhere:** systematic-debugging; test-driven-development for new logic.
- **Every STOP report:** a line "Skills used:" naming each skill and what it changed or found, and
  "Skipped:" with the reason for any skill above that wasn't used.

## Standing rules

- Never publish to the Marketplace or spend Robux without the owner's approval. Publishing to the
  game's own places as part of a release is fine.
- Never ask for, store or paste API keys. If a scope isn't granted, say so; don't work around it.
- No Creator Store models. Never copy another game's art, icons or exact UI.
- Push or merge only with the owner's go-ahead.
- Show the owner only finished, in-game-ready work, judged in game lighting.
- Blocky R15 avatars, 5.1 studs tall. Clothing and gear are sculpted 3D meshes, one piece per R15 body
  part, welded; Roblox layered clothing (WrapLayer) is not used.
- **Every model is built in Blender, where Blender is the right tool** (owner's rule, 2026-12-16:
  "everything model wise should be built in blender ... where it is applicable"). Catalog hair is
  the only outside asset, apart from CC0 photo-scanned textures (owner's yes, 2026-12-17; see
  "Blender build quality").
  - Built in Blender: buildings and every part you can see on them (walls, roofs, windows, doors,
    stairs, porches, fences, gates, pipes), props and furniture, weapons and attachments, foliage
    (trees, shrubs, grass clumps, vines), creatures, characters and clothing, vehicles and wrecks,
    and debris. If you can see it and it has a shape, it is a Blender model.
  - Not Blender, still built in Studio: invisible colliders, trigger and hit boxes, layout and
    TownLayout boxes, blockout used only to test a layout (grey, never shipped as art), terrain,
    lighting and atmosphere, UI, particles and other effects, sounds. Job 1's stair, ramp and
    collider fix is Studio work and is not blocked by this rule; any visible stair or ramp it needs
    is then rebuilt in Blender in the slice.
  - How: at the start of any job that makes or changes a model, run `blender --version` on this
    computer. If Blender isn't there, stop and tell the owner; don't fall back to Studio parts.
    Write the model as a bpy script in `assets/blender/scripts` and run it in background mode
    (`blender -b -P <script>`), or build it through the Blender MCP. Save the .blend in
    `assets/blender` and the exported mesh in `assets/export`, both committed.
  - Import as MeshParts. Collision: Box for small props, Hull for larger ones, PreciseConvexDecomposition
    only for walls, stairs and floors a player walks on or against, or use separate invisible Studio
    colliders and set the MeshPart's CanCollide off. Triangle counts stay inside the frame-time
    budget from job 2; say each model's triangle count in your report.
  - Any visible Part, Union or Studio material standing in for a model in shipped art fails review.
- Banned, because the owner has already rejected them: low-poly houses (brick is allowed only to the
  brick bar below); flat alpha-card
  plants on their own; green camo paint; decals that read as flat stickers; plants growing where
  nothing could root; plants evenly spaced at one size; toy-bright saturated green; flat facades
  with a printed window grid; clean bright interiors with block furniture; flat-slab ground; white
  flower sprites; logs lying across roads; fences that don't meet; animals that look like Lego;
  floating text in the world; grass decals on walls; American houses, cars or signs.
- **Brick bar** (owner, 2026-12-16: the problem was brick that "looked like low poly garbage"; real
  brick built in Blender is fine). A brick wall passes only if all of these hold, checked in a
  close-up and a 30-stud screenshot:
  - Bricks and mortar are real: bricks about 0.93 studs long and 0.27 high per course (250 x 65 mm
    plus a 10 mm joint), with recessed mortar you can see at 3 studs.
  - Depth at every corner and opening: corners alternate brick ends with no seam; window and door
    reveals are at least 0.35 studs deep, with a lintel or brick arch over each.
  - No flat tiled block look: colour varies brick to brick, no repeat visible at 30 studs, no
    Roblox Brick material, no brick texture on a plain box. Bevelled geometry at corners and
    openings; flat runs may use a baked normal map or SurfaceAppearance.
  - It stays inside the frame-time budget from job 2.
  If you can't meet every line, build that wall in wood and say so in your report.
- Fix problems with real geometry, not props or decals that hide them, and never add quantity
  without quality.
- Be honest: if a test fails, say which and why. Don't claim something looks right without a capture.

## How every build task runs (these stop the wasted rebuilds)

1. **Reference first.** No build starts without a saved reference image in
   `docs/references/<folder>/` named in the task. Name the one thing you copy from it (shape, depth,
   wear, density, colour range or light) and copy only that. If no reference is saved, stop and ask.
   If a written description and the owner's image disagree, the image wins. Never trace another
   game's art or use its names, logos or characters.
   **Spec sheet too.** If the reference pack has a spec sheet for the item (clothing and gear,
   P9, K-91, Siltmaw, panel block, izba, VAZ-2101, faction loadouts, and this week's job 1 upstairs, job 2 frame time and slice sheets), its sizes, materials and
   "Never" lines are the standard. Read the sheet's scale rules first. Put each of the sheet's
   numbers, measured in Studio, in your report. A number marked "check the photo" is measured
   from the saved reference before building.
2. **One piece first.** Build ONE house, plant, prop, outfit, mask or creature. Show it as one sheet:
   reference on the left, your in-game capture on the right, same angle. Nothing is copied across
   the map, and no variants are made, until the owner says yes to that sheet.
3. **One asset or one scene per session.** Never "fill an area" or "cover the map". A task graded on
   coverage burns usage and gets rejected.
4. **Never roll out in the same session that built the piece.** A rollout is its own task, after
   the owner's yes. The suburb houses went on 1,977 lots four times without a single house being
   approved; that must not happen again.
5. **Freeze new systems** until one place is at the benchmark bar. Finish what players see first.
6. **One approved benchmark per kind of thing** (house, forest patch, interior, outfit, creature),
   kept as the bar for everything after it. The benchmark street in Flooded Downtown is the bar until
   each one exists.
7. **Vary everything repeated:** at least 3 size tiers, uneven spacing, rotation, tint
   (SurfaceAppearance.Color) and wear on anything placed more than 10 times.

### Self-review gate (before every report; do not skip)

- Put every capture side by side with its saved reference and the benchmark street. Say in one line
  what is worse than the reference and why.
- **Guideline check:** copy every standing rule, every banned item and every reference rule into the
  report and mark each PASS, FAIL or N/A with evidence (a capture name, a number or a file path).
  PASS without evidence counts as FAIL.
- **Setting check:** everything must belong in a post-Soviet city in Russia or Ukraine.
- Run the repo checks that apply (check_roads, check_trees, audit_coverage, check_reach,
  tools/check_tiles.py) and the task's pass test. Fix and capture again until it passes, or say
  plainly what still fails.
- Report: what you built; reference used and the one thing copied; captures; guideline check;
  pass test results with numbers; what is still worse than the reference; performance numbers;
  files changed; what is not done or unsure.

### If the owner pastes STOP

Stop the current step at once. Undo any rollout from that session, rebuild only the one piece
against the reference named, rerun the full gate, show one sheet and wait for the owner's yes.

## Setting and look

- **Setting: a post-Soviet city in Russia or Ukraine** (owner's decision, 2026-12-13). Housing is
  panel apartment blocks (Khrushchevkas and later panel blocks) with wooden izba-style houses at the
  edges; cars are Ladas (VAZ-2101), Volgas (GAZ-24), UAZ vans, ZIL trucks and LAZ buses; signs are in
  Cyrillic; gear and guns are Soviet. Nothing American: no clapboard houses, yellow cabs, pickups or
  US brands.
- The American houses, taxis, pickups and gas station already built are now off-setting. Replace
  them one approved benchmark piece at a time (one panel block, one izba), then district by
  district. Never as one map-wide rollout.
- World look: bleak, overcast, overgrown, muted. Palette only from ART_DIRECTION (charcoal, faded
  black, dirty grey, dark olive, forest green, faded navy, burgundy, weathered brown, dusty beige,
  muted tan, rusted metal). One exception: gas pipes are real yellow, as on post-Soviet streets,
  dirtied and peeling, with rust at brackets and joints. Plants grow where water, light and soil
  would gather (cracks, kerbs, gutters, shade), in dense clusters beside bare patches.
- Metro Exodus and The Last of Us Part II set the mood, Deepwoken sets the character finish. Copy
  principles only, never their art.
- **Every place tells three things** (owner's essay notes, 2026-12-16): what it was, what happened,
  what is there now. Decay keeps the original building and room recognisable; every prop has a
  reason; damage follows a cause (a leak, a fallen roof, the window the glass came from). Some
  buildings stay empty. Enemies and creatures sit where their size and habits fit, with signs they
  live there. Quiet and the existing ambience over music. Full rules and tests: the pack's
  ENVIRONMENT STORY RULES sheet.
- **Extra ways in only in enemy settlements** (owner, 2026-12-16). Broken windows you vault through,
  holes in walls, roof routes and back-alley gaps exist only in enemy settlements. Ordinary houses,
  including the job-1 house, keep their normal doors only: no second way in.
- **Generator code** (build_town.py and any script that places damage, props or plants) follows the
  same rules, and its output is checked by the same tests. This is a rule for the generators that
  exist, not a reason to generate what should be hand-built. Generators that place things in Studio
  place Blender-made MeshParts and invisible colliders only. build_town.py's own note "(no brick)"
  predates the brick bar: brick is allowed where the bar is met.

## The owner's decisions (2026-12-13)

- **Cultists wear robes**, in the spirit of The Last of Us Part II's Seraphites: a plain, hooded,
  ankle-length robe or coat of dark undyed salvaged cloth, belted with rope, worn the same way by
  every member, with the bone masks they already have. Grounded and handmade, never fantasy or
  medieval: no trims, embroidery, armour or capes. Never copy the Seraphites' scars, symbols or
  colours. This replaces the "no robes" line in ART_DIRECTION for Cultists only.
- **Clothing covers civilian, military and tactical gear** (owner's ask, 2026-12-13), built as slots
  that mix freely: head, face, top, bottom, boots, vest or rig, pack. Players and Survivors start in
  civilian clothes (tracksuits, quilted work jackets, sheepskin coats, ushankas, felt boots);
  Ex-military wear Soviet issue (afghanka, Gorka suit, telnyashka, 6B3 vest, canvas chest rig,
  SSh-68 helmet); modern plate vests are rare loot. No camo patterns and no real brand logos. The
  pack's clothing references and wardrobe prompt have the details.
- **P9 is a Makarov PM**, the Soviet and Russian service pistol. The current P9 (steel, checkered
  bakelite grip, lanyard loop) already matches; check proportions against 161.5 mm overall and a
  93.5 mm barrel. The MP-443 Grach is only for a later variant.
- **K-91 is a Mosin-Nagant** bolt-action rifle.
- **Siltmaw is a giant wels catfish** (owner's pick, 2026-12-13). Keep its size (44 studs), its
  role as a river hazard that can't be killed, its patrol, its bite and every clip name. Build it
  from the real fish: a long body that tapers and flattens toward the tail, with a long low fin
  underneath and only a tiny fin on the back; a broad flat head with a very wide mouth lined with
  rows of short teeth, not fangs; two long whip barbels on the upper jaw and four short ones under
  the chin; small dull milky eyes set wide on top of the head; smooth scaleless skin, dark olive and
  brown on the back fading to pale grey underneath, with a wet sheen, old scars and rusted hooks and
  fishing line caught in its lip. The warning is its broad back rolling at the surface, a V-shaped
  wake and the long barbels trailing on the water before it rises.
- **Keep it clearly apart from Metro Exodus's Tsar Fish:** no leg-like fins (small rounded side
  fins held close to the body), no slit reptile eyes, no armoured or crocodile skin, no fight to
  kill it, no cult that worships it, and never the name "Tsar". Copy only the real wels catfish.

## Known stale lines (don't follow them)

- DESIGN_AGENT_PROMPT says the Shellback's Dazed clip is missing; the changelog says it was built.
- WORLD_BUILD_PROMPT says the Undercroft is a script-built box; 0.19.0 rebuilt it as a station.
- ART_DIRECTION's "no robes" line, for Cultists (see above).

## Performance target (PC and console first, bob 2026-12-17)

PC and console are the target. Mobile is not: the game can be played on phones, but no task spends
time or usage optimizing, testing or reporting for phones. Don't measure on phones, don't add
phone-only fixes, and don't cite phone memory or phone crashes as a reason to cut detail.

- The one rule: smooth 60 fps (16.7 ms frame time) on a mid-range PC at the heaviest spot.
- No triangle caps, draw-call budgets or budget reports in each step. Build to the quality bar first.
- Optimize once, after the slice is done, in one pass, and only if it is actually slow on a
  mid-range PC or console.
- Every action still works on keyboard and mouse, gamepad and touch (see Input below); that's input,
  not a performance target.

Reference numbers for that one optimization pass (not per-task gates):
- Per view (Shift+F2, "Draw (scene)"): around 1,000 draw calls and 1,000,000 triangles is a
  comfortable PC/console range.
- Network: client receive 50 KB/s or less in a full fight, send 10 KB/s or less. Server heartbeat
  55/s or more with a full server; server frame 16 ms or less.
- Under 420,000 instances per area. Today the Suburbs is at 701,898 and the SouthEast at 857,280.
  Test for leaks: instance count and Lua heap stay within 5% across 5 raids on one server.
- 20,000 triangles max per mesh (the export script fails anything over 19,000); small props a few
  hundred to 2k; RenderFidelity Automatic, Performance for clutter and foliage, Precise never
  without a written reason.
- Textures sized to the surface: 256 for 5x5 studs, 512 for 10x10, 1024 only for 20x20 or hero items.
  One UV set inside 0-1, OpenGL normal maps, metalness 0 or 1, no lighting baked into albedo.
- Copies share one MeshId and one SurfaceAppearance: import once, duplicate in Studio. Test: no two
  MeshParts with the same name and different MeshIds.
- CollisionFidelity Box for small props, Hull for larger ones, Default only where a player climbs or
  vaults on the exact shape; PreciseConvexDecomposition only on the allowlist in the Blender rule.
  Decoration: CanCollide, CanTouch and CanQuery off; walls that stop bullets keep CanQuery on.
  CastShadow off on props under about 2 studs, interior clutter, foliage at the edges, moving debris.
- Everything static is Anchored. Static world models: Model.LevelOfDetail = SLIM, no Humanoid
  inside. At most 40 unanchored physics props moving at once; debris anchors once it settles.
- Transparency only 0 or 1 on world parts, except glass and foliage cards; foliage cards overlap
  at most 2-3 layers deep in a view. Trim transparent areas of cards (overdraw costs more than
  triangles).
- Lights: at most 4 shadow-casting lights visible at once, none on swaying plants; Range 60 or less
  unless the report says why; lights in a building switch off when no player is in or near it.
- StreamingEnabled on in hub and raid places: ModelStreamingBehavior Improved, StreamingIntegrityMode
  PauseOutsideLoadedArea, StreamingMinRadius 128 (never under 96), target 512-768 in raids.
  Persistent models 5 or fewer per place, each with a reason. Client code survives parts
  streaming out (CollectionService tags with added and removed handlers, no WaitForChild chains on
  world parts).
- Report triangles, draw calls, texture sizes, instances, memory before and after, and frame ms
  before and after with every change. If a number goes over budget, stop and say what you would cut.

## Quality bar (research, 2026-12-16)

The owner's bar: AFTERGROWTH matches the quality of Deepwoken, Rogue Lineage, After the Flash, The
Last of Us Part II and Metro Exodus in look, sound, animation, combat feel and performance. These
rules come from Roblox's docs and staff, named developers of those games and big Roblox games, and
community measurements; the sources and the full findings are in the reference pack's "Quality bar
research" sheets. The owner's own rules above win wherever these differ.

Numbers already in src/shared/Config are the standard. Where a rule here gives a different number
for something that already exists in Config, don't change Config: say so in the report and let the
owner decide. Numbers marked "start" are starting values to tune in playtests.

### Models and materials (with the Blender rule above)
- Scale: 1 Blender unit = 1 stud; a 1x1x1 test cube imports as 1x1x1 studs before any batch. One
  export recipe, written in assets/blender/scripts/README.md, never mixed.
- Before export the script applies transforms, merges by distance, recalculates normals outward and
  fails on negative scale. Faces never seen (undersides, backs against walls) are deleted. Walls and
  floors have real thickness; kit pieces never share coplanar faces (offset 0.01 studs or more).
- Triangle targets: small props 300-1,500; furniture 1,500-5,000; building pieces 1,000-8,000;
  first-person weapon 8,000-15,000 split across its moving parts; third-person weapon 1,500-4,000.
  Every asset logs its count. Moving parts (magazine, bolt, slide, doors) are separate MeshParts
  sharing one origin.
- Origins: kit pieces on one fixed, written point per kit; floor props at the bottom, wall props at
  the back.
- Every edge that catches light is bevelled (1 segment far or small, 2-4 for hero and first-person),
  with smooth shading; no faceted or black-gradient shading in Studio.
- Buildings: a tiling material plus a trim sheet per kit (brick-house, panel-block, garage, interior),
  then a separate grime pass (leaks, stains, cracks, posters) with a cause. Every high-repeat piece
  (window, door, balcony, panel) has 3 variants on the same footprint.
- PBR: colour maps hold no baked light, non-metal colours stay within 30-240 sRGB; rust, dirt, paint,
  concrete, brick and wood are metalness 0; roughness carries wear, wet streaks and grime near the
  player. A script checks albedo range and that a flat normal-map area is near (128,128,255).
- Texel density about 128 px per stud on the world (64 allowed on ground), 2-4x that on first-person
  weapons and hands; variation within one asset under 25%.
- Tints come from SurfaceAppearance.Color on a near-white map, not from new textures. Atlas only
  things seen together, never one map-wide atlas.
- Foliage: geometry trunks and branches with leaf cards cut tight to the leaf shape (the ban on
  cards on their own still holds); wind runs on clients, bones in tree and bush rigs, off beyond
  about 150 studs.
- Gate: a Studio screenshot under the game's lighting at 5, 25 and 100 studs; reject anything that
  reads flat (no bevel highlight, no roughness variation) or tiled (a repeat visible in one screen).

### Blender build quality (2026-12-17, after the first log house "looked poorly built")
- Before building any visible model, read the pack sheet "SHEET: BLENDER BUILD QUALITY" (and the
  item's own sheet, e.g. "SHEET: LOG TERRACE HOUSE"). Its tests are part of the gate above.
- Never judge or show a model from a Workbench, Solid or grey-background render. Proof is a lit
  Cycles/EEVEE render with real materials from fixed cameras, beside the reference photo.
- No flat colour, no raw primitive, no mirrored copies, no carving reduced to a zigzag.
- Test piece first: one representative piece with full materials and wear, then STOP for the owner.
- A separate reviewer subagent that never saw the builder's notes scores the renders against the
  reference; the builder can't pass its own work.
- Textures: CC0 photo-scanned materials from Poly Haven and ambientCG are allowed (owner's yes,
  2026-12-17), each listed in docs/CREDITS.md; procedural Blender materials baked to images where
  no scan fits. Never Textures.com or any licence that bans redistribution (the repo is public).

### Audio
- New sound uses the Audio API (AudioPlayer, AudioEmitter, AudioListener, Wire). No new Sound
  instances in gameplay code; the existing beds stay until a job moves them.
- Every emitter sets its own distance curve. Bus tree: gameplay-critical (shots, footsteps, creature
  and enemy tells), ambience, music, UI; ambience and music duck under gameplay-critical.
- Each gun has close, mid and far versions (heard to about 100, 500 and 1,000+ studs; the far one
  low-passed to the boom), separate indoor and outdoor tails, and a delay of distance / 1,130 s
  beyond 150 studs. Bullets passing close play a crack or a whizz.
- Every repeated one-shot has at least 3 variants, pitch within 5%, volume within 10%, and never the
  same variant twice in a row.
- Footsteps fire from FootStep markers in the walk and run clips, pick a bank by FloorMaterial (every
  floor in the map has one), and get louder from crouch to walk to sprint, so other players hear it.
- No playable area is ever fully silent: a bed plus at least one distant sound. Loops in one zone
  have different lengths so they never repeat together. No music during a run.
- Every enemy and creature has its own idle, alerted and attacking sounds, and every attack windup
  has a sound. Behind a wall, sound is low-passed (more for concrete and stone than wood).
- Client budget: at most 24 gunshot voices at once (start), quietest culled. Audio preloads per
  zone, never the whole library at join. Uploads 48 kHz or lower.

### VFX and lighting
- Bursts use Emit(n) with the emitter disabled: at most 30 particles per emitter and 4 emitters per
  effect (start). No continuous emitter over Rate 100. At most 30 emitters active in view; emitters
  off beyond 150 studs.
- Impact and muzzle particles live 0.05-0.6 s, smoke up to 3 s, nothing over 5 s. VFX textures 512
  or smaller (flipbooks up to 1024), shared between effects. Effects and their parts are pooled.
- Muzzle flash light: one PointLight per gun, Range 16 or less, no shadows, on for 0.05 s or less.
  No flash repeats more than 3 times a second over 20% or more of the screen.
- Every visual effect (tracers, impacts, muzzle flashes, casings) is made on clients from a message;
  the server never creates purely visual instances. Tracers are Beams; melee swings are Trails of
  0.1-0.3 s. At most 30 Highlights at once, reused, never made and destroyed per frame.
- Restraint, as in the references: effects say what happened (a hit, a parry, a posture break), are
  muted to the palette, and never hide the enemy's next tell. Check every effect at the lowest and
  highest quality level; a game setting "Effects: Low / High" halves emit counts.

### Animation
- Each animation loads once per Animator and is cached; never LoadAnimation in an input handler or
  loop. Priorities are set when published, never at runtime: Core base poses, Idle idles, Movement
  locomotion, Action upper-body holds and aim, Action2 fire and swings, Action3 reloads, inspects and
  hit reactions, Action4 stuns and finishers. Same-priority weights add up to 1.
- Fades 0.1-0.2 s; fade 0 only for a viewmodel idle on equip. Wait for Ended, not Stopped, before a
  follow-up that needs a neutral pose.
- Hit, parry, cancel and i-frame windows come from named markers in the clip (HitStart, HitEnd,
  CancelOpen and the like), never from hard-coded waits. Footsteps the same.
- Clips are made in Blender at 30 fps (60 for fast weapon actions). Third-person hands on weapons and
  head look-at use IKControl. Procedural motion writes Motor6D.Transform, never C0 or C1, and skips
  when Animator.EvaluationThrottled is true. Lunges and dodges move the body by code matched to the
  clip, not by animating HumanoidRootPart.
- Weight, as in Deepwoken and TLOU2: every action has anticipation, the action, and a settle; heavy
  things move slower than light ones; nothing snaps.

### Combat feel
- Every attack is data: windup, active, recovery. The hit only lands in the active frames.
- Enemy attacks: windup plus strike 340 ms or more, end pose 170 ms or more, and each one readable
  with the sound off (from the pose) and with the screen off (from the sound). PvP attacks leave the
  defender 200 ms or more from the visible start to the hit.
- Melee hits never use .Touched: the attacking client casts from weapon attachments or a box, the
  server checks distance, one hit per target per swing, and that the swing is still live.
- Input buffer: one action, 150 ms (start), the newest input replaces the buffered one. Light attacks
  cancel into a dodge after the hit; heavies only after the hit.
- Parry beats block: a parry takes no damage and no posture; blocking takes chip and builds posture,
  and the guard breaks at full posture. A missed parry starts a cooldown that a success resets.
- Hit-stop on melee hits slows only the attacker's and victim's clips on clients (50-150 ms by
  damage, start), never the server.
- Every confirmed hit shows, on the attacker's client in the same frame: a hit sound (distinct for
  head and kill) and a reaction on the target (flinch, stagger or impact). A PvP hit also shows a
  hitmarker.
- Camera shake uses a trauma value (shake = trauma squared, decays about 0.5 a second, roll 10
  degrees or less) on the rendered camera only. Settings sliders for shake, head bob and weapon sway
  (0-100%) and a field-of-view setting. Sway, bob and recoil are springs scaled by frame time, so
  they match at 60 and 240 fps.
- Under lag: parry and dodge resolve on the attacker's server timeline with a ping allowance. Every
  "parried but took damage" case is logged as a bug. Test: in a 150 ms ping playtest a parry inside
  the window never takes damage.

### Enemies and creatures
- At most 2 melee enemies attack one player at once (start); the rest hold and circle.
- Awareness has 3 states (unaware, searching, aware), each with its own sound or voice; spotting
  takes 1-2 s in the view cone out of combat; enemies go to the last known position, and give up the
  hunt after a set time (15 s, start).
- Creatures hear more than they see: the noise radius grows with movement speed and is blocked by
  walls; each creature type has a "found you" sound, and silence can mean an ambush.
- New creatures and NPCs: no Humanoid. The server keeps their state as data; clients draw them with
  AnimationController and play their clips. One batched unreliable remote at 10-15 Hz carries their
  moves (each packet under 900 bytes). Creatures exist only near players (on within 250 studs, pooled
  beyond 300). At most 40 active per raid server until a profile says more fit. Paths are recomputed
  only when the target changes or the path is blocked, never every frame. Don't convert existing
  creatures outside a job that asks for it.

### UI, input and code
- Status shows on the body and gear before HUD bars where it can (breath and visor fog, blood on the
  model, an ammo check animation), as in Metro.
- Every action works on keyboard and mouse, touch and gamepad through the Input Action System; the
  whole loop (hub, stash, raid, loot, extract) is playable with each one alone. No action needs hover
  or right-click only. All UI uses Scale and respects safe areas; the HUD can be hidden.
- Remotes: no remote fires every frame; input remotes 20 a second or less; 60 client-to-server calls
  a second in total or less. Send ids and changes, not whole tables; RemoteFunctions only for menus.
  Purely cosmetic messages go on UnreliableRemoteEvent; anything that changes state on RemoteEvent.
- The server owns damage, ammo, loot and inventory; nothing the client says about them is trusted.
  Bullets are raycast in segments with drop (FastCast-style).
- No per-frame work except camera, viewmodel and smoothing; heavy jobs are split to 4 ms or less a
  frame. Every connection belongs to a cleanup object and is disconnected. No print or warn in hot
  paths. Every new system has debug.profilebegin labels.
- Balance numbers (loot rates, raid timer, damage, time to kill, XP) live in Config, never in code.

## Order of work

Do these in order. Each step needs the owner's yes before the next starts.

1. **Finish the sealed upstairs in the suburb house plan.** Run the reach specs in Studio;
   check_reach misses must be 0.
2. **Bring the Suburbs under the frame budget.** All 12 capture spots under 16.7 ms CPU and GPU, and
   the area under 420,000 instances.
3. **One finished vertical slice (owner's call, 2026-12-16).** The Suburbs street around the job-1
   house, finished in look, animations and the full loop (search, one fight, loot, get out), in three
   pieces with a stop after each, inside step 2's frame budget. Nothing copied elsewhere until approved.
4. **Building fronts, then plants.** Fronts with real depth (recessed windows with sills and frames,
   parapets, drainpipes, signs), starting from one approved panel block. Plants placed by cause,
   three size tiers, greens pulled toward the palette. One approved piece of each first.
5. **Weapons in the hand, then melee.** Reload, aim, draw, inspect and recoil clips with
   anticipation and settle; every enemy attack with a clear opening pose, a wind-up of at least
   340 ms and a recovery long enough to punish.

Retention systems (onboarding, the Den hideout, squads, seasons) come after this list unless the
owner says otherwise. When they come, start from the pack's "Quality bar research: replay and
retention" sheet; its design proposals (how death costs, a secure pocket, raid length, parties)
need the owner's yes before any are built.
