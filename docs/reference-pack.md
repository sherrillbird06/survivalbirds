# AFTERGROWTH build-agent reference pack

Dec 12, 2026 · @bob

## How to use this pack

Give the agent the universal rules block and the reference rules, then one prompt below with the \[brackets\] filled in, for one asset or scene per task. Before you send a prompt, save its reference photos from the reference library near the end of this pack into the folder it names, and write that path on the prompt's REFERENCE line. Each prompt explains to the agent what to build, why each rule exists and how it will be judged.

For any item that has a spec sheet (Spec sheets section, below the Self-review gate), paste the scale rules and that item's sheet under the prompt. The sheet's numbers are the standard the build is checked against.

## Universal rules block

Paste this at the top of every task, unchanged. It carries your standing rules so a fresh session can't miss them.

```text
You are building for AFTERGROWTH, a Roblox open-world survival extraction shooter: Metro Exodus meets The Last of Us. A quiet, overgrown, hazy world you walk through with no HUD, and tight, heavy, readable fights when a weapon comes out.

SETTING: a post-Soviet city in Russia or Ukraine. Housing is panel apartment blocks (Khrushchevkas) and wooden houses at the edges; cars are Ladas, Volgas, UAZ vans and ZIL trucks; signs are in Cyrillic; gear and guns are Soviet. Nothing American: no clapboard houses, yellow cabs, pickups or US brands.

READ FIRST, every session: docs/PROJECT_NOTES.md, docs/STYLE.md, docs/ART_DIRECTION.md, docs/RIG_PROPORTIONS.md, and the spec this task names.

STANDING RULES (the owner's; never break them):
- Blocky R15 avatars, 5.1 studs tall. No 3D layered clothing: clothing is flat PBR on the body parts, plus rigid gear.
- Everything is modelled by Blender 5.2 python scripts in assets/blender/scripts. No Creator Store models (catalog hair is the only exception).
- No brick or low-poly houses. No flat alpha-card plants on their own. No green camo paint. No decal that reads as a flat sticker. No plants growing where nothing could root.
- Fix problems with real geometry, not cosmetic tricks.
- Never publish the game and never spend Robux.
- Be honest. If a pass test fails, say which one and why. Don't show the owner unfinished work.
- The benchmark street in Flooded Downtown is the quality bar. Nothing ships below it.

HOW TO WORK:
- Reference first: before you build anything, name the saved reference file (docs/references/...) and the one thing you copy from it. If no reference is saved, stop and ask the owner. Never start from a written description alone.
- One piece first: build ONE house, plant, prop, outfit, mask or creature and show it as a single sheet, reference on the left and your capture on the right, same angle. Do not copy it across the map or build variants until the owner says yes to that sheet. Rolling out unapproved work is what wasted the last four house passes.
- One asset or one scene per task. Never "fill an area".
- If two repo docs disagree, stop and ask which one is current. Do not pick one yourself.
- If the owner pastes a STOP correction, follow it exactly before anything else.
- Variation is required: every repeated thing varies in size (at least 3 tiers), rotation, tint (SurfaceAppearance.Color) and wear.
- Before you report, render or capture the result from the fixed cameras in this task, put it next to the named reference image, and run the self-review gate, including the guideline check.
- Roblox limits: 20,000 triangles per mesh. Texture maps 1024 max; size them to the object (256 for a 5x5-stud face, 512 for 10x10, 1024 for 20x20). One UV set inside 0-1. OpenGL tangent-space normal maps only. Metalness 0 or 1. No lighting baked into albedo. Upload PNG maps directly; FBX-embedded textures come out too dark.
- Performance: copies share one MeshId and one SurfaceAppearance (import once, duplicate in Studio; the importer does not deduplicate). RenderFidelity Automatic. CollisionFidelity Box for small props. CanCollide, CanTouch and CanQuery off when not needed. CastShadow off on small or flat parts.
- Keep data contract tags (LootCrate, Zone, CoverObject, GlassPane, QuestInteract and the rest) on anything you rebuild.

BANNED OUTPUT (the owner has already rejected all of these):
plants evenly spaced at one size; toy-bright saturated green; flat facades with a printed window grid; clean bright interiors with block furniture; flat-slab ground; white flower sprites; logs lying across roads; fences that don't meet; animals that look like Lego; floating text in the world; grass decals on building walls; American houses, cars or signs.
```

## Scenes and map layout

```text
TASK: Author one hand-built scene: [scene name] at [world position / district], on the route from [start] to [end].

WHAT A SCENE IS: a 40-80 stud diorama built around one event that already happened (a "frozen story"). The player arrives after it and should be able to read what happened from the space alone, with no text. Twenty scenes like this matter more than another square kilometre of generated map, because players remember places, not coverage.

STORY: [1-2 sentences: what happened, when, who was here]. Example: "A Militia checkpoint was overrun by an Ashjaw pack two days ago. The survivors fled north and left a radio on."

REFERENCE: [file in docs/references/...]. Copy only [one thing, e.g. the depth layering]. Do not copy its colours or objects one to one.

BUILD (each rule has its reason):
- Decide the story before you place anything. Every prop must answer "why is this here?" in one line. Props with no reason are filler, and filler is what makes the current map read as generated.
- One focal point that tells the story, readable from the route at 30 studs, so the player notices the scene while moving.
- At least 12 story props: belongings, barricades, vehicles, notes, stashes. Signs of recent people make the world feel lived in instead of empty.
- One relic that exists nowhere else in the game. Unique finds reward exploring; repeated collectibles don't.
- Hero props (anything distinctive) appear once per area. A distinctive object looks fake the moment it repeats.
- Place growth and damage by cause: where water pools, where sun reaches, where soil collects, what broke and how. Leave ground bare where nothing would grow. Random plants and random damage read as fake.
- Keep a landmark (tower, crane, church) visible from the scene's entry, so the player always has a pull onward.
- Three depth layers from camera A: something close (a fence, a branch), the story in the middle, a landmark in haze behind. Layers are what make a still frame look rich.
- Light marks the way out: a lit doorway or a sunbeam on the exit.
- Loot and cover go where the story says (ammo by the guard post), tagged LootCrate and CoverObject, so the gameplay agrees with the story.
- No gore: show loss through belongings and abandoned things.
- Footprint [40-80] studs. Keep the existing road and data-contract tags.

CAPTURE: camera A (route approach, eye height 5 studs, 30 studs out), camera B (inside, facing the focal point), camera C (leaving, looking back). Each at 13:00 clear and at dusk, placed next to the benchmark street capture.

PASS TEST:
- A stranger can say what happened from camera B alone.
- No 10x10-stud patch of ground is one flat colour.
- No prop repeats more than 3 times; no hero prop repeats.
- Frame time at camera B is within 1 ms of the area mean.

REPORT: the prop list with a one-line reason each, the captures, and every pass test result.
```

## Buildings and modular kits

```text
TASK: Rebuild the facade kit for [building type: e.g. 4-storey city walk-up / hospital wing / office tower] and use it on [N] buildings in [district].

WHY: the city buildings today are flat walls with a printed window grid. That is what reads as "low-poly". A building reads as real when its surface has depth (recesses, ledges, sills that cast shadows) and when neighbouring buildings differ.

REFERENCE: the benchmark street (Flooded Downtown) for material quality; [reference image] for window depth and roof clutter only.

BUILD IN BLENDER (assets/blender/scripts, one script per kit; each rule has its reason):
- Kit pieces with consistent front-lower-corner pivots on a 5-stud grid, every size a multiple of the smallest piece. Consistent pivots and sizes make pieces snap together with no gaps.
- Pieces: plain wall, wall with window (3 styles), corner, ground-floor shopfront (3 styles), ledge or band course per floor, cornice, parapet with cap, drainpipe run, fire-escape bay. Roof and street-level clutter (AC units, signs, dishes) break the box silhouette.
- Windows recessed [0.3-0.5] studs, sill 0.15 studs proud with a drip edge, frames 0.15-0.25 studs wide. These are the depths that cast visible shadow lines at play distance.
- Glass states: dirty intact, cracked, broken with shards, boarded. Mixed states tell the building's history.
- Behind every window, a real room or an interior card with depth (curtain, shelf, ceiling light), at least 4 variants. Black or flat-colour glass gives the fake away instantly.
- Texture with one square trim sheet (1024 max, about six rows: cornice, sill, frame, panel, pipe, kerb; tiles along one axis; no one-off details because repeats show) plus one tiling wall material. Model trim areas as quad strips and UV them onto trim rows (Smart UV Project, then Follow Active Quads). Don't over-trim, which creates stripes.
- Weathering placed by cause: rain streaks under every sill and ledge, grime at the base and at drainpipe joints, moss on shaded wet faces, cracks running from window corners, soot above broken windows. Damage with a cause looks real; scattered dirt looks like a filter.
- Split each building into child meshes (walls, trims, glass) under one Model so each can carry its own collision and shadow settings. Use invisible simple parts for big collision and Box fidelity for small attached props, to keep physics cheap.
- Banned by the owner: brick-texture houses, low-poly boxes, grass decals on walls.

ASSEMBLE: [N] buildings, each different from its neighbours in at least 3 of: tint, window layout, shopfront, damage state, signage, roof clutter. Keep existing data-contract tags and doorways.

CAPTURE: street level at 30 studs, a 3/4 view at 60 studs, a roofline view. 13:00 clear and dusk, next to the benchmark street.

PASS TEST:
- Every window casts a visible shadow line at 30 studs in the 13:00 capture.
- No two neighbouring buildings share layout and tint.
- No mesh over 20,000 triangles; trim sheet 1024 or smaller; copies share MeshIds.
- The area's instance count does not rise (report before and after).

REPORT: captures, pass test results, triangle counts per piece, instance count before and after.
```

## Foliage and overgrowth

```text
TASK: Redo foliage for [area / scene], replacing the current even scatter.

WHY: today's forests are ferns spaced evenly at one size in toy-bright green on flat ground, and the meadows have white flower sprites that read as stickers. Real overgrowth clusters where water, light and soil allow, leaves bare ground elsewhere, comes in several sizes and ages, and is muted in colour.

REFERENCE: docs/references/2026-12-04-fullness/[image] for density and clustering only; docs/references/2026-12-04-target-look/[image] for colour and haze only.

BUILD (each rule has its reason):
- Plant families: [list, e.g. fern, bramble, tall grass, nettle, ivy, young birch, dead spruce]. Each in 3 size tiers, because one size is the clearest sign of procedural scatter.
- Spend effort on silhouette (leaf size, branch structure, twigs, coverage) before normal maps. Foliage is about 90% silhouette at play distance.
- Trees: 4 live and 4 dead variants per type; mix in trunk-only dead trees, which are cheap and common in real forests; reuse a tree's LOD1 as a bush. Give trunk bases unique detail, because that is eye level.
- Place by cause: along kerbs, cracks, gutters, wall bases, wet low ground and shade. Leave sun-baked paving, roofs and dry lots mostly bare. Old growth smothers newer growth.
- Clusters mix 2-4 species at 3 sizes with clear gaps between them. Dense next to bare is what looks natural; even coverage looks planted.
- Ivy climbs from soil up or hangs from gutters down, follows edges and cracks, is thickest where wet and shaded, single-sided against walls (double-sided doubles the cost). Never a flat picture on a wall.
- One atlas per plant family: 1024 max, padding between elements, the same texel density for all, alpha in the albedo's alpha channel, no lighting baked in (a little AO is fine), mid-grey roughness for waxy leaves.
- Build clumps from a card UV'd over a full clump, duplicated and rotated three times around its axis. Cut UVs tight to the leaves to remove transparent dead space (one fern went from 240 to 144 triangles with a third less transparency). Transparent overdraw costs more than triangles.
- Roblox alpha: SurfaceAppearance AlphaMode Transparency; MeshPart.Transparency 0 for hard cutouts, at least 0.02 for soft edges.
- Colour: tint copies with SurfaceAppearance.Color (free). Pull greens toward dark olive and forest green, keep albedo saturation at or under [45%] HSV, and make 15-25% of plants dry or brown.
- Remove the white flower sprites and anything that reads as a sticker. Plants are geometry, never flat alpha cards alone. No floating leaves or specks in clear weather except directly under trees.
- Ground cover already costs about 3 ms at the densest spot: thin before you add.

CAPTURE: eye height (5 studs) along the route, a 45-degree view at 40 studs, a top-down at 120 studs. Next to the reference and the current version.

PASS TEST:
- The top-down shows clear clusters and gaps, no even grid.
- No single species covers more than 40% of the eye-height capture.
- Foliage albedo at or under the saturation limit.
- Frame time at the densest spot no worse than before; ground-cover cost reported in ms.

REPORT: captures, pass test results, species list with triangle counts, frame time before and after.
```

## Ground, decals and wear

```text
TASK: Ground pass for [scene / street / plaza] at [position].

WHY: players look at the ground constantly, and today's plazas and lots are a clean flat slab with isolated grass tufts on top. STYLE.md layers every material: base, then dirt, cracks and stains, then wet or dull. The ground needs all three layers, placed where their causes would put them.

REFERENCE: the benchmark street for asphalt and kerb quality; [reference image] for litter and rubble density only.

BUILD (each rule has its reason):
- Tiling materials seamless on both axes with no single feature that gives the repeat away, 1024 max; terrain materials as MaterialVariants in MaterialService. Run python tools/check_tiles.py on every new texture.
- Stack dirt, edge wear and rust, each broken up by grunge masks so no layer is uniform. Uniform layers look like a filter, not wear.
- A decal atlas (1024; Color, Normal and Roughness) with at least 6 crack shapes, 4 oil or water stains, 4 leaf-litter patches, 3 soil spills over paving, 3 tyre-rut strips and 3 puddle rims. Put decals on flat quad meshes that share one MeshId per size, because Roblox decals batch poorly and shared meshes batch well. Bake big stains into the base material.
- Every decal changes normal and roughness, not only colour, and sits where its cause would be (oil under a car, never in a field). A colour-only decal is the "sticker" look the owner has banned.
- Wet where water reaches: darker, glossier ground in low spots, gutters, under drips and at puddle edges.
- A soft grime gradient where the ground meets walls, kerbs and tree trunks, so objects sit in the world instead of floating on it.
- Rubble as modelled clusters at wall bases and below broken windows; pebbles only in plant-free spots.

CAPTURE: eye height looking down 30 degrees, a 45-degree view at 40 studs, and the same spot in rain.

PASS TEST:
- No 10x10-stud patch is one flat colour.
- Every decal changes normal and roughness.
- check_tiles.py passes; draw calls reported before and after.

REPORT: captures, pass test results, the decal list, draw calls before and after.
```

## Weapon models and textures

```text
TASK: Model and texture [weapon name] as weapon id [id], replacing [current model].

WHY: players look at their gun more than anything else in a session. It has to read as a real, used object up close: distinct materials, wear where hands touch it, and the most detail where the camera sits.

REFERENCE: [6+ photos, manual pages or replica shots; search exact part names, e.g. "AK dust cover rivets"]. Real dimensions: [overall length, barrel length].

BUILD (assets/blender/scripts/build_weapon_[name].py with weapon_lib.py; each rule has its reason):
- Collect about twice the reference you think you need. Missing reference is the main cause of wrong proportions.
- Block out first (mode geo) and check it against the real length and the existing Grip, Muzzle and Sight positions in Config/WeaponHolds, so animation can start before detail work and old holds still fit.
- Moving parts as separate meshes for Motor6Ds named after the piece: [Magazine, Bolt or Slide, Hammer, charging handle]. Reloads only look real if the parts move.
- Put the densest geometry and texel space on what the camera sees in aim: rear sight, receiver top, grip, charging handle. Detail elsewhere is never seen.
- High-to-low bake with meshes named _high and _low so bake pairs match automatically. Leave grip texture, engraving and serials for the texture stage. If normals look inverted, flip the green channel: Roblox uses OpenGL normals.
- UVs: straighten shells, split cylinders, stack identical shells, pack tightly, because Roblox caps maps at 1024.
- Texture layers: curvature as an overlay at 30-50% to lift edges; AO multiplied into colour; separate bases for polymer, steel, wood and fabric with different roughness; stamped markings and grip texture from alphas; grime in recesses; hand-placed scratches and edge wear on handled parts (slide, safety, pins, mag catch); darker chamber and mag well. This layering is what makes materials read as different at a glance.
- Keep wear subtle enough that the silhouette and focal points still lead.
- Scrap weapons: every part shows where it was salvaged from (pipe couplings, hose clamps, a plank grip on carriage bolts), with weld beads, tape and mismatched finishes.
- Run grade_for_roblox (albedo lift, metalness halved) and upload PNG maps directly; FBX-embedded textures come out too dark.
- One 1024 set (Color, Normal, Roughness, Metalness). Triangles: [under 10k rifle / under 5k pistol]; never over 20,000 per mesh.
- Export the manifest with every attachment point: Grip, Muzzle, Sight, Foregrip, SlingFront, SlingRear, Eject, MagWell.

CAPTURE: Blender previews (side, 3/4, top); in Studio: in hand, in aim view, on the ground, slung, at 13:00 clear and dusk.

PASS TEST:
- Length within 2% of the target; attachment points match the old holds.
- Wood, steel, polymer and fabric read as different materials in the in-hand capture.
- No lighting baked into albedo; normals look correct in Studio.

REPORT: captures, pass test results, triangle count, texture sizes.
```

## Weapon animation

```text
TASK: Animate [clip name] for [weapon id], first and third person.

WHY: crisp gun handling comes from timing, weight and keeping the middle of the screen clear. Stiff clips feel cheap; floaty clips feel unresponsive. Other players also see your third-person pose, so it has to read from a distance.

REFERENCE: [video or game clip]. Copy only [one thing, e.g. the overshoot on mag insert].

TARGET LENGTH (starting points; tune by feel): raise 0.5-0.7 s, fire allowed from about 70%; lower 0.4-0.5 s; recoil per shot 0.08-0.15 s, kick in 2 frames and settle in the rest; rifle tactical reload 1.8-2.4 s; rifle empty reload 2.4-3.0 s (adds bolt release); pistol reload 1.4-1.8 s; ADS in or out 0.2-0.3 s, sight centred on the last frame; inspect 3-5 s. This clip: [target].

BUILD (Blender clip to assets/animations/[clip].json, then build_clips.luau into Config/Clips; each rule has its reason):
- Frame 1 is the rest pose and playback starts on frame 2, so blending in never pops.
- Gun parented to the right hand; the left hand follows by IK. Swap only for clips where the left hand drives (mag out, mag in). This keeps the gun stable on screen.
- Keep the centre of the screen clear in idle, walk and fire. Reloads may dip into it but leave fast. The player aims through that space.
- Set the aim pose against the real in-game camera FOV, not Blender's default, or the sight won't line up in game.
- Weight comes from anticipation, overshoot and settle: recoil kicks back fast, overshoots past rest and settles in 2-3 small moves; a mag pushes in, bounces slightly, then the hand leaves.
- Animate the moving parts on their Motor6Ds (Magazine, Bolt, Slide, Hammer), not just the hands.
- A marker on every contact: [MagOut, MagIn, BoltBack, BoltRelease, SlideLock, ShellEject]. Sound and effects hang on these, so they must land on the visible contact frame.
- Third person: the pose in Config/WeaponHolds reads clearly in silhouette from 30 studs.

CAPTURE: in-game first person at full speed and at 25%; third person from 10 and 30 studs.

PASS TEST:
- No pop when blended from idle or back.
- Each marker lands on its contact frame (check at 25%).
- Crosshair area clear in idle, walk and fire.
- Hands never pass through the gun.
- Third-person pose reads from 30 studs.

REPORT: clip length, marker list with frame numbers, captures, pass test results.
```

## Melee, guard and enemy attack timing

```text
TASK: Author and tune [attack name] for [creature, NPC or weapon].

WHY: a fight feels fair when every attack has a readable wind-up, a short live window and a recovery the player can punish. Players react in about 240 ms, so anything faster than that is luck, not skill. The game has no HUD, so the body must announce the attack.

CURRENT VALUES: parry window 0.22 s, parry cooldown 0.6 s, parry stun 1.1 s, plus posture. [Say if this task may change them.]

REFERENCE: [clip]. Copy only [the tell, e.g. the shoulder drop before the lunge].

BUILD (each rule has its reason):
- Three phases with markers WindupStart, HitStart, HitEnd, RecoverEnd, so code and animation agree on timing.
- Wind-up plus attack at least 340 ms; live hitbox only 2-4 frames (about 33-67 ms); recovery at least 170 ms, or at least 240 ms when the pause is meant as bait. Long hitboxes feel like getting hit by nothing.
- The wind-up pose is distinct in silhouette from every other attack this enemy has, exaggerated, with a sound on WindupStart. If the player can't tell which attack is coming from the pose, it is unfair.
- State the defence: parryable, blockable or dodge-only, and how much posture it deals. Blocking fills posture; a full bar breaks guard and opens a punish. Unblockable attacks need an even clearer tell.
- Player attacks only: allow a feint (cancel during wind-up) at a posture or stamina cost, so parrying stays a read, not a reflex.
- Melee hits and takedowns play matched attacker and defender clips, started only when distance, facing and space allow. Matched pairs are what make melee look authored rather than two models overlapping.
- Light and heavy hit reactions on the target, so the player always knows a hit landed.
- No gore: impact comes from animation, sound, camera shake and dust.

CAPTURE: side view at full speed and at 25% with hitbox debug drawn; one video of a tester fighting it 5 times.

PASS TEST:
- A tester names the attack from its wind-up pose alone.
- A tester parries or dodges it at least 3 of 5 tries after two practice tries.
- The hitbox is live only between HitStart and HitEnd.

REPORT: measured ms for each phase, the defence rules, captures, pass test results.
```

## Characters and clothing

```text
TASK: Build outfit [name] for faction [Scavenger / Ex-military / Cultist / Survivor].

WHY: today's outfits read as flat colour blocks with no main garment, and factions can't be told apart at range. The approach is already settled in the wearables spec: tops and bottoms are PBR maps on the R15 body parts, baked from garments modelled in 3D, and gear is rigid baked 3D pieces, one mesh per body part. Outfits should be recognisable by garment shape, construction and layering, not by accessories or symbols. The setting is a post-Soviet city in Russia or Ukraine, so clothing is Soviet and post-Soviet: telogreikas, greatcoats, ushankas, afghankas, work coats.

REFERENCE: [2-3 images saved in docs/references/clothing/, chosen from the Clothing rows of the reference library]. From Deepwoken's outfits take only the construction principle [e.g. one long asymmetric outer garment over a fitted under-layer]. Never copy its designs, colours or combinations.

BUILD (each rule has its reason):
- One main garment: [name it, e.g. oversized greatcoat, long quilted telogreika, hooded cult robe]. Everything else supports it. If the main garment can't be named from 20 studs, the outfit fails.
- Silhouette from rigid shells per body part (exaggerated collar, structured shoulders, coat skirt, long or asymmetric hem, oversized cuffs), within 0.1-0.15 studs of bulk per side. On a blocky avatar, silhouette only changes through shells.
- Supporting layers, each with a purpose: [undershirt, vest, belt, harness...]. No clutter.
- Model the garment in Blender and bake Color, Normal, Roughness (1024) onto the R15 body-part UV layout, applied as SurfaceAppearance per body part. Simplified folds that show weight, not wrinkles everywhere: the garment shape stays the main feature.
- At least 3 materials (canvas, leather, wool, knit) that differ in roughness and surface pattern, not only colour. Never a flat-coloured shirt, even in black.
- Seams, panels, stitching and repairs at real construction lines (shoulder seam, side seam, pocket edges, elbow patches). Scattered detail reads as noise.
- Wear where bodies wear clothes: elbows, knees, cuffs, hems, under straps, pocket edges; dirt and damp at the hem.
- Faction by shape: Scavengers asymmetric and salvaged; Ex-military structured and worn, Soviet issue, not modern operator kit; Cultists in robes (the owner's decision), in the spirit of The Last of Us Part II's Seraphites: a plain, hooded, ankle-length robe or coat of dark undyed cloth, belted with rope, worn the same way by every member so the group reads as one at range, with the bone masks the game already gives them. Grounded and handmade from salvaged cloth, never fantasy or medieval: no trims, embroidery, armour or capes. Never copy the Seraphites' scars, symbols or exact colours. Survivors in everyday clothes layered for weather.
- Palette only from ART_DIRECTION (charcoal, faded black, dirty grey, dark olive, forest green, faded navy, burgundy, weathered brown, dusty beige, muted tan, rusted metal); saturation under [45%]; no green camo.
- Bake fabric pale and neutral on parts named Cloth so SurfaceAppearance.Color can make colourways for free; metal and leather on separate untinted Trim parts.

CAPTURE: front, side, back and 3/4 at 5 and 20 studs, 13:00 and dusk; one clip of crouch, sprint, aim and a melee swing.

PASS TEST:
- A viewer names the main garment and the faction from the 20-stud capture.
- The three materials read as different at 5 studs.
- No clipping in the movement clip; a robe's hem doesn't pass through the legs when sprinting.

REPORT: captures, pass test results, triangle and texture counts.
```

### Wardrobe and gear: civilian, military and tactical

```text
TASK: Build [one wardrobe item or one gear piece], from the clothing and tactical rows of the reference library, as a piece players can wear and factions can spawn in.

WHY: players and every faction need believable everyday clothes and real kit, not only faction outfits. The setting is a post-Soviet city in Russia or Ukraine, so clothing is what people there actually wore: tracksuits, quilted work jackets, sheepskin coats, ushankas and felt boots, and military kit from Soviet issue (afghanka, Gorka suit, telnyashka, 6B3 vest, canvas chest rig, SSh-68 helmet) up to rare modern plate vests. Mil-sim games on Roblox, Blackhawk Rescue Mission 5 above all, show that a few well-made slots mixing freely give players far more looks than many one-off outfits.

REFERENCE: [2-3 images in docs/references/clothing/ or docs/references/gear/, from the named row]. Copy only what the row's "Copy only" column says. Roblox game screenshots show how gear reads on a blocky avatar; never copy their models or textures.

BUILD (each rule has its reason):
- Slots, so pieces mix freely: Head (hat or helmet), Face (mask, already built), Top, Bottom, Boots, Vest or rig, Pack. Every piece fits every other piece without clipping. Mixing is how players make the look their own.
- Tops and bottoms are flat PBR on the R15 body parts, baked from garments modelled in 3D, as in the outfit prompt. Vests, rigs, helmets, packs and boots are rigid baked 3D pieces, one mesh per body part, within 0.1-0.25 studs of bulk per side.
- Tiers by look, so a player reads danger at a glance: civilian (no armour), old military (6B3, lifchik, SSh-68), rare modern (6B45-style plate vest). Gear stats stay as Config defines them; if a new piece needs a stat, report it and don't invent one.
- Who wears what: players start in civilian clothes and find the rest; Survivors wear civilian clothes; Scavengers mix civilian clothes with scavenged rigs; Ex-military wear Soviet issue, worn and mismatched; Cultists keep their robes and may carry a rig under them; modern plate vests are rare loot only.
- No camo patterns (the owner's ban): uniforms and gear in plain khaki, olive, grey or faded black from the ART_DIRECTION palette, worn and dirtied.
- No real brand logos on tracksuits or gear. Three stripes become plain piping.
- Gear tells a story: worn webbing edges, mismatched pouches, a repaired strap, a dented helmet with chipped paint, dust in the folds.
- Bake pale on parts named Cloth so SurfaceAppearance.Color gives colourways; metal and plates on untinted Trim parts.

CAPTURE: the piece alone at 5 studs; worn with a civilian top and with a military top; at 20 and 30 studs at 13:00 and dusk; a sprint and crouch clip.

PASS TEST:
- A viewer names the piece and its tier (civilian, old military, modern) from the 20-stud capture.
- No clipping with any other slot's pieces in the movement clip.
- Nothing in the capture reads as American, branded or camouflaged.

REPORT: captures, slot, tier, triangle and texture counts, any stat the piece needs, pass test results.
```

## Faces and masks

```text
TASK: Build mask [name], rarity [tier], type [cloth / balaclava / half-face respirator / dust mask / gas mask / hockey-style / salvage].

WHY: masks are a key cosmetic category and part of each character's identity. They should look like designed gear made by people in this world, some manufactured, some handmade from salvage, and fit the blocky 1.20-stud head exactly. Faces come from the player's avatar, so a mask must sit on the face, not inside the head.

REFERENCE: [images]. Copy only [e.g. the twin side filters and the rubber hood shape].

BUILD (assets/blender/scripts/build_masks.py, then scripts/studio/import_masks.luau; each rule has its reason):
- Fit: facepiece 1.25-1.35 studs wide and 0.9-1.1 tall; eye lenses about 0.10 above the head's centre with fronts about 0.66 in front of it (the face is at 0.60); filters 0.5-0.7 below the centre and not deep into the chest. These numbers come from RIG_PROPORTIONS and stop the head poking through.
- Recognisable by shape at 15 studs. Not every mask is military; each type needs its own outline.
- Every part looks like it works: filters with threads where they screw on, straps around the head to a buckle, rivets, wire and tape on handmade masks. The game has no HUD, so gear must explain itself.
- Materials with their own roughness: dull, slightly soft rubber; smooth, faintly reflective lens glass; metal fittings; fabric straps. Different roughness is what tells materials apart.
- Wear: scuffed edges, grime round lens rims (not across the centre, which would block the view), dust in recesses.
- One mesh, 1024 maps, under [4k] triangles.
- If this mask has a first-person visor overlay, match its frame to the lens shape.

CAPTURE: on the avatar, front, side and 3/4 at 3 and 15 studs; the first-person overlay if any.

PASS TEST:
- No part of the head shows through the facepiece; nothing sinks into the chest.
- The mask type is recognisable at 15 studs.
- Rubber, glass and metal read as different materials.

REPORT: captures, pass test results, triangle count.
```

## Creatures

```text
TASK: Polish [creature name] ([Id]) and fix these clips: [list from DESIGN_AGENT_PROMPT section 6]. The changelog says every clip the code calls now exists, including the Shellback's Dazed loop, so this is a polish pass, not filling gaps. If you find a clip missing, report it before building anything.

WHY: the game has no HUD, so creatures must telegraph attacks and show their weak points and counterplay with their bodies. All seven models exist in assets/roblox/Creatures with LOD meshes (the Ashjaw is about 9.7k, 4.8k and 2.1k triangles); the job is to bring them to the benchmark bar and make every clip read well.

REFERENCE: [images or clips saved in docs/references/creatures/, from this creature's row in the reference library]. Copy only [e.g. how a crab braces before it charges].

BUILD (each rule has its reason):
- Silhouette per role, distinct from the other six at 30 studs: Ashjaw low and wolf-like in a pack; Longshank tall and thin; Shellback wide with an armoured front and glowing back; Gloamcrawler low and spider-like; Delver pale and eyeless; Skyharrow huge and winged; Siltmaw a giant catfish, mostly underwater. Players must identify the threat before it reaches them.
- Organic materials, not toy-like: layered chitin, wet hide, scar tissue and dust; slight asymmetry; no smooth blobby primitives or bright saturated skin. The owner has rejected anything that looks like Lego.
- Every attack: wind-up 0.3-0.6 s, readable from 30 studs, at least 340 ms before the hit lands, with markers WindupStart, HitStart, HitEnd, RecoverEnd. The pose must agree with the parry or dodge tell the code shows. Bites and lunges are parryable; the Shellback slam is not, so its tell must be the clearest.
- Weak points visible from the angle the player needs: Shellback back sacs glow at about (0, 0.9, 2.1) from the root, 2.4 x 1.4 x 1.6; its front plate at about (0, 0.65, -2.2), 5.4 x 2.8 x 1.4. Hitboxes follow these positions, so keep them or report new ones.
- Counterplay in the body: Gloamcrawler cringes from flashlight beams; dazed Shellback reels, turned, back open, for 3 s; Longshank freezes when looked at and breaks off a lunge when shot.
- Rig: root at the origin, at most 4 bone influences per vertex; clips baked to Shared/Animations/[CreatureId] with names exactly as CreatureAnimator calls them.
- LODs near 100%, 50% and 20% of the triangles, keeping the silhouette at each step.
- Deaths are falls and collapses with weight and dust; no blood.

SILTMAW ONLY (the owner picked a giant wels catfish on 2026-12-13; this is a rebuild of its look, not its behaviour):
- Keep: 44 studs long, a hazard that can't be hurt, its patrol 8 studs deep, the rear-up and the bite for 40 every 2.5 s, all eight clip names (Idle, Walk, Run, AttackBite, Emerge, Dive, HitReact, DeathSide), LODs near 4.9k, 2.5k and 1.1k triangles.
- Body: a long body that tapers and flattens sideways toward the tail, with a long low fin underneath running to the tail and only a tiny fin on the back. Small rounded side fins held close to the body.
- Head: broad and flat, about a fifth of the body length. A very wide mouth that gapes in Emerge and AttackBite, lined with bands of short teeth, not fangs. Two long whip barbels on the upper jaw, about a third of the body long, and four short ones under the chin. Small dull milky eyes set wide on top of the head.
- Skin: smooth and scaleless, dark olive and brown mottling on the back fading to pale grey underneath, a wet sheen (low roughness on the back), old scars, and rusted hooks and fishing line caught in the lip. That story says people have fished for it and lost.
- Warning before it attacks, readable from 30 studs with no HUD: its broad back rolls at the surface, a V-shaped wake runs ahead of it, and the long barbels trail on the water. This replaces the old bony ridge as the tell.
- Barbels need to move: add up to 2 bones per long barbel only if the rig allows; report the new bone count before you change it.
- Stay clear of Metro Exodus's Tsar Fish: no leg-like fins, no slit reptile eyes, no armoured or crocodile skin, no fight to kill it, no cult that worships it, and never the name "Tsar". Copy only the real wels catfish.

CAPTURE: each clip from the side at 10 studs and from the player's view at 30 studs, full speed and 25%; LOD0, LOD1 and LOD2 side by side. For the Siltmaw, also the surface warning from the bank at 30 studs at 13:00 and dusk, next to a wels catfish photo.

PASS TEST:
- Every clip the code calls exists and plays by name.
- A tester names each attack from its wind-up at 30 studs.
- Weak points are visible from the angle needed to hit them.
- Siltmaw: a tester calls it a giant catfish from the side capture, and nobody who knows Metro Exodus calls it the Tsar Fish.

REPORT: clip list with lengths and markers, triangle counts per LOD, captures, pass test results.
```

## Lighting, atmosphere and interiors

```text
TASK: Light [room / street / area] at [time of day] to match the target-look shot.

WHY: the sky presets in Config/Sky.luau (Future lighting; blue nights, pink dawn, warm haze, overcast midday, amber evening) already work. The gap is how light meets the world: interiors are bright, clean boxes, objects don't sit on the ground, and nothing in the light tells the player where to go.

REFERENCE: docs/references target-look 1-amber-street-taxi. Copy only [e.g. the haze layering between near and far buildings].

BUILD (each rule has its reason):
- Keep the Sky.luau presets. Change Atmosphere only within Density 0-0.35, Offset 0-1, Haze 1-2.8 (Glare needs Haze above 0; Decay needs both) and report the values. Near objects crisp, far ones fading into the warm colour, so the eye reads depth layers.
- Light shows the way: one brighter opening, lit doorway or sunlit clearing marks the way onward, and loot sits where the light lands.
- Interiors lit through their openings: place SurfaceLights or SpotLights just outside windows, doors and roof holes, angled in. No central lamp unless the scene has a lamp. Light from outside is what makes rooms feel abandoned and real.
- Light through damage: shafts through broken roofs and windows onto growth inside; plants grow where that light lands.
- A painted shadow (soft dark decal or vertex colour) at the base of every wall, tree and large prop, so objects sit in the world even where real shadows are off for performance.
- Light Range as small as works; Shadows on only for [list]. Lights and shadows are expensive.
- Night: dark but readable. Silhouettes against a blue sky, pools of light from fires and lamps, the flashlight doing real work.
- Wet areas darker and smoother; dusty areas rougher.
- No floating particles without a visible cause (dust only in light shafts, embers only by fires, rain only in rain). Specks around the camera in clear weather are banned.

CAPTURE: this area's fixed camera spots at 07:00, 13:00, 19:00 and 01:00; one shot inside each room.

PASS TEST:
- A viewer can point to the way onward in every capture.
- Every room is lit through its openings; no flat grey interiors.
- Props and trees look grounded at the base.
- Frame time for the area still under budget (report ms).

REPORT: Atmosphere values, light list, captures, pass test results, frame time.
```

## Performance budget (add to every task)

```text
PERFORMANCE BUDGET (applies to every task; read before you build):

WHY: quality only counts if it runs, and most Roblox players are on phones and low-end PCs. The 2026-12-11 measurements already show the Suburbs at 15.83 ms CPU mean with heavy spots over 16.7 ms, the Suburbs at 701,898 instances and the SouthEast at 857,280 against a 420,000 cap. Ground cover alone costs about 3 ms at the densest spot. Every change must leave these numbers the same or better.

RULES (each with its reason):
- Frame time 16.7 ms (60 fps) at the heaviest spot; aim for the static world under 11 ms so players, creatures and effects fit on top.
- Under 420k instances per area. Merge small static parts; fewer, larger MeshParts beat many small Parts.
- Copies batch into one draw call only when they share the same MeshId and SurfaceAppearance. The importer does not deduplicate: import once, then duplicate in Studio.
- 20,000 triangles max per mesh; small props a few hundred to 2k; RenderFidelity Automatic.
- Texture memory scales with pixels: 256 for a 5x5-stud surface, 512 for 10x10, 1024 only for 20x20 or hero items.
- CollisionFidelity Box for small props; invisible simple parts for big meshes; CanCollide, CanTouch and CanQuery off where not needed. Physics cost is invisible but real.
- CastShadow off on small, flat or distant parts; small light ranges; light shadows off unless needed.
- Stacked transparent cards cause overdraw, which costs more than triangles: trim the transparent area of foliage. Decals batch poorly.
- Model.LevelOfDetail set for streaming; creatures use LOD0, LOD1 and LOD2.
- Check each area on a low-end phone or Studio device emulation at graphics level 1-3; the scene must still read when detail drops.

REPORT WITH EVERY CHANGE:
- Triangles per mesh and texture sizes per asset.
- Unique MeshIds and SurfaceAppearances added; confirm copies share them.
- Instance count for the area before and after.
- Frame time CPU/GPU at the heaviest spot before and after.
- Collision, CastShadow and light settings used.
If any number goes over budget, stop and say what you would cut.
```

## Retention systems

These prompts build what brings players back. Send them in this order, one per task: first five minutes, analytics, squads, seasons and wipes, the Den, weekly rotation, mastery. The first two use content that already exists; the rest wait until the starter route meets the benchmark bar. The review explains why each one matters.

### First five minutes

```text
TASK: Build the first-time player path, from joining to a second raid, so a new player reaches a tense fight and a good find inside 5 minutes.

WHY: Roblox recommends games largely on how many new players come back the next day, and its own guidance is to get players to the fun within about 5 minutes. Today a new player sees the main menu, a full character creator and then the Undercroft, with TUTORIAL showing "SOON". Nothing guarantees a fight or a find early, and the game has no HUD to point the way.

REFERENCE: docs/references/places/ for the starter route; the benchmark street for quality.

BUILD (each rule has its reason):
- Only for players with no saved profile (DataService). Returning players keep CONTINUE.
- 0:00 menu: PLAY is the only lit option for a new player. Every extra choice before the fun costs players.
- 0:20 look: offer the four one-click looks and a Randomise, with one line saying the wardrobe in any safehouse changes it later. The full creator stays one tap away. A long creator before any play loses people.
- 0:45 the Undercroft: a guide NPC by the stairs hands over a pistol, a worn mask and two filters, and says in one spoken line where to go. Put the guide in the player's way so they can't miss them. Speech has captions; nothing else appears on screen.
- 1:30 the starter route: one short, authored route out of Haven in clean air. Light marks the way: a lit gap, a sunbeam on the exit, a landmark ahead. No markers or arrows.
- 2:30 the first fight: a scripted, beatable encounter on the route (one Ashjaw, or two Scavengers who lose their nerve) that teaches aim and cover. It must be winnable with the starting pistol by a new player on a phone.
- 3:30 the first find: a lit crate past the fight with a guaranteed good roll (one better weapon or a rare mask). An early win makes the next raid feel worth it.
- 4:30 the way back: a gate to the Undercroft within 60 seconds' walk. Back inside, the guide points to the trader and the stash in one line each.
- 5:00 the next goal: one quest giver offers a short quest that sends the player back out. Leave every new player with a clear next thing to do.
- New players join normal servers, never a separate tutorial server, so friends can play together.
- Log each step with AnalyticsService:LogOnboardingFunnelStepEvent(player, step, name) from the server: 1 Menu, 2 Look chosen, 3 Undercroft, 4 Starter route, 5 First fight won, 6 First find, 7 Back in Undercroft, 8 Quest taken, 9 Second raid.
- PvP rules stay as they are: a new player on the starter route is in normal PvP space. If testing shows new players are killed by other players there, report it; don't add protection without the owner's yes.

CAPTURE: a screen recording of a new account from join to step 9 on PC and on a phone emulator, with a timer on screen.

PASS TEST:
- Step 5 is reached in under 3 minutes and step 6 in under 4, on both devices.
- A tester who has never played reaches step 9 without help and without asking where to go.
- No HUD element appears apart from speech captions.

REPORT: step times on both devices, anything a tester got stuck on, captures, pass test results.
```

### Analytics and return rates

```text
TASK: Add the analytics events the owner needs to judge retention, and nothing that sends personal data.

WHY: Creator Analytics shows how many new players return on day 1, day 7 and day 30. Those numbers only explain themselves if the game also logs where players drop off and what they do.

BUILD (each rule has its reason):
- Server-only events through AnalyticsService (funnel, economy and custom events). Never from the client, which can lie.
- Onboarding funnel: the 9 steps in the first-five-minutes task.
- Raid funnel each session: deployed, first fight, first find, extracted or died, back in the Undercroft. This shows whether raids end in a win often enough.
- Economy events for scrip in and out (quests, trader sales, crafting, Den upgrades), so the owner can see if the economy inflates.
- Custom events: deaths by cause (player, creature id, NPC faction, radiation, Siltmaw), squad size per raid, Den level, season week.
- Keep within Roblox's event limits; log counts, not every frame.
- No names, chat or anything typed by players in any event.

PASS TEST:
- Each event appears in the Analytics dashboard of the private test place after one play session.
- No event fires from the client.

REPORT: the event list with where each fires, and a screenshot of the dashboard showing them.
```

### Squads and private servers

```text
TASK: Replace the "SOON" on JOIN SQUAD with working squads of up to [4], friend invites, and squad servers.

WHY: players who play with friends stay far longer, and an extraction shooter is built for squads. Parts already exist: TravelService already sends riders who board the same train within its countdown to one server.

BUILD (each rule has its reason):
- Squad state on the server only: leader, members, invites. A squad survives travel between places (write it to each member's profile before a teleport, as TravelService does for trips).
- Invite in the Undercroft by walking up to a player and holding interact, and from the menu to Roblox friends with SocialService:PromptGameInvite, putting the squad id in LaunchData. On join, read Player:GetJoinData() on the server and retry for a few seconds, because launch data can arrive late.
- When the leader boards a train, the whole squad travels together with one TeleportService:TeleportAsync call and one TeleportOptions, so nobody is split across servers.
- Squad servers: if the leader chooses a private run, create a reserved server with a ReservedServerId from HttpService:GenerateGUID(false) and store it so the squad can return to it. Roblox's own private (VIP) servers are the owner's choice to sell; don't set a price.
- No HUD: squad mates are shown by a faint armband glow only squad mates see, and their names at close range. No map markers.
- Squad mates don't go Rogue for hitting each other, and quest kills and finds count for everyone in the squad within [60] studs.
- Add a downed state before death (crawl, bleed out in [30] s, a squad mate holds interact to revive) only if the owner says yes; it changes the PvP rules.

CAPTURE: a 3-player test: invite in the Undercroft, a friend invite from the menu, travelling together, a private run.

PASS TEST:
- All members arrive in the same server on every trip in 10 tries.
- A friend joining from an invite lands in the inviter's squad.
- Nothing about squad membership is decided by the client.

REPORT: what was tested, failures with counts, captures, pass test results.
```

### Seasons and wipes

```text
TASK: Turn the manhunt season into a full season with a wipe at its end, and set up season [2].

WHY: a wipe puts everyone back on equal footing and gives veterans a reason to start fresh, as Escape from Tarkov's wipes and Rust's monthly forced wipes do. Config/Season already runs 11 weekly manhunt weeks from 2026-10-12, which ends around 2026-12-28, and nothing yet says what happens next.

BUILD (each rule has its reason):
- Every profile stores seasonId. When a player joins and their seasonId is older than the current season, archive the old season's results in profile.history, then reset.
- Reset at a wipe: stash, carried items, scrip, level and XP, quests, Den upgrades.
- Keep forever: cosmetics (outfits, masks, wardrobe unlocks), titles, season rewards and a record of past seasons. Players must never lose something they chose to look like.
- Season rewards: one unique cosmetic per season (a mask or armband) earned by finishing the manhunt, so veterans show they were there. Earned by play only.
- Announce the wipe date two weeks ahead in the Undercroft: a radio broadcast and a posted notice board, no HUD.
- Season length set in Config/Season, default [10-12] weeks. A wipe date is fixed in UTC so every server agrees.
- Test the migration on copies of real profiles before it runs on live ones. A bad wipe can lose players' data for good.

PASS TEST:
- A profile from season 1 loads into season 2 with progress reset and every cosmetic kept.
- A profile that already migrated isn't migrated twice.

REPORT: the reset and keep lists, migration test results, the announced date.
```

### The Den (hideout between raids)

```text
TASK: Build the Den: each player's own corner of the Undercroft that they upgrade between raids.

WHY: every raid should add to something the player keeps. In Escape from Tarkov the hideout is that thing: stations paid for with money, salvaged parts and time, each unlocking crafting, healing or storage. AFTERGROWTH already has the pieces (stash of 200, crafting, gun wear, filters, recovery) but nothing the player builds up.

REFERENCE: docs/references/undercroft/ and docs/references/interiors/. Copy only the clutter and light of a lived-in room.

BUILD (each rule has its reason):
- A door per player along an Undercroft service tunnel. Inside, the player's own Den is built from their saved upgrade levels. Other players see a closed door.
- Stations, each with 3 levels, paid for with scrip plus parts found only on raids (wire, pipe, filters, cloth, electronics), and a real-time build timer ([30 min] to [8 h]):
  - Shelves: stash 200, then 260, then 320.
  - Workbench: repairs gun wear, then crafts better ammo, then weapon parts.
  - Filter bench: makes [1] mask filter every [6] hours from salvaged charcoal and cloth.
  - Cot and stove: faster recovery between raids.
  - Radio: hears the week's rotation and season intel early.
  - Generator: needed for level 3 of any station; burns fuel found on raids.
- Each level changes how the room looks (bare to cluttered and lit), so progress is visible without a HUD.
- Something to collect each day (filters, a crafted item) gives a reason to log in daily.
- Server owns all upgrade state and timers; the client only draws the room.
- The Den resets at a season wipe; its look items (posters, trophies) are cosmetic and stay.

CAPTURE: the Den at each level from the door and from inside, 13:00 lighting.

PASS TEST:
- Upgrades and timers survive leaving and rejoining.
- Two players' Dens never show each other's upgrades.
- Frame time in the Undercroft stays within budget with the Den built.

REPORT: costs and timers per level, captures, pass test results.
```

### Weekly world rotation

```text
TASK: Make the world change each week from one data file.

WHY: a world that changes gives returning players something new to find and talk about. The day cycle already runs on real time and the manhunt already unlocks weekly, so the week number exists.

BUILD (each rule has its reason):
- Config/Rotation: one entry per week, picked by the UTC week number so every server agrees. Each entry sets:
  - weather for each place (clear, fog, rain, storm) and its Atmosphere values within the limits in the lighting prompt;
  - creature movement: which districts each pack type favours this week (for example, Ashjaws move to the rail yard);
  - a hot loot zone with better crate tables, and a cold one;
  - one event: a Vault 7 restock, a supply drop, a named enemy on the move.
- SpawnService, LootService and the sky read the entry; nothing is hard-coded per week.
- Tell players in the world: the Undercroft radio and the manhunt board say what changed. No pop-ups.
- Rain needs real weather: wet ground, the visor rain layer that already exists, darker roads.
- Plan [8] weeks ahead in the file, and let the owner reorder them.

PASS TEST:
- Two servers started in the same week show the same weather and hot zone.
- Changing the week in a test changes spawns, loot and weather with no code edits.

REPORT: the 8-week plan, captures of each weather, pass test results.
```

### Mastery and trials

```text
TASK: Give skilled players something to master and show, using the parry and creature counters that already exist.

WHY: Deepwoken keeps players for years because fights reward skill: parries, posture and reading wind-ups. AFTERGROWTH already has a 0.22 s parry window, posture and creatures with counters (shoot the Shellback's back, light the Gloamcrawler, watch the Longshank). Players need a way to practise those and be seen doing it.

BUILD (each rule has its reason):
- Field notes: a journal in the Den with one page per creature and faction. A page fills in as the player uses its counter (5 parried lunges, 3 Shellbacks killed from behind). Completed pages give a cosmetic patch. Learning is rewarded, not only killing.
- A training ring in the Undercroft: a sparring NPC who runs timed drills (parry 10 attacks, break posture, feint). Best times are written on a chalkboard in the ring for that server.
- Named-enemy records: the fastest squad kill of each High-Value Target this season, on a physical board in the Undercroft.
- No stat bonuses from mastery, only cosmetics and recognition, so skill stays the thing that wins fights.

PASS TEST:
- A field-notes page fills only when the counter was really used (checked on the server).
- The training ring drills use the same attack timing as the real enemies.

REPORT: the page list and their conditions, drill times, captures, pass test results.
```

## Stepping in: the correction prompt

When a capture or report breaks your rules, stop the session and paste this instead of explaining again in your own words.

```text
STOP. Do not continue the current step.

This breaks these rules: [paste the rule lines, word for word, from the universal rules or reference rules].
What I see: [one line: e.g. "the houses are American clapboard; the setting is Russia or Ukraine"].

Do this now, in order:
1. Undo any rollout from this session that copied the piece across the map.
2. Rebuild only the one piece, against [docs/references/... file], copying only [one thing].
3. Run the full self-review gate, including the guideline check with evidence for every rule.
4. Show me one sheet: reference on the left, your capture on the right. Then stop and wait for my yes.
```

## Self-review gate and report template

```text
SELF-REVIEW GATE (do this before you report; do not skip):
1. Open every capture you took. Compare each one side by side with the saved reference and with the benchmark street in Flooded Downtown.
2. For each, answer in one line: what is clearly worse than the reference, and why.
3. GUIDELINE CHECK. Copy every line of STANDING RULES, BANNED OUTPUT and REFERENCE RULES into your report and mark each one PASS, FAIL or N/A, with the evidence in a few words (a capture name, a number or a file path). "PASS" with no evidence counts as FAIL.
4. Setting check: does everything you built belong in a post-Soviet city in Russia or Ukraine? American houses, cars, signs or brands are a FAIL.
5. Check variation: are there at least 3 sizes, uneven spacing and colour variation in anything placed more than 10 times?
6. Run the repo checks that apply (check_roads, check_trees, audit_coverage, check_reach, tools/check_tiles.py) and the PASS TEST from the brief.
7. If anything fails, fix it and capture again. Only report when it passes, or say plainly what still fails. Never roll a piece out across the map in the same task that built it.

REPORT TEMPLATE:
- What I built: [one line].
- Reference used: [file path] and the one thing copied.
- Captures: [list with camera names and times of day].
- Guideline check: [every rule, PASS / FAIL / N/A, with evidence].
- Pass test: [each line, pass or fail, with the number measured].
- Worse than the reference: [honest list, or "nothing I can see"].
- Performance: [triangles, textures, instances before/after, frame ms before/after].
- Files changed: [paths].
- Not done or unsure: [list].
```

## Spec sheets: exact builds

A prompt says what to make. A spec sheet says exactly how big, what it's made of, how it's put together, how it wears and what would make it wrong. Paste the matching sheet under the prompt in every build task, and the agent checks its result against the sheet line by line in the self-review gate. Numbers marked **real** come from a source in the Reference library or the Sources list. Numbers marked **game** are the size to build in studs. Where a sheet says **check the photo**, no source gave the number, so the agent measures it from the reference photo before building.

### How to read a sheet (paste once per task)

```
SPEC SHEET RULES
Three scales. Never mix them up.
1. WORN GEAR (clothes, vests, helmets, packs): sized to docs/RIG_PROPORTIONS.md, not real metres.
   The blocky R15 body is not human-shaped, so real sizes don't fit it. Use the real item
   only for ratios (length to width, where pockets sit, how many there are).
   Body parts: Head 1.20 cube (centre 1.50 above root). UpperTorso 2.00 x 1.60 x 1.00
   (front face Z = -0.50). LowerTorso 2.00 x 0.40 x 1.00. Upper arm 1.00 x 1.17 x 1.00.
   Forearm 1.00 x 1.05 x 1.00. Hand 1.00 x 0.30 x 1.00. Thigh 1.00 x 1.22 x 1.00.
   Shin 1.00 x 1.19 x 1.00. Foot 1.00 x 0.30 x 1.00. Axes: +Y up, -Z forward.
   Thickness over the body: thin layer +0.10 per side, normal +0.12, thick +0.15. Never more.
   When an outer layer goes on, HIDE the layer under it. Never stack two full shells.
2. HELD ITEMS (weapons, tools): overall length from docs/WEAPONS_KIT.md. Every other size
   comes from the real item's ratios, scaled by (game length / real length).
3. WORLD (buildings, vehicles, props): 1 stud = 0.28 m, which is why a doorway is 7.5 studs
   tall (about 2.1 m). Before building, measure one door and one storey on the benchmark street.
   If they disagree with 0.28, stop and ask. Never shrink a door to the avatar.

LONG GARMENTS (coats, robes, anything below the hips):
   If the outfit system uses rigid pieces per body part: build the torso shell on UpperTorso
   and LowerTorso, and split the skirt into four panels (front-left, front-right, back-left,
   back-right). Each panel rides its own thigh, with a lower panel on the shin for ankle-length
   items. Panels overlap 0.10 at the centre so no gap opens with legs swung 30 degrees.
   If it uses layered clothing (WrapLayer cages): one mesh, same panel plan.
   Either way: test walk, sprint, crouch and aim. Report any clipping with a screenshot.

EVERY SHEET ALSO MEANS:
   - Palette only (ART_DIRECTION): charcoal, faded black, dirty grey, dark olive, forest green,
     faded navy, burgundy, weathered brown, dusty beige, muted tan, rusted metal.
   - No camo patterns, no logos or brand stripes, no stickers, no alpha cards, no gore.
   - Under about 10,000 triangles per model. Textures 1024 for big or hero items, 512 for small.
   - Wear tells a story: it goes where hands, knees, straps, rain and mud would put it.
   - Done means: in-game screenshots front, side, back and in motion, next to the reference
     photo, with this sheet's numbers measured in Studio and written in the report.
```

### Clothing and gear

```
SHEET: TRACKSUIT (civilian top and bottom)
Who: player start, Scavengers, Ferals, Undercroft people.
Real: synthetic (nylon or polyester) zip jacket with a stand collar and elastic cuffs and hem;
  trousers with an elastic waist and contrast piping down the outer leg.
Game sizes (thin layer, +0.10 per side):
  Top shell on UpperTorso 2.20 x 1.70 x 1.20, hem band 0.12 tall sitting on LowerTorso.
  Stand collar 0.18 tall, open 0.15 at the front zip. Zip: a raised line 0.03 wide, puller at chest.
  Sleeves 1.20 x 1.20, cuff band 0.10 that bunches slightly over the hand's top edge.
  Trousers 1.20 wide per leg, waistband 0.10, piping 0.06 wide down the outer seam.
Colours: body in faded navy, charcoal, burgundy or dark olive. Piping and shoulder panels in
  dirty grey or dusty beige. One contrast colour only.
Material: slight sheen (roughness 0.45), smooth, no weave.
Wear: pilling on elbows and seat, shiny knees, stretched cuffs, mud splash below the knee,
  a torn knee on Feral versions.
Never: three stripes or any brand mark (that is a logo). No hood unless asked.
```

```
SHEET: TELOGREIKA (quilted work jacket)
Who: player start option, Scavengers, Undercroft workers, Militia off duty.
Real: cotton cloth over cotton wadding, quilted in long ribs; buttons up the front and at the
  sleeves; one hip pocket; usually khaki, also black (tank crews) and grey.
Game sizes (thick layer, +0.15 per side):
  Shell on UpperTorso 2.30 x 1.80 x 1.30, ending 0.25 below the top of LowerTorso (hip length).
  Quilting: VERTICAL channels on body and sleeves, about 0.14 apart (about 15 across the front).
  Build the channels as real geometry ridges 0.03 deep, not only a normal map.
  5 buttons down the front, 0.10 across. One button at each cuff.
  One patch pocket on the right hip, 0.40 x 0.40.
  Collar: small turn-down, 0.15 tall.
Colours: muted tan or dark olive (khaki), faded black, dirty grey.
Material: matte cotton, roughness 0.85.
Wear: one burst channel with grey wadding showing, patched elbow in a different cloth,
  grease on the cuffs, darker damp at the hem.
Never: shiny, puffer-style rounded tubes, horizontal channels, zips.
```

```
SHEET: SHEEPSKIN COAT (tulup, civilian winter)
Who: Undercroft people, older Survivors, Scavenger leaders.
Real: hide outside (suede), fleece inside showing at the collar, cuffs, front edges and hem.
Game sizes (thick, +0.15 per side, long garment rules apply):
  Torso shell 2.30 x 1.80 x 1.30. Skirt panels to just above the knee joint.
  Big shawl collar of fleece 0.30 wide, standing 0.25 at the back of the neck.
  Fleece trim 0.12 wide along the front edges, cuffs and hem.
  Front overlaps 0.20, closed by 3 toggles or a belt.
Colours: hide in weathered brown or muted tan, fleece in dusty beige or dirty grey.
Material: hide roughness 0.75; fleece is lumpy geometry with a normal map, not fur cards.
Wear: hide rubbed dark and shiny at the cuffs and pocket edges, cracked at the elbows,
  fleece matted and grey where it touches the neck.
Never: alpha fur cards, clean white fleece, decorative embroidery.
```

```
SHEET: USHANKA (fur hat with ear flaps)
Who: almost everyone in winter; Militia wear it under the helmet.
Real: round crown; two side flaps covering ears, jaw and chin; a front flap folded up; the
  flaps tie up on the crown, under the chin or behind the head. Fur, sheepskin, or cheap
  synthetic pile on cloth with a cloth top.
Game sizes (on the 1.20 head):
  Crown 1.44 wide x 1.44 deep, top 0.30 above the head top.
  Front flap folded up: a band 0.25 tall across the forehead, its lower edge above the eyes
  (eyes sit about 0.10 above head centre).
  Ear flaps 0.12 thick, hanging to 0.10 above the bottom of the head.
  Three versions: flaps down and tied under the chin, flaps up and tied on top, flaps loose.
Colours: pile in dirty grey, weathered brown or faded black; cloth top in dark olive or charcoal.
Material: pile is lumpy geometry plus a normal map. No fur cards.
Wear: pile flattened on the crown, a frayed tie string, one flap bent.
Never: a badge or star on the front (no insignia), alpha fur cards, cartoon-round shapes.
```

```
SHEET: VALENKI (felt boots)
Who: Undercroft people, Scavengers, Cultists (old pairs, wrapped).
Real: one piece of pressed felt, no seams, blunt rounded toe, often with rubber galoshes.
Game sizes: cover the foot and the shin up to 0.10 below the knee.
  Foot 1.24 x 0.36 x 1.24, toe rounded on a 0.30 radius. Shaft 1.24 wide, straight, no cuff.
  Galosh option: black rubber shell over the foot, 0.25 tall, with a small heel.
Colours: dirty grey, faded black, off-white gone dusty beige.
Material: matte felt, roughness 0.95, fuzzy normal map.
Wear: compressed and dark around the ankle crease, wet dark band at the bottom, a patch.
Never: laces, stitching, shine, heels on the felt itself.
```

```
SHEET: KIRZA BOOTS (tall service boots)
Who: Militia, Raiders (blackened), Scavengers who looted them.
Real: tall boots with an artificial leather (kirza) shaft and leather foot, no laces.
Game sizes: foot 1.20 x 0.36 x 1.24 with a heel 0.08 tall and a sole 0.06 thick.
  Shaft to 0.85 of the shin, slightly flared at the top (1.28 wide).
  Trousers tuck in: build 3 soft folds of trouser cloth bunching over the shaft top.
  Toe cap seam across the foot.
Colours: faded black, worn through to weathered brown at the toe and heel.
Material: semi-matte, roughness 0.55 on the shaft, 0.4 on the polished toe.
Wear: creases across the ankle, mud to 0.40 up, scuffed toes, a cracked shaft on old pairs.
Never: laces, buckles, modern tactical boot shapes, bright shine.
```

```
SHEET: AFGHANKA (Obr88 field uniform)
Who: Militia standard issue.
Real: long, loose jacket with 6 pockets, a large stand-and-fall collar, shoulder straps
  (epaulettes), concealed buttons and armpit vents. Straight field trousers with thigh cargo
  pockets. Khaki at first; also olive, tan and sage. Winter version has a fur collar liner.
  In service from the early 1980s; standard from 1988.
Game sizes (normal layer, +0.12; long garment rules apply, ends mid thigh):
  Torso shell 2.24 x 1.76 x 1.24. Collar 0.20 tall standing, folds down 0.15.
  Epaulettes 0.35 x 0.12, buttoned near the collar.
  Pockets: 6. Check the photo for where they sit (expected: 2 on the chest, 2 low on the front,
  the rest on the upper sleeves). Each has a flap with a hidden button.
  Front closure: a placket 0.12 wide, NO visible buttons.
  Trousers 1.24 wide per leg, cargo pocket 0.45 x 0.50 on the outer thigh.
Colours: muted tan or dusty beige (khaki), dark olive variant. Plain. Never camo.
Material: cotton twill, roughness 0.8, fine diagonal weave in the normal map.
Wear: faded paler on shoulders and back, salt sweat marks under the arms, knees darker,
  frayed pocket flaps.
Never: camo, rank badges, flags, name tapes, modern MOLLE.
```

```
SHEET: GORKA (mountain suit)
Who: Militia scouts, Raiders (dyed faded black), rare player loot.
Real: water-repellent canvas jacket and trousers with a sewn-on hood, drawstrings and
  reinforcement patches. Early version (1981-87) 5 front buttons, late (1987-91) 6.
Game sizes (thick, +0.15; jacket ends 0.20 below the top of LowerTorso):
  Shell 2.30 x 1.80 x 1.30. Hood 1.50 wide, sits as a bunched roll at the back of the neck when
  down; when up its front edge stands 0.15 ahead of the face.
  6 buttons, 0.10 across. Drawstring cords at hood edge, waist and hem, each with a toggle.
  Reinforcement patches as raised separate panels 0.02 proud: shoulders, elbows, knees, seat.
  Trousers 1.26 wide per leg, tucked into boots.
Colours: canvas in muted tan or dusty beige, patches one shade darker (weathered brown).
  Raider version: faded black with charcoal patches.
Material: heavy canvas, roughness 0.85, visible weave.
Wear: patches scuffed lighter, hood edge frayed, mud spray up the back of the legs.
Never: camo panels, modern softshell look, zips on the front.
```

```
SHEET: TELNYASHKA (striped undershirt)
Who: Militia, under the jacket; Scavengers as a top in warm areas.
Game: a texture on the base torso and arms, not a separate shell.
  Horizontal stripes: faded navy 0.05 tall, white 0.09 tall (about 11 repeats on the torso).
  Shows at the open collar and when sleeves are rolled.
Colours: faded navy on dirty off-white that has gone dusty beige.
Wear: stripes slightly wavy where the knit stretches, collar stretched, a few holes.
Never: bright blue, perfectly straight vector stripes, any print.
```

```
SHEET: 6B3 ARMOUR VEST (Militia, common armour)
Real: Soviet vest adopted 1983. Buckles on the shoulders. Four magazine pockets across the
  front, four grenade slots on the back, two pouches on each side. Titanium plates inside.
Game sizes (vest slot, over the jacket):
  Shell 2.36 x 1.50 tall x 1.40 deep, top edge 0.10 below the shoulder line, bottom edge at the
  top of LowerTorso. Thickness 0.18, looks rigid and blocky (plates inside).
  Front: 4 magazine pockets in one row low on the front, each 0.40 w x 0.55 h x 0.22 deep,
  flap with a strap and buckle, pouch back face at Z = -0.70.
  Sides: 2 pouches each side, 0.30 x 0.40 x 0.18.
  Back: 4 grenade slots, each 0.28 x 0.32 x 0.18.
  Shoulders: strap with a metal buckle each side, at the shoulder joint (+-1.00, +0.56).
Colours: canvas cover in dark olive or muted tan, buckles rusted metal.
Material: canvas roughness 0.85, buckles metal roughness 0.4 with rust.
Wear: cover rubbed through at the edges showing the plate outline, sun-faded shoulders,
  one pouch flap torn off, a field repair in a different cloth.
Never: MOLLE webbing (that is the modern 6B45), camo, patches.
```

```
SHEET: LIFCHIK (1988 canvas chest rig)
Who: Militia riflemen, Scavengers (patched and taped).
Real: canvas rig: 3 pockets each holding 2 AK-74 magazines, 4 grenade pouches,
  2 flare pouches, a belt strap and two padded shoulder straps.
Game sizes (vest slot): fits inside the chest rig volume 2.20 x 1.60 x 1.25.
  3 magazine pockets centred on the front, each 0.42 w x 0.62 h x 0.26 deep, back face at
  Z = -0.65 (RIG_PROPORTIONS), snap flaps.
  4 grenade pouches (2 each side of the magazines), each 0.28 x 0.32 x 0.20.
  2 flare pouches, tall and narrow, 0.14 x 0.55, at the outer edges.
  Belt strap round the LowerTorso. Two padded shoulder straps 0.22 wide; check the photo for
  how they cross at the back.
Colours: dusty beige or muted tan canvas, dark olive on later pairs.
Wear: faded flaps, dark hand grime on the magazine pocket tops, a strap repaired with cord.
Note: the existing ChestRig asset is a different rig (wooden toggles). Keep it; this is a
  second rig, not a replacement.
Never: plastic buckles, MOLLE, camo.
```

```
SHEET: 6B45 PLATE VEST (rare, high tier)
Who: rare loot, Raider elites (blackened), Colonel Hask's guards.
Real: modern modular vest, Kevlar with Granit plates, MOLLE front and back, a collar that can
  be raised; adopted 2014-15, replacing the 6B23.
Game sizes (vest slot): shell 2.40 x 1.60 x 1.50, the bulkiest vest in the game.
  Plate area on the front 1.10 w x 1.10 h, flat and slightly curved.
  MOLLE: 6 horizontal webbing rows on the front and back, each 0.06 tall with 0.06 gaps.
  Collar ring 0.25 tall round the neck, with a raised and a lowered version.
  Pouches are separate items that clip to the MOLLE.
Colours: plain dark olive or faded black. The real one comes in camo; ours never does.
Material: nylon cordura roughness 0.7; webbing slightly shinier (0.6).
Wear: dust in the webbing, a cut in the cover, a missing pouch leaving a clean patch.
Never: camo, patches, flags. Must look rare and different from the 6B3.
```

```
SHEET: SSh-68 STEEL HELMET
Who: Militia, rare Scavenger loot.
Real: steel, about 1.3 kg, usually dark green. Front slopes more steeply than the older SSh-60.
  Leatherette liner. Made big enough to wear over an ushanka. Size 2 is 290 long x 270 wide x
  170 mm tall.
Game sizes (on the 1.20 head):
  1.44 wide x 1.55 long (keep the real 290:270 length to width). Top 0.18 above the head top.
  Rim: front at +1.78, sides at +1.65, back at +1.55 (low at the back, clear of the eyes in
  front). Shell 0.05 thick with a rolled rim edge.
  Winter version over the ushanka: scale 1.10, ushanka flaps show below.
  Chin strap: two leather straps to a buckle under the chin, or hanging loose.
Colours: dark olive paint, chipped to rusted metal at the rim and top.
Material: paint roughness 0.6, bare steel 0.35.
Wear: chips concentrated on the rim and front, dents, faded top from sun, rust runs.
Never: a star or badge, a net or cover with camo, a modern rail.
```

```
SHEET: VESHMESHOK (Soviet duffel backpack)
Who: player start, Scavengers, Militia.
Real: a canvas sack with a drawstring mouth; the strap runs from the gathered neck over the
  shoulders to the bottom corners.
Game sizes (pack slot, back face at Z +0.55, under 1.8 wide and tall):
  Bag 1.20 wide x 1.50 tall x 0.60 deep when full, saggy and rounded at the bottom.
  Neck gathered by a cord into a knot 0.25 across at the top.
  One strap 0.12 wide from the neck over both shoulders to two loops at the bottom corners.
Colours: muted tan, dark olive, dusty beige.
Wear: the bottom corners dark and worn, a patch, the shape of a tin can pushing the cloth.
Never: zips, plastic buckles, modern hiking-pack shapes.
```

```
SHEET: CULTIST ROBE
Who: Cultists. The Lantern Mother gets the same robe, longer, with many lanterns.
Owner's decision: in the spirit of The Last of Us Part II's Seraphites. Plain, hooded,
  ankle-length, dark undyed salvaged cloth, rope belt, worn the same by every member, with the
  bone masks they already have. Never copy the Seraphites' scars, symbols or colours.
Game sizes (thick, +0.15; long garment rules apply, panels to the ankle):
  Torso shell 2.30 x 1.80 x 1.30. Skirt panels to 0.10 above the top of the foot.
  Hood: deep, front edge 0.20 ahead of the face, opening 1.10 wide so the bone mask shows.
  Hood down: heavy folds at the back of the neck.
  Sleeves 1.32 wide, ending at the wrist (hands must hold weapons and lanterns).
  Rope belt: twisted rope 0.08 thick, wrapped twice, knot on the left hip, two ends hanging 0.6.
  Front overlaps 0.20, no buttons.
Colours: weathered brown, dirty grey or charcoal, slightly different shades on the same robe
  where cloth was patched in.
Material: rough homespun, roughness 0.95, coarse weave normal map.
Wear: hem frayed and torn, a dark mud band 0.40 tall at the bottom, mends with big stitches,
  wax drips near the lantern hand.
Never: trims, embroidery, symbols, armour, capes, medieval or fantasy shapes, bright colour.
```

### Weapons

```
SHEET: P9 = MAKAROV PM (pistol)
Real: 161.5 mm long, 29.4 mm wide, 93.5 mm barrel, 730 g, 8-round magazine. All steel.
  Double/single action with an exposed hammer. One-piece wraparound grip of bakelite or
  plastic. Blade front sight cut into the slide, drift-adjustable notch rear sight. The trigger
  guard is hinged and pivots down to take the slide off.
Game: length 0.85 studs (WEAPONS_KIT). Scale = 0.85 / 161.5 = 0.00526 studs per mm.
  Width 0.155 (grip 0.15-0.20 across, RIG_PROPORTIONS). Barrel 0.49.
  Height: about 0.67 (real is about 127 mm; check the photo before building).
  Slide runs the full length; rear third has a block of vertical grip serrations.
  Small safety lever at the left rear of the slide. Rounded hammer spur.
  Lanyard loop at the bottom of the grip, as the current P9 has.
  Grip: one piece, moulded checkering, small blank round medallion near the top of each side.
  Magazine base flush with the grip with a small rear lip.
Moving parts (keep names): Slide (back about a fifth of its length when fired, locks back
  on empty), Hammer, Magazine. Named points: Grip, Muzzle, Sight.
Handedness: ejection port on Blender -X (WEAPONS_KIT).
Materials: blued steel, satin black worn to bare steel on slide edges, muzzle and safety;
  grip reddish-brown bakelite (WEAPONS_KIT).
Budget: about 4,000 triangles, as now.
Never: a rail, a modern polymer frame, a red dot, a star on the grip.
Done when: side screenshot laid over a real side photo at the same length, outlines match.
```

```
SHEET: K-91 = MOSIN-NAGANT M91/30 WITH PU SCOPE (bolt-action rifle)
Real: 1,232 mm long, 730 mm barrel, 4 kg, 5-round internal magazine. Ladder rear sight
  marked 100 to 2,000 m, hooded post front sight. The sniper version has a 3.5x PU scope over
  the receiver and a longer bolt handle bent down so the scope doesn't block it. With the scope
  on, it can't be loaded from stripper clips, so rounds go in one at a time.
Game: length 4.6 studs (RIG_PROPORTIONS). Scale = 4.6 / 1,232 = 0.00373 studs per mm.
  Barrel 2.73 (muzzle to chamber). Only a short length of barrel shows past the front band;
  check the photo.
  Scope: short tube, about 0.6-0.7 long, its centre 0.66 above the Grip point
  (RIG_PROPORTIONS), on a side mount over the receiver.
  Bolt handle: long, bent down, ending in a round knob.
  Magazine: box shape below the stock just in front of the trigger guard, with a hinged
  floorplate.
  Stock: one piece of wood with a straight wrist (no pistol grip), steel buttplate, two barrel
  bands, sling slots cut through the stock, cleaning rod under the barrel.
Moving parts: Bolt (lift 90 degrees, pull back about 0.35, push, lower). Named points: Grip
  (the wrist), Foregrip (middle of the fore-end), Muzzle, Sight (scope eyepiece).
Reload: one round at a time, to match the real rifle. If the game config says otherwise,
  flag it in the report; don't change the config.
Materials: varnished birch (WEAPONS_KIT), darker and glossier at the wrist and fore-end;
  blued steel worn bright on the bolt; canvas sling.
Budget: under 10,000 triangles.
Never: a bayonet unless asked, a modern scope, a synthetic stock, camo wrap.
```

### Siltmaw

```
SHEET: SILTMAW (giant wels catfish, river hazard that can't be killed)
Real wels catfish: long eel-like body; very slimy, scaleless skin; a large mouth with many
  small teeth in several rows; two long barbels on the upper jaw and four shorter ones on the
  lower jaw; a small sharp fin on the back set well forward; sharp side fins; a long fin
  underneath that runs back to the tail. Back and flanks near-black in clear water,
  green-brown in muddy water; belly always pale yellow to white. Largest real ones about 2.5 m.
Game: 44 studs long (keep, CLAUDE.md). All sizes below are design values for that length.
  Head: 9 long, 8.5 wide, 4.5 tall. Flat and wider than tall.
  Body: deepest just behind the head, 6 tall x 6.5 wide. From the middle back it is taller than
  wide (flattened side to side). At the tail root 2 tall x 1 wide.
  Mouth: 7.5 wide, gape opens about 45 degrees, hinge 6.5 back from the snout. Bands of short
  teeth (low bumps plus texture). No fangs.
  Barbels: 2 upper, 11 long each, 0.5 thick at the root to 0.1 at the tip. 4 under the chin,
  2.5 long.
  Eyes: 0.5 across, milky, on top of the head 3 back from the snout, 6 apart.
  Back fin: tiny, 1.2 tall x 1.5 long, 13 from the snout.
  Side fins: 3 long, rounded, held close to the body, a stiff leading edge.
  Under fin: 1.8 tall, from 20 studs back to 42 (nearly the tail).
  Tail fin: small and rounded, 3 tall.
Skin: smooth, wet sheen (roughness 0.25-0.35). Dark olive and weathered brown on the back,
  irregular darker blotches on the flanks, pale dirty grey-yellow belly. Old scars, two rusted
  hooks and a trail of fishing line caught in the lip.
Rig: 12 spine bones (head stiff, tail loose), jaw, 6 barbel chains of 4 bones, 2 side fins.
Motion: an S-wave that travels head to tail, near zero at the head and 2.5 studs side to
  side at the tail tip. Slow on patrol (about one wave every 2.5 s), fast when it lunges.
  Barbels trail and sway on their own.
Warning at the surface: its broad back rolls up about 1 stud above the water, a V-wake at about
  30 degrees each side, barbels trailing on the water before it rises.
Keep: its patrol, its bite and every clip name.
Budget: under 10,000 triangles; ask the owner before going over.
Never: leg-like fins, slit reptile eyes, armour or crocodile skin, a fight to kill it, a cult
  that worships it, the name "Tsar", anything from Metro Exodus's Tsar Fish.
```

### Buildings and vehicles

```
SHEET: KHRUSHCHYOVKA (5-storey panel block, series 1-464 style)
Real: the standard is a 4-section, 5-storey rectangular block with few bumps beyond balconies,
  entrances and cornices. Large concrete panels, room-sized and often square, each with a
  window in the middle, so the walls show a regular grid of seams (one early house used 3 x 3 m
  panels). Ceilings at least 2.5 m. Raised ground floor: the first stair flight rises to it,
  so basement vents sit above the ground. Central two-flight staircase in each section, usually
  4 flats per floor around it. Each flat has a balcony. Wooden windows with two equal hinged
  sashes and concrete sills. Plain grey outside, some painted white, some tiled.
  Kitchens 4.6-7.9 m2, bedrooms 8-13 m2, bathtub 150 x 75 cm.
Game (1 stud = 0.28 m):
  Panel module 10 x 10 studs (2.8 m). Floor to floor 10 studs. 5 floors = 50 + roof parapet.
  Section: 6 panels wide (60 studs). Block: 4 sections = 240 long. Depth: 4 panels = 40.
  Plinth: 3 studs tall, darker concrete, basement vents 1.0 x 0.6 in it.
  Window: 5 wide x 5.4 tall, two equal sashes, concrete sill 0.4 proud.
  Stairwell windows sit HALF a floor off the flat windows (they light the landings).
  Entrance: steel door 4 x 7.5, 3 steps up, concrete canopy slab 6 wide x 2.5 deep x 0.4.
  Balcony: slab 0.5 thick, 3.5 out, 9 wide; sheet-steel railing 3.5 tall. Vary them: some
  glazed in with mismatched frames, some boarded, some bare.
  Panel seams: 0.15 wide, dark, with damp streaks below.
  Roof: flat, parapet 1.5 tall, vent stacks, bent TV aerials.
Interior (enterable sections only): stairwell with two flights per floor, each 4 wide,
  walkable steps. 4 flats per floor. Kitchen about 9 x 7 studs, bedroom about 11 x 10, bathtub
  5.4 x 2.7. Every doorway 4 x 7.5. Radiators under windows, gas stove, peeling wallpaper,
  mailboxes in the stairwell.
Kit: about 6 reusable panel meshes (plain, window, balcony door, stairwell, plinth, corner).
  Build the whole block from them. That's the 'one panel block' step in the order of work.
Budget targets (mine, confirm in the micro-profiler): a block with only its outside under
  1,500 instances; with one enterable section under 4,000.
Colours: dirty grey concrete, some faded white, rust streaks from railings, moss on the
  parapet and plinth.
Never: brick texture on a panel block, low-poly flat walls without seams, American siding.
```

```
SHEET: IZBA (wooden village house)
Real: walls of local logs. Northern houses are larger, sit high over a cellar 1-3 m deep, have
  a two-slope (gable) roof and more carving. Southern ones sit low, often have a four-slope
  (hip) roof and are painted more than carved; on the steppe, a whitewashed khata with
  wattle-and-daub walls. Inside, the big Russian stove takes up to a quarter of the floor. The
  house sits near the road in a yard with a vegetable garden, hay shed and barn.
Game (1 stud = 0.28 m), northern type first:
  Main room 21 x 21 studs (about 6 x 6 m) plus an unheated entry room 10 deep.
  Logs 0.9 across, round, corner ends crossing and sticking out 0.7 (check the photo for
  the notch). About 12 logs to the eaves.
  Floor 4 studs above the ground over the cellar; porch with 5 steps and a small roof.
  Roof: gable, about 40 degrees, plank or grey corrugated sheet; boarded gable end with one
  small attic window.
  Windows: 3 on the road side, 3 x 4 studs, carved painted frames with a crown piece on top
  (check the photo), wooden shutters, some hanging off.
  Stove: about 8 x 7 studs, 6 tall, whitewashed, a sleeping ledge on top, in one corner.
  Benches along the walls, a table, a curtain doorway.
  Yard: plank fence 5 tall with a gate, garden beds gone wild, a hay shed and a barn.
Colours: logs weathered silver-grey and brown; frames faded navy, white or forest green,
  flaking; corrugated roof dirty grey.
Wear: moss on the lower logs and the north roof slope, a sagging porch, a fallen fence span.
Never: brick, American clapboard siding, alpha-card plants, a log-cabin-kit look.
```

```
SHEET: VAZ-2101 (small Soviet saloon car, common wreck)
Real: four-door saloon. About 4,073 mm long, 1,611 mm wide, height given as 1,382 or 1,440 mm,
  wheelbase 2,424 mm, ground clearance 170 mm. The original had bumpers with overriders
  ('fangs'); the later 21011 has more grille slots, fangless bumpers and a rubber strip.
Game (1 stud = 0.28 m): 14.5 long x 5.75 wide x 5.0 tall. Wheelbase 8.65. Ground clearance 0.6.
  Two round headlights and the grille shape: check the photo. Bright metal bumpers with fangs,
  now pitted. Tyres about 2.1 across (check the photo).
  States: intact, rusted on flat tyres, glass broken and a door open, burned shell, on its side.
  Collision: one simple hull box plus wheels; tag it CoverObject.
Colours: faded beige, faded navy, burgundy or dark olive paint, rust through at wheel arches,
  sills and door bottoms.
Never: badges or logos, a modern car shape, perfect paint.
```

### Faction loadouts

```
SHEET: WHO WEARS WHAT (slots: head / face / top / bottom / boots / vest / pack)
Factions are from DESIGN_AGENT_PROMPT. Every outfit must read at 100 studs, at night.

PLAYER START: bare or flat cap / none / tracksuit top or telogreika / tracksuit or work
  trousers / kirza boots or worn trainers / none / veshmeshok.
UNDERCROFT PEOPLE: ushanka / none / sheepskin coat or telogreika / work trousers / valenki /
  none / none. Each named NPC gets one item nobody else has.
SCAVENGERS: ushanka or hood plus cloth face wrap / cloth wrap / layered telogreika and patched
  coats / mixed trousers / valenki with galoshes or looted kirza / taped lifchik or
  improvised vest / veshmeshok. Asymmetric, taped and repaired.
MILITIA: SSh-68 (over the ushanka in winter) / none or gas mask / afghanka with telnyashka
  under, Gorka for scouts / matching trousers / kirza / 6B3, or lifchik for riflemen /
  veshmeshok. Ordered and matching: the only faction that looks issued.
  NCO: lifchik over the 6B3. Colonel Hask: long officer's coat and peaked cap.
RAIDERS: balaclava, cosmetic night-vision mount / balaclava / Gorka dyed faded black /
  black trousers / blackened kirza / lifchik or, for elites, 6B45 in faded black / small
  pack. Their 'red accents' are burgundy, so they stay in the palette.
CULTISTS: hood / bone mask / robe / robe / wrapped feet or old valenki / rope belt and
  firebomb satchel / none. Lanterns and charms. All dressed alike.
FERALS: none / none / torn tracksuit or work clothes / torn trousers / barefoot or broken
  boots / none / none. No wounds or gore.
RARE LOOT (high tier): 6B45, Gorka, SSh-68 in good condition, sheepskin coat.

Rule: two factions never share the same top in the same colour. If they must share a
  garment, colour or wear sets them apart.
```

### This week's jobs: the slice, frame time, the upstairs (added 2026-12-16)

These sheets cover this week's three jobs in the order they run: job 1 (the house upstairs), job 2 (Suburbs frame time), job 3 (the finished slice: the Suburbs street around the job-1 house, in three pieces: look, then animations, then the loop). Numbers marked Config come from the game's own settings files and are the standard: don't change them without the owner's word. Numbers marked "check the photo" are measured from the saved reference before building. Every sheet ends with pass tests the agent runs itself and puts in its report, with the measured number beside each one.

```
SHEET: JOB 1, THE HOUSE UPSTAIRS (one house: the one the reach specs flag)
Scale: 1 stud = 0.28 m. Body 5.1 studs tall, the reach grid uses a 2-stud-wide body (Util/FloorReach).
Config and docs numbers (the standard):
  Doorway: at least 4 wide x 7.5 tall (WORLD_BUILD_PROMPT section 4)
  Ground slab top about y 1.6; upper floor top about y 11.825, board 0.35 thick
    -> floor to floor about 10.2 studs (2.9 m: a real storey)
  Stair ramp pitch 0.6511 rad = 37.3 degrees (TownLayout). Real stairs run 30 to 37 degrees.
  Run of the ramp = 10.2 / tan(37.3) = about 13.4 studs
  Camera: SHOULDER_OFFSET (2.1, 0.85, 4.4), COLLISION_RADIUS 0.45 (Config/Camera)
How the stairs work in Roblox:
  The player walks up ONE invisible WedgePart (Transparency 1, CanCollide on), not the steps.
  The visible steps are CanCollide off and sit on the wedge. Roblox has no step-height setting,
  so a ramp is the reliable way up (DevForum thread in the rows below).
  Humanoid.MaxSlopeAngle is not set anywhere in our code, so the engine default applies: read it
  in Studio, print it in the report; it must be above 37.3.
  Never raise HipHeight to get over steps: it lifts the whole rig off the floor.
Headroom: from the ramp surface up to the underside of the upper floor, at least 7.5 at every
  point the player stands (same as a doorway). So the hole in the upper floor has to start where
  the ramp is 7.5 below the underside: with the numbers above that is about 3 studs into the run,
  so the hole is at least about 10.3 studs long and at least 4 wide. Measure it; don't trust this sum.
Top and bottom: the ramp ends flush with each floor (step at the joint under 0.05). A flat landing
  at least 4 x 4 at the top before any door. Nothing (rail, door frame, furniture) inside the 4-wide path.
Never: other houses, map-wide changes, new systems, art passes, ladders or teleport prompts, a
  bigger doorway on every house "to be safe".
Pass tests:
  1 HouseReach spec green for this house; paste the before (failing) and after output.
  2 Walk test at Walk 12 from the front door to every upstairs search spot and back down, no jump:
    no stop, no catch at the top or bottom joint. Do it once crouched (Crouch 7) too.
  3 Camera: going up and down, the camera never shows through the ceiling or the upper floor.
  4 Every doorway on the path measured: width and height in the report, each at least 4 x 7.5.
  5 Headroom measured at the lowest point of the hole: at least 7.5.
  6 Check gate (format, lint, type check) passes; one commit.
```

```
SHEET: JOB 2, SUBURBS FRAME TIME (profile first, fix the biggest cost only)
Targets: client 60 FPS = 16.67 ms per frame; static world (standing still, nothing fighting)
  under 11 ms (CLAUDE.md); server heartbeat 60. Roblox's own example budget for a baseline
  device: under 1,000 draw calls and under 1,000,000 triangles in view. Lowest-quality draw
  distance stays at least 500 studs.
Where to measure (same 4 every time, before and after):
  A the middle of the job-1 street, looking along it
  B upstairs in the job-1 house, looking out the window
  C the garage row or the densest corner of the Suburbs
  D a 60-second walk from the Haven gate to the house
  At graphics quality 1 and at quality 10, in Play (not edit mode).
Keys: F9 Developer Console (Memory, Scripts); Ctrl+Alt+F7 Performance Stats;
  Shift+F2 Render Stats (draw calls, triangles); Ctrl+Alt+F6 MicroProfiler, Ctrl+P to pause it
  on a slow frame and open the detailed view; Ctrl+Shift+F5 Performance Summary.
Before profiling: wrap every per-frame callback in our code (RenderStepped, PreRender,
  Heartbeat, Stepped) in debug.profilebegin("AG_<System>") / debug.profileend() so it shows by name.
Read these labels in the paused frame and write down the ms of each:
  Scripts: RunService.PreRender, PreSimulation, PostSimulation, Heartbeat, and our AG_ labels
  Physics: physicsStepped, worldStep
  Characters: stepHumanoid, stepAnimation; updateInvalidatedFastClusters over 4 ms is bad
  Rendering: Prepare/Perform, Perform/Scene/UpdateView, RenderView
  Lighting: computeLightingPerform, LightGridCPU, ShadowMapSystem
  Network: ProcessPackets
Fix list by cause (pick the ONE line that matches the biggest cost):
  Script per frame: move to events, run at 10-20 Hz instead of every frame, cache lookups,
    spread work with task.wait; raycasts: fewer per second (the docs' example: 1,500 a second
    dropped a game to 45 FPS)
  Physics: anchor everything static; CanCollide, CanTouch, CanQuery off on dressing;
    CollisionFidelity Box or Hull on props, never PreciseConvexDecomposition on dressing
  Characters: AnimationController on NPCs that stand still; turn off Humanoid states they never
    use; animate NPCs on the client and only near the player
  Draw calls: same MeshId plus same SurfaceAppearance so copies instance; upload each mesh once;
    RenderFidelity Automatic or Performance; fewer decals and particles; no Transparency
    between 0 and 1 on big surfaces
  Lighting: CastShadow off on small, far or moving parts; Light.Shadows off on most lights;
    fewer lights, shorter Range
  Textures: most 512 or less, small things 256 or less
  Streaming: StreamingEnabled on; ModelStreamingBehavior Improved; StreamingIntegrityMode
    PauseOutsideLoadedArea; big far models LevelOfDetail StreamingMesh
Never: fix more than one thing; change the look to hit the number without saying so; measure
  only in edit mode.
Report template:
  table: spot A-D x quality 1/10 -> average ms, worst frame ms, draw calls, triangles (before)
  top 3 costs: label, ms, what causes it, file
  the one fix, files changed
  same table after
Pass tests: 1 the table filled before and after; 2 the biggest label dropped; 3 nothing else in
  the table got worse by more than 1 ms; 4 static spots under 11 ms or the gap stated plainly.
```

```
SHEET: SLICE PIECE 1, THE STREET LOOK (the Suburbs street around the job-1 house)
Size: one street only: the job-1 house plot, the houses either side, the road in front and the far
  end, about 200 x 80 studs. Check against the benchmark door and storey before building.
Real: a post-Soviet private-house street at a town edge, left in spring and untouched for 20+
  years (Pripyat: decaying walls, children's toys, gas masks). A five-storey panel block
  (KHRUSHCHYOVKA sheet) closes the far end; a garage row runs along one side; old dacha plots behind.
Three layers first (ENVIRONMENT STORY RULES, R1): before building, write a table for the street and
  for each house on it: 1 what it was, 2 what happened, 3 what is there now. No two houses alike.
  Job-1 house: 1 a family's two-storey house; 2 left in a hurry in spring (a half-packed suitcase,
  the kitchen table overturned, a note on the door); 3 looted once since, the roof leaking over one
  upstairs room, a birch in the gutter, nobody living there.
Depth, every screenshot must show all 4 layers:
  1 Near, 0-30 studs: kerb, broken asphalt, a puddle, one prop group of 3 props at most
  2 Middle, 30-120: house fronts, fences, the gas pipe, garages
  3 Far, 120-400: the panel block, poles with sagging wires, a birch line
  4 Sky and haze: the far layer is lighter and bluer than the near one (Atmosphere)
Facades: no flat wall bigger than 12 x 8 studs without a break: window recess at least 0.35 deep,
  sill 0.15 proud, a drainpipe, the gas pipe, a patch of different plaster, or a sign.
Decay keeps the building readable (R2): from 30 studs away you can say what each building was.
Damage and grime follow a cause (R4):
  dark streaks run down from every sill and roof edge (rain); green stain and moss at the foot of
  walls on the shaded side; rust bleeds below metal; soot above burnt windows; a roof hole lets rain
  into the room right under it (stain, rot, a fallen ceiling there and nowhere else); broken glass
  lies under the window it came from; leaves and dust collect in corners and against kerbs, never in
  the open middle of the road.
Props (R3): every prop belongs to the room's use or to the story table; no filler.
Repeats: no prop, decal or tree model twice in one camera view unless rotated, scaled (+-15%) and
  tinted (+-10%). Never two identical houses side by side, never two windows broken the same way.
Colours (ART_DIRECTION palette only): walls in dusty beige, muted tan, dirty grey, weathered brown,
  or real brick where it meets CLAUDE.md's brick bar; roofs dirty grey slate and rusted metal; grass
  dark olive and dried tan. The one exception: gas pipes are real yellow (owner, 2026-12-16).
Models: every visible model on the street is built in Blender (bpy in background mode or the
  Blender MCP), saved as a .blend in assets/blender and exported to assets/export, imported as a
  MeshPart. Run blender --version first; if Blender isn't there, stop and tell the owner. Studio
  parts only for invisible colliders, triggers, layout boxes, terrain, lighting and effects.
Ways in: every house on this street has its front door only. Extra ways in (vault windows, holes,
  roof routes) belong only in enemy settlements (owner, 2026-12-16).
Light: the Lighting section's rules; one clear sun direction; interiors darker than outside, so the
  doorway shows a step in brightness. Compose each of the 4 views on purpose (R10): light through a
  broken window, a long shadow across an empty room, dust in a sunbeam.
Never: American porches, white picket fences, mailboxes on posts, lawns, clean roads, palm or
  acacia-like trees, flower sprites, plants in even rows, random holes in walls, rubble with no source.
Budget: inside job 2's numbers. The worst street view stays under 1,000 draw calls and
  1,000,000 triangles at quality 10 (Shift+F2).
Pass tests: 4 screenshots (each end of the street, the house door, the upstairs window), each with
  all 4 layers; the three-layer table; a list of props per room, each with its reason; the repeat
  test; Shift+F2 numbers for each view; frame time at spot A within budget.
```

```
SHEET: POST-SOVIET PRIVATE HOUSE (re-dress of the job-1 house; owner's call 2026-12-16: do it in slice piece 1)
Keep: the job-1 layout, stairs, doorways and floor heights exactly (they pass the reach specs).
Change only the outside and the dressing. Every visible part is a Blender model (CLAUDE.md: built
  in Blender where Blender is the right tool); Studio parts only for invisible colliders.
  Walls: BRICK if you can meet CLAUDE.md's brick bar (owner, 2026-12-16: brick is fine when it is
    real brick built in Blender, not low-poly). The bar: bricks about 0.93 x 0.27 studs per course
    (250 x 65 mm plus a 10 mm joint) with recessed mortar you can see at 3 studs; corners alternate
    brick ends with no seam; window and door reveals at least 0.35 deep with a lintel or brick arch;
    colour varies brick to brick, no repeat visible at 30 studs; no Roblox Brick material, no brick
    texture on a box; inside job 2's frame-time budget. Red-brown or grey-yellow (silicate) brick,
    dirtied and darkened at the base; plaster over brick on some walls is fine, cracked to show the
    brick where it fell.
    If you can't meet every line of the bar: WOOD, horizontal boards or logs (IZBA sheet materials),
    painted and peeling, on a low plastered plinth. Say which you built and why in the report.
  Roof: gable, dirty grey corrugated asbestos slate or rusted roof iron; 30-40 degree pitch (check the photo)
  Windows: double wooden frames with carved or plain painted surrounds, peeling; about 4.3-5.4 studs
    wide, 5-5.4 tall, sill 2.9-3.2 above the floor (1.2-1.5 m wide, 1.4-1.5 m tall, sill 0.8-0.9 m;
    check the photo); each one damaged differently, but none you can climb or vault through: frames,
    bars or glass stay in the opening and an invisible collider closes it
  A glazed veranda on one side (common on dachas and private houses), its outer door locked shut
  Porch: 3-4 concrete steps with a pipe railing; steel sheet gate in a plank fence 5.4-7 studs
    tall (1.5-2 m)
  Gas: the gas pipe runs along the front and into the wall, real yellow (YARD SET sheet)
  Colours: walls in brick red-brown, grey-yellow brick or the palette (weathered brown, dusty beige,
    muted tan, dirty grey); the gas pipe is the one yellow
One way in (owner, 2026-12-16): the front door only. Extra ways in (vault windows, holes, roof
  routes, back gaps) exist only in enemy settlements, never in this house.
Inside, by the story table (SLICE PIECE 1): peeling wallpaper, a carpet on the wall, linoleum, a wall
  unit with glass doors, an iron bed, a gas stove; the overturned table, the half-packed suitcase, the
  note; the leak's room stained and rotting. 3-6 search containers in the house (WORLD_BUILD_PROMPT),
  each a thing that room would hold (kitchen cupboard, wardrobe, desk drawer).
Never: siding, flat or tiled brick, Roblox Brick material, a garage door in the house, a porch with
  columns, a second way in, anything that moves a stair or door, visible Studio parts as art.
Pass tests: reach specs still green; screenshot front and side; a brick close-up at 3 studs and a
  wall at 30 studs (or the reason it is wood); each model's triangle count; only the front door lets
  a player in; 3-6 containers listed by room with why each is there.
```

```
SHEET: GARAGE ROW (one row along the slice street)
Real: a garage cooperative: brick or block cells in one line, the roofs forming "a single grey
  mass" of tar felt; steel double doors, many from the 1990s, painted and rusted; some cells
  taller (sheds raised for vans); a concrete wall round the back; a cellar pit inside for preserves.
  Some cells collapsed or burned; painted car-repair signs; a sofa outside; bottles and broken glass.
Sizes (check the photo): cell 3 m wide x 6 m deep x 2.5-2.8 m tall = 10.7 x 21.4 x 9-10 studs;
  door opening about 2.4 x 2.1 m = 8.6 x 7.5 studs; 8-12 cells in the row.
Colours: doors in faded green, brown, rust-red, grey, each different; tar-black roof; grey block.
Gameplay: 1-2 cells open and searchable (toolbox, shelf); the rest shut with a padlock you can see.
  The roof is reachable by mantle (Config/Movement: mantle up to 7.5) from a pile of tyres or a crate.
Never: one door model copied down the row unchanged; clean concrete; a working light.
Pass tests: screenshot down the row; no two doors alike; the mantle to the roof works.
```

```
SHEET: YARD SET AND YELLOW GAS PIPE (use at most 4 yard items in the slice)
Every item here is a Blender model (CLAUDE.md), imported as a MeshPart.
Yard items, each placed where people used it:
  Bench by a door: seat 1.6 studs high, 6.4 long (0.45 m, 1.8 m)
  Carpet-beating frame: iron pipe, about 7 tall x 9 wide (2 m x 2.5 m; check the photo), by the block
  Laundry poles: two posts about 7.9 tall (2.2 m) with sagging ropes, behind the house in the sun
  Sandbox with a mushroom-shaped sun shade; swing; merry-go-round; climbing frame
  A game table; a dovecote; a car up on bricks with its bonnet open
Yellow gas pipe (Ukraine and Russia):
  Gas pipes are yellow by building rule so people know them at once; owners may not repaint them.
  Other pipe colours (water green, sewage grey, steam red, air blue) stay out of sight indoors.
  Runs along the front of each house on brackets about 7-9 studs up (2-2.5 m; check the photo), drops
  to a regulator box by the door and goes into the wall; over a driveway it rises in an upside-down
  U high enough for a truck (check the photo).
  Model it 0.25 studs thick (thicker than real so it reads). Colour: real yellow, the one exception
  to the ART_DIRECTION palette (owner, 2026-12-16). Weathered, not new: dirt and dust on the top,
  paint peeling to grey primer in patches, rust at every bracket and joint.
Never: a playground that looks new; more than 4 yard items; a pipe in any colour but yellow; a clean,
  bright, freshly painted pipe.
Pass tests: each item listed with why it sits where it is; the pipe visible in 3 of the 4 street
  screenshots.
```

```
SHEET: FOLIAGE BY LOGIC (the slice street; every plant has a reason: water, light, soil, time, people gone)
Time: 20+ years since people left. That sets the sizes below.
Birch: the first tree to take over: saplings 3.5-10.7 studs (1-3 m) in roof gutters, balcony
  cracks and garage roofs; grown birches 54-71 studs (15-20 m; check the photo) along the street.
  A tree through a roof only where that roof has already fallen in.
Hogweed (Sosnowsky's): dense stands 10.7-17.9 studs tall (3-5 m), stems up to 0.43 thick (12 cm),
  huge leaves, flat white flower heads; in ditches, along the road edge and on damp waste ground.
  Flowers July to September; dead brown stalks the rest of the year. Never single plants in the open.
Dacha plots gone wild: apple trees, currant and raspberry bushes along fences, the potato patch
  now weeds. Bushes grown up round any car left standing.
Roses: the town planted tens of thousands; the beds by entrances are now thorny scrub.
Grass: knee to waist high (1.8-3.6 studs) where people walked; short in road cracks; thin under
  dense trees; dark olive and dried tan, not bright green. Roots lift and crack asphalt and paths.
Walls: moss on the shaded side and on slate roofs. Ivy and vines start at soil or a gutter and thin
  as they climb, on the sunny, damp walls only; never the same vine on every house.
Inside (essay notes, R5): plants only where light and water get in: under a roof hole, by a broken
  window (a branch can push through it). Dark, shut rooms get damp stains and mould, nothing green.
Spacing: thick by fences, walls and ditches; thin in the middle of the road; in clumps, never more
  than 3 of one plant at the same spacing in a row.
Never: flower sprites, an even grass carpet, tropical leaves, the same tree twice in view unchanged,
  plants where nothing could root.
Pass tests: a top-down screenshot of the street with each plant kind marked, and one line per kind
  saying why it grows there; one screenshot of an interior plant with its light and water source.
```

```
SHEET: SLICE PIECE 2, MOVEMENT AND ANIMATION (every move in the street plays a clip)
Config numbers (the standard; Config/Movement):
  Walk 12, Sprint 21, Crouch 7, Prone 3; aiming x0.65
  Stamina 100; sprint drains 14/s; regen 22/s after 1.1 s
  Slide: from 16+, speed 30, 0.7 s. Roll: speed 26, 0.42 s, cooldown 0.6
  Vault: reach 3.2, height 1.4-4, wall up to 3.5 thick, 0.42 s. Mantle: up to 7.5 high, 0.6 s
  Walk stride 4.4, run stride 7 (GAIT)
The gap: Movement.ANIMATIONS has empty ids for Crouch, Prone, Slide, Roll, Vault and Mantle
  ("empty until the M3 animation pass"). Config/Clips already lists Run, CrouchWalk, RunLegs,
  CrouchWalkLegs, Vault, Mantle, MantleOneHand, Draw, Holster, Fire, FireAim, Reload, Clear, the
  melee combo and Critical, Block, Parry, Deflect, Blocked, Recoil.
Order of work (one move at a time, each checked before the next): idle, walk, sprint, crouch walk,
  roll, vault over the garden fence, mantle onto the garage roof, draw and holster, aim and fire,
  reload, melee combo 1-4, critical, block, parry, getting hit.
Rules:
  Priorities as Config/Clips: loops Movement; watch and mask Action; hits Action3; climbs Action4.
    Never Core. (Order: Idle 0, Movement 1, Action 2, Action2 3, Action3 4, Action4 5.)
  Play() fades in 0.1 s by default. Use 0.15-0.2 between walk, run and crouch; 0.05-0.1 into a hit
    or a hit reaction; Stop() with the same fade.
  Timed moves play at speed = clip length / Config time (roll 0.42, vault 0.42, mantle 0.6) using
    AdjustSpeed, so the clip ends when the move ends.
  Feet: a planted foot moves less than 0.2 studs while planted, at Walk 12 and at Sprint 21. Fix with
    AdjustSpeed against the GAIT strides, not by changing the speeds.
  Events come from markers in the clip (GetMarkerReachedSignal: Hit, FootL, FootR, Release), not
    from timers in scripts.
  Response: from key press to the first moving frame, 6 frames or fewer at 60 FPS (100 ms). 50-100
    ms feels tight; about 200 ms feels sluggish.
  Wind-up before every swing, follow-through after; the pack and a slung rifle lag the body a little.
Never: swap the speeds to hide sliding feet; leave an ANIMATIONS entry empty without saying it is
  drawn by Util/Pose on purpose; play two loops of the same priority at full weight together.
Pass tests: a 60 FPS clip of each move in the street; a table: move, clip, priority, fade, speed,
  feet slide measured, input-to-motion frames.
```

```
SHEET: MELEE AND ENEMY ATTACK TIMING (the one fight in the slice)
The player's side (Config/Melee and Config/Guard, the standard):
  M1 combo of 4: forehand, backhand, overhead chop, lunging thrust; 0.55 s recovery after the 4th
  R critical: wind-up 0.45 s, whole move 1.0 s, cooldown 4 s, reach 9, can't be parried
  Parry window 0.22 s, cooldown 0.6; roll i-frames 0.32 s; posture max 100, regen 18/s after 1.5 s
Every enemy attack is built in 5 parts (Dark Souls 3 breakdown):
  1 opening pose  2 tell  3 hit (live for 2-4 frames at 60 FPS)  4 end pose  5 return
  Tell plus hit start: at least 0.34 s (a person needs about 0.24 s to see and react)
  End pose plus return (the player's chance to hit back): at least 0.17 s; 0.5 s or more after a heavy hit
  The creature slam already has a 0.6 s wind-up (Config/Creatures): keep it.
TLOU2 rules for enemy melee:
  Make every tell longer and more obvious than real life: a clear pose change plus a sound.
  An enemy only starts an attack when it is in range, facing the player and has a clear path for the
    swing; otherwise it moves, it never swings into a wall.
  Damage lands on the clip's Hit marker (server checks it in CombatService), not on the button press.
The player can parry on the tell, because 0.22 s is shorter than human reaction; so a tell under
  0.34 s is a bug.
Pass tests: a table for each enemy attack in the fight: tell, hit frames, recovery, all measured from
  a 60 FPS recording and all above the minimums; one parry, one roll through a hit and one block shown.
```

```
SHEET: SLICE PIECE 3, THE FULL LOOP (search the house, one fight, loot, get out)
The run, in order:
  1 Arrive in the Suburbs by the Haven gate and walk to the job-1 house
  2 Search 3-6 containers in the house: LootService prompt "Search", hold 1 s, reach 8 studs,
    NeedsSight on any container that could be searched through a wall
  3 One fight: one enemy group from the Suburbs' own encounters (1-2 Scavengers or Ferals), gun or
    melee, timed to the MELEE sheet
  4 Loot the body (the death drop)
  5 Get out: walk back to the Haven gate (station "Haven" or "Haven hatch"); the Suburbs has no
    helicopter, that is only the Contested Zone
  6 The loot shows in the stash in the Undercroft
Empty buildings (R6): at least 2 houses on the street hold nothing hostile and nothing scripted. The
  fight happens in one place only, so the empty houses keep the player unsure.
Where the enemies are (R7): placed where their habits fit and with signs they live there, seen
  before the fight: Ferals in a dark interior or a garage cell (bedding, bones, scratched doors);
  Scavengers in a spot with a view of the street and a way out (a sleeping mat, a fire, tins). Never
  standing in the open waiting. Check their way in, their way out and what the player sees first.
Sound (R8): the existing ambience only (Audio.AMBIENCE plus the district bed in SoundController); no
  music during the run; footsteps and gear audible; an enemy calls out before it attacks. Footsteps
  change between wood, concrete and grass; each container has an open sound.
Config behaviour to see in the run: containers are shared and finite, refill after 900-1500 s;
  an enemy hunts 16 s after losing you and sweeps 14 studs; leaving mid-fight is logged for 15 s.
Test at day and once at night (night runs 19.5 to 5.5 on a 30-minute day).
Never: a dev command anywhere in the run; a container you can't reach on foot; new systems.
Pass tests: one recorded run start to finish with times for each step; which houses are empty and
  where the enemies' signs are; frame time during the fight inside job 2's numbers; the stash shows
  what was looted.
```

```
SHEET: ENVIRONMENT STORY RULES (from the owner's notes on a video essay about post-apocalyptic
  environments, 2026-12-16; R numbers are used by the other sheets)
R1 Three layers. Every location answers: what it was (original use, layout, objects), what
   happened (left, looted, fought over, infested, decayed), what is there now (plants, creatures,
   survivors, more decay). Test: a written table per location, in the report.
R2 Decay keeps the original. A hospital still reads as a hospital, a kitchen as a kitchen; damage
   changes a place, it never erases it. Test: from 30 studs away, name what each building was.
R3 Every prop has a reason: the room's use, the story table, or who lives there now. No props
   placed to look busy. Test: a prop list per room with its reason.
R4 Damage follows a cause: a fallen roof wrecks the rooms under it; water damage sits under a
   leak; rubble lies under what broke; no random holes; no two windows broken alike. Test: point
   to the cause of each damaged spot in a screenshot.
R5 Plants follow light, water, soil and time, inside and out: the FOLIAGE BY LOGIC sheet.
R6 Not every building is occupied. Mix: plainly abandoned, a failed attempt to hold out (a fallen
   barricade), and (elsewhere, later) survivors who adapted. Some stay empty on purpose. Test: say
   which kind each building is.
R7 Enemies and creatures live where they fit: dark-loving ones inside, big ones where their bodies
   fit (the Siltmaw by water), with nests, bedding or feeding signs, placed with their way in and
   out in mind. Test: name the signs and the routes.
R8 Quiet over music: the existing ambience beds and silence do the mood; footsteps, gear and
   breath are heard. Test: no music during a run.
R9 Life goes on somewhere: gardens, mended things, water collection, trade, in the hubs and the
   places survivors hold (not in the slice street, which is abandoned).
R10 Compose on purpose: light through broken windows, long shadows in empty rooms, dust in
   sunbeams, rust against the sky. Test: each report screenshot names what it was composed around.
R11 Roblox first: blocky R15 proportions kept; detail where the eye goes; no tiny parts that add
   nothing; vary materials, don't lean on textures alone; convincing from far and up close.
R12 Generator code (build_town.py and any script that places damage, props or plants) must follow
   R3-R5, and its output is checked by the same tests. This is a rule for the generators that
   exist, not a reason to generate what should be hand-built.
R13 Extra ways in only in enemy settlements (owner, 2026-12-16): broken windows you vault through,
   holes in walls, roof routes and back gaps exist only where enemies have settled. Ordinary houses,
   the job-1 house included, keep their normal doors only. Test: in the slice street, every way
   into a house is a door.
This week: R1-R5, R10, R11, R13 in slice piece 1; R6-R8 in slice piece 3; R12 whenever a generator runs.
Later, not this week (each is new work for its own approved job):
  - more ambience beds per place (streets, forest, buildings, industry, underground, danger zones)
  - new ways to move: squeezing through gaps, moving debris, unstable floors, collapsed stairs, ladders
  - rooftop routes and several ways into buildings (front, back alley, window, neighbour, roof),
    in enemy settlements only (R13)
  - keys and other alternative entrances
  - survivor places that show rebuilding (gardens, water filters, workshops, trade)
  - buildings used for something new (office as hideout, school as faction base, station as camp)
  - characters who don't understand old-world things (an ATM, an advert)
  - full hospital, shop and school sets built to R1-R4
```

## Quality bar research (2026-12-16)

Your ask: research every dev forum and source we can reach so the guidelines are enough for AFTERGROWTH to match Deepwoken and the other references in models, audio, VFX, animation, combat feel, performance and replayability. Five research passes read about 300 sources: Roblox’s docs and staff posts, named developers of Deepwoken, Rogue Lineage, The Last of Us Part II, Metro Exodus, Frontlines and other big games, GDC talks, interviews, wikis and community measurements. Reddit, X and YouTube refused every request from here, and some DevForum threads were down for maintenance, so those are missing. Project Delta, Apocalypse Rising 2 and Blackhawk Rescue Mission 5 are still thin.

What went where:

- **CLAUDE.md** got a measured performance budget (a baseline 2-3 GB phone, draw calls, triangles, memory, network, streaming) and a new “Quality bar” section with checkable rules for models, audio, VFX, animation, combat feel, enemies, input and code. Your own rules (brick bar, yellow gas pipe, front door only, Blender for visible models, the job order, model and effort, the skills list) are unchanged and win where anything differs.
- **These sheets** hold every finding with its source and strength, the candidate rules, where sources disagree, and what refused. Numbers marked as a researcher’s own starting value have no source and need tuning in playtests.
- **Design calls stay yours.** How death costs (downed state, second chance, PvE vs PvP loss), a secure pocket, raid length and server size, parties, wipes or seasons, and monetization are proposals in the replay and retention sheet. None of them is in CLAUDE.md as a rule.

Where research clashed with your rules (your rule kept in each case):

- Foliage research says leaf cards are the standard; your ban on flat cards on their own stands, so CLAUDE.md asks for geometry trunks and branches with cards only for leaves.
- Some sources put large surfaces on Studio materials or Parts; your Blender rule stands, so Studio materials are only for terrain and MaterialVariants on Blender meshes.
- The research’s parry, dodge and feint timings (for example a 150 ms parry window) differ from the game’s Config (parry window 0.22 s). CLAUDE.md keeps Config as the standard and has the agent report differences for you to decide.

### Quality bar research: Performance and optimization

Researched 2026-12-16. Topic: client frame time on low-end phones and PCs, memory, server performance, networking, streaming. Strength labels: **official docs** (create.roblox.com), **staff** (Roblox employee post or Roblox newsroom), **named big-game dev / expert** (named developer of a shipped game, or a Roblox-invited guest expert), **community** (forum users, single tests). Dates are as shown on the page. Where a page showed no date, that is said.

---

#### 1. Findings

##### A. Budgets and targets

1. **Example baseline budget: under 1,000 draw calls and under 1,000,000 triangles** in the “Draw (scene)” render stats, on the chosen baseline device. Choose at least one baseline device and test on it all through development; Studio’s emulator is not accurate for memory because Studio runs server and client together. Source: “Design for performance”, https://create.roblox.com/docs/performance-optimization/design (no date shown). Strength: official docs.
2. **Tighter budgets from a Roblox-invited performance consultant (mid-2024): 500,000 triangles and 500 draw calls in scene; client memory under 1.3 GB so 2 GB phones work; client network receive under 50 KB/s, ideally under 40 KB/s, where physics updates begin to throttle; target Quality 10 at 60 FPS on 90%+ of phones and tablets.** UI draw calls over \~150 are a concern. Draw (depth) can be ignored because it disappears at lower quality. Each moving physics assembly costs about 0.4–0.9 KB/s, so roughly 40–60 moving assemblies fit the budget. Source: Peter “MrChickenRocket” McNeill, “Real world building and scripting optimization for Roblox” (Roblox Staff section guest article tied to his RDC 2024 talk), https://devforum.roblox.com/t/real-world-building-and-scripting-optimization-for-roblox/3127146 (Aug 20, 2024). Strength: named expert, published by Roblox.
3. **His demo game’s split of that budget:** map \~300k triangles / 300 draw calls, leaving \~200k / 200 for players, pets, pickups and effects. With up to 8 zones visible at once, each zone got \~40k triangles and \~40 draw calls. Measured average view was \~100 draw calls and \~150k triangles. Source: same as 2. Strength: named expert.
4. **Roblox staff raised the in-game client memory target to 1.3 GB** because their data shows going over 1.3 GB on Android substantially increases crash rates; target may vary by platform later. A user measured an empty baseplate at \~1,090 MB in the in-game display (Task Manager \~700 MB), so the overlay is not exact. Source: “As a Roblox developer it’s STILL currently impossible to hit the 200.00 MB memory target...”, staff reply by WheretIB, https://devforum.roblox.com/t/as-a-roblox-developer-it%E2%80%99s-still-currently-impossible-to-hit-the-20000-mb-memory-target-set-by-the-performance-stats/3971703 (Oct 2, 2025). Strength: staff.
5. **Roblox defines low-end as Android under 2 GB RAM; out-of-memory is one of the most common crash causes there.** The analytics insight appears when ≥5% of concurrent users are on <2 GB Android and their crash rate is much worse than average; staff said fewer than 10% of experiences see it, including some of the largest. Source: “Analytics: Optimize low-end Android crash rates, server memory and CPU performance”, https://devforum.roblox.com/t/analytics-optimize-low-end-android-crash-rates-server-memory-and-cpu-performance/3145364 (Sep 3, 2024). Strength: staff (official announcement).
6. **Roblox’s hardware testing guide: low-end devices (2–4 GB RAM) are the “bread and butter” of the user base. For games with 1,000+ concurrent players, roughly 65% of players are on Android and \~60% of those have 2–4 GB RAM.** Thermally limited devices can slow by up to 40% and sustained performance may last 30 s to 30 min, so test long sessions (popular games average 10–15 min). A Galaxy S8 ran a demanding game at 10–20 FPS and lost \~12% after 5 min. Use a fixed manual quality level when comparing changes. Roblox caps at 60 FPS by default even on 120 Hz screens. Source: “Hardware testing guide” (video page), https://create.roblox.com/docs/videos/hardware-testing-guide (no date shown). Strength: official docs.
7. **Benchmark-guide targets (community, updated Oct 2025):** test on Graphics Mode Manual at quality 10 (8 on very old devices); CPU and GPU frame time 33 ms is the upper limit, aim 15–20 ms; typical client memory today is 900–1,200 MB and most games sit near 1,500 MB. Test devices listed include 2 GB iPhone 8 / iPad 9.7 and 4 GB Galaxy S9. Source: TechSpectrum, “Improving Game Performance: Benchmarking, MicroProfiler, Developer Stats, and Developer Console”, https://devforum.roblox.com/t/improving-game-performance-benchmarking-microprofiler-developer-stats-and-developer-console/1002074 (Jan 23, 2021, updated Oct 5, 2025). Strength: community (author reportedly interned at Roblox).
8. **Server memory limit formula: 6.25 GiB + 100 MiB × the largest number of players ever connected; keep usage under 50% of it** (30 players ≈ 9.18 GiB total). Memory does not drop when players leave. Server heartbeat is capped at 60/s; consistently lower means a problem. Investigate client crash rate above \~2–3%. Under PlaceMemory watch GraphicsMeshParts, GraphicsTexture and Sounds. Source: “Identify performance issues”, https://create.roblox.com/docs/performance-optimization/identify (no date shown). Strength: official docs.
9. **Performance dashboard guidelines: client CPU time < 16 ms; server CPU time < 16 ms; server FPS ideally 60; server memory below 50% of total and below 3 GB.** Dashboard shows OOM exits, memory as % of device memory, and a Place Version breakdown to compare releases; roll back on severe regressions. Needs 100+ DAU. Source: “Performance dashboard”, https://create.roblox.com/docs/production/analytics/performance (no date shown). Strength: official docs.
10. **Use `DataModel.ServerLowMemoryWarning` for early warning; play long sessions to catch slow memory growth; confirm crash rate returns to baseline after a fix.** Source: “Monitor performance”, https://create.roblox.com/docs/performance-optimization/monitor (no date shown). Strength: official docs.
11. **Per-server memory cap was 6.4 GB in Aug 2024, with experiments to raise it** using a “dynamic formula based on multiple signals”. Source: “Increasing Server Memory Experiments”, https://devforum.roblox.com/t/increasing-server-memory-experiments/3105354 (Aug 6, 2024). Strength: staff (announcement).
12. **Memory APIs (`Stats:GetTotalMemoryUsageMb`, `GetMemoryUsageMbForTag`, etc.) return 0 on most Android devices since Dec 2025** unless `Stats.MemoryTrackingEnabled` is true; code that adapts quality to these numbers silently breaks on Android. Source: “\[Potential Action Required\] An Update to Memory Tracking: Introducing MemoryTrackingEnabled API”, https://devforum.roblox.com/t/potential-action-required-an-update-to-memory-tracking-introducing-memorytrackingenabled-api/3986299 (Oct 9, 2025; revised Dec 8, 2025). Strength: staff.

##### B. Rendering: draw calls, meshes, LOD, culling

13. **Batching: meshes with the same MeshId and material batch into one draw call even with different color, scale or rotation.** Instancing requires identical MeshContent and matching SurfaceAppearance or TextureContent. Each unique TextureId/DecalId counts as a separate material. Upload each mesh once and duplicate it in Studio; import maps piece by piece because the importer does not de-duplicate meshes. Sources: “Improve performance”, https://create.roblox.com/docs/performance-optimization/improve (no date shown), official docs; MrChickenRocket article (finding 2), named expert.
14. **Things that each cost extra draw calls: every ParticleEmitter (1 each), every Beam (1 each), transparent parts (they do not batch), SurfaceGuis and BillboardGuis (use their distance culling), many terrain materials in view, skinned meshes with many bones.** A forum user reported semi-transparent parts with decals/textures not batching; fixing it removed 100+ draw calls. Source: MrChickenRocket article appendix (finding 2). Strength: named expert.
15. **Baking cut draw calls: a townhouse went from 100+ parts / 12 draw calls to 6 meshes / 6 draw calls** by combining parts per material and re-importing. Keep material count low and use vertex color for variation; kitbash reusable meshes (an \~80-triangle beveled cube reused for walls). Source: MrChickenRocket article (finding 2). Strength: named expert.
16. **RenderFidelity Automatic (the default): under 250 studs highest detail, 250–500 medium, 500+ lowest.** Precise always renders full detail. Source: “RenderFidelity” enum, https://create.roblox.com/docs/reference/engine/enums/RenderFidelity (no date shown). Strength: official docs.
17. **Individual meshes cannot exceed 20,000 triangles; at most 4 bone influences per vertex.** Source: “General specifications” (meshes), https://create.roblox.com/docs/art/modeling/specifications (no date shown). Strength: official docs.
18. **Texture sizing: memory depends on pixel count, not file size; 1024² = 4× the memory of 512². Most images need at most 512², minor ones under 256². Compression or removing alpha does not reduce memory.** Rule of thumb: 5-stud object 256², 10-stud 512², 20-stud 1024². PBR maps max 1024² for characters; non-albedo maps on rigid accessories 256². Use one texture + `SurfaceAppearance.Color` tints instead of per-color textures; use trim sheets. Sources: “Memory consumption”, https://create.roblox.com/docs/projects/performance-optimization/memory (no date shown); “Texture specifications”, https://create.roblox.com/docs/art/modeling/texture-specifications (no date shown). Strength: official docs.
19. **Texture Streaming (live since Dec 2025): in Roblox’s test, texture memory fell 280 MB → 155 MB and download 236 MB → 110 MB.** Best practice: use atlases only when their textures are seen together on batchable parts (one needed texture pulls the whole atlas), keep texel density near-uniform across a mesh’s UVs. Not yet streamed: UI images, SurfaceGui textures, ParticleEmitter, Terrain, Sky; classic Shirts/Pants never. Low-end Android/iOS (<3.5 GB) have 4k disabled. Source: “Introducing Texture Streaming”, https://devforum.roblox.com/t/introducing-texture-streaming/4144855 (Dec 12, 2025, updated Mar 23, 2026). Strength: staff.
20. **4k textures are live (Jan 2026) for MeshPart, SurfaceAppearance, Texture, Decal, MaterialVariant, served only when the device has resources.** Staff suggest them for large surfaces and PBR detail. Source: “4k Texture Rendering”, https://devforum.roblox.com/t/4k-texture-rendering/4316229 (Jan 30, 2026). Strength: staff.
21. **Occlusion culling is automatic on all platforms (Android since Jan 27, 2025; terrain since Jun 23, 2025).** Not occluded and not occluders: avatars, lights, VFX, UI, shadows. Small-on-screen or highly detailed meshes are not used as occluders; CSG unions are occluded but never occlude. In The Haunt, P10 Android frame time improved \~33%. Interiors and cityscapes gain most; open arenas little. Source: “Occlusion Culling Now Live in Roblox Client”, https://devforum.roblox.com/t/occlusion-culling-now-live-in-roblox-client/3300953 (Dec 10, 2024, updated to Jun 23, 2025). Strength: staff.
22. **SLIM (Scalable Lightweight Interactive Models) is live: set `Model.LevelOfDetail = SLIM` on static world models; needs StreamingEnabled and a published place.** It merges parts into fewer draw calls and builds LODs. Excluded: models changed at runtime, animated models, models containing a Humanoid, Scale 0. Separate coplanar overlapping parts by \~0.01 studs to avoid z-fighting. `Workspace.EnableSLIMAvatars` renders far R15 player avatars cheaply: far scene \~170k vs \~2.6M triangles and \~4k vs \~60k client instances. NPCs and R6 are excluded from SLIM avatars; changes after CharacterAppearanceLoaded (tools, accessories, Highlights) exclude an avatar. Source: “SLIM”, https://create.roblox.com/docs/workspace/streaming/slim (no date shown). Strength: official docs.
23. **SLIM test scene: client instances 159,745 → 92,536, triangles 20M → 3.35M, draw calls 2,402 → 1,454.** Source: “Introducing Roblox SLIM”, https://about.roblox.com/newsroom/2025/12/introducing-roblox-slim-scalable-lightweight-interactive-models (Dec 5, 2025). Strength: staff (newsroom).
24. **Roblox’s SLIM renderer targets \~4.7M triangles on desktop, \~2.4M on tablet and \~1.1M on phone. Unique geometry used only once gains little and can exceed the memory budget (forcing low-res LODs); stable, reused structure works best; large but spatially sparse models make frustum and occlusion culling less efficient.** Source: “SLIM: Scaling User-Generated 3D Worlds on Roblox”, SIGGRAPH 2026 Advances course, https://www.advances.realtimerendering.com/s2026/content/SMAK\_SIG26\_SLIM-Scaling\_User-Generated\_3D\_Worlds\_on\_Roblox\_8\_Aug\_2026.pdf (Aug 8, 2026). Strength: staff (Roblox engineers’ talk).
25. **Roblox roadmap (Dec 2025): planned frustum-shaped instance streaming, improved mesh LoDs (early 2026), native code generation on Android (early 2026), improved physics solver (mid 2026); real-time OOM analytics by place version shipped.** Source: “Creator Roadmap: 2025 End of Year Recap”, https://devforum.roblox.com/t/creator-roadmap-2025-end-of-year-recap/4156739 (Dec 16, 2025). Strength: staff.
26. **`Workspace.MeshStreamingAndImprovedLoDs` exists (opt-in, 2026); a bug left meshes stuck at low LoD in \~50% of sessions until an experiment was rolled back (Sep 4, 2026).** Source: “Meshes intermittently stuck at low LoD in live sessions with MeshStreamingAndImprovedLoDs Enabled”, https://devforum.roblox.com/t/meshes-intermittently-stuck-at-low-lod-in-live-sessions-with-meshstreamingandimprovedlods-enabled/4818992 (Aug 18, 2026). Strength: community report with staff-attributed reply.
27. **Distance and zone culling in Lua: small details tagged and removed beyond 300 studs from the camera, checks only after the camera moves a set distance, capped at 50 per frame; whole zones de-parented on the client using hand-written visible-zone lists.** Reparenting many instances at once has a CPU cost, so limit frequency. Source: MrChickenRocket article (finding 2). Strength: named expert.
28. **Environment artist guide (2025): target \~500 draw calls for low-end; delete hidden interior faces in Blender; one 1024² texture beats four 512² textures; fully transparent parts are not rendered but still simulated; Roblox sorts transparency per instance back to front, so overlapping transparent objects are costly; FBX import ≤200 objects per file.** Source: BlackoutCedar, “Optimization For Roblox Environments”, https://devforum.roblox.com/t/optimization-for-roblox-environments/3844846 (Jul 27, 2025). Strength: community.
29. **Unions changed from a script (color/material) break instancing and recompute the whole object; reuse a small set of MeshIds with varied size/rotation/color (a forest built from 2 MeshIds).** Source: BullfrogBait, “MeshPart Usage, Performance & Optimizations”, https://devforum.roblox.com/t/meshpart-usage-performance-optimizations/1319217 (Jun 29, 2021). Strength: community (older).
30. **Creatures of Sonaria (Twin Atlas) hit Roblox memory limits; fixes were instance streaming, carving terrain from the bottom (cells 99M → 25M), replacing complex meshes with simplified hulls, and built-in Color/Material instead of textures.** Frontlines’ studio frames its goal as “Can we build a AAA game that downloads in 10 seconds?” Source: “Roblox Studio fidelity creator interviews”, https://about.roblox.com/newsroom/2026/07/roblox-studio-fidelity-creator-interviews-twin-atlas-fluorlite-maximillian-ecos (Jul 1, 2026). Strength: named big-game devs via Roblox newsroom.
31. **Frontlines’ producer: some players on 10–15-year-old devices still struggle; aim is that players never have to check their device.** Source: “Maximilian Studios on the success of Frontlines”, https://www.pocketgamer.biz/maximilian-studios-on-the-success-of-frontlines-you-dont-need-a-3000-rig-or-a-500-console-you-can-boot-it-up-on-your-mobile-device (Mar 21, 2023). Strength: named big-game dev.

##### C. Lighting, shadows, effects, UI

32. **Shadows are disabled automatically below graphics quality 4. Lower shadow cost by turning off CastShadow on small/distant parts and moving objects, Light.Shadows off where not needed, limiting light range/angle and light count, and disabling lights per room.** Source: “Improve performance” (finding 13). Strength: official docs.
33. **Use ShadowMap for big sunny outdoor maps; Future for indoor/complex scenes; keep shadow-casting Future lights sparse and away from moving geometry (swaying trees); non-shadow point/spot lights add little cost.** Shadow triangles and draw calls cost less than scene geometry. Source: MrChickenRocket article (finding 2). Strength: named expert.
34. **Light cost rises steeply with range; the max range is 120 (was 60). Fewer lights are better: five 120-range lights replaced twenty 60-range lights in a template.** Source: “Extended Light Ranges: Doubling the Limit to 120”, https://devforum.roblox.com/t/extended-light-ranges-doubling-the-limit-to-120/3954367 (Sep 23, 2025). Strength: staff.
35. **SpotLights and SurfaceLights are cheaper than PointLights; point-light shadows go in all directions and add many shadow draw calls; moving lights force re-rendering.** Source: BlackoutCedar (finding 28). Strength: community.
36. **Highlights: up to 255 render at once (extras silently ignored; disabled ones still take a slot). Adding/removing a Highlight can trigger a geometry rebuild and spike; change properties instead. The first visible Highlight costs up to 1 ms GPU on mobile; more add little. On mobile, cost grows with screen coverage. Invisible highlights cost nothing to render.** Source: “Highlighting objects”, https://create.roblox.com/docs/effects/highlighting (no date shown). Strength: official docs.
37. **ParticleEmitter: live particles = Rate × Lifetime. Setting Enabled false leaves existing particles until they expire; Clear() removes them. Keep pre-made effects disabled until needed. FlipbookFramerate max 30.** Source: “ParticleEmitter” API, https://create.roblox.com/docs/reference/engine/classes/ParticleEmitter (no date shown). Strength: official docs.
38. **Particles can be very costly on CPU and through overdraw: one test had 200–300 static particles drop a mid-range PC below 10 FPS; large overlapping particles cut FPS on high-end PCs too. BillboardGuis cost two draw calls per ImageLabel and heavy CPU when many move.** Source: Hexcede, “Improve the performance of ParticleEmitters”, https://devforum.roblox.com/t/improve-the-performance-of-particleemitters/3547121 (Mar 12, 2025). Strength: community (feature request with measurements).
39. **Scale `:Emit()` counts by graphics quality (quality level ÷ 10); keep emission rates low; hide GUIs with Visible rather than tweening off-screen; 9-slice images over UICorner; keep ViewportFrame models static.** Source: Mystifine et al., “Performance considerations, improvements, and optimizations when making a game”, https://devforum.roblox.com/t/performance-considerations-improvements-and-optimizations-when-making-a-game/817499 (Oct 12, 2020, updated Aug 12, 2023). Strength: community.
40. **CanvasGroup uses extra texture memory for its flattened image; memory is capped by QualityLevel and a group over the cap renders blank. Keep sizes static and counts low.** Source: “CanvasGroup” API, https://create.roblox.com/docs/reference/engine/classes/CanvasGroup (no date shown). Strength: official docs.

##### D. Physics, collision, queries

41. **Collision fidelity cost order: Box < Hull < Default < PreciseConvexDecomposition (most expensive). Box for small or non-interactable objects; Box or Hull for small–medium; for large complex objects build collision from invisible box parts. Collision geometry is stored in memory even when CanCollide is off, so use Box/Hull on non-colliding parts too.** Find precise meshes by filtering Explorer with `CollisionFidelity=PreciseConvexDecomposition`. Sources: “Improve performance” (finding 13); “Meshes”, https://create.roblox.com/docs/parts/meshes (no date shown); “Collisions”, https://create.roblox.com/docs/workspace/collisions (no date shown). Strength: official docs.
42. **Set CanTouch false on objects that do not need touch events. Collision-summary cost grows with the number of parts subscribed via BindToCollisionSummaries.** Source: “Collisions” (finding 41). Strength: official docs.
43. **CanQuery can only be turned off when CanCollide is off; with CanCollide, CanTouch and CanQuery all off, the part is excluded from all collision computations, which “can provide a significant performance benefit”.** Source: “New Part Collision Property: CanQuery”, https://devforum.roblox.com/t/new-part-collision-property-canquery-now-in-beta/1452707 (Sep 3, 2021). Strength: staff (announcement).
44. **Adaptive physics stepping (60/120/240 Hz islands) can improve physics performance up to 2.5×; fixed mode steps everything at 240 Hz (4 steps per frame). Use Fixed only for precise mechanisms (racing, tanks, destruction).** Anchor parts that do not need simulation; minimize joints/constraints; reduce self-collision (e.g. ragdoll limbs). Sources: “Adaptive timestepping”, https://create.roblox.com/docs/physics/adaptive-timestepping (no date shown); “Improve performance” (finding 13). Strength: official docs.
45. **Network ownership: server always owns anchored parts; client-owned parts are faster for the client and save server CPU but an exploiter controls them, including firing Touched on them. Validate touch-based hits on the server. Don’t change ownership often (jitter).** Source: “Network ownership”, https://create.roblox.com/docs/physics/network-ownership (no date shown). Strength: official docs.
46. **Raycasts got up to 10× faster for long rays in big dense maps (2021); max ray length 15,000 studs.** No official per-ray cost exists; a community user saw FPS drops at 500+ rays per frame. Sources: “Upgraded, Improved, and Faster Raycasts”, https://devforum.roblox.com/t/upgraded-improved-and-faster-raycasts/1420368 (Aug 17, 2021), staff; “Ideal number of raycasts/frame”, https://devforum.roblox.com/t/ideal-number-of-raycastsframe/1968393 (Sep 1, 2022), community.
47. **Moving 1,000 parts: server-side TweenService \~20 FPS; client Heartbeat CFrame updates with CanCollide/CanQuery/CanTouch off \~55–60 FPS; welding a group to one part and moving that part \~60 FPS.** Single tester, no hardware stated. Source: Wizzthepixelcat, “31 Methods for moving your parts efficiently”, https://devforum.roblox.com/t/31-methods-for-moving-your-parts-efficiently-dos-and-donts-list/2496519 (Jul 30, 2023). Strength: community.
48. **Moving 2,000 MeshParts on the server caused \~2,500 KB/s client receive; one remote telling clients to move them caused almost none.** FindFirstChild is \~8× slower than a stored reference. Source: WoloPoints, “The definitive tutorial to game optimization”, https://devforum.roblox.com/t/the-definitive-tutorial-to-game-optimization-everything-you-need-to-know/4629258 (May 10, 2026). Strength: community (developer of Conquest: Napoleonic Wars).

##### E. Characters, NPCs, animation, pathfinding

49. **Humanoid guidance: disable unused HumanoidStateTypes with SetStateEnabled; use AnimationController instead of Humanoid for static NPCs and consider a custom controller for moving NPCs; create the Animator on the client for large NPC counts and play animations only for nearby NPCs; pool NPC models; spawn NPCs only near players and cull when they leave; use Motor6D.Transform (not C0/C1) for procedural animation; attach parts to rigs from outside the model; avoid size/scale changes (rebuild FastClusters); `updateInvalidatedFastClusters` over 4 ms means too many avatar invalidations.** Source: “Improve performance” (finding 13) and “Computation”, https://create.roblox.com/docs/projects/performance-optimization/computation (no date shown). Strength: official docs.
50. **Measured bandwidth of plain Humanoid NPCs moved with MoveTo: 5 NPCs ≈ 4 KB/s, 25 ≈ 17 KB/s, 75 ≈ 40 KB/s, 200 ≈ 110 KB/s, 500 ≈ 160 KB/s** (above the \~50 KB/s throttle point). Custom replication: send at \~10 Hz, only NPCs that moved, quantize (Vector3int16 ≈ 6 bytes vs Vector3 ≈ 12, CFrame ≈ 20; each RemoteEvent ≈ 9 bytes overhead), interpolate on the client, spread client updates over frames (1,000 NPCs went from \~30 to \~60 FPS updating \~333 per frame), move with BulkMoveTo. Source: Downrest, “Performance tips (network bandwidth, client framerate, etc.) for custom NPC replication”, https://devforum.roblox.com/t/performance-tips-network-bandwidth-client-framerate-etc-for-custom-npc-replication/4202236 (Dec 31, 2025, updated Feb 1, 2026). Strength: community (measured).
51. **Pets/coins pattern from a published demo: entities exist only as server data; the server sends spawn/target events; each client builds and moves the models locally (raycast for ground height, skip raycast and PivotTo when unchanged); no humanoid rigs (“heavy on bandwidth and CPU”).** Spatial hash (10-stud cells, check 9 cells) beat GetPartBoundsInRadius for pickup checks. Source: MrChickenRocket article (finding 2). Strength: named expert.
52. **Humanoid states raycast constantly; put NPC body parts in a non-colliding CollisionGroup; parent far NPCs out of Workspace; Box collision and Automatic render fidelity on NPC MeshParts. Problems reported at 100+ NPCs (humanoid physics + replication).** Source: Intended\_Pun, ForeverHD and others, “How to Optimize Humanoids”, https://devforum.roblox.com/t/how-to-optimize-humanoids/389801 (Nov 17, 2019). Strength: community (older).
53. **Pathfinding: a path fails if the straight line exceeds 3,000 studs; node budget 20,000; recompute only when Path.Blocked fires at or ahead of the current waypoint, not on a timer; larger WaypointSpacing gives fewer waypoints.** Source: “Character pathfinding”, https://create.roblox.com/docs/characters/pathfinding (no date shown). Strength: official docs.
54. **Pathfinding with 100+ NPCs chasing players lags** (community statement). No official per-call cost was found. Sources: WoloPoints (finding 48); “Realistic Limits of PathfindingService”, https://devforum.roblox.com/t/realistic-limits-of-pathfindingservice/616790 (Jun 8, 2020). Strength: community.
55. **Animation throttling (opt-out via Workspace.ClientAnimatorThrottling) lowers animation update rate on characters that are not highly visible; stronger when all parts are off-screen.** Source: “Animation Throttling is Moving to Opt-out”, https://devforum.roblox.com/t/animation-throttling-is-moving-to-opt-out/1745000 (Apr 5, 2022). Strength: staff.
56. **Interpolation throttling drops remotely-owned mechanisms outside the client’s simulation radius to 30 Hz when interpolation costs \~1 ms+.** Source: “New Optimization Feature: Interpolation Throttling”, https://devforum.roblox.com/t/new-optimization-feature-interpolation-throttling/796195 (Sep 29, 2020). Strength: staff (announcement).
57. **Server Authority (released 2026): client prediction with resimulation; at 100 ms latency a correction can cost \~6.25× the simulation load of a client-authoritative game, so it raises client CPU, especially on low-end. Predicted logic must run under `RunService:BindToSimulation`, not Heartbeat/RenderStepped; inputs go through InputActions; no built-in server rewind for hit detection yet.** Source: Khanovich, “Server Authority - Tech Deep Dive + Engineering Insights”, https://devforum.roblox.com/t/server-authority-tech-deep-dive-engineering-insights/4624565 (May 8, 2026). Strength: staff.

##### F. Networking

58. **UnreliableRemoteEvent: payloads over 1,000 bytes are dropped; delivery unordered and not guaranteed. Client→server remotes are rate-limited to \~500 requests/s per client, shared by all remotes of that type.** Use for short-lived effects and continuously changing data. Source: “UnreliableRemoteEvent” API, https://create.roblox.com/docs/reference/engine/classes/UnreliableRemoteEvent (no date shown). Strength: official docs.
59. **Prefer RemoteEvent over RemoteFunction when no result is needed (less traffic, no yield).** Source: “RemoteEvent” API, https://create.roblox.com/docs/reference/engine/classes/RemoteEvent (no date shown). Strength: official docs.
60. **Unreliable events may be dropped to save bandwidth or CPU on top of packet loss and are not prioritized over reliable traffic; limit raised to 1,000 bytes in Mar 2025 (was 900).** Source: “Introducing UnreliableRemoteEvents”, https://devforum.roblox.com/t/introducing-unreliableremoteevents/2724155 (Nov 29, 2023, updated Mar 12, 2025). Strength: staff.
61. **Networking rules from docs: replicate state on change, not every frame; throttle input-driven remotes; send only what changed (the item bought, not the inventory); avoid big payloads in one remote; never replicate purely visual instances (explosions, spell effects, first-person viewmodels); tween on the client (server tweens replicate every frame); strip animation metadata from rigs that are cloned often; load large instance trees in chunks.** Source: “Improve performance” (finding 13). Strength: official docs.
62. **A RemoteFunction round trip takes about two network frames regardless of size; pack numbers in binary (string.pack/buffers) instead of JSON; minimize remote call count.** Source: Kironte et al., “Custom Character Replication Research”, https://devforum.roblox.com/t/custom-character-replication-research/733474 (Aug 20, 2020). Strength: community.
63. **Optimize when total network data exceeds \~100 KB/s; strip dictionary keys (send arrays), send only needed fields, buffers for small integers.** Source: WoloPoints, “The Bandwith Art”, https://devforum.roblox.com/t/the-bandwith-art-learning-how-to-optimize-and-improve-your-game-network-performance/3865361 (Aug 7, 2025). Strength: community.

##### G. Streaming

64. **StreamingEnabled defaults: StreamingMinRadius 64, StreamingTargetRadius 1024. Docs recommend StreamOutBehavior = Opportunistic, StreamingIntegrityMode = PauseOutsideLoadedArea, ModelStreamingBehavior = Improved.** Streaming applies only to Workspace descendants. Streamed-out instances are parented to nil and local property changes can be lost. Client physics runs only in streamed areas. Source: “Instance streaming”, https://create.roblox.com/docs/workspace/streaming (no date shown). Strength: official docs.
65. **Model streaming modes: Atomic models stream as a unit (WaitForChild the model, not its parts); Persistent models never stream out and should be rare (“overuse hurts performance”; wait for Workspace.PersistentLoaded); PersistentPerPlayer for per-player needs. Each extra replication focus costs about as much as another player (one player with 9 moving foci ≈ 10 players). Avoid moving assemblies with very large instance counts (network and CPU spikes).** Source: “Instance streaming” (finding 64). Strength: official docs.
66. **Instance streaming is the highest-impact way to cut client memory; with streaming on, reduce Persistent use and lower Min/Target radius to stream more aggressively.** Source: “Memory consumption” (finding 18). Strength: official docs.
67. **Streaming join test: Modern City template joined in \~1.4 s with streaming vs \~3 s without.** Community: terrain spikes with radius below 96; streaming does not fix runtime cost in very dense worlds. Source: “Updates to Streaming Enabled”, https://devforum.roblox.com/t/updates-to-streaming-enabled/2391960 (May 24, 2023). Strength: staff (with community replies).
68. **Streaming-in can cause frame spikes of 10–50 ms (Replicator ProcessPacket and bulk instance creation). Staff shipped a partial fix in May 2026 and more work is pending; users hid spikes with a larger radius and Opportunistic stream-out.** Source: “Streaming in/out causing massive lag spikes”, https://devforum.roblox.com/t/streaming-inout-causing-massive-lag-spikes/4010658 (Oct 16, 2025 – Oct 2026). Strength: community reports with staff replies.
69. **On a 2 GB device (\~800 MB usable by Roblox), streaming with Min 64 / Target 96 / LowMemory could stream in faster than it freed memory and crash; staff said low-RAM memory management was improved (Nov 2025).** Source: “Streaming Enabled Can Run Over Memory Management to Crash Client”, https://devforum.roblox.com/t/streaming-enabled-can-run-over-memory-management-to-crash-client/3305729 (Dec 14, 2024). Strength: community report with staff replies.
70. **One developer saw server “compute efficiency” fall from 100–130% to 20–40% after enabling streaming; server memory \~1.8 GB.** No staff answer. Source: “Does StreamingEnabled make server performance worse?”, https://devforum.roblox.com/t/does-streamingenabled-make-server-performance-worse/3173053 (Sep 26, 2024). Strength: community (single report).

##### H. Scripting, CPU, memory hygiene

71. **At 60 FPS each frame has 16.67 ms. Prefer events over per-frame code; keep RunService frame events (PreRender, PreSimulation, Heartbeat...) for work that truly needs every frame; split long work (e.g. 5 ms per frame over 20 frames). A 100 ms task every frame caps the game at 10 FPS.** Source: “Design for performance” (finding 1). Strength: official docs.
72. **Memory hygiene: disconnect every connection; enable Workspace.PlayerCharacterDestroyBehavior or clean player/character objects on leave; remove player entries from tables; watch LuaHeap, InstanceCount and PlaceScriptMemory for growth; server leaks matter because servers run for days.** Sources: “Improve performance” and “Memory consumption” (findings 13, 18). Strength: official docs.
73. **Load times: keep ReplicatedStorage lean (clients download all of it; put the rest in ServerStorage); ReplicatedFirst only for the loading screen; PreloadAsync only loading-screen images, key menu images and the start area, with a Skip button; never preload the whole Workspace; don’t rely on RequestQueueSize; spread startup work over frames.** Source: “Improve performance” (finding 13). Strength: official docs.
74. **Parallel Luau: parallelism needs separate Actors (scripts in one Actor run in sequence); docs use 64+ actors for per-player raycast validation even on 4-core machines; group by logic unit; `require` only in serial; frequent task.synchronize limits gains; parallel code generally cannot write the DataModel.** A community note: client parallel threads are capped at 3. Sources: “Parallel Luau”, https://create.roblox.com/docs/scripting/multithreading (no date shown), official docs; Downrest (finding 50), community.
75. **Native code generation (`--!native` / `@native`) helps numeric, frequently-called functions; it runs on the server and (per docs) on Android clients only; costs startup time and memory, and total native code per game is capped (per-module 1M instructions). Use `@native` on hot functions with typed arguments (e.g. Vector3), not on every script.** Source: “Native code generation”, https://create.roblox.com/docs/luau/native-code-gen (no date shown). Strength: official docs.
76. **Luau: build objects with table literals, `table.create` for known sizes, avoid temporary tables/allocations in tight loops (GC assists stall scripts), use generalized iteration, use the native `vector`/Vector3 types, never use getfenv/setfenv/loadstring.** Source: “Performance”, https://luau.org/performance (no date shown). Strength: official docs (Luau).
77. **Small audio clips are decompressed into memory, long ones streamed from disk (CPU cost); a user-uploaded 42 s clip took \~7.5 MB. Load audio only when needed.** Sources: “User-uploaded audios use much more client memory...”, staff reply by ReallyLongArms, https://devforum.roblox.com/t/user-uploaded-audios-use-much-more-client-memory-than-roblox-uploaded-audios/2196654 (Feb 24, 2023), staff; “Memory consumption” (finding 18), official docs.

##### I. Profiling and terrain

78. **MicroProfiler: Ctrl+F6. Orange frame = scripts/physics/animation bound; blue = render bound; red = render bound with GPU wait > 2.5 ms (object complexity, texture size, effects). Profile phones by turning MicroProfiler on in the client settings and opening the shown IP:port (example 1338) from a PC; desktops can hide problems. Tag code with `debug.profilebegin/profileend`.** Render stats: Ctrl+Shift+F2 in Studio, Shift+F2 / Ctrl+F2 in client; network stats Shift+F3 (Shift+1 for streaming); memory F9 / Ctrl+F7. Sources: “MicroProfiler”, https://create.roblox.com/docs/performance-optimization/microprofiler (no date shown), official docs; MrChickenRocket (finding 2).
79. **Terrain: keep terrain voxels under \~100M; hollowing terrain reported +15–48 FPS; \~75k parts suggested as a mobile ceiling; decals under 500×500 for mobile; do not use “anti-lag” scripts.** Source: Craixzo, “The Hitchhiker’s Guide To Optimization”, https://devforum.roblox.com/t/the-hitchhikers-guide-to-optimization-optimize-your-game-using-just-one-post-instead-of-many/3358345 (Jan 8, 2025, updated Dec 12, 2025). Strength: community.
80. **Server CPU is now allocated dynamically per server; a 2025–26 bug degraded full servers until fixed in early 2026; staff cite 200+ player battles running normally. Send a MicroProfiler capture with any report.** Source: “Significantly degraded performance since Server CPU Allocation update”, https://devforum.roblox.com/t/significantly-degraded-performance-since-server-cpu-allocation-update/4070777 (Nov 14, 2025; staff reply Jul 8, 2026). Strength: staff reply.

---

#### 2. Candidate rules (for CLAUDE.md)

Budgets and gates

- R1. Per-view budget, measured with Render Stats at Quality 10 on the baseline phone in the busiest hub and raid views: Draw (scene) ≤ 500, scene triangles ≤ 500k, Draw (UI) ≤ 150. Hard fail above 1,000 draw calls or 1M triangles. \[1, 2, 3, 28\]
- R2. Split each view budget: static map ≤ 60% (300 draws / 300k tris), players + creatures + loot + VFX ≤ 40%. \[3\]
- R3. Client memory (Performance Stats / F9 total) ≤ 1.3 GB on the baseline phone after a 20-minute raid; raise an issue at 1.1 GB. \[2, 4, 7\]
- R4. Baseline test devices: one 2–3 GB Android phone (e.g. 2017–2019 mid-range) and one 2 GB iPhone; test at Graphics Mode Manual, Quality 10 and Quality 1, for ≥ 20 minutes (thermal). Never accept Studio emulator numbers for memory. \[1, 5, 6, 7\]
- R5. Frame time on the baseline phone: median ≤ 16.7 ms in hub, ≤ 25 ms (40 FPS) worst sustained in raid; MicroProfiler spikes > 50 ms are bugs. \[6, 9, 71, 78\]
- R6. Server: heartbeat ≥ 55/s at full lobby with max creatures; server CPU ≤ 16 ms/frame; server memory ≤ 3 GB and ≤ 50% of (6.25 GiB + 100 MiB × max players). \[8, 9\]
- R7. Client network receive ≤ 50 KB/s sustained (target 40) in a full raid firefight; client send ≤ 10 KB/s. \[2, 50, 63\]
- R8. Every release: compare Performance dashboard by place version (FPS, OOM exits, crash rate); roll back if crash rate rises > 1 point or exceeds 3%. \[8, 9, 10\]
- R9. Do not drive quality settings from Stats memory APIs; if used, check `Stats.MemoryTrackingEnabled` first and treat false as “unknown”. \[12\]
- R10. Server scripts connect `game.ServerLowMemoryWarning` (DataModel) to shed optional content (despawn idle creatures, clear caches). \[10\]

Blender meshes and textures

- R11. Every Blender mesh ≤ 20,000 triangles (hard engine limit); props ≤ 2,000, small clutter ≤ 500, weapons first-person ≤ 10,000; delete interior faces before export. \[17, 28\]
- R12. One MeshId per distinct prop shape; variants via scale/rotation/Color, never re-imported duplicates. Audit: group MeshParts by name; one name with many MeshIds is a duplicate bug. \[13, 29, 24\]
- R13. Max one material/texture set per mesh; environment props share trim sheets; texture size by size on screen: ≤ 256² for props under 5 studs, ≤ 512² default, 1024² only for large walls/hero assets and first-person weapons; no 4k except large architectural surfaces. \[18, 19, 20\]
- R14. Atlas textures only for props that appear together; keep texel density uniform per mesh. \[19\]
- R15. Prefer built-in materials / MaterialVariant for terrain-like and large surfaces; SurfaceAppearance only where PBR detail is visible up close; tint with SurfaceAppearance.Color instead of new textures. \[18, 28, 30\]
- R16. RenderFidelity: Automatic for all MeshParts; Precise is forbidden except whitelisted landmarks (≤ 10 per place). \[16, 29\]
- R17. No script-modified unions; static unions are exported from Blender as MeshParts. Unions never used for walls that should occlude. \[21, 29\]
- R18. Static world models (buildings, ruins, vehicles that never move): `Model.LevelOfDetail = SLIM`, no Humanoid inside, no runtime property changes, coplanar overlaps separated ≥ 0.01 studs. \[22, 24\]
- R19. Build interiors and town blocks with large solid walls so occlusion culling works; don’t rely on thin detailed meshes or unions as occluders. \[21\]

Transparency, lights, VFX, UI

- R20. Transparency only 0 or 1 on world parts, except glass/foliage cards listed in an allowlist; never stack transparent layers (foliage cards overlap ≤ 2 deep). \[1, 14, 28\]
- R21. Lighting: ShadowMap for outdoor raid zones; Future allowed only in the hub/interiors. Shadow-casting lights: ≤ 4 visible at once, none on swaying foliage; prefer Spot/Surface lights over Point; Range ≤ 60 unless justified; lights in a room disabled when the player is not in or near it. \[32, 33, 34, 35\]
- R22. CastShadow = false on all props under \~2 studs, on interior clutter, and on moving debris. \[32, 33\]
- R23. Every ParticleEmitter/Beam counts as a draw call: ≤ 30 emitters active in view; Rate × Lifetime ≤ 100 live particles per emitter; scale Emit counts by quality level; disable emitters beyond 150 studs. \[14, 37, 38, 39\]
- R24. All VFX, tracers, impacts, muzzle flashes, viewmodels and loot spin are created on clients from a remote message; the server never creates purely visual instances. \[48, 61\]
- R25. Highlights (loot/creature outlines): reuse one Highlight per highlighted object and toggle properties; never create/destroy per frame; ≤ 30 active. \[36\]
- R26. BillboardGui/SurfaceGui: set MaxDistance on every one (≤ 100 studs); no per-loot BillboardGui beyond the nearest 10 items. \[14, 38\]
- R27. CanvasGroup only with static sizes, ≤ 3 per screen. \[40\]

Physics and collision

- R28. Decorative MeshParts: CanCollide false, CanTouch false, CanQuery false, CollisionFidelity Box. Walls/floors that block bullets: CanQuery true, CanTouch false, Box/Hull; Default only where shape matters (doorways); PreciseConvexDecomposition forbidden without a written reason. Test: Explorer filter `CollisionFidelity=PreciseConvexDecomposition` returns only allowlisted parts. \[41, 42, 43\]
- R29. Everything static is Anchored; PhysicsSteppingMethod = Adaptive. \[44\]
- R30. Unanchored physics props in a raid: ≤ 40 moving at once (≈ 0.4–0.9 KB/s each). Debris becomes anchored after it settles. \[2, 51\]
- R31. Never trust Touched on client-owned parts for damage or looting; validate on server. \[45\]

NPCs and creatures

- R32. Creatures: no Humanoid. Server holds creature state (position, target, health) as data; clients render rigs with AnimationController, interpolate, and play animations locally. \[49, 50, 51, 52\]
- R33. Creature replication: one batched UnreliableRemoteEvent at 10–15 Hz with quantized positions (int16) for creatures that changed; payload ≤ 900 bytes per packet; reliable remotes only for spawn/death/damage results. \[50, 58, 60, 62\]
- R34. Creatures exist only near players (activate ≤ 250 studs, despawn/pool beyond 300); pool models instead of Destroy/Clone. Client updates spread over frames (≤ 50 creature transforms per frame) using BulkMoveTo. \[27, 49, 50\]
- R35. Max 40 active creatures per raid server; benchmark before raising. \[50, 52, 54\]
- R36. Pathfinding: compute only on target change or Path.Blocked, never every frame or on a timer < 1 s; share paths between creatures going the same way; straight-line steering when line of sight exists. \[53, 54\]
- R37. If any Humanoid is kept (players), disable unused states (Climbing, Swimming, Seated, etc.) with SetStateEnabled on both server and client. \[49, 52\]
- R38. Animation work uses Motor6D.Transform; never re-parent rig parts or rescale rigs at runtime. \[49\]

Networking

- R39. No remote fires every frame. Input-driven remotes throttled (e.g. fire ≤ 20/s). Total client→server ≤ 60 remote calls/s. \[58, 61\]
- R40. Remotes send deltas and ids, never whole inventories or tables with string keys in hot paths; use buffers for position/aim data. \[61, 62, 63\]
- R41. RemoteFunctions only for request/response UI flows, never in gameplay loops. \[59, 62\]
- R42. No server-side TweenService on anything that moves often; tween on clients. \[47, 61\]

Streaming and loading

- R43. StreamingEnabled on for hub and raid places. StreamOutBehavior Opportunistic, StreamingIntegrityMode PauseOutsideLoadedArea, ModelStreamingBehavior Improved; StreamingMinRadius 128 (≥ 96 to avoid terrain spikes), StreamingTargetRadius 512–768 in raids. Measure ProcessPacket spikes and adjust. \[64, 66, 67, 68, 69\]
- R44. Persistent models: ≤ 5 per place, each with a written reason; everything else Atomic or Nonatomic, and client code tolerates parts streaming out (no WaitForChild chains on world parts; use CollectionService tags with added/removed handlers). \[64, 65\]
- R45. Each raid zone is its own place (teleport from hub) so a client only ever loads one zone; accept the extra join time per teleport and keep it within R47. \[1 (the “Design for performance” page advises splitting large places with teleports), 30\]
- R46. ReplicatedStorage holds only assets clients need soon; maps and unused zone content live in ServerStorage. ReplicatedFirst holds only the loading screen. PreloadAsync only for loading-screen and start-area assets, with a Skip button. \[73\]
- R47. Join-to-control time ≤ 10 s on the baseline phone on 4G. \[30, 67, 73\]

Scripting

- R48. No per-frame work in RunService events except camera, viewmodel, interpolation; everything else event-driven or throttled loops. Heavy jobs split ≤ 4 ms per frame. \[71\]
- R49. Every connection is owned by a cleanup object (Trove/Janitor) and disconnected; PlayerCharacterDestroyBehavior Enabled; player tables cleared on PlayerRemoving. Test: InstanceCount and LuaHeap flat (±5%) across 5 consecutive raids on one server. \[72\]
- R50. Parallel Luau (Actors) for server hit validation and creature AI sensing when profiling shows > 4 ms; group by system, `require` in serial. \[74\]
- R51. `@native` only on profiled hot numeric functions with typed arguments. \[75\]
- R52. No `print`/`warn` in hot paths of published builds; no getfenv/setfenv/loadstring; preallocate with table.create; no table allocation inside per-frame loops. \[48, 76\]
- R53. Audio: Sound instances created when needed and pooled; music loaded per zone, not all at join. \[77\]

Profiling

- R54. Every new system ships with `debug.profilebegin` labels and a MicroProfiler dump from the baseline phone attached to its PR. \[78\]

---

#### 3. Disagreements

- **Draw-call and triangle budget.** Official docs give ≤ 1,000 draw calls and ≤ 1M triangles as an example baseline \[1\]. The Roblox-published guest expert \[2\] and two community guides \[28, Curs1der 2025 tutorial https://devforum.roblox.com/t/tutorial-roblox-optimization-guide-memory-draw-calls-and-network-tips/3881861\] use \~500. Roblox’s SLIM renderer targets \~1.1M triangles on phones \[24\] but that is after SLIM merging. Rules above use 500 as target and 1,000 as hard limit.
- **Client memory target.** Old in-game target 200 MB; staff now say 1.3 GB \[4\]; community guides say 900–1,200 MB typical and \~1,500 MB common \[7\]; a 2 GB device may give Roblox only \~800 MB \[69\]. Rules use 1.3 GB with warning at 1.1 GB, but true 2 GB devices may need less.
- **Network receive ceiling.** 50 KB/s (ideal 40) \[2, 50\]; community guides say optimize above \~80–100 KB/s \[48, 63\]. An older thread argued the cap is 50 kilobits, not kilobytes \[62\]. Rules use 50 KB/s.
- **RenderFidelity.** Docs and most guides: Automatic default, avoid Precise \[13, 16\]. BlackoutCedar: Performance for \~95% of objects \[28\]. A community reply says Automatic “does literally nothing most of the time” (Unions vs MeshParts 2023, https://devforum.roblox.com/t/unions-vs-meshparts-2023/2638232). Another commenter says draw calls matter more than fidelity \[79 source replies\].
- **CastShadow.** Docs and the expert recommend turning it off on small/distant parts \[2, 32\]; a commenter on \[2\] said documentation states it does not help performance; bug reports say shadow updates still happen for CastShadow-false parts (search results, not read in full).
- **Per-mesh triangle limit.** Docs: 20,000 \[17\]. BlackoutCedar: 21k via 3D Importer, 10k via other importers \[28\].
- **Texture atlasing.** BlackoutCedar: one 1024² beats four 512² \[28\]. Staff texture-streaming post: atlas only when textures are seen together, because one visible texture pulls the whole atlas \[19\].
- **SurfaceAppearance vs textures on mobile.** Craixzo says prefer SurfaceAppearance over Texture objects on mobile \[79\]; BlackoutCedar says minimize SurfaceAppearances for load and performance \[28\]; Twin Atlas used built-in Color/Material plus SurfaceAppearance \[30\]. No benchmark found.
- **Terrain hollowing.** Craixzo reports +15–48 FPS from hollowing; a reply cited a 2021 Roblox post saying flat-bottomed terrain performs better \[79\]. Twin Atlas carved terrain from the bottom to cut cells 99M → 25M \[30\].
- **Persistent models.** Craixzo: set problem models to Persistent \[79\]; docs and a reply: Persistent is rare and removes streaming’s benefit \[65, 79\].
- **Streaming on or off.** Docs: on for most places \[1, 66\]. WoloPoints: off for network-heavy RTS games \[48\]. Community reports of server-cost increase \[70\], stream-in spikes \[68\] and low-RAM crashes \[69\]; staff say fixes are ongoing.
- **Native codegen on client.** Docs say client support is Android only \[75\]; WoloPoints and a Hitchhiker’s-guide reply say server only (older info); roadmap planned Android for early 2026 \[25\].
- **Light ranges.** Staff: one big light can replace several small ones \[34\]; BlackoutCedar and the expert: keep light areas small and lights few \[2, 35\]. Both agree fewer shadow-casting lights is better.
- **FindFirstChild speed.** WoloPoints: \~8× slower than a stored reference \[48\]; a reply noted Studio-specific optimizations may distort tests.

---

#### 4. Sources tried that refused

- devforum.roblox.com/t/checklist-for-building-optimization/3232350 — redirected to create.roblox.com/maintenance (302).
- devforum.roblox.com/t/in-depth-explanation-of-robloxs-remoteevents-instance-replication-and-physics-replication-w-sources/1847340 — redirected to maintenance (302).
- devforum.roblox.com/t/client-beta-introducing-scalable-lightweight-interactive-models-slim/4034709 — redirected to maintenance (302); the SLIM docs page and newsroom article were used instead.
- devforum.roblox.com/t/full-release-ship-fair-and-competitive-games-with-server-authority/4727993 — redirected to maintenance (302); the staff deep-dive post was used instead.
- reddit.com (r/robloxgamedev search) — blocked (“SITE\_BLOCKED”). Not retried through any copy.
- YouTube — not reachable from here; not tried.
- X/Twitter — web searches returned no relevant posts from known Roblox developers; nothing fetched.
- No primary posts were found from the developers of Deepwoken, Blackhawk Rescue Mission 5, Pressure, Doors, Dead Rails, Jailbreak, Arsenal, Phantom Forces, Bad Business or Rivals on performance; searches returned only community threads.

### Quality bar research: Models and materials (Blender to Roblox)

Researched 2026-12-16. Strength labels: **official docs**, **staff** (Roblox staff post or Roblox-run announcement/newsroom), **named big-game dev** (lead of a known high-CCU or showcase studio), **industry** (AAA/professional game-art source outside Roblox), **community** (DevForum users, forum threads, tutorials).

Unit note used below: 1 stud is about 0.28 m (Roblox’s own Beyond the Dark write-up, finding 23). So 512 px/m is about 143 px/stud, and 128 px/stud is about 457 px/m.

---

#### 1. Findings

##### A. Hard engine limits and specs

1. **Mesh limits.** One mesh can have at most 20,000 triangles (about 65,535 vertices). Studio auto-decimates anything over the limit; reducing it yourself gives you control. Each MeshPart dimension is capped at 2,048 studs (bigger imports are scaled down). A vertex can be weighted to at most 4 bones. Roblox uses metalness/roughness PBR, normal maps are OpenGL tangent space (Y+) with a MikkTSpace basis, and each triangle can have only one material, so split meshes by material. Source: “Onboarding for artists”, https://create.roblox.com/docs/onboarding/artists (read 2026-12). **Official docs.**
2. **General mesh specs.** 20,000 triangles per individual mesh. Meshes must have volume (no zero-thickness geometry). Bones/joints frozen at scale 1,1,1 and rotation 0,0,0; root joint at 0,0,0; max 4 influences per vertex; no influences on the root bone. Cage meshes are named `<mesh>_InnerCage` / `<mesh>_OuterCage`. Source: “General specifications”, https://create.roblox.com/docs/en-us/art/modeling/specifications.md. **Official docs.**
3. **Importer cap differences (community reports).** A 2025 optimization guide says the 3D Importer caps at about 21k triangles while the Asset Manager and other upload paths cap at 10k. A Feb 2024 thread reports the Asset Manager path heavily downscaling a 24,000-vertex mesh, with users saying Import 3D avoids it. Users were still asking for the 20k cap to be raised in Dec 2025 and May 2026, with no staff reply, so it was still in force in mid-2026. Sources: “Optimization For Roblox Environments” (BlackoutCedar, credits Roblox Rendering team input), https://devforum.roblox.com/t/optimization-for-roblox-environments/3844846, 2025-07-27; “Roblox Heavily Downscaling Mesh Assets”, https://devforum.roblox.com/t/roblox-heavily-downscaling-mesh-assets/2823001, 2024-02-04; “Increase Triangle Limit”, https://devforum.roblox.com/t/increase-triangle-limit/4141468, 2025-12-10; “Increase the max triangle limit”, https://devforum.roblox.com/t/increase-the-max-triangle-limit/4650221, 2026-05-23. **Community.**
4. **Roblox’s stated direction: upload at full fidelity.** In a Dec 2025 Tech Talk, Roblox leaders said creators should be able to “upload that car however you’ve built it” and let cloud transcoding (SLIM) make lower LODs and compressed textures per device; low-end Android RAM target mentioned as 2 GB. This is direction, not a current spec; the 20k per-mesh cap still applies (findings 1-3). Source: “Roblox Tech Talks Episode 30: SLIM and cloud transcoding”, https://about.roblox.com/newsroom/2025/12/roblox-tech-talks-episode-30-slim-and-cloud-transcoding, 2025-12-01. **Staff.**
5. **SurfaceAppearance (PBR) rules.** Five maps: ColorMap (alpha in its channel), NormalMap, RoughnessMap, MetalnessMap, EmissiveMaskContent (with EmissiveStrength/EmissiveTint). All maps should match the color map’s size. Only OpenGL tangent-space normals (flat = 127,127,255); DirectX normals are wrong. Works on MeshPart only. Generally cannot be changed by scripts at runtime because the engine pre-processes it; `SurfaceAppearance.Color` is the live-tintable multiplier. Metalness is usually 0% or 100%. For rough surfaces add about 0.1 roughness for consistent lighting. Hide texture seams, because normal maps accentuate them. Test materials across several lighting setups. Source: “PBR textures (Surface appearance)”, https://create.roblox.com/docs/art/modeling/surface-appearance.md. **Official docs.**
6. **AlphaMode.** Overlay (default) shows MeshPart.Color through transparent areas; Transparency cuts the mesh out; TintMask tints selectively; Opaque is a beta. For cutouts (foliage) set MeshPart.Transparency to 0; for soft semi-transparency use at least 0.02 (0.01 may act opaque). For tint masks author the color map near-white. Source: same page as finding 5. **Official docs.**
7. **Texture specs.** Uploads: .png, .jpg, .tga, .bmp. One UV set per component; all UVs in 0-1 space; overlapping UVs allowed. A mesh object can have only one material assigned. Suggested sizes by object scale: 5x5 studs -> 256, 10x10 -> 512, 20x20 -> 1024. Reference densities: a default Part shows 1024x1024 across an 8x8 stud face (128 px/stud); terrain shows 512 across 8x8 studs (64 px/stud); PBR budget about 256x256 per 2x2x2 studs. Map formats: albedo RGB 24-bit, normal RGB 24-bit OpenGL tangent, roughness/metal/emissive 8-bit grayscale. (The page still says texture maps “support up to 1024x1024”; see finding 8 for the newer 4K rule.) Source: “Texture specifications”, https://create.roblox.com/docs/art/modeling/texture-specifications.md. **Official docs.**
8. **4K textures are live (since Jan 2026).** Up to 4096x4096 renders on MeshPart (skinned and unskinned), SurfaceAppearance, Texture, Decal and MaterialVariant. You may upload up to 8K; it is stored at original quality and transcoded to 4K. Clients only get the high resolution if they have the memory and the engine judges it justified for that object and view; weaker devices get a lower mip. Depends on Texture Streaming. Longer import/transcode times. Source: “4k Texture Rendering” (Rendering team), https://devforum.roblox.com/t/4k-texture-rendering/4316229, 2026-01-30. **Staff.**
9. **Texture Streaming (shipped; client rollout from 2026-03-23).** Textures load at baseline first, then mips rise per object importance (distance, screen footprint) within a memory budget. Modern City template: time to baseline 20.6 s -> 3.0 s, texture memory 280 MB -> 155 MB, download 236 MB -> 110 MB. Covers MeshPart, SurfaceAppearance, Texture, Decal, MaterialVariant; ParticleEmitter, SurfaceGui, Terrain, Sky not yet. Staff best practices: use texture atlases only for parts that are normally seen together (an atlas needed at one mip streams the whole atlas at that mip); keep texel density near-uniform across UV-mapped meshes; watch memory on not-yet-streamed instances like ParticleEmitter. Source: “Introducing Texture Streaming”, https://devforum.roblox.com/t/introducing-texture-streaming/4144855, 2025-12-12 (update 2026-03-23). **Staff.**
10. **Older “1024 max” sources (now superseded).** A Roblox staff Substance Painter guide said 1024x1024 was the max “as of March 2024” and suggested authoring larger only to future-proof. Community posts from 2020-2025 repeat a 1K cap, and say higher uploads only cost upload time. Sources: “Substance Painter - Overview, Setup, and General PBR Creation” (blutzer, Roblox Staff category), https://devforum.roblox.com/t/substance-painter-overview-setup-and-general-pbr-creation/2884177, 2024-03-21 (**staff**); “Baked textures appear in low quality when applied to SurfaceAppearance”, https://devforum.roblox.com/t/baked-textures-appear-in-low-quality-when-applied-to-surfaceappearance/2341116, 2023-05-18 (**community**); “What is the fidelity limitations for PBR textures?”, https://devforum.roblox.com/t/what-is-the-fidelity-limitations-for-pbr-textures/2402387, 2023-06-02 (**community**); “Substance Painter to Studio Tutorial | SurfaceAppearance PBR” (Caladudes), https://devforum.roblox.com/t/substance-painter-to-studio-surfaceappearance/866962, 2020-11-12 rewritten 2024-05 (**community**).

##### B. Performance: memory, draw calls, instancing, LOD, collision

11. **Texture memory.** Memory depends on pixel count, not file size: 1024x1024 uses 4x the memory of 512x512. Roblox transcodes to a fixed format, so pre-compressing or dropping channels does not cut memory. “Most minor images should be smaller than 256x256”; images rarely need more than 512x512 unless they cover a large part of the screen. Identical textures uploaded under different IDs load twice. Use one texture plus `SurfaceAppearance.Color` tints instead of per-color textures. “Use trim sheets to ensure maximum texture reuse in 3D maps.” Sources: “Improve performance”, https://create.roblox.com/docs/performance-optimization/improve.md; “Memory usage”, https://create.roblox.com/docs/projects/performance-optimization/memory. **Official docs.**
12. **Draw calls and instancing.** MeshParts with the same MeshContent batch into one draw call when their SurfaceAppearances match (or TextureContents match; or Materials match if neither). Re-uploading a duplicate mesh gives it a new asset ID, which prevents instancing and duplicates memory. Importing a whole scene at once causes this, because the importer does not de-duplicate meshes. “Upload each mesh in a map once and then duplicate them in Studio.” Use Packages for reuse. A command-bar script printing each MeshPart’s name and MeshId finds duplicates (same name, different IDs = duplicate uploads). Combining the meshes of one component cut a tower from 8 draw calls to 1, but do it late because it removes per-part control. Sources: “Improve performance” (above); “Optimize your experience”, https://create.roblox.com/docs/tutorials/curriculums/environmental-art/optimize-your-experience.md. **Official docs.**
13. **Baseline budgets.** Example budget on a baseline device: stay below 1,000 draw calls and 1,000,000 triangles (read “Draw (scene)” in the Render/Summary debug stats). Reusing meshes and textures with resize/rotate/overlap builds varied scenes with few draw calls. Built-in materials use far less memory than custom textures. Use transparency values of only 0 or 1 when possible. Draw distance is at least 500 studs even at the lowest quality. Source: “Design for performance”, https://create.roblox.com/docs/performance-optimization/design.md. **Official docs.**
14. **Community budgets for low-end.** About 500 draw calls on lower-end devices. Most assets 512 or 256; one 1024 beats four 512s (fewer draw calls). Use a single-pixel map for flat metal/roughness. Minimize SurfaceAppearance objects and group parts that share a material set (example: 40 SurfaceAppearances / \~160 textures / 42 meshes reduced toward \~16 textures / 8 objects). Transparent objects do not batch. FBX import takes up to 200 objects per file. Join objects that share a texture map. Source: “Optimization For Roblox Environments” (finding 3). **Community** (with Roblox Rendering-team input credited).
15. **RenderFidelity.** Default Automatic: under 250 studs Highest, 250-500 Medium, 500+ Lowest. Performance also lowers detail when frame rate drops. Precise keeps full detail at all distances; scenes with many Precise meshes are a common problem. A 2021 guide measured Automatic at about half the triangles between 250 and 500 studs, recommends Performance for decoration, Automatic for gameplay items, Precise only for landmarks. The 2025 guide says about 95% of objects should use Performance. Sources: “Meshes”, https://create.roblox.com/docs/parts/meshes.md (**official docs**); “Improve performance” (**official docs**); “MeshPart Usage, Performance & Optimizations” (BullfrogBait), https://devforum.roblox.com/t/meshpart-usage-performance-optimizations/1319217, 2021-06-29 (**community**); finding 14 source (**community**).
16. **CollisionFidelity.** Box has the lowest memory; Hull next; Default and PreciseConvexDecomposition cost “significantly more memory” and Precise is the most expensive. “It’s generally safe to set any small anchored part’s collision fidelity to Box.” Collision geometry stays in memory even if unused, so set CanCollide/CanTouch/CanQuery false on non-interactive parts. For large complex objects build collisions from invisible box parts. Studio can filter `CollisionFidelity=PreciseConvexDecomposition` in Explorer. Twin Atlas converts complex meshes (e.g., antlers) to hulls. Sources: “Improve performance”; “Memory usage”; “Meshes” (**official docs**); Roblox Newsroom creator interviews (finding 45, **named big-game dev**).
17. **Shadows.** Shadows are expensive with many small shadowed parts; shadows are disabled below graphics quality 4. Set CastShadow false on small, distant parts and on foliage at the play-area edge; turn off shadows on moving objects and on lights that don’t need them. Sources: “Improve performance”; “Optimize your experience”. **Official docs.**
18. **SLIM (automatic model LOD), shipped v1 late 2025.** Needs StreamingEnabled, `Model.LevelOfDetail = SLIM`, a published place and Team Create. Best for static geometry (buildings, props); it ignores runtime-changed parts and animated models, and models containing a Humanoid. Keep visually related parts in one model; avoid coplanar faces (separate by about 0.01 studs); isolate unions; use SurfaceAppearance on key surfaces because SLIM regenerates UVs and can shift default material tiling. Doc example: far view 2.6M -> 170k triangles, 60k -> 4k client instances. Sources: “SLIM”, https://create.roblox.com/docs/workspace/streaming/slim.md (**official docs**); “Creator Roadmap: 2025 End of Year Recap”, https://devforum.roblox.com/t/creator-roadmap-2025-end-of-year-recap/4156739 (**staff**).
19. **Roadmap items affecting art.** Shipped: Texture Streaming, SLIM v1, Reimport beta (updates imported models and SurfaceAppearances in place without breaking welds/scripts). Planned early 2026: improved mesh LoDs, CSG on meshes, emissive masks. RDC26 (2026-09-11): material layering with custom masks for weathering/damage (mid 2027), better automatic collision geometry with debug overlay (late 2026), minimum draw distance raised to 500 studs on all devices (late 2026), terrain scattering/splines/projected terrain decals (mid 2027). Sources: “Creator Roadmap: 2025 End of Year Recap” (above); “RDC26: What We Announced”, https://devforum.roblox.com/t/rdc26-what-we-announced/4865880/1, 2026-09-11. **Staff.**

##### C. Blender export, scale, import

20. **Official FBX export from Blender.** File > Export > FBX; Path Mode = Copy; Embed Textures on; Transform > Apply Scalings = “FBX Unit Scale” (screenshot caption shows Transform Scale .01); Armature: Add Leaf Bones off; Bake Animation off unless exporting animation. Source: “Export requirements”, https://create.roblox.com/docs/art/modeling/export-requirements.md. **Official docs.**
21. **Official Blender setup.** Set Scene Units > Unit System = None so Blender units read as studs. Blender is Z-up, Studio is Y-up. Recommended FBX fix: Apply Scalings = FBX Unit Scale with other scale values at 1.0; alternatives (export Scale 0.01, or scene Unit Scale 0.01) work but can cause re-import, camera and modifier problems. **glTF (.gltf/.glb) needs none of these scaling steps.** Studio import: Scale Unit = Stud, World Forward = Front, World Up = Top, Import Only as a Model, Insert Using Scene Position. Older tutorials use inconsistent scale settings, so test them. Source: “Blender” (art/blender), https://create.roblox.com/docs/en-us/art/blender. **Official docs.**
22. **3D Importer settings.** Formats .fbx, .obj, .gltf/.glb. Import Only As Model (default on); Upload to Roblox (turn off while iterating to avoid junk copies); Set Pivot to Scene Origin (default on); Use Imported Pivot per object (default on); Anchored (default off); Make Double Sided (off; costs performance); Ignore Vertex Colors; Merge Meshes (off). Vertex colors are supported in FBX and glTF. A glTF mesh becomes one MeshPart per primitive. Name suffixes convert on import: `_Att` -> Attachment, `_OuterCage` -> WrapTarget, `_InnerCage`+`_OuterCage` -> WrapLayer. Sources: “3D Importer”, https://create.roblox.com/docs/en-us/studio/importer.md; https://create.roblox.com/docs/en-us/art/modeling/3d-importer.md; “Meshes” (finding 15). **Official docs.**
23. **Beyond the Dark (Roblox’s own sci-fi showcase).** Built from a small modular kit on a 16-stud grid used by every artist; studs treated as about 28 cm. About 90% of architectural elements used a few swappable trim-sheet sets sharing one template, so clean metal could be swapped for rusted metal. SurfaceAppearances named with a `_SA` suffix (e.g., `Metal_Trim_A_SA`). Nearly every object was a Package; one wall-panel package had over 1,000 instances; packaged SurfaceAppearances acted as a shared material library. Early layout was blocked out with plain Parts. Source: “Building architecture”, https://create.roblox.com/docs/resources/beyond-the-dark/building-architecture. **Official docs.**
24. **Develop polished assets (Roblox curriculum).** Tileable textures must tile on X and Y with no seam, even element distribution, no large standout features, and stay at or below 1024 (pre-4K guidance). Trim sheets tile on one axis only, are square, have distinct rows (sample: 6 rows), and must not carry object-specific details. Modular kit: one consistent pivot per piece, 5-stud snapping, every piece at least 5 studs, max dimensions divisible by the smallest (e.g., 15x5). Split big assets into separate MeshParts under a Model (UpperTrim, LowerTrim, Wall) so each gets its own material/collision/render settings. Props: pivots logical for placement (wall props at back, crates at bottom), only enough geometry for a clear silhouette, reuse the kit trim sheet. Distinct markers become more noticeable the more they are reused. Source: “Develop polished assets”, https://create.roblox.com/docs/tutorials/curriculums/environmental-art/develop-polished-assets.md. **Official docs.**
25. **Modern City kit (Roblox template).** Move snap 7.5 studs, rotate snap 45 degrees, minimum piece length 7.5 studs and max lengths divisible by 7.5. Pivot at the forward-most lower corner (or a logical snap point for balconies/cornices). Move one mesh at a time, since multi-select averages pivots. Source: “Assemble modular environments”, https://create.roblox.com/docs/tutorials/use-case-tutorials/modeling/assemble-modular-environments.md. **Official docs.**
26. **Keep positions on import / split moving parts.** Put every mesh’s origin at the same world point (cursor to world origin, Origin to 3D Cursor), apply all transforms, and accept Roblox’s “Mesh contains positional data” prompt so parts land in place. Export scale 0.01 with one Blender grid square = 1 stud. Make each moving weapon part (springs, bolt) a separate MeshPart. Source: “High-Fidelity Weapons Within the Triangle Limit?”, https://devforum.roblox.com/t/high-fidelity-weapons-within-the-triangle-limit/1182935, 2021-04-25. **Community.**
27. **Alternative export recipe.** Grid snap 1 = 1 stud; before export join what should combine, Ctrl+A apply scale, Merge by Distance, Recalculate Outside normals; FBX scale 0.10, Apply Scalings “All”; in Roblox untick “Rescale if too large”. Bevel segments 4 for realism vs 1 for low triangles; remove hidden edges before beveling. A reply adds: delete faces never visible in game, bake normals from high to low, keep most props well under about 1k polys unless characters/deforming. Source: “Realism 101: Building in Roblox using Blender” (TucsonGuy), https://devforum.roblox.com/t/realism-101-building-in-roblox-using-blender/4081400, 2025-11-19. **Community.**
28. **Shading / normals.** Roblox staff guide: Shade Auto Smooth at 30 degrees, export scale 0.01, selected geometry only. Community: weird lighting on meshes that round-tripped Roblox -> Blender is fixed by “Clear Custom Split Normals Data” before re-export. A 2018 test suggested Roblox splits edges rather than keeping custom split normals, so verify shading after import. Sources: finding 10 staff Substance guide (**staff**); “How to fix weird lighting on meshes imported from blender”, https://devforum.roblox.com/t/how-to-fix-weird-lighting-on-meshes-imported-from-blenderbasic-guide/1898391, 2022-07-29 (**community**); “Blender Tip: Auto Smooth instead of Edge Split Modifier”, https://devforum.roblox.com/t/blender-tip-auto-smooth-instead-of-edge-split-modifier/72237, 2018-01-01 (**community**).
29. **Staff Blender basics.** Roblox staff box-modeling tutorial: keep the 3D cursor/origin at world 0,0,0, use Merge by Distance at 0.01, bevel with Clamp Overlap on (example 6 segments on a hero prop), use Mirror with bisect then apply. Source: “Modeling 101 in Blender (Box Modeling)” (SCHLEEMPH, Roblox Staff), https://devforum.roblox.com/t/modeling-101-in-blender-box-modeling/2963814, 2024-05-09. **Staff.**
30. **Substance -> Roblox.** Substance Painter ships a “Roblox (MaterialVariant)” project template (sets OpenGL normals) and a “Roblox Surface Appearance” export preset that outputs Color, Metalness, Normal, Roughness. Chrome example: roughness 0, metallic 1. Source: finding 10 staff guide. **Staff.**

##### D. Making it look real (not flat, not tiled)

31. **Trim sheets workflow (DevForum tutorial series).** Model in quads so strips unwrap cleanly; add edge loops/insets to end large flat areas in strips; avoid “over-trimming” (banded look); pair tileables for flat areas with trims for panels/junctions; unwrap with Smart UV Project then Follow Active Quads, then scale strips onto the trim; keep pixel density consistent; place seams where texture hides them. Source: “Trim Textures - 3D Modeling and Unwrapping Trim Sheets”, https://devforum.roblox.com/t/3171223 (author not shown on the page; same series as finding 38). **Community/staff series (unconfirmed).**
32. **Removing visible tiling on Parts.** Use a MaterialVariant in MaterialService with MaterialPattern = Organic (stochastic tiling) and tune StudsPerTile last. Normals must be GL. MaterialVariants are referenced by name (renaming breaks parts) and must live in MaterialService; “Set as Override” replaces a base material everywhere, including terrain. For UV-mapped meshes Roblox points to SurfaceAppearance instead. Decal overlays also hide repetition (finding 24). Sources: “How to Make Detailed Textures and Remove Obvious Tiling Effect”, https://devforum.roblox.com/t/how-to-make-detailed-textures-and-remove-obvious-tiling-effect-no-code-required/3047355, 2024-07-01 (**community**); “Materials”, https://create.roblox.com/docs/parts/materials.md (**official docs**).
33. **Custom terrain materials (Oct 2026).** Up to 62 editable custom terrain materials (Expanded Terrain = Enabled); 90% less terrain CPU memory and 45% lower meshing latency in a benchmark. MaterialVariant physical properties are not yet respected in terrain slots. Source: “\[Full Launch\] Publish Games with Custom Terrain Materials and Performance Improvements”, https://devforum.roblox.com/t/full-launch-publish-games-with-custom-terrain-materials-and-performance-improvements/4950620, 2026-10-22. **Staff** (Announcements category).
34. **PBR value rules (industry reference).** Dielectric base color: darkest at or above 30 sRGB (strict 50), brightest at or below 240 sRGB; no lighting or AO baked into base color. Raw metal base color 180-255 sRGB. Metallic map is essentially binary (0 or 255); rust, dirt, grime, paint are non-metal (0); exposed metal under chipped paint is 1. Roughness carries the “story” of wear. Source: “The PBR Guide - Part 2” (Adobe Substance), https://www.adobe.com/learn/substance-3d-designer/web/the-pbr-guide-part-2. **Industry.**
35. **Roblox team house build (Duvall Drive).** Heavily reused textures: four textures across several rooms; furniture shares trim/tileable sheets for wood, metal, stone, glass, fabric. Retopologized scans used 512 PBR textures with lighting painted out of the albedo, because Roblox lights via IBL. Packages let normal and “corrupted” room states share one source. Cites a 10,000-vertex mobile limit and retopo of scans to about 1,000 vertices. Source: “Constructing the house”, https://create.roblox.com/docs/resources/the-mystery-of-duvall-drive/constructing-the-house. **Official docs.**
36. **Mid-poly / weighted normals (industry).** Hard-surface and architecture: one-segment or multi-loop bevels on visible hard edges plus face-weighted normals give clean shading without a high-to-low bake; more bevels where screen size is large, fewer on small parts; fewer UV splits -> less padding, more texel density; time saved goes into materials. Warning: can raise triangle counts. Sources: “Creating Assets Within the Mid-Poly Workflow in UE5” (Angelic studio lead), https://80.lv/articles/creating-assets-within-the-mid-poly-workflow-in-ue5/, 2022-09-27 (**industry**); “Weighted Normals (Mid Poly) Workflow Clarification?”, https://polycount.com/discussion/238054/weighted-normals-mid-poly-workflow-clarification, 2026-01-05 (**community/industry**).
37. **Weathering stack (industry).** A believable rusty building combines tileable metal/rust materials, a hybrid trim sheet shared by a whole kit (one sheet served 36 pipe pieces), a decal atlas for dirt/stains/scratches, procedural edge wear, and a separate damage/stains pass; UV mirroring on symmetric parts saves texture space. Rust is a non-metal layer. Source: “Combining Workflows to Create Weathered, Rusty Building” (Mudra Roy), https://80.lv/articles/combining-workflows-to-create-weathered-rusty-building, 2025-05-21. **Industry.**
38. **No layered PBR yet.** One SurfaceAppearance per MeshPart; there is no built-in way to layer a grime SurfaceAppearance over a base one, and flat Decals are the only overlay. A studio lead estimated 10,000+ unique textures needed without layering. Roblox announced mask-based material layering for mid 2027 (finding 19). Source: “Layered PBR SurfaceAppearance”, https://devforum.roblox.com/t/layered-pbr-surfaceappearance/4501956, 2026-03-09. **Community.**
39. **Vertex colors.** FBX/glTF vertex colors import (finding 22), but SurfaceAppearance ignores them; they only affect built-in/Roblox materials (workaround: semi-transparent color map). Source: “Vertex Coloring Support for SurfaceAppearance”, https://devforum.roblox.com/t/vertex-coloring-support-for-surfaceappearance/3981469, 2025-10-06. **Community.**
40. **Texel density (industry).** Uncharted 3 team: 512 px/m standard for tiling textures, sources made at 2K; big rock cliffs used more to avoid visible repeats. Others: 1024 often enough at 1080p. Modular-kit guide: 2K across a 3 m wall = about 683 px/m, with up to about 25% variation acceptable. Sources: “current environment specs”, https://polycount.com/discussion/116557/current-environment-specs, 2013-02 (**industry/community**); “Modular Level Kit Design Considerations” (Ian London), https://ianlondon.github.io/posts/modular-level-kit-geometry, 2025-08-14 (**industry**); “Texel Density Standards for AAA First-Person Shooter Games?”, https://forums.unrealengine.com/t/texel-density-standards-for-aaa-first-person-shooter-games/1646118, 2024-04-11 (**community**).
41. **Modular kits (Skyrim, GDC 2013).** Grid snap as large as possible; sub-kit footprints are multiples of each other (512 room with 256 hall); pivot at center of the ground plane, decided early; never build walls on the footprint edge (coplanar z-fighting), set fixed floor thickness; avoid patch-up pieces; players notice repeated clutter before repeated architecture, so vary props/lighting first; number variant pieces 01/02/03 sharing a footprint. Source: “Skyrim’s Modular Approach to Level Design” (Joel Burgess), https://gamedeveloper.com/design/skyrim-s-modular-approach-to-level-design, 2013-05-01. **Industry.**
42. **Modular wall geometry details.** Give walls/floors real thickness so back-to-back surfaces don’t z-fight; door/window frames run to the footprint edge to meet neighbors; inside corners need their own piece; outside corners need caps/bevels; leave a margin so perpendicular pieces don’t clip. Source: Ian London (finding 40). **Industry.**
43. **Normal-detail baking on Roblox (community).** High-poly -> low-poly -> bake normals (Substance) to make static props read higher-poly; keep triangle counts as low as good topology allows. Source: “How to Get The Best Meshes Possible On ROBLOX”, https://devforum.roblox.com/t/how-to-get-the-best-meshes-possible-on-roblox-with-pictures-intermediate-advanced-mesh-makers/327729, 2019-08-11. **Community.**
44. **Texture VRAM rough math (community).** Treat 1024x1024 RGB as about 3 MB and a full 4-map 1024 SurfaceAppearance as about 12 MB before compression; dropping to 512 cuts that by over 50%; match resolution to screen coverage; use power-of-two sizes; export grayscale maps as grayscale. Source: “Guide to Textures/Materials”, https://devforum.roblox.com/t/guide-to-texturesmaterials/1658926, 2022-02-06. **Community** (author’s own estimates; Roblox actually stores compressed formats).

##### E. What the top Roblox studios say

45. **High-fidelity studios (Roblox Newsroom, July 2026).** Fluorlite (showcase environment artist, now at Twin Atlas): models in Blender, composes and set-dresses in Studio, uses 4K textures on everything, emissive maps for fire, and custom MaterialVariants for terrain; uses procedural models for scattering fence posts/rocks. Twin Atlas (Creatures of Sonaria): cut a 99M-cell terrain map to about 25M for mobile; converts complex meshes to hulls; SurfaceAppearance and emissive maps “leveled up the visuals ... tenfold”. Frontlines (Maximillian): goal is “a AAA game that downloads in 10 seconds”; focus is on how it feels more than peak fidelity. Sources: “Inside Roblox Studio: Creators Discuss Working in Unique Art Styles”, https://about.roblox.com/newsroom/2026/07/roblox-studio-fidelity-creator-interviews-twin-atlas-fluorlite-maximillian-ecos, 2026-07-01 (**staff + named big-game devs**); “Twin Atlas is among the studios changing what Roblox games look like”, https://gamesbeat.com/twin-atlas-is-among-the-studios-changing-what-roblox-games-look-like-exclusive-interview/, 2026-07-01 (**named big-game dev**).
46. **Frontlines tooling.** Uses industry tools (Substance, Adobe, Octane) to get its high-fidelity look; acknowledges players on 10-15 year old devices struggle and works on reach. Source: PocketGamer.biz interview, https://www.pocketgamer.biz/interview/81103/maximilian-studios-on-the-success-of-frontlines-you-dont-need-a-3000-rig-or-a-500-console-you-can-boot-it-up-on-your-mobile-device/, 2023-03-21. **Named big-game dev.**
47. **Mesh reuse at scale (community).** Players download every unique MeshId/TextureId on join; each MeshId downloads once and is reused. Vary size, color, rotation to disguise reuse (example forest using only two MeshIds for leaves and rocks). Avoid Unions for repeated objects; a plain Part is preloaded so use Parts for plain cubes. Source: finding 15 BullfrogBait guide. **Community.**

##### F. Foliage

48. **Foliage atlas (Roblox staff).** Build plants from cards: start from one quad, add vertices only where needed for depth, duplicate/rotate; use clump cards for dense foliage. Pack the atlas with padding around each element; keep relative texel density consistent; leave room for additions. Cut card shapes to the leaf: a leaf from 8 to 6 tris cut unused transparency about 38%; a fern from 240 to 144 tris. Overdraw from transparent dead space often matters more than triangle count. DoubleSided doubles a foliage asset’s cost; turn it off when backs aren’t seen. Keep opaque and alpha textures on separate atlases. Source: “Texture Atlases - Creating Foliage Texture and Meshes” (SCHLEEMPH, Roblox staff), https://devforum.roblox.com/t/3171224, 2024-09-24. **Staff.**
49. **Alpha overdraw is the real tree cost.** Roblox has no alpha-test/hash mode, so every card is alpha-blended and stacked cards hurt mobile FPS; reduce leaf density with distance/quality; remove billboard planes at a distance. Source: “Is 1k - 4k Tris per Tree Model Decent For Performance?”, https://devforum.roblox.com/t/is-1k-4k-tris-per-tree-model-decent-for-performance/4022269, 2025-10-23. **Community.**
50. **Cards vs geometry (industry).** Cards give the best tree silhouettes per triangle; a few extra polys that remove many transparent pixels are worth it; stacked semi-transparent pixels are the main risk; grass blades as geometry around 10 tris per blade, 120 per clump is reasonable if instanced. Source: “alphas vs geo for foliage”, https://polycount.com/discussion/112248/alphas-vs-geo-for-foliage, 2012-12. **Industry/community.**
51. **Wind.** WindShake (CollectionService tag, default render distance 150 studs, refresh up to 1/60 s) claims 77,750+ leaf meshes at 400+ FPS on the author’s PC. Bone-based (skinned) foliage is faster to animate: 2,000 bones in 20 skinned meshes updated in about 0.99 ms vs 3.43 ms for 2,000 MeshParts via BulkMoveTo, but static skinned meshes and their shadows cost slightly more than static MeshParts. A skinned-tree wind system measured about 0.43 ms average for about 225 tagged trees with distance fade. Sources: WindShake, https://github.com/boatbomber/WindShake (**community**); “SkinnedGrass - Performant interactive foliage”, https://devforum.roblox.com/t/skinnedgrass-performant-interactive-foliage/3364812, 2025-01-10 (**community**); “Canopy Flow - Realistic Wind for Skinned foliage”, https://devforum.roblox.com/t/canopy-flow-realistic-wind-for-skinned-foliage/4693945, 2026-06-20 (**community**).

##### G. Weapons and characters

52. **Roblox weapon triangle opinions (community).** 2024: about 5k tris for low-poly style, at least 10k for high detail; above about 30k reduce. 2020 thread split between “20k is fine” and “aim for 1k and put detail in textures”; multiple replies say many 20k guns at once can lag users. Split magazines/bolts into separate MeshParts for reload animation; use a more detailed first-person model and a low-poly version for other players’ guns. Sources: “Optimal triangle count for weapons”, https://devforum.roblox.com/t/optimal-triangle-count-for-weapons/2973011, 2024-05-17; “Is 20K triangles for one gun model too much?”, https://devforum.roblox.com/t/is-20k-triangles-for-one-gun-model-too-much/775793, 2020-09-18; “How much tris is recommended for guns?”, https://devforum.roblox.com/t/how-much-tris-is-recommended-for-guns/809459, 2020-10-07. **Community.**
53. **Industry weapon budgets.** FPS first-person weapons: 5k-15k is reasonable for a modern FPS; AAA current-gen up to about 40k; third-person 500-5,000; texture size (e.g., a 4K weapon texture plus 2K attachments) costs more than triangles. UE forum: ShooterGame weapons about 15k+, Gears of War 3 weapons about 1.8k-6.5k; put detail where the camera gets close and keep world models lower. Sources: Polycount “Weapon polycount?”, https://polycount.com/discussion/comment/981635, 2009-2016 (**industry**); “Recommended poly count for player models and weapons”, https://forums.unrealengine.com/t/recommended-poly-count-for-player-models-and-weapons/7497, 2014 (**industry/community**).
54. **Layered clothing and cages (for R15 clothing).** Marketplace limit 4k triangles per layered accessory, textures up to 2048 (marketplace), rig to R15, max 4 bone influences, single watertight mesh, quads preferred, no 5+ sided faces; at least one attachment. Start from Roblox cage templates; never edit cage UVs or delete cage vertices; clothing sits between inner and outer cage; keep outer cage close and evenly spaced; align cage break lines with joints. Roblox raised texture resolution for avatars/layered clothing/accessories in 2026. Sources: “Layered accessory specifications”, https://create.roblox.com/docs/en-us/avatar/layered-accessories/specifications.md; “Caging best practices”, https://create.roblox.com/docs/en-us/art/accessories/caging-best-practices.md (**official docs**); “Higher Texture Resolutions for Platform Avatars, Layered Clothing, and Rigid Accessories”, https://devforum.roblox.com/t/higher-texture-resolutions-for-platform-avatars-layered-clothing-and-rigid-accessories/4358444 (title only seen in search; **staff**, not read).
55. **SurfaceAppearance vs TextureID (community).** Case by case: plain TextureID for simple diffuse-only props, SurfaceAppearance where gloss variation and normals matter (realistic builds use it more). If both exist, SurfaceAppearance wins; TextureID cannot override PBR. Sources: “SurfaceAppearence X Mesh Texture: Which One is Better?”, https://devforum.roblox.com/t/surfaceappearence-x-mesh-texture-which-one-is-better/2662853, 2023-10 (**community**); “Meshes” (**official docs**).
56. **Unverified SurfaceAppearance count claim.** One 2026 reply claims about 100 unique SurfaceAppearance map sets before far ones get unloaded and suggests sharing one SurfaceAppearance across chunks; another poster had never seen a limit. No staff confirmation. Source: “Maximum amount of surface appearances in general?”, https://devforum.roblox.com/t/maximum-amount-of-surface-appearances-in-general/4420654, 2026-02-21. **Community (unverified).**

---

#### 2. Candidate rules (for the build agent)

Scale and export

- R1. Every bpy export script sets scene Unit System = None and treats 1 Blender unit = 1 stud; a 1x1x1 test cube must import as 1x1x1 studs before any batch is uploaded. \[21, 26\]
- R2. Prefer glTF/.glb export (no scale hacks needed); if FBX, use Apply Scalings = FBX Unit Scale, Add Leaf Bones off, Bake Animation off for static meshes, Path Mode Copy + Embed Textures. Pick one recipe, write it in the pipeline file, never mix. \[20, 21, 27\]
- R3. Before export, the script applies all transforms (rot 0, scale 1), merges by distance at 0.001-0.01, recalculates normals outward, and clears custom split normals unless weighted normals are intended; zero negative-scale objects. \[2, 27, 28, 29\]
- R4. Origin rules: architecture kit pieces pivot at one fixed, documented point per kit (bottom corner or bottom center) on the grid; props pivot where they rest (bottom for floor props, back for wall props); weapons and multi-part assets share one origin so parts import in place. \[24, 25, 26, 41\]
- R5. Studio import: Upload to Roblox off while iterating; Scale Unit = Stud; Front/Top; Make Double Sided off unless the asset is a card seen from both sides. \[21, 22, 48\]

Geometry budgets

- R6. No single mesh over 20,000 triangles; the export script fails the build if any mesh exceeds 19,000 (headroom) instead of letting Studio auto-decimate. \[1, 3\]
- R7. Triangle targets: small props 300-1,500; medium props/furniture 1,500-5,000; building modules 1,000-8,000 per piece; first-person weapon 8,000-15,000 total split across moving parts; third-person/world weapon copy 1,500-4,000; hero landmarks up to 20k per piece. Every asset logs its count. \[1, 27, 35, 52, 53\]
- R8. Delete faces that are never visible in game (undersides on the ground, backs against walls, interior of closed boxes). \[14, 27\]
- R9. No zero-thickness geometry except foliage cards; walls and floors have real thickness; no coplanar faces between kit pieces (offset at least 0.01 studs). \[2, 18, 41, 42\]
- R10. Moving parts (mag, bolt, slide, trigger, doors, hatches) are separate MeshParts sharing one origin. \[26, 52\]

Shading and realism

- R11. Hard-surface assets (buildings, guns, crates, cars, garages) get bevels on every edge that catches light: 1 segment for distant/small, 2-4 for hero and first-person; shading = smooth with auto-smooth 30 degrees or weighted normals; check in Studio that no faceted or black-gradient shading appears. \[27, 28, 29, 36\]
- R12. Base color maps contain no baked lighting or AO; dielectric albedo stays within 30-240 sRGB (aim 50-240); metal is 0 or 1 in the metalness map; rust, dirt, paint, concrete, brick, wood are metalness 0. A script checks min/max luminance of every albedo. \[5, 34, 35\]
- R13. Every realistic surface uses all four maps (color, normal, roughness, metalness); flat metal/roughness may be a tiny uniform map, but roughness should carry variation (wear, wet streaks, grime) on anything close to the player. \[5, 14, 34\]
- R14. Normal maps are OpenGL (Y+), tangent space, same resolution as the color map. A script checks the average color of a flat area is near (128,128,255). \[5, 7\]
- R15. Buildings = tileable material + trim sheet per kit (target: about 90% of architecture surfaces on trim/tile sets) + a separate decal/unique pass for grime, stains, leaks, posters, cracks. No building ships with one flat tiled texture and no breakup. \[23, 24, 31, 37\]
- R16. Tileables have no visible standout feature; test by viewing a 5x5 repeat. Large Part-based surfaces use MaterialVariant with Organic pattern. \[24, 32\]
- R17. Trim sheets: square, tile on one axis only, rows are generic (no object-specific details), one trim sheet shared per kit (brick-house kit, panel-block kit, garage kit, interior kit). Rusted/clean variants share the same UV layout so they can be swapped. \[23, 24, 31\]
- R18. Every kit has 01/02/03 variants of high-repeat pieces (windows, doors, balconies, wall panels) sharing a footprint; variety goes first into props, clutter, decay decals and lighting, not into new architecture. \[41\]

Textures and texel density

- R19. Texel density target: environment surfaces about 128 px/stud (about 457 px/m, matching Roblox’s default Part density); first-person weapons and hands about 2-4x that; ground/terrain may go down to 64 px/stud. Variation within one asset under 25%. Use a Blender texel density checker in the pipeline. \[7, 9, 40\]
- R20. Texture sizes: tiny props 256; normal props 512; buildings/trim sheets 1024-2048; first-person weapons 2048 (4096 only for a hero weapon set); nothing over 4096 is uploaded. Texture Streaming will lower these on weak devices. \[7, 8, 9, 11, 14\]
- R21. Upload each texture once; reuse IDs. Color variants use `SurfaceAppearance.Color` tinting on a near-white/gray map instead of a new texture. \[5, 6, 11\]
- R22. Atlas only things that are seen together (one building’s props, one weapon); do not make map-wide mega-atlases. \[9\]

Reuse, draw calls, LOD, collision

- R23. Upload each mesh once, then duplicate in Studio or via Packages; never import a whole level as one file. A command-bar audit (name -> MeshId) must show no same-named MeshParts with different MeshIds. \[12, 47\]
- R24. Repeated objects share the same MeshId AND the same SurfaceAppearance (same texture IDs) so they batch; vary with scale, rotation, color tint. \[12, 47\]
- R25. Budget on the chosen baseline phone: under 1,000 draw calls (aim under 500 in dense zones) and under 1,000,000 visible triangles, measured in the “Draw (scene)” stat. \[13, 14\]
- R26. RenderFidelity: Performance for clutter/decoration and foliage, Automatic for gameplay-relevant objects and buildings, Precise only for named landmarks; zero Precise meshes under 20 studs in size. \[15\]
- R27. CollisionFidelity: Box for small anchored props; Hull for rounded medium props; Default only where players climb/vault on exact shape; never PreciseConvexDecomposition on map dressing. Decorative meshes get CanCollide/CanTouch/CanQuery = false. Large complex buildings get simple invisible box collision parts. \[16\]
- R28. CastShadow = false on small props (under about 1 stud), on foliage cards at the edge of play areas, and on moving decoration. \[17\]
- R29. Static world models go in Models with `LevelOfDetail = SLIM` (StreamingEnabled on), no Humanoid inside, unions isolated, key surfaces on SurfaceAppearance. \[18\]
- R30. Split big assets into child MeshParts by material/collision need (wall, upper trim, lower trim, window glass) under one Model. \[24\]

Foliage

- R31. Foliage = alpha cards cut tightly to the leaf shape (more verts to remove empty alpha is fine); atlases padded; opaque and alpha textures on separate atlases; MeshPart.Transparency = 0 with AlphaMode = Transparency; DoubleSided only where backs are seen. \[6, 48, 49, 50\]
- R32. Limit stacked alpha: no more than about 3 overlapping card layers in a typical view; thin leaf density by distance and quality level. \[48, 49\]
- R33. Wind is client-side, distance-culled (about 150 studs), and uses bones in skinned foliage for trees/bushes rather than moving many separate MeshParts. \[51\]

Characters, clothing, naming

- R34. Skinned meshes: max 4 influences per vertex, frozen bone transforms, root at origin, no weights on root. Clothing follows the layered clothing spec (4k tris, cages from Roblox templates, cage UVs untouched). \[2, 54\]
- R35. Naming: `<Kit>_<Piece>_<Variant##>` for meshes, `<Material>_<Variant>_SA` for SurfaceAppearances, `_Att` suffix for attachment empties, `_InnerCage`/`_OuterCage` for cages. One .blend and one bpy script per kit, outputs in a matching folder. \[22, 23\]

Quality gate

- R36. Before any asset is accepted: screenshot in Studio under the game’s lighting at 5, 25 and 100 studs; reject if it reads as flat (no visible bevel highlight, no roughness variation) or tiled (obvious repeat within one screen). \[5, 15, 24\]

---

#### 3. Disagreements

- **Texture size cap.** Older staff and community sources (2020-2025) and the texture spec page’s UV section say 1024x1024 is the maximum for PBR maps; the Jan 2026 staff announcement says 4096 now renders on SurfaceAppearance, MeshPart, Decal, Texture and MaterialVariant. Treat 4K as current, but docs pages lag. \[7, 8, 10, 14\]
- **Use fewer textures vs more.** Docs and a 2025 community guide say minimize SurfaceAppearances, keep most textures at 256-512, use trim sheets. The Texture Streaming staff post says creators can use more unique textures over time and should not over-atlas; Fluorlite uses 4K on everything. Resolution: reuse and trims for repeated architecture, higher unique resolution only where the camera gets close. \[9, 11, 14, 45\]
- **Export scale.** Docs recommend Apply Scalings = FBX Unit Scale (and say glTF needs nothing); staff Substance guide, Katsbits and a 2021 thread use Scale 0.01; a 2025 tutorial uses 0.10 with “Rescale if too large” off. Pick one and verify with a test cube. \[20, 21, 26, 27, 28\] (Katsbits: “Roblox & Blender - FBX Export/Import Object Scale”, https://www.katsbits.com/codex/?p=8437, 2024-02-22, **community**.)
- **Triangle cap.** Docs: 20,000 per mesh. 2025 guide: about 21k via 3D Importer and 10k via Asset Manager. Roblox Tech Talk: upload at full fidelity and let SLIM handle it. In practice the 20k per-mesh cap still applies in 2026. \[1, 3, 4\]
- **Default RenderFidelity.** Docs default is Automatic and they suggest Automatic or Performance; one 2025 guide says about 95% of objects should be Performance; a 2021 guide says Performance for decoration, Automatic for gameplay items. \[15\]
- **Custom normals.** One 2018 test says Roblox does not keep custom split normals; staff 2024 guide just uses auto smooth; industry mid-poly relies on weighted normals. Must be verified on Roblox per asset. \[28, 36\]
- **Modular grid size.** Roblox’s own examples use 5 studs, 7.5 studs and 16 studs; Skyrim advice is “as large as possible, multiples of each other”. Choose one per kit. \[23, 24, 25, 41\]
- **Weapon triangle counts.** Community answers range from 1k to 20k; industry from about 1.5k (Source era) to 40k (AAA). \[52, 53\]
- **Mobile vertex limit.** Duvall Drive page cites a 10,000-vertex mobile limit; no other docs page states it. \[35\]
- **Opaque vs alpha foliage.** A staff tutorial focuses on alpha cards; a commenter (agreed by the author) notes opaque low-poly foliage can render faster than transparent cards. \[48, 49\]

---

#### 4. Sources tried that refused

- Reddit (r/robloxgamedev search): blocked (“Access to this website has been blocked”).
- DevForum pages that redirected to create.roblox.com/maintenance at fetch time (not retried through any copy): “Roblox and normal maps: a guide to baking and hacks” (t/370063); “Vertex Colored Meshes using Blender and Studio” (t/3050119); “\[Full Release\] SurfaceAppearance Tinting” (t/3129960); “Checklist for building optimization” (t/3232350); “\[Client Beta\] Introducing SLIM” (t/4034709).
- X/Twitter: no relevant posts surfaced in search results; not fetched.
- YouTube: not reachable from here; not attempted.

Count: 56 findings; 73 distinct URLs cited (one, the 2026 avatar texture-resolution post, seen only as a search title). About 25 are official Roblox docs or staff posts.

### Quality bar research: Audio, VFX, animation and game feel

Researched 2026-12-16. Topic: audio, VFX and animation on Roblox, plus game feel tied to them, for a PvEvP extraction shooter with melee (parry, dodge, combos), creatures and humans, quiet ambient sound over music, blocky R15 avatars animated in Blender.

How to read strength labels:

- **Official docs**: create.roblox.com reference or guide pages.
- **Staff**: a Roblox staff announcement on the DevForum.
- **Named big-game dev**: a developer of a shipped commercial or top Roblox game speaking about their own work.
- **Community**: DevForum tutorials, replies, wikis, opinion columns. Treat as advice, not fact.

Some numbers below are derived by me (for example, converting metres to studs). They are marked “derived”.

---

#### 1. Findings

##### A. Roblox audio engine (new audio API)

1. **The new audio API replaces `Sound`.** It is built from AudioPlayer (loads and plays an asset), AudioEmitter (3D “speaker” positioned by its parent), AudioListener (3D “microphone” on camera or character), AudioDeviceOutput (player’s speakers) and Wire (connects SourceInstance to TargetInstance). Effects include AudioEqualizer, AudioCompressor and AudioReverb. The page says `Sound`, `SoundGroup` and `SoundEffect` “are discouraged in favor of audio objects”. 2D setup: AudioPlayer, Wire and AudioDeviceOutput under SoundService. 3D setup: AudioPlayer, AudioEmitter and Wire under the object, with SoundService.ListenerLocation set to Character or Camera. The example curve halves volume at 50 studs and reaches zero at 70 studs. Source: “Audio objects”, https://create.roblox.com/docs/audio/objects.md (no date shown). Strength: official docs.
2. **`Sound` is documented as legacy.** The Sound objects page calls `Sound` “legacy instances” and points to the audio API. Volume runs 0 to 10 and is multiplicative; values above 2 are “usually unnecessary”. PlaybackSpeed 2 means one octave up and twice as fast. A Sound under an Attachment or MeshPart is a point source (explosions, impacts, dialogue); under a BasePart with VolumetricAudio on it is volumetric; under SoundService or Workspace it is 2D. RollOffMode defaults to Inverse. With Inverse or Linear, a low MaxDistance can cut audio off abruptly. Source: “Sound objects”, https://create.roblox.com/docs/sound/objects.md. Strength: official docs.
3. **AudioEmitter distance and angle curves.** `SetDistanceAttenuation` takes up to 400 distance-to-volume pairs (volume 0 to 1), linearly interpolated, held flat beyond the end points. An empty table falls back to inverse-square. Preset modes use `DistanceAttenuationBounds` (default 4 to 10,000 studs). `SetAngleAttenuation` takes 0 to 180 degrees against the emitter’s LookVector, also up to 400 pairs; the doc suggests it for cues such as “a monster facing the player”. `AudioInteractionGroup` (string) means a listener only hears emitters in the same group. `GetAudibilityFor(listener)` returns combined audibility from 0 to 1. One AudioPlayer can be wired to several emitters to play one asset from several places. An emitter whose parent is not an Attachment, Camera or PVInstance is silent. Source: “AudioEmitter” reference, https://create.roblox.com/docs/reference/engine/classes/AudioEmitter.md. Strength: official docs.
4. **Acoustic simulation exists, with a three-switch requirement.** `AudioEmitter.AcousticSimulationEnabled` gives occlusion (muffling through walls), diffraction (bending around corners) and reverberation. It works only when AudioListener.AcousticSimulationEnabled and SoundService.AcousticSimulationEnabled are also true. `SimulationFidelity` is deprecated. Sources: AudioEmitter reference (finding 3); “SoundService” reference, https://create.roblox.com/docs/reference/engine/classes/SoundService.md. Strength: official docs. A DevForum thread titled “\[Full Release\] Acoustic Simulation: Emit Audio with Presence” appeared in search, but the page could not be read (see section 4), so the release state and its performance cost are unverified.
5. **Audio API left beta on 10 September 2024.** Added: AudioPlayer.Volume (no separate fader needed), AudioFilter (single-band filter), visual editors for AudioEqualizer and the roll-off curve, and `AudioAnalyzer.SpectrumEnabled` (turn off to save performance when only metering volume). At that date, staff said occlusion, diffraction and automatic reverb were still in progress and told developers to muffle sounds by hand with AudioFilter or AudioEqualizer. Source: “Roblox Audio API Exits Beta: Enhanced Sound Controls Now Available”, https://devforum.roblox.com/t/roblox-audio-api-exits-beta-enhanced-sound-controls-now-available/3153454, 2024-09-10. Strength: staff.
6. **SoundService defaults.** `DistanceFactor` is 3.33 studs per metre (used for Doppler). `RespectFilteringEnabled` defaults to true, so a Sound played on a client does not replicate to other clients. `AmbientReverb` (an FMOD preset) affects only legacy Sounds, not AudioPlayer/AudioEmitter; use AudioReverb for those. `VolumetricAudio` applies only to Sounds in Parts, not to AudioEmitters. Source: SoundService reference (finding 4). Strength: official docs.
7. **RollOffMode curves (legacy Sound).** Inverse attenuates as MinDistance/distance. Linear is a straight line between Min and Max. LinearSquare squares Linear. InverseTapered takes the lesser of Inverse and LinearSquare, so it sounds natural up close and still reaches zero at MaxDistance. Source: “RollOffMode” enum, https://create.roblox.com/docs/reference/engine/enums/RollOffMode.md. Strength: official docs.
8. **Audio upload limits and rules.** Formats .mp3, .ogg, .wav, .flac. Max 20 MB and 7 minutes. Sample rate 48 kHz or less. Mono or stereo (also 3.0 and 5.1). Free imports: 2,000 per 30 days for ID-verified accounts, 100 per 30 days unverified. New uploads sit in moderation and are visible only to the uploader until they pass. Inserting a Toolbox audio creates a legacy `Sound`; the doc advises copying the asset ID into an AudioPlayer instead. Source: “Audio assets”, https://create.roblox.com/docs/audio/assets.md. Strength: official docs.
9. **Audio and animation permissions.** The Asset Privacy setting does not apply to audio or animations; they have their own defaults. A restricted audio or animation asset needs an explicit grant (to a friend, a group with Edit permission, or a game by universe ID). Without it, the asset does not load in Studio and audio is silent at runtime, with a clickable error in Output. Game grants cannot be revoked. Source: “Asset privacy”, https://create.roblox.com/docs/projects/assets/privacy. Strength: official docs.
10. **Audio memory.** Audio files can be “a surprising source of memory use”, especially if all load at once. Load only what the current part of the game needs and preload only necessary assets with `ContentProvider:PreloadAsync()`. No numeric limit on simultaneous sounds is given. Source: “Improve performance”, https://create.roblox.com/docs/performance-optimization/improve.md. Strength: official docs.
11. **No published cap on simultaneous voices.** No Roblox page or staff post read here gives a maximum number of sounds playing at once. The one community figure seen (about 50) was a guess about voice chat, not sound playback. Sources: “New Audio API \[Beta\]” thread page 4, https://devforum.roblox.com/t/new-audio-api-beta-elevate-sound-and-voice-in-your-experiences/2848873?page=4 (2024); plus the limit thread that refused (section 4). Strength: community. Practical result: the game must budget its own voices.

##### B. Ambience and mix (official Roblox showcases and big games)

12. **Dark soundscape recipe (Roblox’s “Mystery of Duvall Drive”).** Volumetric emitters carry the ambience beds (rain, room tones, static), so the scene “never goes fully silent”. Every room has “a more intriguing sound in the distance” to pull players to explore (radio, dripping sink, rain on a roof). Example volumetric rain: RollOffMinDistance 15, RollOffMaxDistance 60. Nested SoundGroups by priority, with a compressor on the low-priority group (wind, rain, footsteps, atmosphere) sidechained to the high-priority group (gameplay-critical audio) so important sounds duck the bed. Advice: avoid silence; low-level ambience gives unexpected sounds more impact. Source: “Design dark soundscapes”, https://create.roblox.com/docs/resources/the-mystery-of-duvall-drive/design-dark-soundscapes. Strength: official docs (Roblox showcase).
13. **Beyond the Dark mix structure.** A 2D soundbed as the base, 3D spot ambiences on objects to pull attention, and local ambiences that duck the generic bed via sidechain compression on a nested bus. Layering loops of different lengths gives free variety (a 6 s loop and a 5 s loop repeat together only every 30 s). Content count for a full showcase: 1 2D bed, 2 dialogue tracks, 3 music tracks, 10 scripted events, 50 3D sounds. Compressor values depend on source loudness and should not be copied. Source: “Sound design” (Beyond the Dark), https://create.roblox.com/docs/resources/beyond-the-dark/sound-design. Strength: official docs.
14. **The Last of Us Part II (Naughty Dog).** Reverb and reflectivity set per audio region, matched to level art. Ambience beds kept sparse, made of hundreds of overlapping emitters heard only by moving through space. Foley: 40 surface types, 50 to 60 recorded assets per locomotion tag, up to 16 tags per moveset (stand, crouch, prone), surface blends add a layer such as glass or moss, six water depths. Because 1 to 6 animations blend at once, foley could not simply be tied to one animation. Infected use distinct vocal states (Shambler breathing relaxed when unaware, louder in combat; Clicker vocals tagged to animation frames). High dynamic range, but story-critical audio must stay intelligible. Source: “The Last of Us Part II sound” (Jennifer Walden interview), https://asoundeffect.com/the-last-of-us-part-ii-sound/, 2020-06-30. Strength: named big-game dev.
15. **Hunt: Showdown (Crytek): sound as information.** Three pillars: feedback, immersion, emotion. Every sound comes from a real source and attenuates realistically; if crows take off, another player caused it. Gunshots are audible across the whole map. Secondary triggers (dogs, horses, crows) leak player positions. High dynamic mix: quiet moments build tension. Guns are made “larger than life”. Source: “Listen Closely: Insight into the Sound Design of Hunt: Showdown”, https://blog.playstation.com/?p=221483, 2020-02-17 (Florian Füsslin, Audio Director). Strength: named big-game dev.
16. **Hunt: Showdown update 2.4 audio changes.** Occlusion filter strength depends on the blocking material (stone and rock strongest, wood and fabric weaker). Vertical footsteps: a player above sounds “close and bassy”, below sounds “hollow and clicky”. A close-range “cinematic” gunshot mix was reverted because it made enemy distance harder to judge. Indoor gunshot tails attenuate more smoothly. Echo off distant terrain only for gunshots and explosions. Ambient loops were made quieter “and less likely to mask important sounds”. 3D positions update more often. Source: “Dev Insight: Audio Design Recap, What’s New in Update 2.4”, https://patchtracker.gg/hunt-showdown/dev-insight-audio-design-recap-what-s-new-in-update-2-4, 2025-06-06 (mirror of Crytek’s patch post on a patch tracker, not a cache of a refused page). Strength: named big-game dev.
17. **Roblox horror hits use sound as warning.** Doors gives each entity its own audio signal (Rush: distant roar plus light flicker). Pressure uses groaning metal, dripping and alarms. Apeirophobia uses long near-silence so rare encounters hit harder. All three alternate tension and release. Source: “Horror Game Design on Roblox: How Doors, Pressure, and Apeirophobia Create Real Fear”, https://endsights.com/horror-game-design (no date). Strength: community (editorial analysis, no developer quotes).

##### C. Gun audio

18. **Gun sound layers.** Five layers: transient (click or snap), body (core character), sub (low weight; target around 80 Hz so small speakers and laptops reproduce it), mechanical (gun-specific action, often placed slightly before the main transient), and tail (reverb and decay for environment and distance). Make several tail variations and swap them by indoors, outdoors and distance. Print sounds near their in-game level. Source: “First-person shooter gun sound design”, https://www.liortega.com/post/first-person-shooter-gun-sound-design. Strength: community (professional sound designer’s blog).
19. **Classic weapon recording practice.** Record close (8 to 12 ft), mid (10 to 12 ft, elevated) and distant (about 30 ft) perspectives at once, 8 to 14 tracks. Featured sounds are built from layers: base recording, mechanical layer, low and high elements, and natural ambience. Reflections from buildings or hills are a valuable source. Source: “Weapons Sound Effects Recording and Design for the Next Generation”, Charles Maynes, https://www.gamedeveloper.com/audio/weapons-sound-effects-recording-and-design-for-the-next-generation, 2007-01-04. Strength: named industry sound designer.
20. **PUBG’s gunshot model.** Three sounds: the gunshot (travels at 340 m/s, so delayed by distance), the whizz (bullet passed near; larger radius) and the crack (supersonic shockwave close by). Subsonic bullets give only a whizz. Samples blend by distance; suppressors change max distance and the attenuation curve. Example: AWM at 1,000 m: see flash, about 1 s later hear the crack, about 3 s later hear the shot. Source: “How gunshot sounds work in PlayerUnknown’s Battlegrounds”, https://pcgamer.com/how-gunshot-sounds-work-in-playerunknowns-battlegrounds, 2017-03-29 (summarising Bluehole’s post). Strength: named big-game dev (via press). Derived: at Roblox’s 3.33 studs per metre (finding 6), sound travels about 1,130 studs per second.
21. **Roblox community distant-gunshot setup.** Close shot RollOffMaxDistance about 50 to 100 studs; medium about 500; distant 1,000+, all InverseTapered, played together from the muzzle. Distant version EQ: high -80, mid -80, low +10 (only the boom survives); optional mid-distance version: high -80, mid +10, low +10. Alternative: the server relays the shot and each client picks the sound by its own distance. Sources: “Distant gunshot sound effects”, https://devforum.roblox.com/t/distant-gunshot-sound-effects/1358291 (2021-07-18, reply 2023-04-22); “How to make a good distant gun shot sound effect”, https://devforum.roblox.com/t/how-to-make-a-good-distant-gun-shot-sound-effect/1639337 (2022-01-22). Strength: community.
22. **Indoor vs outdoor shots, caliber character.** Indoor shots read shorter and punchier; outdoor shots longer, slightly lower, with a tail that keeps travelling. Do not use pistol samples for rifles or shotguns; they sound weak. Source: “Creating realistic gun SFX”, https://devforum.roblox.com/t/creating-realistic-gun-sfx/939339, 2020-12-22. Strength: community.
23. **Frontlines invested months in weapon audio.** Clarence Maximillian (Frontlines, a top Roblox shooter) said one team member spent six months on weapon audio, including how sounds reflect off different surfaces. The studio’s goal was a “AAA game that downloads in 10 seconds”. Source: “Roblox Studio fidelity creator interviews”, https://about.roblox.com/newsroom/2026/07/roblox-studio-fidelity-creator-interviews-twin-atlas-fluorlite-maximillian-ecos, 2026-07-01. Strength: named big-game dev (Roblox).
24. **Random pitch reduces repetition.** Shift pitch by “a small amount” each play for frequent sounds (gunshots, footsteps). One semitone is a pitch multiplier of about 1.06 (N semitones = 1.06^N). No range is given. Source: “The power of pitch shifting”, George Prosser, https://gamedeveloper.com/audio/the-power-of-pitch-shifting, 2017-01-02. Strength: community (Game Developer blog).
25. **Material footsteps on Roblox.** Read `Humanoid.FloorMaterial`, pick a random sound from that material’s list, and disable the default RbxCharacterSounds. One published version randomises volume by about ±10% and pitch by about ±0.05, with Linear rolloff from 7 to 13 studs, and times steps from walk speed (default 0.3 s). Source: “Simple Replicating Material Footsteps”, https://devforum.roblox.com/t/simple-replicating-material-footsteps/3165822, 2024-09-20 (mod 2024-12-30). Strength: community. Compare with the official animation-event method (finding 47).

##### D. Hit feedback, recoil, shake, hit-stop

26. **Hit markers: useful in PvP, a crutch in PvE.** They give exact hit confirmation where network and competitive play need it. For AI enemies, in-world feedback (hit reactions, wounds, blood, enemy behaviour) is better; the column praises Left 4 Dead 2’s per-impact reactions. Source: “Hit markers are an FPS crutch”, Morgan Park, https://www.pcgamer.com/games/fps/hit-markers-are-an-fps-crutch/, 2026-08-09. Strength: community (opinion column).
27. **Trauma-based screen shake.** Trauma value 0 to 1, added per event (the example adds 0.4), decaying at 0.5 per second. Shake = trauma squared (higher exponent makes it more abrupt). Max 10 degrees roll and 20 px offset at full shake. Smooth Perlin noise per axis at noise speed 20. Applied to the camera only before render and restored next frame, so gameplay is untouched. Credits Squirrel Eiserloh’s GDC talk “Juicing Your Cameras With Math”. Source: Bevy “2D screen shake” example, https://bevy.org/examples/camera/2d-screen-shake/. Strength: community (open-source engine example of a GDC technique).
28. **Vlambeer game feel.** Jan Willem Nijman showed about 30 small tweaks to make shooting feel good, including screen shake in the direction opposite to gunfire. Source: “Vlambeer co-founder shares advice on building better action games”, https://gamedeveloper.com/design/vlambeer-co-founder-shares-advice-on-building-better-action-games, 2014-01-02. Strength: named big-game dev (via press).
29. **Hit-stop scales with damage and is capped.** Super Smash Bros. Ultimate: hitlag frames = (damage × 0.65 + 6) × multipliers, capped at 30 frames; zero when no damage; a 15-damage hit gives 15 frames. Shielded hits get 0.67×. Source: “Hitlag”, SmashWiki, https://www.ssbwiki.com/Hitlag. Strength: community wiki documenting a shipped game. Derived: at 60 fps, the base is 100 ms, a typical hit is about 250 ms and the cap is 500 ms.
30. **Screen-shake and motion settings must be adjustable.** Avoid camera shake, camera bob, motion blur and repetitive side-to-side movement such as weapon sway, or provide an option to turn them off; preferred pattern is a 0 to 100% slider per effect (Halo Infinite). Provide adjustable FOV (examples 97 degrees, Minecraft max 110). Source: “Xbox Accessibility Guideline 117”, https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/117, updated 2026-12-02. Strength: platform-holder guideline.
31. **Photosensitivity thresholds.** More than 3 flashes per second over about 20% or more of the screen fails. Saturated red (R/(R+G+B) ≥ 0.8) fails at lower contrast. Remove triggers rather than warn. Source: “Xbox Accessibility Guideline 118”, https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/118. Strength: platform-holder guideline.

##### E. First-person weapons, projectiles, replication

32. **Viewmodel framework pattern.** Client-only viewmodel (rootPart, arm Motor6Ds, AnimationController) kept in ReplicatedStorage; on equip, the gun is cloned into it and attached to a `weaponRootPart`. Springs drive sway (shove by mouseDelta / 200), walk bob (scaled by deltaTime × 60 × speed so it stops when the character stops, and is frame-rate independent) and recoil (shove 0.03 rad per shot, shove back after 0.15 s). Play idle with fade 0 so arms do not lerp from the default pose; keep idle loops still and add idle motion in code. Animate in Blender with the rig plugin; rig parts to weaponRootPart. Server should own damage, ammo and equipped state; replicate effects by running the same effect code on other clients. Source: “Writing an FPS framework (2020)”, BlackShibe, https://devforum.roblox.com/t/503318/1, 2020-03-31. Strength: community (widely used tutorial).
33. **Third-person weapons need their own setup.** The client viewmodel does not replicate, so other players need a separate weapon model and separate third-person animations played from the server or the character; IKControl can place third-person hands without re-animating. Source: “Designing an FPS Framework: Beginner’s guide” (page 9), https://devforum.roblox.com/t/designing-an-fps-framework-beginners-guide/1198208?page=9, reply 2022-12-04. Strength: community.
34. **FastCast projectile simulation.** Splits a projectile’s path into short raycast segments per Heartbeat, with gravity (bullet drop) and extra force (wind); lag-compensated by Heartbeat timing. Last listed version 13.2.0 (2020-11-12); a separate “FastCast2” thread (parallel Luau, typed) exists. Source: “Making a combat game with ranged weapons? FastCast may be the module for you!”, Xan\_TheDragon, https://devforum.roblox.com/t/making-a-combat-game-with-ranged-weapons-fastcast-may-be-the-module-for-you/133474, 2018-06-06. Strength: community (most-used Roblox projectile module).
35. **Effect replication pattern.** Server validates, then tells clients to render; the originating client renders instantly and the server tells only the others, or the effect plays twice. Replicate visuals only, never hitboxes. Send effects only to players in range. Source: “Client Replication 101”, https://devforum.roblox.com/t/client-replication-101-the-guide-to-replicating-effects-to-clients/1789487, 2022-05-12, and its replies. Strength: community.
36. **UnreliableRemoteEvent.** Asynchronous, unordered, unreliable one-way messages that do not yield. Fits cosmetic, frequent messages where a drop is harmless. Source: “UnreliableRemoteEvent” reference, https://create.roblox.com/docs/reference/engine/classes/UnreliableRemoteEvent. Strength: official docs (the “fits cosmetic” part is my inference).

##### F. Melee timing (parry, dodge, combos)

37. **Melee hitboxes on Roblox.** Do not use `.Touched` for attacks (unreliable for moving parts). Detect on the attacking client, validate on the server with a lenient distance check, block repeat hits on the same target, and reject expired attacks. Methods: magnitude sphere (cheap, checked every 0.05 s in the example), `GetPartBoundsInBox` (shaped; 0.1 s), raycasts along weapon attachments between last and current positions (most precise; 0.1 s). Fast projectiles need sweeps. Open issue: latency makes the server reject valid hits for fast players. Source: “The Basics of Combat Games: Hitboxes”, https://devforum.roblox.com/t/the-basics-of-combat-games-hitboxes/3002930, 2024-06-03. Strength: community.
38. **Enemy attack anatomy (Dark Souls 3).** Opening pose (telegraph), attack signal, attack (hitbox active only 2 to 4 frames), end pose, return (the punish window, usually longest). Attack signal plus attack needs at least 340 ms for a reliable reaction, longer for unseen moves. End pose used as bait: at least 240 ms. End pose before the return window: at least 170 ms. Roll i-frames start on frame 1 and last 433 ms. Input response measured at 60 to 100 ms. Human reaction model: perceive \~100 ms, think \~70 ms, act \~70 ms. Telegraph silhouettes should be readable; similar poses with different timings can be told apart by SFX or VFX. Source: “Anatomy of an Enemy Attack in Dark Souls 3”, Jerry Zhang, https://www.gamedeveloper.com/game-platforms/anatomy-of-an-enemy-attack-in-dark-souls-3, 2022-05-31. Strength: community (Game Developer blog analysis of a shipped game).
39. **For Honor PvP parry timing.** Under the 2020 change, the opponent’s minimum reaction window for a parry is 200 ms (first 100 ms of an attack’s animation and indicator hidden, 100 ms guard-switch time). A 500 ms light attack shows its last 400 ms. Players who react in under 200 ms consistently are “exceedingly rare”. Goal: move offence from reaction to reads. Source: “Testing Grounds: How Attacks Are Changing”, Ubisoft, https://www.ubisoft.com/en-us/game/for-honor/news-updates/9OPowoU28h2YRO8zSvw5z/testing-grounds-how-attacks-are-changing, 2020-02-27. Strength: named big-game dev.
40. **Cancel windows and input buffering (God of War).** Partial cancels open pre-hit (before the first hit frame) or post-hit (after the last). A buffered input is stored and runs when its window opens, and can be replaced by a newer input before then. Example: 60-frame attack, hit frames 15 to 20, buffer from frame 0 to 21, instant cancel from 21 to 60. Ninja Gaiden allows no pre-hit cancels (fair but hard); God of War allows pre-hit cancels on basic attacks (forgiving) and post-hit only on specials (prevents lock-down loops). Kratos had about 4,000 cancel branches. Source: “Combat Canceled: God of War & Action Game Design”, Eric Williams, https://www.gamedeveloper.com/pc/combat-canceled-i-god-of-war-i-action-game-design, 2008-02-15. Strength: named big-game dev.
41. **Animation-driven windows, short buffers.** Mark interruptible windows with animation tags and check tags to allow or block actions. Keep buffer windows “generally quite short”; the newest input wins. Optionally accept input slightly outside a window to offset display latency. Source: “Animation - Tactile Response”, Joakim Hagdahl, https://sites.google.com/view/realtime-animation-tips/tutorials/animation-tactile-response. Strength: named industry animator (personal site).
42. **Deepwoken (top Roblox melee game).** Fan wiki lists a parry cooldown of 1.4 s and a “Flourish” after 4 uninterrupted M1 hits; it gives no parry window or dodge i-frame timings. Source: “Combat Mechanics”, Deepwoken Wiki, https://deepwoken.fandom.com/wiki/Combat\_Mechanics. Strength: community (fan wiki).

##### G. Animation system on Roblox

43. **AnimationTrack basics.** `Play(fadeTime, weight, speed)` defaults to 0.1 s, 1, 1. `Stop(fadeTime)` defaults to 0.1 s. Seven priorities, highest first: Action4, Action3, Action2, Action, Movement, Idle, Core. A higher-priority track wins on shared joints; same-priority tracks blend by weight. `Length` is 0 until loaded. `GetMarkerReachedSignal(name)` fires on named markers; `KeyframeReached` fires on named keyframes. `Stopped` fires when playback ends; `Ended` fires later, after fade-out completes. Do not compare WeightCurrent and WeightTarget with ==. Fade 0 with Motor MaxVelocity 0 can freeze joints. Source: “AnimationTrack” reference, https://create.roblox.com/docs/reference/engine/classes/AnimationTrack.md. Strength: official docs.
44. **Staff: how to override and blend.** Preferred: publish an overriding animation with a higher priority than the track it should override. Keep weights of same-priority tracks summing to 1.0. Changing `AnimationTrack.Priority` at runtime is a last resort because it does not replicate between client and server. With the weighted-blend fix, four tracks at 0.5 each blend at 0.25 each, and call order no longer decides overrides. Stop() or weight 0 can flash the default pose, mostly with 0 fade; staff suggest AdjustWeight to a tiny value (0.0001) or non-zero fades. Source: “Animation Engine - Runtime Changes and Fixes”, https://devforum.roblox.com/t/animation-engine-runtime-changes-and-fixes/1320674/1, 2021-06-29 with updates to 2022-03-22. Strength: staff.
45. **Animator replication and cost.** Tracks started by a player’s client on their own character replicate. For non-character models, load and play on the server to replicate. The Animator must be created on the server to replicate. Each `LoadAnimation` creates a new track; use `GetTrackByAnimationId` to reuse. Skip procedural offsets when `EvaluationThrottled` is true. Keep `PreferLodEnabled` true except for characters that must always animate at full fidelity; disabling LOD on many animators hurts performance. Source: “Animator” reference, https://create.roblox.com/docs/en-us/reference/engine/classes/Animator.md. Strength: official docs.
46. **256-track limit per Animator.** Repeatedly calling LoadAnimation (for example each time sprint starts) hits “AnimationTrack limit of 256 tracks for one Animator exceeded, new animations will not be played”. Fix: load once, cache the track, play it many times. Source: “AnimationTrack limit of 256 tracks”, https://devforum.roblox.com/t/animationtrack-limit-of-256-tracks/1881119, 2022-07-16. Strength: community (the warning text itself is engine output).
47. **Animation events for footsteps and hit frames.** Place named event markers on the timeline, optionally with a string parameter, and listen with `GetMarkerReachedSignal("Name")` in a LocalScript. The doc’s example is a `FootStep` event on each foot plant. Source: “Animation events”, https://create.roblox.com/docs/animation/events.md. Strength: official docs.
48. **IKControl.** Types include Position, Rotation, Transform and LookAt. `Weight` 0 to 1 (blend in and out by animating it; 0 still runs; use `Enabled` to switch off). `SmoothTime` default 0.05 s (critically damped spring; 0 disables smoothing). Overrides the animation for every part from ChainRoot to EndEffector. Uses: planting feet on slopes, head and torso LookAt, hands on a gun grip without per-item animations, aiming the gun tip at a point in third person. Do not use the character root as ChainRoot; check `GetChainCount` is not 0. Constraints: HingeConstraint for elbows; BallSocketConstraint with UpperAngle 80 degrees for wrists. Sources: “IKControl” reference, https://create.roblox.com/docs/reference/engine/classes/IKControl.md; “Inverse kinematics”, https://create.roblox.com/docs/animation/inverse-kinematics. Strength: official docs.
49. **Animation editor frame rate is only an editing grid.** The editor offers 24, 30 and 60 fps for keyframe snapping; on import it checks alignment to 30, 24, then 60. It does not change runtime playback, which interpolates keys in seconds. Source: “\[New\] Set custom framerate in Animation Editor \[Beta\]”, https://devforum.roblox.com/t/new-set-custom-framerate-in-animation-editor-beta/392218, 2019-11-21. Strength: staff-era announcement (poster’s role not stated on the page).
50. **Blender to Roblox pipeline.** The long-standing community plugin exports a Roblox rig to Blender, rebuilds it as an armature, and exports animation back for upload. Frame step 1 at 30 fps is suggested for quality. Motor6Ds must be direct children of the parent part. For skinned meshes and bones, the plugin’s author recommends Roblox’s built-in FBX animation importer. Source: “Blender rig exporter/animation importer”, Den\_S, https://devforum.roblox.com/t/blender-rig-exporteranimation-importer/34729, 2017-03-30 (thread active since). Strength: community.
51. **No native root motion.** Roblox has no engine root-motion feature (as of the thread). Community workaround: read XZ translation and yaw from the root joint’s Transform each frame, drive the Humanoid with it, and strip it from the pose; disable AutoRotate. Collision handling is weak in all versions shown. Source: “Help with Root Motion (animating the HumanoidRootPart)”, https://devforum.roblox.com/t/help-with-root-motion-animating-the-humanoidrootpart/1556616, 2021-11-19 to 2022-10. Strength: community.
52. **Humanoid and NPC animation cost.** Humanoids are expensive; disable unused HumanoidStateTypes (for example Climbing). Static NPCs: use AnimationController. Play NPC animations on the client, animate only NPCs near the player, spawn and cull by distance, and pool respawning NPC models. For procedural motion, write `Motor6D.Transform`, not C0/C1 (changing C0/C1 on avatars is costly). Clean animation metadata out of rigs after import. Profile `stepHumanoid` and `stepAnimation`. Source: “Improve performance” (finding 10). Strength: official docs.
53. **Community priority guide (weak).** One guide suggests Action2 for constantly looping animations, Action3 for normal actions such as firing and inspect, Action4 for rare actions such as reload. Source: “Animation Priority Guide (Fix for your animations)”, https://devforum.roblox.com/t/animation-priority-guide-fix-for-your-animations/4597074, 2026-04-25. Strength: community. See Disagreements.

##### H. VFX on Roblox

54. **ParticleEmitter limits and properties.** Rate up to 400 per second per emitter (100 on mobile); keep it as low as practical. Lifetime capped at 20 s. Flipbooks: 2x2, 4x4, 8x8 or custom; example 1024x1024 texture with 8x8 (64 frames); FlipbookFramerate max 30 fps; OneShot mode spreads frames over the lifetime; flipbooks cost memory and may be disabled on low-memory phones; reuse textures. LightEmission 1 is additive (use for grayscale textures without alpha). Brightness works when LightInfluence is 0. ZOffset moves render order without resizing. Use `Emit(n)` with Enabled false for bursts. Larger particles cost GPU fill rate; overlapping transparent layers cost overdraw. Test at lowest and highest Editor Quality Level. Source: “Particle emitters”, https://create.roblox.com/docs/effects/particle-emitters.md. Strength: official docs.
55. **Rendering costs relevant to VFX.** Particles, decals and textures batch poorly and add draw calls. Changing ParticleEmitter properties at runtime can have “a dramatic performance impact”. Avoid layered transparency. Shadows are expensive and disabled below quality level 4; turn off `CastShadow` on small and moving parts and `Light.Shadows` where not needed. Use fewer lights with limited range and angle, and disable lights outside a range or room by room. Keep textures at 512x512 or less unless they fill much of the screen, most minor images under 256x256; 1024 uses 4x the memory of 512. Source: “Improve performance” (finding 10). Strength: official docs.
56. **Design budgets.** At 60 fps the frame budget is 16.67 ms. Example baseline target: under 1,000 draw calls and 1,000,000 triangles. Avoid transparency values other than 0 and 1. Do not change effects in scripts based on SavedQualityLevel (it fights automatic scaling). Source: “Design for performance”, https://create.roblox.com/docs/performance-optimization/design.md. Strength: official docs.
57. **Light range doubled to 120 studs.** PointLight, SpotLight and SurfaceLight Range now goes to 120 (was 60). Staff: cost rises sharply with range, but one 120-range light can replace four 60-range lights, and fewer lights perform better (a track lit by 20 lights now uses 5). Source: “Extended Light Ranges: Doubling the Limit to 120”, Roblox Rendering Team, https://devforum.roblox.com/t/extended-light-ranges-doubling-the-limit-to-120/3954367, 2025-09-23. Strength: staff.
58. **Light types.** PointLight (bulbs, torches, fire; parent to an Attachment), SpotLight (flashlights, headlights; Angle up to 180), SurfaceLight (screens, panels). Brightness does not extend reach; Range does. Source: “Light sources”, https://create.roblox.com/docs/effects/light-sources.md. Strength: official docs.
59. **Highlight cap.** Community report: only 31 Highlights can be active at once; no staff reply in that thread. A later thread titled “Lights, Camera, More Highlights!” appeared in search but could not be read, so the cap may have changed. Source: “Raise limit on the number of active Highlights”, https://devforum.roblox.com/t/raise-limit-on-the-number-of-active-highlights/2005711, 2022-10-03. Strength: community.
60. **Beams and Trails.** Both need two Attachments. Beams draw a texture along a cubic Bézier between attachments (CurveSize0/1), with Width0/Width1, per-length transparency, and FaceCamera to stay visible from all angles (useful for tracers). Trails take their width from the spacing between attachments; shorter Lifetime gives a snappier, shorter trail (0.5 vs 3.0 in the doc). Use cases: sword slashes, projectiles. Test at lowest and highest quality. Sources: “Beams”, https://create.roblox.com/docs/effects/beams.md; “Trails”, https://create.roblox.com/docs/effects/trails.md. Strength: official docs.
61. **Burst example values.** Official explosion tutorial: one emitter, Enabled off, `Emit(100)`, Drag 10, Lifetime 0.2 to 0.6 s, Speed 20 to 40, SpreadAngle 180, transparency ramps up to fade. Artist curriculum: Size 1 to 10 and Speed 10 to 100 for explosions; Lifetime 0.5 s for a flash, 2 s for lingering; randomise Min/Max to avoid repetition. Sources: “Use particles for explosions”, https://create.roblox.com/docs/tutorials/use-case-tutorials/vfx/use-particles-for-explosions.md; “Work with particle emitters”, https://create.roblox.com/docs/tutorials/curriculums/artist/work-with-particle-emitters. Strength: official docs.
62. **Particle performance measurements.** One emitter with size 50 and lifetime 10 to 20 s cost 10 to 18 ms GPU on a GTX 1080 (scene was 3 ms without it); shrinking size and lifetime brought it to about 7 ms; each extra visible emitter added about 3 ms. Advice: smaller particles over large ones, shorter lifetimes, lower-resolution textures, space emitters apart, offer a setting to reduce effects. Source: “How to Improve Performance on Particle Effects?”, https://devforum.roblox.com/t/how-to-improve-performance-on-particle-effects/503741, 2020. Strength: community (measured).
63. **Hit-effect recipe and VFX polish.** Layer a mesh burst (0.25 s) with particles (about 1 s). Make cores smaller and brighter, give still parts slight motion, make slashes fast enough to read as a flash, smooth loop starts and ends, add debris and glows. Use ZOffset to put fire in front of smoke. Sources: “Hit Effect Handler”, https://devforum.roblox.com/t/hit-effect-handler-how-to-make-a-good-hit-effect-in-5-minutes-mesh-particles/1511337 (2021-10-16); “How can I make my visual effects look better?”, https://devforum.roblox.com/t/how-can-i-make-my-visual-effects-look-better/2963977 (2024-05); “Introduction to VFX: Particles”, VisuallyFX, https://devforum.roblox.com/t/introduction-to-vfx-particles/2068650 (2022-12-01). Strength: community.
64. **Fidelity choices from top Roblox creators.** Emissive maps (fire, lava), SurfaceAppearance and high-resolution textures were the biggest visual gains named; Creatures of Sonaria models in Blender, segments for articulation, and uses instance streaming (terrain cells cut from about 99 million to 25 million) for mobile. An early build exceeded Roblox’s memory limits. Source: Roblox newsroom fidelity interviews (finding 23). Strength: named big-game dev (Roblox). Note: the “4K on everything” quote is from a showcase builder, not a shipped game, and conflicts with finding 55.

---

#### 2. Candidate rules

Each rule is one line, checkable, with the findings it rests on.

##### Audio

- A1. All new 3D sound uses AudioPlayer + AudioEmitter + Wire; no new `Sound` instances in gameplay code (test: grep for `Instance.new("Sound")` returns 0 outside a legacy folder). \[1, 2, 8\]
- A2. Every AudioEmitter sets an explicit distance curve (SetDistanceAttenuation or a preset with bounds); none relies on the 4 to 10,000 stud default. \[3\]
- A3. Each weapon has at least 3 distance versions (close, mid, far) with max audible distances of about 100, 500 and 1,000+ studs, the far version low-passed so only the low boom remains. \[18, 19, 21\]
- A4. Each weapon has separate indoor and outdoor tails; the tail is chosen by whether the shooter is indoors. \[16, 18, 22\]
- A5. Gunshots heard beyond about 150 studs are delayed by distance / 1,130 seconds (speed of sound at 3.33 studs per metre). \[6, 20\]
- A6. Supersonic rounds passing within a set radius of a listener play a crack; all near misses play a whizz; subsonic rounds play only the whizz. \[20\]
- A7. Every repeated one-shot (shots, footsteps, impacts, casings) has at least 3 variants and random pitch within ±5% (about ±1 semitone) and volume within ±10%; the same variant never plays twice in a row. \[14, 24, 25\]
- A8. Footsteps are triggered by `FootStep` animation-event markers (not a timer) and pick their bank from `Humanoid.FloorMaterial`; every material in the map has a bank. \[14, 25, 47\]
- A9. Footstep loudness depends on stance (crouch < walk < sprint) and is audible to other players, so movement leaks information. \[14, 15\]
- A10. Ambience never drops to full silence in a playable area; each zone has a bed plus at least one distant point-of-interest sound. \[12, 13, 17\]
- A11. Mix is a bus tree: Gameplay-critical (shots, footsteps, creature cues), Ambience, Music, UI; Ambience and Music are ducked by a compressor sidechained to Gameplay-critical. \[12, 13, 16\]
- A12. Ambient loops in a zone use different loop lengths (for example 5 s and 6 s) so they do not repeat in sync. \[13\]
- A13. Every creature and human enemy has distinct audio states (idle, alerted, attacking) and its attack wind-up has a sound cue. \[14, 17, 38\]
- A14. Wall muffling: when SoundService acoustic simulation is verified working in the live client, enable it on gameplay emitters; until then, apply an AudioFilter/AudioEqualizer low-pass when a raycast from listener to emitter is blocked, stronger for stone and concrete than wood. \[4, 5, 16\]
- A15. Only one AudioPlayer per weapon type per shooter; distance versions are wired to emitters rather than duplicated. \[3\]
- A16. The game keeps its own voice budget: at most N simultaneous gunshot voices per client (start at 24) and culls the quietest by `GetAudibilityFor`. \[3, 11\]
- A17. Audio is preloaded per zone with `ContentProvider:PreloadAsync`, never the whole library at start. \[10\]
- A18. Every audio and animation asset ID used in the place is owned by, or granted to, the group or universe that publishes the game (test: no permission errors in Output on a live server). \[9\]
- A19. Uploaded audio is 48 kHz or lower; weapon sub layer has energy around 80 Hz so phones and laptops reproduce it. \[8, 18\]

##### Hit feedback and camera

- F1. Hit markers and a hit sound show on confirmed PvP hits on players; PvE hits rely on enemy flinch animation, impact VFX and impact sound, with hit markers optional in settings. \[26\]
- F2. Camera shake uses a trauma value 0 to 1 with shake = trauma², decay about 0.5 per second, max 10 degrees roll, applied only to the rendered camera. \[27\]
- F3. A settings slider (0 to 100%) exists for camera shake, head bob and weapon sway; at 0 none of them move the camera. \[30\]
- F4. An FOV setting exists. \[30\]
- F5. Muzzle flash light and screen flashes never repeat more than 3 times per second over 20% or more of the screen; automatic-weapon muzzle lights alternate or skip frames to stay under that. \[31\]
- F6. Melee hit-stop is applied locally only to the attacker’s and victim’s animation speed (AdjustSpeed near 0), scaled by damage, between 50 and 150 ms, never pausing the server. \[29, 43\] (range is derived; tune in playtest)
- F7. Viewmodel sway, bob and recoil are springs multiplied by deltaTime, so motion is identical at 60 and 240 fps (test: record recoil peak at both frame rates). \[32\]

##### Weapons, projectiles, replication

- W1. First-person viewmodel exists only on the local client; other players see a separate third-person weapon and third-person animations. \[32, 33\]
- W2. Bullets use segmented raycasts per Heartbeat with gravity (FastCast-style); server owns damage, ammo and equipped state. \[32, 34\]
- W3. Shot and impact VFX: the shooting client renders at once; the server validates and tells only other clients within audible or visible range. \[35\]
- W4. Purely cosmetic messages (impact effects, shell casings) use UnreliableRemoteEvent; anything that changes state uses RemoteEvent. \[36\]

##### Melee

- M1. No melee hit detection uses `.Touched`; hits come from weapon-attachment raycasts or GetPartBoundsInBox on the attacking client, validated on the server (distance check, one hit per target per swing, swing still active). \[37\]
- M2. Every enemy attack’s telegraph plus strike lasts at least 340 ms; new or rare attacks are longer. \[38\]
- M3. PvP attacks leave the defender at least 200 ms between the visible start of the attack and the hit. \[39\]
- M4. Every attack has an end-pose of at least 170 ms before its punish window. \[38\]
- M5. Hit windows, parry windows, cancel windows and i-frames are set by named animation-event markers (for example `HitStart`, `HitEnd`, `CancelOpen`), not by hard-coded waits. \[40, 41, 47\]
- M6. Input buffer is one action, short (start at 150 ms), and the newest input replaces the buffered one. \[40, 41\] (length derived; tune in playtest)
- M7. Light attacks allow post-hit cancels into dodge; heavy and special attacks allow post-hit cancels only. \[40\]
- M8. Dodge i-frames start on the first frame of the dodge (start at about 400 ms, tune to animation length). \[38\]
- M9. Parry has a cooldown after a failed attempt (Deepwoken uses 1.4 s) so it cannot be spammed. \[42\]

##### Animation

- N1. Each animation is loaded once per Animator and cached; LoadAnimation is never called inside input handlers or loops (test: no “256 tracks” warning in a 30-minute session). \[45, 46\]
- N2. Priorities are set at publish time, not changed at runtime: Core for base poses, Idle for idles, Movement for locomotion, Action for upper-body holds and aims, Action2 for fire and melee swings, Action3 for reloads, inspects and hit reactions, Action4 for stuns and finishers. \[43, 44\] (mapping is a proposal built on staff guidance)
- N3. Same-priority tracks keep weights summing to 1.0. \[44\]
- N4. No animation is stopped or started with fade 0 except a viewmodel idle on equip; default fades are 0.1 to 0.2 s. \[32, 43, 44\]
- N5. Code listens for `Ended`, not `Stopped`, before starting a follow-up that needs a neutral pose. \[43\]
- N6. Blender animations are authored at 30 fps (60 for fast weapon actions), uploaded to the group that owns the game, and keyframe snapping in Studio matches. \[49, 50\]
- N7. Third-person hands on weapons and head look-at use IKControl (Weight blended, Enabled false when unused), not per-weapon arm animations. \[33, 48\]
- N8. Procedural offsets write `Motor6D.Transform`, never C0/C1, and are skipped when `Animator.EvaluationThrottled` is true. \[45, 52\]
- N9. NPC animation plays on clients, only for NPCs within a set range; NPCs that never move use AnimationController, not Humanoid. \[52\]
- N10. Animations that must move the character (lunges, dodges) move it by code-driven velocity matched to the animation, not by animating HumanoidRootPart. \[51\]

##### VFX and lighting

- V1. Bursts use `Emit(n)` with Enabled false; no impact effect emits more than 30 particles per emitter, and no effect uses more than 4 emitters. \[54, 61, 62\] (caps are proposals)
- V2. No continuous emitter exceeds Rate 100 (the mobile cap). \[54\]
- V3. Impact and muzzle particles live 0.05 to 0.6 s; smoke may live up to 3 s; nothing lives longer than 5 s. \[54, 61, 62\]
- V4. VFX textures are 512x512 or smaller (flipbook sheets may be 1024x1024) and are shared between effects. \[54, 55\]
- V5. Effects do not change ParticleEmitter properties every frame; they pick prepared emitters. \[55\]
- V6. Muzzle flash light: one PointLight per gun, Range at most 16 studs, Shadows false, on for at most 0.05 s per shot. \[55, 57, 58\] (values are proposals)
- V7. Map lights: Shadows on only for hero lights; lights inside buildings switch off when no player is in that building. \[55\]
- V8. Pool effect parts and emitters instead of creating and destroying them per shot. \[52, 55, 62\]
- V9. At most 31 Highlights exist at once (test: count at peak); use them only for short-lived pings. \[59\]
- V10. Tracers are Beams with FaceCamera on; melee swings use Trails with Lifetime 0.1 to 0.3 s. \[60\]
- V11. Every effect is checked at Editor Quality Level lowest and highest before merge. \[54, 56, 60\]
- V12. Effects never read SavedQualityLevel; a game setting “Effects: Low / High” halves emit counts. \[56, 62\]
- V13. Frame budget: 16.67 ms on a mid phone with 20 players fighting; under 1,000 draw calls in the busiest view. \[56\]

---

#### 3. Disagreements

1. **Sound vs AudioPlayer.** The docs call `Sound`, `SoundGroup` and `SoundEffect` legacy or discouraged \[1, 2\], but Roblox’s own showcase guides still teach volumetric Sounds, SoundGroups and CompressorSoundEffect sidechains \[12, 13\], and a community member in the beta thread said the new API needed extra scripting to match old Sound behaviour \[11\]. Volumetric audio (sound from a whole part) works only with legacy Sounds \[6\]. Proposal: use the audio API for gameplay, and allow legacy volumetric Sounds only for large ambient areas.
2. **Is acoustic simulation ready?** In September 2024 staff said occlusion and diffraction were still in progress \[5\]. The current docs document `AcousticSimulationEnabled` and mark `SimulationFidelity` deprecated \[3, 4\]. A “Full Release” thread exists but could not be read. Performance cost is unknown. Rule A14 hedges for this.
3. **Exaggerated vs readable gunshots.** Hunt makes guns “larger than life” \[15\] but reverted its close-range “cinematic” mix because it hurt distance judgement \[16\]. For PvEvP, distance readability should win.
4. **Hit markers.** The PC Gamer column calls them a crutch and prefers in-world feedback \[26\], but the same column accepts them for competitive PvP. AFTERGROWTH has both, hence rule F1.
5. **Many small particles vs low rate.** A 2020 measurement thread says small particles at higher rate beat a few large ones \[62\]; the docs say keep Rate as low as practical \[54\]. Both agree that size (fill rate) and overdraw are the main costs.
6. **High-resolution textures.** A showcase builder put “4K on everything” \[64\], but the docs say most images should be 512 or less and 1024 costs 4x the memory of 512 \[55\], and an early Creatures of Sonaria build exceeded memory limits \[64\]. For a mobile-friendly 5k-CCU target, follow the docs.
7. **Animation priority mapping.** A 2026 community guide puts idles at Action2 or Action3 \[53\], while staff advice is to publish each animation at the priority above what it must override \[44\], and the enum has dedicated Idle and Movement levels \[43\]. The community guide is likely about viewmodel-only rigs, where everything is upper-body. Rule N2 follows the staff approach.
8. **Where NPC animations play.** Performance docs say play NPC animations on the client \[52\]; the Animator reference says non-character models must be played on the server to replicate \[45\]. These are consistent only if each client plays NPC animations locally from server state; the build must pick that model on purpose.
9. **Client-side melee hit detection.** The hitbox tutorial recommends client detection with server checks \[37\]; the same thread notes latency makes server distance checks reject valid hits. Tolerances need playtesting.
10. **Footstep timing.** The community footstep script uses a timer from walk speed \[25\]; the official doc uses animation event markers \[47\]; TLOU2 notes foot sounds cannot simply follow one animation when several blend \[14\]. Markers on each locomotion clip, with a cooldown to stop double triggers during blends, combines both.
11. **Hit-stop amount.** Smash uses up to 500 ms \[29\]; For Honor’s PvP model treats 100 ms as meaningful \[39\]. Long hit-stop in a networked PvP game delays the defender’s reaction; rule F6 keeps it short and local, which is my own inference.
12. **Highlight cap.** The 31-highlight figure is a 2022 community report \[59\]; a later staff-sounding thread title suggests more highlights may be allowed now. Re-check before relying on it.

---

#### 4. Sources tried that refused

- **Roblox DevForum pages not already held by the fetch tool redirected to a maintenance page** (create.roblox.com/maintenance), so these could not be read:
  - “\[Full Release\] Acoustic Simulation: Emit Audio with Presence”, https://devforum.roblox.com/t/full-release-acoustic-simulation-emit-audio-with-presence/4307121
  - “New Audio API Features: Directional Audio, AudioLimiter and More”, https://devforum.roblox.com/t/3282100
  - “Total sound instance limit”, https://devforum.roblox.com/t/total-sound-instance-limit/3736250
  - “Writing an FPS framework (2020)”, https://devforum.roblox.com/t/writing-an-fps-framework-2020/503318 (the same post was read at https://devforum.roblox.com/t/503318/1)
  - “Blender rig exporter/animation importer”, https://devforum.roblox.com/t/34729 (the same post was read at its full-slug URL)
- “\[Beta\] Acoustic Simulation”, https://devforum.roblox.com/t/beta-acoustic-simulation/3634265: returned an empty page.
- Reddit (r/robloxgamedev search): blocked (“Access to this website has been blocked”).
- X / Twitter search: refused (robots disallowed).
- YouTube: not reachable from here; not attempted.
- Unity Audio Random Container manual: redirected to a different host; not followed.
- CRYENGINE “Weapons and Sound” docs page: the readable part was navigation only; no content extracted.
- Pages that loaded but held nothing usable: gamejuice.pages.dev hit-stop article (placeholder), A Sound Effect footsteps page (navigation only), “Real Game feel and Execution on Roblox” DevForum thread (question with no replies), “Making an anatomy of an attack” DevForum thread (question with no replies), 80.lv Hunt summary (no specifics), Deepwoken wiki (no parry window or i-frame timings).

### Quality bar research: The reference games: Deepwoken, Rogue Lineage, After the Flash, TLOU2, Metro Exodus

Research date: 2026-12-16. Research only: nothing was posted, signed in to or changed.

Strength labels: **developer** (a dev talk or interview, or the game’s own store page), **official** (the official bug tracker or store listing), **critic** (press review or feature), **wiki** (fan wiki), **community** (forum, guide site, stats tracker).

Limits of this pass. The shared web-search budget for this run ran out after the first round of searches, so everything after that came from fetching pages already found or well-known wiki and Wikipedia pages. As a result:

- **Blackhawk Rescue Mission 5, Apocalypse Rising 2 and Project Delta have no findings.** Their wikis refused the fetch, and no other page could be found without search.
- **4A Games art and audio talks for Metro Exodus were not reached.** Metro findings come from Wikipedia and the Metro fan wiki.
- **No source gave exact Deepwoken parry, dodge or feint windows in ms or frames.** The wiki says outright that it has none. Every such timing in the rules below is my own starting value, and is marked as such.
- **After the Flash is mostly a text-roleplay series, not a looting shooter** (finding AF-3). Treat it as the reference for factions, lore and towns, not for combat.

---

#### 1. Deepwoken (Roblox, Monad Studios / Vows by the Sea)

##### What makes it good

**DW-1. Death has steps, and every step hurts more.** You have 2 lives. The first death “stains” the health bar. Dying while stained “Drowns” you into the Depths, the First Layer. Dying in the Depths is a Wipe, which deletes the character permanently. Each death drops about 50% of your Notes (money) and unequipped items. Soulbound items are kept. Source: Deepwoken Wiki, “Death”, https://deepwoken.fandom.com/wiki/Death. Strength: wiki. Agrees with Destructoid (DW-17) and GameBoost (DW-20).

**DW-2. Progress gives lives back.** Raising Power cleans a stained bar. A Power-up also fully restores health, hunger, thirst and blood. Max Power is 20, and each Power level gives 15 investment points. Each Power level adds about 30% of weapon or mantra base damage against NPCs. Source: Deepwoken Wiki, “Power”, https://deepwoken.fandom.com/wiki/Power. Strength: wiki.

**DW-3. The death zone is a second chance, not a game-over screen.** The Depths are a hostile layer you fight your way out of. You escape through a Depths Trial that scales with you, or once per character through a wish. Escaping restores all lives. Monsters in the Depths ignore each other and all hunt the player. Corrupted monsters have 2.5x HP and 1.5x damage but drop better chests. Monsters drop aggro about 15 s after you stop attacking them. Sanity drains, with each point lasting about 30 s; at max insanity a downed player, or one under 10% HP, dies instantly. Source: Deepwoken Wiki, “First Layer”, https://deepwoken.fandom.com/wiki/First\_Layer. Strength: wiki.

**DW-4. The void is an escape that costs health.** Jumping into the void while HP is above the “Void Threshold” sends you down a layer instead of killing you. The threshold is 50% out of combat or in PvE. In PvP it rises with level to 75% at Power 20. It drops 5% per player combat tag, to a floor of 40%. The threshold shows as a corroded section of the health bar. Source: Deepwoken Wiki, “First Layer” (as DW-3). Strength: wiki.

**DW-5. A wipe feeds the next character.** On wipe you reach “Fragments of Self”. There you earn Echoes, a meta-currency scored from your Triumphs, with ranks E to W. You can pass 2 items to the next character, up to 6 with upgrades. Passing a Legendary or Enchanted item costs 40 Echoes. Echo upgrades cost 25–50 each, rising per purchase, plus one 500-Echo special. Sources: Deepwoken Wiki, “Fragments of Self”, https://deepwoken.fandom.com/wiki/Fragments\_of\_Self (wiki); Destructoid, “What happens when you die in Deepwoken”, 2024-11-20, https://www.destructoid.com/what-happens-when-you-die-in-deepwoken/ (critic).

**DW-6. Combat rests on parry, block, posture and feint.**

- Parry (tap F before impact) negates damage and briefly stuns the attacker.
- Block (hold F) builds your own posture. Guard Break happens when posture passes 100%; it resets posture and stuns.
- Chip damage is the share of a hit that passes a block. For example, 75% chip means 75% of the damage still lands.
- Light weapons deal little posture damage, which makes them easier to block but harder to parry.
- Feint (M1+M2) cancels your swing or a roll.
- Criticals are slow and cannot be feinted, but they deal heavy posture damage and break block. Sources: Deepwoken Wiki, “Terminology (game)”, https://deepwoken.fandom.com/wiki/Terminology\_(game) (wiki); Deepwoken Wiki, “Controls”, https://deepwoken.fandom.com/wiki/Controls (wiki); TV Tropes, “Deepwoken”, https://tvtropes.org/pmwiki/pmwiki.php/VideoGame/Deepwoken (community).

**DW-7. A successful parry is rewarded and a missed one is punished.** Parry cooldown is 1.4 s. A successful parry resets the cooldown, so you can parry again immediately. Spamming parry therefore fails, while reading the opponent chains. Source: Deepwoken Wiki, “Combat Mechanics”, https://deepwoken.fandom.com/wiki/Combat\_Mechanics. Strength: wiki. The wiki gives no parry window in frames.

**DW-8. Attacks have named phases.** Windup is the time before the hitbox becomes active (example: one critical has 0.25 s of windup). “Active frames” are when contact deals damage. A “perfect dodge” is a roll during the active frames. A “spot dodge” is a roll through the active frames, cancelled, so you counter from the same spot. Source: “Terminology (game)” (as DW-6). Strength: wiki.

**DW-9. Basic attacks run in a 4-hit cycle with a finisher.** A Flourish triggers after 4 consecutive M1 hits; it is faster, hits harder and knocks the target back. Feints and uppercuts count toward the cycle. Flourishing an airborne target slams them down and stuns them for 1.3 s. The uppercut has “noticeable end lag”, so a whiffed or blocked uppercut leaves the user open. Sources: “Combat Mechanics” (as DW-7); Item Level, “Deepwoken: Heavy Weapon Guide”, 2025-11-08, https://itemlevel.net/deepwoken-heavy-weapon-guide-combos-instant-uppercut/ (community).

**DW-10. There is a combo breaker with a resource cost.** Tempo is 120 at base. Venting needs at least 40 Tempo; it breaks you out of a combo, knocks enemies back and deals 5 damage. Some effects block venting or drain Tempo as a counter. Sources: “Combat Mechanics” (as DW-7); TV Tropes “Deepwoken” (as DW-6).

**DW-11. Downed is not dead.** At 0 HP you are knocked (ragdolled). An enemy must grip or execute you (B), or carry you (V). An assassination stuns NPCs for 5 s and players for 2 s, and deals at most 15% to players. A target that takes more than 40% damage from an assassination wakes early. Sources: “Combat Mechanics” (as DW-7); “Terminology (game)” (as DW-6); TV Tropes “Deepwoken” (as DW-6).

**DW-12. Logging out to escape a fight is punished.** Leaving while in combat often kills you. The exception is a PvE combat tag with HP above 60% (TV Tropes says 75% for some cases). The menu blocks logging out during a fight. Sources: “Death” (as DW-1); GameBoost (as DW-20); TV Tropes (as DW-6).

**DW-13. Builds come from drafted cards, so two players of the same level play differently.** Each Power-up offers a hand of Talent or Mantra cards, with a rare fifth option, “Fold”, that swaps this hand for a bigger random hand next level. Talents need stat totals. The build space also includes 6 attunements, Oaths, Origins, Boons paired with Flaws, and 3 weapon classes. Sources: “Power” (as DW-2); GameBoost (as DW-20); Sportskeeda, “Roblox Deepwoken: how to play”, https://www.sportskeeda.com/roblox-news/roblox-deepwoken-how-to-play-features-and-more (community); RoWatcher (as DW-14).

**DW-14. Critics single out combat depth, build variety and visuals.** RoWatcher calls the parry and posture system among the most demanding on Roblox; skill lets players beat enemies far above their Power. It says builds vary widely, and the visuals exceed Roblox’s usual standard. The game won Best New Experience at the 2022 Roblox Innovation Awards and has about 1.52 billion visits. Source: RoWatcher News, “Deepwoken: Inside Roblox’s Most Brutal Hardcore RPG”, https://rowatcher.com/news/deepwoken-inside-roblox-s-most-brutal-hardcore-rpg. Strength: critic.

**DW-15. It keeps a large, steady audience behind a hard design.** About 2.8K–3K players online on a normal day, a 24-hour peak of 4.6K, and an all-time peak of 27K (December 2024). Like ratio is 86–87%. Visits are 1.5–1.7 billion. Sources: Bloxodes, https://bloxodes.com/stats/games/deepwoken-1359573625 (community); RoWatcher game page, https://rowatcher.com/games/1359573625/deepwoken (community).

**DW-16. Harder modes are opt-in, and reward runs only in the normal mode.** In Vow of Iron (trailer 2025-11-29, live December 2025), any death sends you to the Depths, and banking and trading are disabled. In the normal mode, Pathfinder, a wipe awards Echoes. Sources: Deepwoken Wiki, “Vow of Iron”, https://deepwoken.fandom.com/wiki/Vow\_of\_Iron (wiki); GameBoost (as DW-20).

**DW-17. Particles tell you your progress state without UI.** White sparkles mean you are gaining EXP, and denser sparkles mean more. Gold sparkles mean you have hit the EXP threshold. Blood shows on the model as health drops. The screen border turns blue as insanity rises. Sources: “Power” (as DW-2); TV Tropes “Deepwoken” (as DW-6).

**DW-18. The game spells out that it is hard.** The store page states permanent character loss up front, and the Rogue Lineage page says “little to no hand holding”. The game sells a fantasy of earned progress. Sources: Roblox store page, https://www.roblox.com/games/4111023553/Deepwoken (developer); RoWatcher (as DW-14).

**DW-19. Factions gate content through reputation.** Negative reputation makes your bounty visible so other players can hunt you. Some bosses need Ally reputation. Voidwalkers cannot legally hunt players below Power 5. Sources: TV Tropes “Deepwoken” (as DW-6); TV Tropes “Deepwoken Factions”, https://tvtropes.org/pmwiki/pmwiki.php/Characters/DeepwokenFactions (community); “Death” (as DW-1).

**DW-20. The beginner guides converge on one lesson: parry, don’t hold block.** GameBoost tells new players to parry rather than block every hit, because block fills posture until the guard breaks. It also confirms the 2 lives, the roughly 50% Notes drop, the ban on logging out in combat, and that starter zones attract hunters. Source: GameBoost, “Deepwoken beginner guide”, updated 2026-11-05, https://gameboost.com/blog/deepwoken-beginner-guide. Strength: community.

##### What players say is wrong (Deepwoken)

- **DW-X1. One fight can erase many hours.** RoWatcher lists the stepped permadeath as the main frustration, together with RNG talent and resonance draws that “ruin a build” and lead to rage-quits (RoWatcher, as DW-14; critic). A forum commenter says permadeath “holds the game back” for competitive multiplayer (Arcane Odyssey forum, as DW-X3; community).
- **DW-X2. Veterans hunt fresh characters in starter zones.** RoWatcher, GameBoost and TV Tropes all report this griefing. In the Depths, guilds and high-level groups are reported to ambush and wipe players (“First Layer”; wiki).
- **DW-X3. The early game is slow, and the late game is grind.** The reviewer cites “the early game’s terrible pacing” and an empty ocean. Commenters say there is “almost no endgame content except more grinding” and that the game is “very ping heavy”. Source: Arcane Odyssey forum, “A review of Deepwoken”, 2022-04-15, https://forum.arcaneodyssey.dev/t/a-review-of-deepwoken/73730 (community). TV Tropes adds that EXP gain is largely ineffective at max Power.
- **DW-X4. The game teaches almost nothing.** The tutorial does not explain venting, feinting, dodge cancelling or perfect casting (TV Tropes). The reviewer says “the game doesn’t tell you” about cooking, crafting, mantras or EXP. RoWatcher says crafting and stat synergies need the wiki.
- **DW-X5. Parry sometimes fails with no clear reason, and lag can wipe you.** Players report that parried attacks, especially projectiles, still deal damage and posture loss; they say the bug has existed “for years”. Bug #298, 2025-11-08, https://app.betahub.io/projects/pr-8346521607/issues/298 (official tracker, player reports, no developer reply).
  - A second report disputes parry stun length; a commenter claims M1 parry stun rose 33%. Players argue whether parry into roll-cancel only works with high ping or macros. Bug #1194, 2025-11-26, https://app.betahub.io/projects/pr-8346521607/issues/1194 (official tracker).
  - The wiki says “severe lag can cause a wipe” (“First Layer”), and TV Tropes calls hitboxes inconsistent.
- **DW-X6. Balance keeps churning.** Many items and talents have been nerfed or patched (TV Tropes). One commenter says enchantments “kinda ruin” otherwise good combat (Arcane Odyssey forum).

---

#### 2. Rogue Lineage (Roblox, Monad Studios)

##### What makes it good

**RL-1. Lives, then heir.** Characters start with 3 lives, and losing all of them wipes the character. The store page says that when a character dies, their heir takes over and inherits some of their traits. In the Khei server type, wipe chance is a percentage: no wipe before 3 deaths, and the chance stops rising at 9 deaths, where it is 90%. Sources: TV Tropes, “Rogue Lineage”, https://www.tvtropes.org/pmwiki/pmwiki.php/VideoGame/RogueLineage (community); Roblox store page, https://roblox.com/games/3016661674 (developer).

**RL-2. PvE death is cheap and PvP death is expensive.** Dying to an NPC costs no silver. Dying to a player costs half your silver. Source: TV Tropes “Rogue Lineage” (as RL-1).

**RL-3. Combat logging is the worst offence.** Logging out in combat costs one life and all silver, and leaves you near death with insanity. The developers later added a safer menu-escape option, because escaping by quitting had depended on how Roblox servers behaved. Source: TV Tropes “Rogue Lineage” (as RL-1).

**RL-4. Class unlocks depend on alignment.** Order and Chaos thresholds lock most classes: up to 60 Orderly, 300 Orderly for one elite class, and 120 Chaotic (160 for Wrath Knight). Khei uses Purity and Corruption the same way. Many classes need player kills to advance, which drives PvP. Source: TV Tropes “Rogue Lineage” (as RL-1).

**RL-5. Fresh spawns are protected, and the protection is enforced.** A spawn forcefield lasts about 1–2 minutes. Forcing someone out of it and killing them is a bannable offence. Source: TV Tropes “Rogue Lineage” (as RL-1).

**RL-6. Restores for unfair deaths.** Developers can run a “global restore” of everyone’s lives after a bad update or a Roblox outage. Individual lives are restored for deaths caused by bugs or exploiters if the player has video evidence. Source: TV Tropes “Rogue Lineage” (as RL-1).

**RL-7. Groups fight over territory.** The store page pitches teaming up with friends to take control of cities, or playing solo. Source: Roblox store page (as RL-1). Strength: developer.

##### What players say is wrong (Rogue Lineage)

- **RL-X1. Veterans stomp new players.** Fresh spawns generally can’t beat top-class players without luck, and players are described as often unfriendly because class progress needs kills (TV Tropes).
- **RL-X2. Being swarmed means being stun-locked.** Fighting even two weaker monsters at once risks a stun-lock (TV Tropes).
- **RL-X3. Paid lives feel bad.** An extra life costs 1,000–2,000 Robux and can be bought only once (TV Tropes). This is a design fact, not a quoted complaint.

---

#### 3. After the Flash (Roblox series, DaredevilDJ and the “After The Flash Advisory Board”)

##### What makes it good

**AF-1. Deep, consistent lore and named factions with motives.** Each installment has its own setting and factions with clear aims: USCPF (preserve the pre-war government), CDF (a militia alliance of scrap towns), ACMF (stranded foreign soldiers, hostile to everyone), Refugees, and Mutants. Each faction holds named places on the map, such as gates, a bar, a refinery, subzones and a clinic. Sources: Jasper’s ATF guide, “Factions”, https://sites.google.com/view/jasper122345atfguide/factions (community); DevForum, “After The Flash: Mirage Lore”, DaredevilDJ, 2018-11-18, https://devforum.roblox.com/t/after-the-flash-mirage-lore/202816 (developer).

**AF-2. Scarcity runs the economy.** The Mirage lore describes barter, pre-war coins as currency, and prices tied to scarcity. Many named locations (Craterview trade town, a nuclear plant, a factory, a bar, forts, mines) each serve a role. Source: DevForum “Mirage Lore” (as AF-1). Strength: developer.

**AF-3. It is a roleplay sandbox, not a shooter.** In Wintertide, the 8th installment, combat is narrative and resolved by chat and dice the players agree on. Players use IC/OOC chat conventions, a prop placer and cosmetic customisation. Factions open at about level 10. Places include Sunrise City, Bargetown, Black Mountain Complex and the Mudlands. Sources: Deltia’s Gaming, “How to play After the Flash Wintertide”, https://deltiasgaming.com/?p=277637 (community); The Alumni, “ATF 8 Lore”, https://sites.google.com/view/the-alumni/story/atf-8-lore (community).

**AF-4. The story carries on across installments.** The timeline runs from a nuclear war (2032 in Mirage, 2071 in later entries) to 2162. Political factions and parties rise and fall across acts. Source: The Alumni “ATF 8 Lore” (as AF-3). Strength: community.

##### What players say is wrong (After the Flash)

- No complaints were found. The DevForum lore thread was closed to replies a minute after posting, and the wiki refused the fetch.

---

#### 4. The Last of Us Part II (Naughty Dog)

##### What makes it good

**LU-1. Melee was raised to equal guns.** The team’s stated goal was melee that “bears equal weight and complexity to gun combat”.

- Enemy attack tells were lengthened and made more obvious.
- A dodge was added; in earlier games an enemy melee almost always landed once it started.
- Each attack defines animations for both attacker and target. It starts only if range, facing and line-of-motion conditions are met.
- Timeline events mark hit frames, target tracking and invincibility windows. Sources: Game Developer, “How Naughty Dog defined melee attacks and behaviors in TLOU2”, Allen Chou GDC 2021 talk, 2021-07-21, https://gamedeveloper.com/design/how-naughty-dog-defined-melee-attacks-and-behaviors-in-i-the-last-of-us-part-ii-i- (developer); GDC Vault, “Melee AI in ‘The Last of Us Part II’”, https://gdcvault.com/play/1027115/Melee-AI-in-The-Last (developer).

**LU-2. Melee enemies keep to slots and pick one behaviour at a time.**

- In the open, 16 radial lines extend from the player and NPCs occupy the gaps between them (“strafe slots”). The lines reroute around obstacles, which doubles as pathfinding.
- Each NPC is in only one melee behaviour at a time. A behaviour has an attack list, a destination (close in or hold distance), a motion type (walk, run or sprint) and enter/exit conditions.
- There are separate high and low attacks near waist-high cover. Sources: 4Gamer report of the same GDC 2021 talk, 2021-07-22, https://www.4gamer.net/games/364/G036471/20210722007/ (critic report of a developer talk); Game Developer (as LU-1).

**LU-3. There is a middle “vague awareness” state.** Enemies who see an ally die to a silent kill know someone is nearby but not where. They say lines like “I think it came from over there” and search in that direction. They read where an arrow hit to estimate the shot’s direction, and use further bodies to narrow down the player. Enemies were deliberately made less than perfect, so the player can escape. Sources: UnGeek, Anthony Newman interview, 2020-06-01, https://ungeek.ph/2020/06/how-naughty-dog-made-enemies-smarter-in-the-last-of-us-2 (developer); GameSpot, “TLOU2’s upgraded enemy AI”, https://www.gamespot.com/articles/the-last-of-us-2s-upgraded-enemy-ai-will-make-for-/1100-6470119/ (developer); GamingBolt, 2020-06-03, https://gamingbolt.com/the-last-of-us-part-2-ai-is-smarter-in-reacting-to-stealth-than-first-game (critic); PSU, https://www.psu.com/news/the-last-of-us-part-2-dev-reveals-how-it-improved-enemy-ai-for-the-sequel/ (critic); Wccftech, 2019-10-01, https://wccftech.com/the-last-of-us-part-ii-companion-and-enemy-ai-to-be-massively-improved-says-developer/ (critic).

**LU-4. Every human enemy is named, and the group reacts to loss.** Enemies call each other by name during tactics. Friends shout the name when someone dies. Dog handlers cry out when their dog dies. Survivors get more aggressive after a teammate dies, and wounded enemies may beg. Newman says this is “meant to be unsettling”. Sources: GameSpot, “It’s meant to be unsettling”, https://www.gamespot.com/articles/the-last-of-us-part-2-its-meant-to-be-unsettling-c/1100-6470111/ (developer); GameSpot, “You could kill a lot of dogs in TLOU2”, 2019-09-30, https://www.gamespot.com/articles/you-could-kill-lots-of-dogs-in-the-last-of-us-2/1100-6470114/ (developer and critic); The Last of Us Wiki, “The Last of Us Part II”, https://thelastofus.fandom.com/wiki/The\_Last\_of\_Us\_Part\_II (wiki).

**LU-5. Dogs track scent, which punishes standing still.** Ellie leaves a scent trail that dogs follow if they cross it, and Listen Mode shows the trail. Hiding still behind cover does not save you; you must keep moving or use a distraction until the trail fades. Tall grass and larger areas with more routes help. Killing the handler first leaves the dog confused. Sources: GameSpot “dogs” (as LU-4); GameSpot “unsettling” (as LU-4); PlayStation LifeStyle, 2019-09-26, https://www.playstationlifestyle.net/?p=804737 (critic).

**LU-6. Enemies whistle to relay position, and allies can deal real damage.** One faction’s whistles relay Ellie’s position over distance; the sound team drew on whistled languages. Allied gunfire does the same damage as the player’s. Sources: TLOU Wiki “Part II” (as LU-4); TLOU Wiki “Seraphites”, https://thelastofus.fandom.com/wiki/Seraphites (wiki); Wikipedia, “The Last of Us Part II”, https://en.wikipedia.org/wiki/The\_Last\_of\_Us\_Part\_II (critic summary); Wccftech (as LU-3).

**LU-7. Stealth gives a short window, then the alarm.** A front-on grab gives about 2 s before allies are alerted. Ellie can go prone in grass and hide under beds and cars, but enemies can pull her out. Source: TLOU Wiki “Part II” (as LU-4). Strength: wiki.

**LU-8. Perception numbers from the first game, carried into Part II.**

- View cones are keyhole-shaped: wide close up, narrow at range.
- Being spotted takes 1–2 s inside the cone, less in combat.
- Line-of-sight checks aim at the chest when the player is undetected and at the head in combat.
- Infected hear up to 6x better than humans.
- Hunters converge on the last known position once the player moves more than 5 m away from it. Source: Game Developer, “Endure and Survive: the AI of The Last of Us”, Tommy Thompson, 2020-06-17, https://gamedeveloper.com/design/endure-and-survive-the-ai-of-the-last-of-us. Strength: critic analysis of developer talks.

**LU-9. Combat roles have caps, and cover choice is scored.**

- A Combat Coordinator assigns Flankers, Approachers and Opportunistic Shooters, with a cap per role.
- A Flanker is valid only if it has a path that does not cross the player’s line of fire.
- Cover choice scores the 20 nearest cover points with 4 raycasts each.
- A spotter shares a timestamped position with nearby NPCs. Source: Game Developer “Endure and Survive” (as LU-8). The GDC 2014 human-AI postmortem by Travis McIntosh (https://gdcvault.com/play/1020338/contactUs, developer) covers the same systems.

**LU-10. Infected hear, and the player can read their state by ear.**

- Each sound has a designer-set radius, scaled by Infected type and by player speed, and occluded by walls.
- The player emits a quiet breath event that Infected detect at close range.
- Clickers are blind. A brief burst of rapid clicks tells the player they have been detected, and a grab is lethal without a counter item.
- Stalkers go silent and hide, so silence itself is the tell. Their croak is heard at a distance.
- Chasing Infected periodically pause to “canvass”, which gives the player a breather.
- An early echolocation design was dropped because players couldn’t understand how a blind creature “saw” them. Sources: Game Developer “Endure and Survive” (as LU-8); TLOU Wiki “Clicker”, https://thelastofus.fandom.com/wiki/Clicker (wiki); TLOU Wiki “Stalker”, https://thelastofus.fandom.com/wiki/Stalker (wiki).

**LU-11. The mix keeps tactical cues clear.** Naughty Dog’s audio talk was about making immersion “believable but subtle” while keeping tactical cues and key dialogue audible. They used the environment to guide the player, changed the mix with game state, and modelled occlusion. Their dialog system gives sound designers direct control. Source: Naughty Dog blog, “2014 Naughty Dog GDC talks”, https://naughtydog.com/blog/2014\_naughty\_dog\_gdc\_talks\_and\_the\_last\_of\_us\_accolades. Strength: developer.

**LU-12. Critics praise the AI, the movement, the sound and the art.** GamesRadar+ called the AI among the most advanced in any game. GameSpot praised combat intensity and the fluidity of Ellie’s movement. Push Square called the sound design “stunning”, and Vice said the audio made places feel more real than the visuals did. Critics praised subtle facial animation and the “gorgeous” overgrown Seattle. Artists photographed Seattle textures and vegetation on location. Source: Wikipedia “The Last of Us Part II” (as LU-6). Strength: critic summary.

##### What players say is wrong (The Last of Us Part II)

- **LU-X1. Pacing can feel like punishment.** Kotaku said the pacing “sometimes felt like punishment” (Wikipedia; critic).
- **LU-X2. Constant killing clashes with the story’s message.** USgamer and Polygon pointed to the gap between the anti-violence message and the reliance on combat (Wikipedia; critic).
- **LU-X3. Some players objected to killing dogs.** Killable dogs caused controversy (TLOU Wiki; GameSpot “dogs”).

---

#### 5. Metro Exodus (4A Games)

##### What makes it good

**ME-1. Open sandbox levels alternate with linear stretches.** Prokhorov compared the structure to an accordion. There are no quest markers; visible landmarks pull the player. Sandbox regions reach about 2 km², against roughly 200×100 m for the largest areas in the previous game. Sources: Wikipedia, “Metro Exodus”, https://en.wikipedia.org/wiki/Metro\_Exodus (critic summary); Metro Wiki, “Metro Exodus”, https://metrovideogame.fandom.com/wiki/Metro\_Exodus (wiki).

**ME-2. Information lives on the character’s gear, not the screen.** A physical map replaces the minimap. A wristwatch shows the filter timer, a flashlight flickers when its battery is low, and Artyom inspects his weapon to check ammo. IGN praised the immersive avoidance of menus and markers. Sources: Wikipedia “Metro Exodus” (as ME-1); Wikipedia, “Metro 2033”, https://en.wikipedia.org/wiki/Metro\_2033\_(video\_game) (critic summary).

**ME-3. The gas mask is a timer you feel through several senses.**

- Filters last about 3 minutes in earlier games; Wikipedia gives 1 minute per filter in Exodus.
- Hits crack the mask. Dirt and blood must be wiped off, and cracks are taped.
- Breathing speeds up and the visor fogs as the filter runs out.
- Without a mask you survive about 30 s. Sources: Metro Wiki, “Gas Mask”, https://metrovideogame.fandom.com/wiki/Gas\_Mask (wiki); Wikipedia “Metro Exodus” (as ME-1).

**ME-4. Weapons are scavenged, can be modded, and wear out.** You carry 3 weapons. Each can be modded in 5 areas (scope, barrel, magazine, attachment, stock), and you can strip attachments from enemy guns. Uncleaned weapons lose performance and jam. Ammo for real guns is crafted only at a workbench. Sources: Wikipedia “Metro Exodus” (as ME-1); Metro Wiki “Metro Exodus” (as ME-1).

**ME-5. The world changes with time and weather.** The day/night cycle is 2 hours. Enemy behaviour changes with time of day, rain and storms mask footsteps, and human enemies share the player’s location. You can turn off lights or throw cans as distractions. Sources: Wikipedia “Metro Exodus” (as ME-1); Metro Wiki “Metro Exodus” (as ME-1).

**ME-6. Gunfire reverb was recorded on location.** The team recorded gunfire in various real environments for reverb-accurate 3D audio. A six-person team checked that the improvised weapons would work in real life. Source: Metro Wiki “Metro Exodus” (as ME-1). Strength: wiki citing developers.

**ME-7. The hardcore options are popular and specific.** Ranger mode removes the HUD, cuts ammo and raises enemy damage. Exodus New Game+ adds an armour level to humans, restricts crafting to workbenches, makes weather more frequent and enables Iron Mode (no manual saves). Sources: Wikipedia “Metro 2033” (as ME-2); Metro Wiki “Metro Exodus” (as ME-1).

**ME-8. Atmosphere is what critics praise most.** GameSpot called Metro 2033’s atmosphere “oppressive”. Eurogamer said it was “heaving with apocalyptic detail” and that the gas masks were claustrophobic. NPC routines and overheard gossip carry the story. For Exodus, Game Informer called the biomes and pacing its “greatest triumph”. Metacritic scores are 80–85. Sources: Wikipedia “Metro 2033” (as ME-2); Wikipedia “Metro Exodus” (as ME-1).

##### What players say is wrong (Metro Exodus)

- **ME-X1. Slow movement and unrewarded exploration.** GameSpot found Artyom’s slow movement a problem in big levels and said exploration isn’t rewarded. Mutants drop no resources, so fighting them wastes time.
- **ME-X2. Combat is ordinary.** PC Gamer called it “a pretty rote FPS” and said the game loses its identity outside the underground.
- **ME-X3. The earlier games’ gunplay and AI fell short.** Metro 2033 drew complaints of loose aiming, weak AI and stealth bugs, including enemies who were invincible during certain animations (Wikipedia “Metro 2033”).

---

#### 6. Project Delta, Apocalypse Rising 2, Blackhawk Rescue Mission 5

No findings. Their fan wikis refused the fetch, and the search budget was spent before other sources could be found. A DevForum thread on server size gives only generic advice (see the cross-game section).

---

#### What they share

1. **Death costs something real, the cost comes in steps, and progress softens it.** Deepwoken has stain, then Depths, then wipe (DW-1, DW-3), and Power-ups give lives back (DW-2). Rogue Lineage has 3 lives, then an heir (RL-1). Metro’s Iron Mode is opt-in (ME-7). No game wipes everything on a first mistake, and each gives a fightable second chance (DW-3, DW-4).
2. **Losses carry over into the next run.** Deepwoken’s Echoes and item pass-down (DW-5) and Rogue Lineage’s heir traits (RL-1) turn a loss into a reason to replay.
3. **The penalty depends on who killed you.** Rogue Lineage makes PvE deaths free and PvP deaths cost half (RL-2). Every game punishes combat-logging hard (DW-12, RL-3).
4. **Defence that reads the attacker beats defence that is held.** Parry beats block, and block leads to posture break (DW-6, DW-20). Parry has a cooldown that a success resets (DW-7). Feints bait parries, and a combo breaker costs a resource (DW-10). TLOU2 added a dodge and lengthened tells so melee is about skill (LU-1).
5. **Enemies telegraph clearly, by sight and by sound.** TLOU2 lengthened and exaggerated tells (LU-1). Infected announce detection with a click burst, and silence means a hidden Stalker (LU-10). Metro uses breathing and fogging as the filter tell (ME-3).
6. **Enemies coordinate, but within limits.** Role caps, a few melee attackers at a time held in strafe slots, vague awareness, and deliberate imperfection (LU-2, LU-3, LU-9).
7. **Enemies feel like people, which gives fights weight.** Names, mourning, whistles, handler grief (LU-4, LU-6).
8. **The UI is diegetic and minimal, and particles carry state.** Watch, map, flicker, fog and breath (ME-2, ME-3). EXP sparkles, model blood and an insanity border (DW-17).
9. **Atmosphere and audio get as much praise as gameplay.** Metro’s oppressive atmosphere (ME-8). TLOU2’s audio “more lifelike than the visuals” (LU-12). Mixing for tactical clarity (LU-11).
10. **Factions and territory hold the world together.** ATF’s factions with goals and owned places (AF-1), Rogue Lineage’s city control and alignment gates (RL-4, RL-7), Deepwoken’s reputation and bounties (DW-19).
11. **The shared weaknesses are griefing of new players, opaque systems, lag-driven unfair deaths and grind** (DW-X1 to DW-X5, RL-X1). The best responses seen are spawn protection with enforcement (RL-5), restores for unfair deaths (RL-6), and opt-in hardcore modes (DW-16, ME-7).

---

#### Candidate rules

Each rule cites the findings it rests on. “Own starting value” means no source gave the number and I chose it; tune it in playtests.

##### Death, risk and replay

- R1. Death runs in at least 2 steps before total loss: first a downed or injured state, then loss of the run’s gear. Never wipe permanent progress on a single death (DW-1, DW-3, RL-1).
- R2. Downed is not dead: at 0 HP the player is knocked and must be finished or carried by another player or by an AI (DW-11). Own starting value: 30 s bleed-out.
- R3. Dying to a creature or NPC costs less than dying to a player. Test: the NPC-death loss fraction is lower than the PvP-death loss fraction (RL-2). Own starting value: NPC death drops 50% of the raid’s loot; PvP death drops 100% of unsecured loot.
- R4. Leaving the game while combat-tagged leaves your body in the world, killable, for a set time. Test: disconnect mid-fight, and the body stays killable for N s (DW-12, RL-3). Own starting value: 30 s tag, with the body left for 60 s.
- R5. Every wipe or run-loss grants a meta-currency based on how far the run got, spendable on the next character. Test: a wipe always shows a carry-over screen (DW-5, RL-1).
- R6. Give one fightable second chance before total loss: a hostile zone or extraction the player can escape to restore their state (DW-3, DW-4).
- R7. New players get spawn protection, and attacking a protected player is impossible, not just against the rules (RL-5, DW-X2). Own starting value: 120 s, or until the player first attacks.
- R8. Hardcore variants (no HUD, one life, no trading) are opt-in, separate queues or modes (DW-16, ME-7).
- R9. Keep a logged path to restore progress lost to a server fault: store enough data to restore a character lost to a server crash or a confirmed bug (RL-6, DW-X5).

##### Melee and combat feel

- R10. Parry beats block: a successful parry takes 0 damage and 0 posture, while blocking takes chip damage and builds posture. Test: block 5 heavy hits in a row and the guard breaks; parry 5 and it doesn’t (DW-6, DW-20).
- R11. A missed parry starts a cooldown, and a successful parry resets it (DW-7). Cooldown 1.4 s (Deepwoken’s own value). Own starting value: parry window 150 ms, plus 50 ms latency allowance on the server.
- R12. Every attack has three data-driven phases (windup, active, recovery), and the hit only lands in the active frames (DW-8, LU-1). Own starting values: light attack windup 250–350 ms, heavy 500–700 ms; no enemy windup under 250 ms.
- R13. Feint cancels windup only, never during active frames. A feint costs a resource or starts a cooldown (DW-6, DW-10). Own starting value: feint cooldown 1 s.
- R14. Criticals and heavies cannot be feinted, deal high posture damage, and have long recovery so a miss can be punished (DW-6, DW-9).
- R15. Basic attacks run as a short chain with a finisher on the last hit (4 hits in Deepwoken) that knocks back (DW-9).
- R16. There is a combo breaker that costs a meter, so no true combo lasts longer than a set time (DW-10, RL-X2). Own starting value: no player is stunned for more than 2.0 s in a row from one attacker.
- R17. Guard break triggers at 100% posture, stuns briefly and resets posture (DW-6). Own starting value: 1.0 s stun.
- R18. Dodge has i-frames and can be cancelled into an attack. A whiffed dodge or uppercut has visible end lag (DW-8, DW-9, LU-1). Own starting value: 200 ms i-frames in a 450 ms roll.
- R19. Combat input must feel responsive under typical Roblox ping. Parry and dodge resolve against the attacker’s server timeline with a ping allowance. Log every “parried but took damage” case as a bug (DW-X5). Test: in a 150 ms ping playtest, a parry pressed inside the window never takes damage.

##### Enemies and AI

- R20. Every enemy melee telegraph is readable: a windup pose plus a sound, both happening before the active frames. Test: mute the game and each attack is still readable from the pose; turn the screen off and each is still readable from the sound (LU-1, LU-10).
- R21. At most N melee enemies attack the player at once; the rest circle in slots (LU-2, RL-X2). Own starting value: 2 attackers. The source uses 16 radial slot lines.
- R22. AI awareness has at least 3 states (unaware, suspicious or searching, aware), each with a voice line. A silent kill seen by an ally gives a search direction, not the exact position (LU-3).
- R23. Spotting takes time in the view cone: 1–2 s out of combat, less in combat (LU-8). The cone is wide close up and narrow at range.
- R24. AI moves to the last known position once the player moves more than 5 m from it (LU-8).
- R25. Human factions assign roles with caps (flanker, suppressor, approacher), and flankers never path across the player’s line of fire (LU-9).
- R26. Human enemies have names and call them out, and their squad reacts audibly to a death (LU-4, LU-6).
- R27. Creatures hear rather than see: sound radius scales with player movement speed and is blocked by walls. Each creature type has an audio tell for “detected you” and uses silence as an ambush tell (LU-10).
- R28. Make AI deliberately imperfect: after losing the player, AI gives up the hunt after a set time (LU-3, DW-3). Own starting value: 15 s, as in Deepwoken’s Depths.
- R29. At least one tracker enemy (a dog or something like it) follows a scent trail. Standing still does not hide the player; moving, water or distractions break the trail (LU-5).

##### World, UI and atmosphere

- R30. Status is shown through gear and the body before HUD bars: filter or stamina by breathing audio and visor fog, injury by blood on the model, ammo by an inspect animation (ME-2, ME-3, DW-17).
- R31. Use a gas-mask style timer: a hard limit, with a breath and visual warning stage before it runs out (ME-3). Own starting value: warning at 25% remaining.
- R32. Show no quest markers. Every point of interest gets a landmark that can be seen from about 150 m (ME-1). The 150 m is my own starting value.
- R33. Maps alternate open sandbox areas with linear connectors (ME-1).
- R34. Weapons are scavenged, modded in a few slots, and degrade until maintained (ME-4).
- R35. The audio mix ducks ambience under tactical cues: enemy voice, footsteps and tells always cut through (LU-11, LU-12).
- R36. Weather and time of day change AI and noise, for example rain masks footsteps (ME-5).
- R37. Every faction has a stated goal, a home location it owns on the map, and a hostility table (AF-1, AF-2, DW-19).
- R38. Exploration always pays: every enemy type and every point of interest drops or holds something useful (ME-X1).

##### Onboarding and fairness

- R39. Teach every core combat verb (parry, feint, dodge cancel, posture break, combo breaker) in a tutorial or safe area before the first PvP-able zone. Test: a new player has used each verb once before leaving spawn (DW-X4).
- R40. Display the risk the game asks for in the game’s own UI before the first raid, not only on the store page (DW-18).
- R41. Reduce griefing of new characters: a low-level zone or matchmaking band, and fewer rewards for killing much weaker players (DW-X2, RL-X1). Own starting value: no XP or loot bonus for killing a player more than 5 levels below you.
- R42. Avoid pure-RNG build draws that can ruin a character. If cards are drafted, offer a reroll or fold option (DW-13, DW-X1).

---

#### Disagreements

- **Lives count.** Some guides say Deepwoken has “three lives” (two regular lives plus one Depths life; Destructoid, Sportskeeda, ProGameGuides). The wiki and GameBoost say two lives, with the Depths as a separate state. Same mechanic, counted differently.
- **Logout threshold.** The Deepwoken “Death” page says a PvE combat tag above 60% HP does not kill you. TV Tropes says 75%. The “First Layer” page also has conflicting void thresholds (50% baseline against a tip citing 60%).
- **Metro filter length.** The Metro Wiki says about 3 minutes in earlier games. Wikipedia says 1 minute per filter in Exodus.
- **Permadeath value.** RoWatcher and the Arcane Odyssey reviewer accept permadeath as the game’s identity. A commenter on the same review says it “holds the game back” for competitive multiplayer. For an extraction game, rule R1 keeps total loss to the run, not the account.
- **Parry stun.** Players disagree on whether a parry into roll-cancel into M1 works without high ping or macros (Bug #1194). There is no developer answer.
- **After the Flash as a combat reference.** The brief assumed After the Flash has maps, factions and looting like a shooter. The sources show a roleplay series with dice-resolved combat (AF-3). Use it for factions, lore and towns only.
- **Server size.** No source gave server sizes for Deepwoken, Rogue Lineage or ATF. Six DevForum replies (2020-09-17, https://devforum.roblox.com/t/how-many-people-should-o-fit-in-a-server/775457, community) suggested 10–35 players for combat games, mostly because of lag. One reply suggests sizing by zone population. That thread is generic advice, not a reference-game fact.

#### Sources tried that refused

- Web search: the shared budget of 200 searches per turn ran out after about 15 searches in this agent. No further searches were made, and no workaround was used.
- https://deepwoken.fandom.com/wiki/Deepwoken\_(game): client error.
- https://deepwoken.fandom.com/wiki/Talents: client error.
- https://en.wikipedia.org/wiki/Deepwoken: not found.
- https://en.wikipedia.org/wiki/Rogue\_Lineage: not found.
- https://roguelineage.fandom.com/wiki/Rogue\_Lineage\_Wiki, https://rogue-lineage.fandom.com/wiki/Rogue\_Lineage\_Wiki and https://roguelineage.wiki.gg/: client error.
- https://apocalypserising.fandom.com/wiki/Apocalypse\_Rising\_2 and https://apocalypse-rising.fandom.com/wiki/Apocalypse\_Rising\_2: client error.
- https://project-delta.fandom.com/wiki/Project\_Delta\_Wiki and https://projectdelta.fandom.com/wiki/Project\_Delta\_Wiki: client error.
- https://after-the-flash.fandom.com/wiki/After\_the\_Flash\_Wiki: client error.
- https://thelastofus.fandom.com/wiki/Listen\_Mode: client error.
- https://metrovideogame.fandom.com/wiki/Ranger\_Hardcore: client error.
- https://www.scribd.com/document/950840951/Deepwoken-Direct-Verse-3-Developer-Q-A: the developer Q&A is behind a sign-in; only a blurb was readable.
- https://recapio.com/digest/top-5-pvp-mechanics-you-need-to-learn-deepwoken-by-spidersdw: the service has closed and the page is empty.
- https://web.roblox.com/games/4111023553/Deepwoken: redirected; the www page loaded but lists no server size.
- Not attempted because search was unavailable: YouTube, Reddit and X (unreachable from here per the brief), and 4A Games and 80.lv art and audio interviews.

#### Count

- 66 numbered findings in total: 51 positive (DW 20, RL 7, AF 4, LU 12, ME 8) and 15 player or critic complaints (DW 6, RL 3, LU 3, ME 3). The file also has 42 candidate rules.
- 53 distinct sources read successfully (listed inline above), plus 14 refused or empty pages.

### Quality bar research: Replay and retention

Researched 2026-12-16. Pages were read directly unless marked otherwise. Strength labels: **official** (Roblox docs, Roblox newsroom, Roblox financial filings), **staff** (Roblox staff posts or interviews with Roblox executives), **named dev** (named developer of a shipped game, in an interview or their own write-up), **analytics firm** (GameAnalytics and similar data publishers), **press** (journalist summary without a developer quote), **community** (forum posts, third-party trackers, blogs, unsourced claims).

No CCU figure below is something a feature guarantees. Numbers about big games describe what those games did or are reported to do.

---

#### 1. Findings

##### A. How Roblox decides who sees your game (discovery)

1. **Ranking signals, in Roblox’s own priority order.** Most important: play-through rate from Home “Recommended for You” (RFY), first-play bounce rate (a negative signal, measured in two buckets: under 60 seconds and 61-180 seconds), play days per user (Day 1, Day 2-7, Day 8-28), and playtime per user **capped at 60 minutes per user, per game, per day**. Also important: intentional co-play days per user (joins, invites, private servers), qualified play sessions per user, spend days per user, Robux spent per user. Signals are averaged per user, not totalled, so a small game with engaged players is not disadvantaged. Only users who arrived organically from RFY count toward ranking; users from ads, friends, search or social media are excluded from the ranking stage. A custom thumbnail is required to get Home recommendation impressions at all. Weekly traffic usually peaks on Saturday. Source: “Discovery”, Roblox Creator Hub, https://create.roblox.com/docs/discovery.md (page metadata: last updated 2026-12-15). Strength: official.
2. **Retention window widened from 7 to 28 days; Roblox says it wants games players return to, bring friends to and spend in.** The old qualified play-through signal was split into play-through, session-quality and spend signals. Roblox says over-valuing short-term engagement had let “eye-catching thumbnails” outrank games with lasting value, and that testing the new version raised platform-wide DAU and engagement. Platform: 132M DAU (Q1 2026). Source: “Optimizing Discovery”, John Ciancutti (Chief Growth Officer), Roblox Newsroom, https://about.roblox.com/newsroom/2026/06/optimizing-discovery-great-games-reach-millions-players-roblox, 2026-06-15. Strength: official.
3. **New and old games are re-tested daily; there is no penalty for a weak start.** Retrieval needs only a very low number of plays. The ranking stage tests the game on a small set of users daily and raises impressions if performance improves, so you can fix onboarding and be re-tested. Each user’s Home narrows to about 100 games. Example given: a 50% signal gain can bring little extra exposure if competitors improved more. Roblox’s ordering of work: core gameplay, retention and accurate metadata first; improve monetization only once retention is strong. Games that look “virtually indistinguishable” from others may get reduced discovery. Ads do not hurt RFY ranking, but users first acquired by an ad are excluded from RFY signals and generally won’t see the game in RFY later. A temporary dip in play-through rate when impressions rise is normal. Source: “Discovery FAQ”, https://create.roblox.com/docs/discovery-faq.md (retrieved 2026-12-16). Strength: official.
4. **Signals Roblox’s SVP named in 2026, and one studio’s target.** Nick Tornow (SVP Engine and Creator Engineering, Roblox) listed seven weighted signals: qualified play-through, D1 retention, D7 retention, 7-day playtime, payer conversion, ARPPU, intentional co-play. He said extra playtime past a threshold does not improve discovery and Roblox does not want creators optimising for addictive loops. WonderWorks CEO Zach Letter: “As long as we’re in the 90th percentile across all those metrics, we know we’re going to have a hit.” SpongeBob Tower Defense shipped in six weeks with four people, then shipped 52 consecutive weekly updates. Top Roblox teams often cap around 20 people; many run 10-15. On-platform ads cost under a penny per user and are described as useful for bootstrapping or re-boosting after big updates, not as the main growth driver. Ports from other platforms are described as “all but fruitless”; almost all hits were made by platform natives. Source: “How to Build a Real Business on Roblox in 2026”, Aylin Yazıcı, Deconstructor of Fun, https://www.deconstructoroffun.com/blog/how-to-build-a-real-business-on-roblox-in-2026, April 2026. Strength: staff + named dev (reported by an industry analyst site).
5. **Friends signals were added after a late-2024 test.** Roblox tested adding “the frequency with which users return to play, spend, and interact with friends” (co-playing, joining because a friend is playing, chatting with friends in the game) as RFY signals. Source: “Testing Improvements to the ‘Recommended For You’ Algorithms”, Roblox DevForum staff announcement, https://devforum.roblox.com/t/testing-improvements-to-the-%E2%80%9Crecommended-for-you%E2%80%9D-algorithms/3275201, 2024-11-26. Strength: staff.
6. **Thumbnails: what is allowed and what testing does.** Up to 10 images or videos per detail page; images 16:9, ideally 1920x1080, under 3 MB for personalization. Home thumbnail personalization starts with at least 2 active thumbnails (activate 2-5); Roblox tests each on random user groups and shifts impressions to the best one per segment. In Roblox’s testing this raised qualified play-through rate by **+8.5% on average and up to +50%** for some games. Test new thumbnails with major updates. Content rules that matter for a shooter: no **firearms aimed at the viewer**, no heavy bloodshed or violent contact, no horrifying characters, no gambling imagery; must accurately represent gameplay; keep key text off the bottom edge (player-count metadata covers it). Videos: authentic gameplay only, no voice-over, no music with lyrics; 3 uploads a month; not shown on Xbox, PlayStation or VR. Source: “Thumbnails”, https://create.roblox.com/docs/production/publishing/thumbnails (retrieved 2026-12-16). Strength: official.
7. **What QPTR is, per one developer on X (not verified).** A search-result snippet of a post by a Roblox developer gave “QPTR = >3-minute plays ÷ Home Rec. Impressions” and complained that QPTR drops when a game grows because new-user influx lowers it. The post itself could not be opened (X refused). Roblox’s own pages give no minute threshold for a “qualified play”. Source: post by SigmaTechRBLX on X, https://x.com/SigmaTechRBLX/status/2028282497579221065 (search snippet only). Strength: community, unverified.

##### B. Retention numbers and what Roblox says moves them

8. **Roblox’s own retention advice by horizon.** D1: make the core loop clear and fun, keep tutorials brief or use tooltips, give a satisfying moment after the first completion, show what repeat runs offer, track each FTUE step including wins and losses and fix the largest drop-off, **get users to the fun ideally within 5 minutes**, monitor crash rate, frame rate and errors every update. D7: short- and long-term goals; progression too fast or too slow both hurt; measure how many users reach each level. D30: an “ending system” with something to do after main objectives; **small updates to existing mechanics every 2-4 weeks, larger feature updates every 2-3 months**; social mechanics such as parties, guilds, PvP, tournaments, leaderboards, trading. Definitions: D7 counts returns on the 8th day, D30 on the 31st. A retention dip after a large influx of new users is typical and temporary. Source: “Retention”, https://create.roblox.com/docs/production/analytics/retention.md (retrieved 2026-12-15). Strength: official.
9. **Benchmarks for large Roblox games (Aug 2025 - Jul 2026, 500+ games with 1M+ MAU).** D1: median 10.3%, top 1% 22.2%. D7: median 1.6%, top 1% 9.1%. D30: median 0.5%, top 1% 4.7%. Session length: median 9.8 min, top 5% 16.6 min, top 1% 21.1 min. Sessions per player per day: median 1.56, top 10% 3.22. Playtime per player per day: median 22.4 min, top 10% 123.85 min. Payer conversion: 3.80% annual (4.2% two years earlier). ARPPU: median $0.70, top 10% $2.33. Source: “GameAnalytics: Key Roblox & Games for Roblox metrics”, Game Dev Reports, https://gamedevreports.substack.com/p/gameanalytics-key-roblox-and-roblox, 2026-09-25. Strength: analytics firm.
10. **Longer-session games retain better.** In GameAnalytics’ 2025 Roblox data, games whose sessions run 19-24 minutes have D1 median 11.46% (top 10%: 18.20%) and D7 top 10% of 5.15%; games with 0-3 minute sessions have D1 median 4.31% and D7 top 10% of 1.78%. ARPPU also rises with session length (median $0.48 at 0-3 min vs $2.12 at 25+ min). Platform-wide session length per user in 2025: P50 6.62 min, P75 14.53, P90 26.38. Device mix in the GameAnalytics network: PC + mobile 48.4%, PC only 37.6%, mobile only about 7-10%, console about 2%. Source: “2025 Roblox Benchmark Report”, GameAnalytics, https://www.gameanalytics.com/reports/2025-roblox-report (page last updated 2026-08-24; data Jan 2023 - Jul 2025). Strength: analytics firm. Correlation only, not cause.
11. **First-session retention chart.** Roblox’s Engagement page shows the share of new users still playing N minutes after first joining. Staff’s worked example: the share still in at 5 minutes falling from 56% to 42% week over week, to be investigated through recent onboarding changes and error and performance reports. Sources: “Engagement”, https://create.roblox.com/docs/production/analytics/engagement (retrieved 2026-12-15); “Analytics: New User First Session Retention & New and Returning Users”, Roblox staff, https://devforum.roblox.com/t/analytics-new-user-first-session-retention-new-and-returning-users/2890832, 2024-03-26. Strength: official / staff.
12. **One indie launch’s numbers: 0 to 2,000 CCU in 4 weeks.** The developer’s benchmark targets were **D1 at least 15%** and initial average session at least 8-9 minutes. Ads (20k Robux day 1, then 5k/day for 5 days) were used mainly to get early data, not players. The game reached Top 200 for D1 but was below Top 1000 for session time; adding content raised average session from about 9 to about 13 minutes, and CCU grew 500 -> 1k -> 2k over weeks 2-4, with weekend bumps. Thesis: “Focus on improving your game’s engagement metrics, and the algorithm will give you players.” Source: “From 0 to 2000 players in 4 weeks: ‘Fantasy Forest’ launch post-mortem”, FriendlyStoneGolem, Roblox DevForum, https://devforum.roblox.com/t/from-0-to-2000-players-in-4-weeks-fantasy-forest-launch-post-mortem/2044257, 2022-11-05. Strength: named dev (one developer’s account).
13. **A Roblox survival game with players who love it but bad numbers.** “No One Leaves the Woods”: a core of daily multi-hour players, but sessions averaged 5-14 minutes, D1 about 3-4%, and many players left before a round started. The developer suspected the first 1-3 minutes (onboarding and matchmaking wait). Ad-acquired players left faster than organic ones. No reply offered a tested fix. Source: Roblox DevForum thread by Kollector98, https://devforum.roblox.com/t/my-game-has-players-who-play-for-hours-every-day-but-the-overall-stats-are-bad-what-am-i-missing/4842120 (2026). Strength: community.
14. **Daily rewards did not fix a shooter’s retention.** “Zombie Zone” (wave-based zombie shooter, 40-70 CCU) had good session time, conversion and QPTR but D1/D7 below benchmark; a daily reward with exclusive guns on days 3 and 7 did not lift retention and metrics got worse. Replies: “The key point is whether the game is really fun”; playtest with others for hours; add randomness where play is repetitive; check whether progression and win rewards are motivating. Source: “Looking for advice on improving retention for a wave-based zombie shooter”, Roblox DevForum, https://devforum.roblox.com/t/looking-for-advice-on-improving-retention-for-a-wave-based-zombie-shooter/3307981, 2024-12-16 to 12-30. Strength: community.
15. **First impressions, from a Roblox developer.** silky\_dev (Destruction Simulator, Lucky Block Battlegrounds): the first 5 minutes are critical; show the most fun element immediately (Destruction Simulator opens with explosions on join); keep tutorials short, interactive, device-specific and skippable; tie early achievements to first actions; always display the next unlock. Source: “From the Devs: The Importance of First Impressions on Player Retention”, Roblox Developer (Medium), https://medium.com/roblox-developer/from-the-devs-the-importance-of-first-impressions-on-player-retention-by-silky-dev-e63a90291279 (no date shown). Strength: named dev.

##### C. Onboarding and measurement tools Roblox provides

16. **Onboarding guidance.** Teach navigation, interaction and the core loop (what to do and why). Keep early XP thresholds low so players level up fast. Give starter items and soft currency, but not so much it removes the reason to play. By the end of onboarding, show the full range of content and set visible short-, mid- and long-term goals. **End onboarding with a deliberately designed moment of joy** (rewards, animation, celebration). Use Experiments to A/B test tutorial steps and Configs to tune values live. Source: “Onboarding”, https://create.roblox.com/docs/production/game-design/onboarding (retrieved 2026-12-15). Strength: official.
17. **Funnel events.** `AnalyticsService:LogOnboardingFunnelStepEvent(player, step, name)` for one-time funnels; `LogFunnelStepEvent(player, funnelName, funnelSessionId, step, name)` for repeatable ones. Server only, published games only; up to 10 funnels on the dashboard; skipped steps count earlier ones as done; validate client-reported steps on the server. Start with onboarding. Roblox’s example funnel lost 70% between steps 1 and 2; suggested fixes were contextual indicators, requiring the core action first, and positive feedback. Source: “Funnel events”, https://create.roblox.com/docs/production/analytics/funnel-events.md (retrieved 2026-12-14). Strength: official.
18. **Journey events** track branching flows (`AnalyticsService:LogJourneyEvent`, 2-10 stages, 1-10 nodes per stage, up to 3 custom fields, server only). They report the biggest drop-off node, path Sankey charts and churn by node, filterable by platform, payer status and new users. Source: “Journey events”, https://create.roblox.com/docs/production/analytics/journey-events.md (retrieved 2026-12-11). Strength: official.
19. **Experiments and Configs.** Configs change values live (reach servers within 5 minutes; up to 1,000 active configs). Experiments run 14-60 days, report D1, D7, playtime, ARPU, ARPPU, payer conversion and session time, and stop early for harm at playtime -10% or ARPU/conversion -20%. Games under 1,000 DAU “may struggle to get useful data”; the launch post said games under 500 DAU should grow first. Only one matchmaking experiment at a time. Sources: “Experiments”, https://create.roblox.com/docs/production/experiments.md (retrieved 2026-12-09); “\[Live now\] Use configs and experiments to grow your game faster”, Roblox staff, https://devforum.roblox.com/t/live-now-use-configs-and-experiments-to-grow-your-game-faster/4051385, 2025-11-06. Strength: official / staff.
20. **Roblox’s recommended overall strategy.** Define KPIs before building (D1 and playtime early; D7, D30, conversion, ARPPU later). Support mobile “even for PC-leaning genres like shooters”; optimise for low-end devices. Make the fun obvious in the first few minutes. **Don’t block players from joining friends or split them into isolated instances. Huge, empty maps spread players too thin.** Encourage shareable “wow” moments and secrets; keep UI streamer-friendly. Test in stages: small invite-only playtests, limited-time public tests (a weekend or a week), closed group betas, open beta. Minor content updates every 1-2 weeks, major every 2-3 months; keep a 6-12 month roadmap. Most users discover games through Home recommendations. Source: “Recommended strategies”, https://create.roblox.com/docs/get-started/strategies (retrieved 2026-12-15). Strength: official.

##### D. Social play, parties, servers and matchmaking

21. **Party on Roblox.** Up to six friends group up and move between experiences together; sessions with friends **average 1.9x longer** than solo (data as of 2024-06-30). A Party API was promised so games can keep party members together and teleport them to a private lobby. Source: “Join the Party on Roblox”, Roblox Newsroom, https://about.roblox.com/newsroom/2024/12/join-the-party-on-roblox, 2024-12-03. Strength: official.
22. **Party and invite APIs that exist now.** `SocialService:GetPartyAsync(partyId)` returns party members in the experience across servers; `GetPlayersByPartyId(partyId)` returns those in this server. `PromptGameInvite` with `ExperienceInviteOptions` (custom prompt text, target friend, `LaunchData` up to 200 characters, e.g., the inviter’s id, read with `Player:GetJoinData()` and retried because it can arrive late; use it to spawn the friend next to the inviter). `PromptLinkSharingAsync` makes share links with launch data. Event RSVP prompts exist too. Sources: “SocialService”, https://create.roblox.com/docs/reference/engine/classes/SocialService.md (retrieved 2026-12-15); “Player invite prompts”, https://create.roblox.com/docs/production/promotion/invite-prompts (retrieved 2026-12-13). Strength: official.
23. **Moving a squad to a raid server.** Generate a GUID, set `TeleportOptions.ReservedServerId`; the first teleport with that id creates the server and later teleports with the same id route to it. Gather the group with `Team:GetPlayers()` or `SocialService:GetPlayersByPartyId()`. Teleport data is visible to the client and unencrypted, so inventory must live in data stores, not teleport data. Call `TeleportAsync` from the server only; wrap in pcall and retry (the doc example: 5 attempts, 1 s delay, 15 s wait on `Flooded`); listen for `TeleportInitFailed`. Custom loading screens via `SetTeleportGui`. Source: “Teleport between places”, https://create.roblox.com/docs/projects/teleport (retrieved 2026-12-14). Strength: official.
24. **Server size and friend joins.** Max server size is 200. About **10% of attempts to follow a friend into a server failed because the server was full**, which is why Roblox added join queues and “social slots” (up to 20 reserved slots for places of 100 or fewer players). Roblox gave no recommended server size. Source: “Experience Join Improvements: Server Size, Join Queues and Social Slots Reservations”, Roblox staff, https://devforum.roblox.com/t/experience-join-improvements-server-size-join-queues-and-social-slots-reservations/2294621, 2023-04-13 (updated 2023-05-11). Strength: staff.
25. **Matchmaking can be customised.** Roblox scores eligible servers by a weighted sum of signals (location, age group, latency by default) and lets you add custom attributes (for example a skill or gear-value number) and weights, test them on mock servers, and A/B test configurations. Source: “Matchmaking”, https://create.roblox.com/docs/matchmaking.md (retrieved 2026-12-03). Strength: official.
26. **A Roblox extraction shooter from a veteran studio.** Drifters (Look North World, Bungie co-founder Alex Seropian): deployments take about **10 minutes**; **squads of up to four, three squads per match (up to 12 players)**; an open town split into districts (4 at launch, 12 designed); contracts, monsters, extraction of loot, rank unlocks, crafting; about 15 unlockable weapons; free-to-play with Robux cosmetics; aimed at 18+. Built in about five months by a five-person core team plus contractors, in early access. Source: “Bungie cofounder Alex Seropian unveils early access for Drifters...”, Dean Takahashi, GamesBeat, https://gamesbeat.com/bungie-cofounder-alex-seropian-unveils-early-access-for-drifters-in-first-game-for-roblox-exclusive/, 2026-10-20. Strength: named dev (press interview).
27. **Socialising is a big part of why Roblox players return.** Voldex: 66% of returning daily players in Driving Empire and 55% in Dungeon Quest complete a core action, meaning a third to almost half come back for something else, mostly hanging out (“20 minutes just chatting, hanging out, peacocking”). Design hangout space alongside gameplay; Voldex earns most revenue from avatar items sold to socialising players. Players expect devs to talk with them and tweak often. Source: “Roblox devs say socialization is what makes the creator-led sandbox tick”, Bryant Francis, Game Developer, https://www.gamedeveloper.com/design/roblox-devs-say-socialization-is-what-makes-the-creator-led-sandbox-tick, 2024-05-01. Strength: named dev.

##### E. Platforms, devices, input and performance

28. **Platform share.** In 2024, 80% of Roblox daily users were on mobile, 17% on PC, 3% on console; mobile app stores were 46% of Robux revenue. Source: “80% of Roblox users are on mobile, contributing 46% of Robux revenue”, Aaron Astle, PocketGamer.biz (from Roblox’s annual report), https://www.pocketgamer.biz/80-of-roblox-users-are-on-mobile-contributing-46-of-robux-revenue, 2025-04-23. Strength: official data via press.
29. **Audience age is shifting older.** Of age-checked users (Q2 2026): 35% under 13, 38% aged 13-17, 27% 18+. US 18+ DAU grew 32% year over year; the 18-34 cohort grew 42%. Total DAU 123M. Source: Roblox Q2 2026 Shareholder Letter, https://s27.q4cdn.com/984876518/files/doc\_financials/2026/q2/Roblox-Q2-2026-Earnings-Shareholder-Letter.pdf, 2026-07-30. Strength: official.
30. **Low-end hardware is the norm.** Android is roughly 65% of a typical game’s players; over 50% of players use devices scoring 10,000-20,000 on Passmark; about 60% of Android players have 2-4 GB RAM. Pick a low-end baseline device and test on it throughout development; watch for steady FPS decline over a 10-15 minute session (thermal throttling); time join-to-gameplay on the baseline device and use streaming if it exceeds a few seconds. Studio’s emulator is not reliable for memory. Source: “Test on hardware”, https://create.roblox.com/docs/performance-optimization/test-on-hardware.md (retrieved 2026-12-11). Strength: official.
31. **Performance budgets.** 60 FPS = 16.67 ms per frame; spread heavy work over frames. Example low-end budget: under 1,000 draw calls and 1,000,000 triangles. Use streaming for large places; reuse meshes and textures; built-in materials use far less memory than custom textures; avoid stacked transparency; don’t change effects based on the saved quality level. Source: “Design for performance”, https://create.roblox.com/docs/performance-optimization/design.md (retrieved 2026-12-15). Strength: official.
32. **Cross-platform input.** Support mouse/keyboard, touch and gamepad through the Input Action System (one action, several bindings). Detect `UserInputService.PreferredInput` and adapt UI; show the right input hints (`InputActionLabel`). Size UI with Scale, respect device cutouts and Roblox’s own buttons, constrain text size. Gamepad conventions: A confirm/jump, B cancel/secondary, left stick move, right stick camera, triggers shoot/aim, bumpers and X/Y for reload, inventory, map. Test with the Device Emulator and Controller Emulator; add haptics. Sources: “Cross-platform development”, https://create.roblox.com/docs/projects/cross-platform.md; “Gamepad input”, https://create.roblox.com/docs/input/gamepad; “Mobile input”, https://create.roblox.com/docs/input/mobile.md (all retrieved Dec 2026). Strength: official.
33. **Roblox ships an aim-assist module.** Added to the FPS and Laser Tag templates in Nov 2025 as a reusable `AimAssistController` (friction, tracking, centering; strengths 0-1). It turns on for gamepad and touch when a weapon is equipped; tune per weapon via Attributes and ease it off at point-blank range. Roblox calls it “critical” for levelling play across input devices. Source: “Get Aim Assist in Studio Templates, or Add It to Your Experience”, Roblox staff, https://devforum.roblox.com/t/get-aim-assist-in-studio-templates-or-add-it-to-your-experience/4082644, 2025-11-19. Strength: staff.
34. **Roblox military shooters lean on mobile reach.** Frontlines’ studio: “You don’t need a $3,000 rig or a $500 console, you can boot it up on your mobile device”; owners of 10-15-year-old devices struggled and performance work was ongoing. Around launch it had about 200,000 daily players and 3,000-6,000 concurrent, and was working on better mobile controls, UI usability and mobile-only and Xbox-only servers. Sources: “Maximilian Studios on the success of Frontlines...”, Iwan Morris, PocketGamer.biz, https://Www.pocketgamer.biz/interview/81103/maximilian-studios-on-the-success-of-frontlines-you-dont-need-a-3000-rig-or-a-500-console-you-can-boot-it-up-on-your-mobile-device/, 2023-03-21; Tom Henderson, Insider Gaming, https://insider-gaming.com/roblox-frontlines-developers/, 2023-03-08. Strength: named dev.
35. **A mobile extraction shooter’s choices.** Arena Breakout (Tencent/MoreFun): rebuilt tutorials for genre newcomers; complex systems need not be mastered up front; touch was the design baseline and controller players gain “no noticeable advantages”; a “sound visualization assistance system” for players with sound off; paid “guaranteed safety boxes” reduce losses on death; goal is that paying players cannot buy combat abilities others can’t get free. Source: Interview with Yiming Sun, Pocket Gamer, https://www.pocketgamer.com/arena-breakout/interview-yiming-sun, 2023-04-05. Strength: named dev.

##### F. Extraction design: gear loss, fairness, wipes

36. **Arc Raiders’ safety nets.** Approachability was “a key design tenet”: quests that don’t require extraction, a safe pocket for quest items, feats/trials that show progress after a failed run, a free no-strings loadout so players are never “down to just your knife,” and a character (Scrappy) that hands materials to players on a losing streak because tests showed struggling players fell behind. Longer time-to-kill so fights have back-and-forth and time to react. Telemetry showed extraction camping was uncommon. Expected play: about 4-10 hours a week. Source: Interview with design director Virgil Watkins, Claire Jackson, Kotaku, https://kotaku.com/arc-raiders-embark-extraction-virgil-watkins-interview-2000639879, 2025-10-29. Strength: named dev.
37. **Opt-in wipes, and their traps.** Arc Raiders “Expeditions” are voluntary resets: about 1 million players completed one and 40-45% earned all five skill points. Watkins called the 5-million-coin requirement late and a possible “dark pattern” that pushed people to play against intent; rewards will cap and move to small quality-of-life perks. Free loadouts made some players reckless. An auction house is “very risky territory” because it makes the game about coins, not items. He encourages players to use their best gear: the fun is “obtaining it, getting to use it.” Source: Austin Wood, GamesRadar+, https://www.gamesradar.com/games/third-person-shooter/its-emboldened-us-to-keep-going-arc-raiders-devs-dive-deep-on-plans-for-bigger-updates-changing-expeditions-and-learning-from-the-best-and-worst-in-players, 2026-01-27. Strength: named dev.
38. **A reset must never give power.** Arc Raiders’ Projects run on an eight-week window; players who miss it keep progress. Their dev blog: “Completing a reset should never give a player a power or combat advantage over anyone who has not completed a reset.” Watkins: mandatory wipes don’t “respect the investment of those players who do not have as much time to play.” Source: Claire Jackson, Kotaku, https://kotaku.com/arc-raiders-extraction-pvpve-progression-wipe-loot-2000633739, 2025-10-09. Strength: named dev.
39. **Delta Force makes wipes optional.** Three-month seasons end with a choice to wipe (with rewards, or to spawn as a boss) or keep everything; the safebox resets to two slots for everyone and is re-earned through missions. Director Shadow Guo framed it as giving players control. Source: PCGamesN, https://www.pcgamesn.com/delta-force/wipe (around the Dec 2024 open beta). Strength: named dev via press.
40. **Tarkov’s loss-softeners.** Insurance (items not taken by another player come back by mail after 18-36 hours; lost after a week), a secure container that survives death and can’t be looted, and Scav runs with random free gear for risk-free looting. Source: “12 things new players need to know about Escape from Tarkov”, John Schutt, Shacknews, https://www.shacknews.com/article/146186/wardogs-recon-guide, 2025-10-02. Strength: press.
41. **Tarkov’s lead says the steep curve is intentional.** Nikita Buyanov: the learning curve “was intentional from the beginning”; newcomers learn from YouTube and a “Sherpa” system of veteran helpers. Battlestate banned over 100,000 cheating accounts in a year and now sets traps where exploiters go. In 2026 he called Arc Raiders “an extraction shooter for casual people” and wants the “most painful, most challenging, and most rewarding experience.” Sources: ESPN interview, https://www.espn.ph/gaming/story/\_/id/44700185/escape-tarkov-nikita-buyanov-interview, 2025-04-17; Rory Norris, PC Gamer, https://www.pcgamer.com/games/fps/tarkov-lead-vows-to-make-the-upcoming-fragmentary-order-the-opposite-of-arc-raiders-which-he-calls-an-extraction-shooter-for-casual-people/, 2026-04-23. Strength: named dev.
42. **40% of Hunt: Showdown players never kill another player.** GM David Fifield (GDC 2023 roundtable): 40% of people trying Hunt never got a player kill; he called being beaten by veterans “the brick of getting in” and wants more ways for new players to reach the fun before they quit. Perfect balance can be dull; underdogs winning makes stories. Source: Jody Macgregor, PC Gamer, https://www.pcgamer.com/40-of-hunt-showdown-players-have-never-killed-another-player-says-hunt-showdowns-general-manager, 2023-05-05. Strength: named dev.
43. **Hunt’s live-service lessons.** A community-wide event unlocked the fourth boss by pooling everyone’s points (“If you want to do it, do it right”); developers “have to be part of that experience”; listen to understand, not to act on every request; the team stopped using the public test server so players aren’t “guinea pigs”; short dev videos for patches worked. Source: Duncan Robertson, GamesRadar+, https://www.gamesradar.com/games/fps/hunt-showdowns-design-directors-share-their-formula-for-live-service-success-you-have-to-be-part-of-that-experience, 2024-06-27. Strength: named dev.
44. **The Cycle: Frontier died of cheating and economics.** Yager said cheaters hit the game before extra anti-cheat arrived and the player base dropped sharply; season-two efforts to be more approachable were “still not enough”; it shut down in Sept 2023 despite about 2,000 concurrent at times. Source: PC Gamer, https://www.pcgamer.com/with-thousands-still-playing-this-extraction-shooter-is-shutting-down-after-barely-a-year-online, 2023-06-28. Strength: named dev (studio statement).
45. **Dark and Darker: don’t lock new players out of the loop.** Ironmace admitted its free tier, where free players could only bring “common” items and lost most loot, “forced upon a large contingent of the player-base the inability to utilize their hard-earned loot,” and promised a fix letting new players “experience a complete loop of a full loot extraction experience.” Source: PC Gamer, https://pcgamer.com/games/rpg/dark-and-darker-developer-is-looking-to-make-amends-because-its-free-to-play-model-is-not-well-designed, 2024-06-10. Strength: named dev (studio statement).
46. **Exoborne’s lighter model.** No server wipes, stockpiled money and materials to buy baseline gear, short matches with optional PvE objectives and extraction whenever the player chooses, planned skill-based matchmaking, no pay-to-win (“The only way to get better gear is to go out there and find it… or kill someone else and take theirs”). Source: Dominic Tarason, PC Gamer (creative director Petter Mannerfelt), https://www.pcgamer.com/games/third-person-shooter/how-exoborne-is-making-extraction-shooters-less-punishing-and-taking-storytelling-notes-from-hades, 2024-08-16. Strength: named dev.
47. **Why extraction shooters fail (press view).** Stakes too low (DMZ: dying costs a weapon and minutes), empty-looking maps and unclear objectives (Marathon), diluting challenge to chase casuals, hype fading without long-term content. Successes: real consequences (Tarkov) or approachable-but-challenging with a clear audience (Arc Raiders). Source: “Why Do Most Extraction Shooters Fail?”, Eliza Crichton-Stuart, GAMES.GG, https://games.gg/it/news/why-most-studios-struggle-to-make-a-successful-extraction-shooter/, 2025-07-08. Strength: press.
48. **Free loadouts in practice.** A player’s account: free loadouts act as a casual mode for looting and quests, players bring best gear mostly in squads where losses feel shared, and limiting free-loadout use would bring gear fear back. Source: “How ARC Raiders Solves Extraction Shooter ‘Gear Fear’ with Free Loadouts”, Gfinity, https://www.gfinityesports.com/article/how-arc-raiders-solves-extraction-shooter-gear-fear-with-free-loadouts, 2025-11-28. Strength: press.
49. **Rust: a fixed monthly forced wipe.** All official servers wipe on the first Thursday of each month; everything built or gathered resets. Source: GameSpot, https://www.gamespot.com/articles/rust-force-wipes-schedule-explained/1100-6505244/, 2022-07-08. Strength: press.
50. **Roblox’s own extraction/survival games (low-grade sources).** Project Delta: raids deployed from a Metro hub, a 20-second extraction countdown, death loses the inventory, periodic progress wipes that keep skins and premium currency, NPC traders and quests. Apocalypse Rising 2: one persistent world, no extract button, death costs that survivor’s progress. Deepwoken: paid access (400 Robux), permadeath softened by a first-death “stain” before real loss, frequent reports of veterans griefing new characters in starting areas. Sources: earnaldo.com blog, https://earnaldo.com/blog/project-delta-vs-apocalypse-rising-2, 2026-07-03 (promotional site, no primary sources); RoWatcher, https://rowatcher.com/news/deepwoken-inside-roblox-s-most-brutal-hardcore-rpg, 2026-02-11 (mostly unsourced). Strength: community. Verify in-game before relying on them.

##### G. Gameplay feel

51. **Weapon feel is mostly hit reactions and reticle trust.** Naughty Dog (GDC 2024): players notice when enemies don’t react as expected; they rebuilt hit collision for reliable leg and torso hits; “Almost missing feels worse than missing by a mile”; near-miss problems are the kind that make players quit; if there is a reticle, players expect it to be reliable; build solid hit detection and animation before layering VFX, sound and haptics. Player-favouring fixes may not suit competitive multiplayer. Source: Derek Mattson, “A Second Shot” GDC 2024 notes, https://media.gdcvault.com/gdc2024/Slides/GDC+slide+presentations/Mattson\_Derek\_ASecondShot\_Notes.pdf. Strength: named dev.
52. **Perceived power comes from sound and effects.** Bungie’s Sage Merrill: he can make a weapon seem overpowered by changing only its sound; testers called a rocket launcher weak when a bug removed its trails and effects, though its numbers were unchanged. Source: MeinMMO report of a Game Informer interview, https://mein-mmo.de/en/destiny-overpowered-waffe-198,48479/, 2015-08-19. Strength: named dev.

##### H. Live ops, events, re-engagement

53. **Weekly updates are the norm for big Roblox games.** Roblox’s monetization guide: aim for weekly updates, monthly at minimum, each themed; avoid timers that cut play short (“appointment mechanics”); no fake urgency or permanent “sales”; tourists like immediate-effect items, regulars like long-term benefits such as passes. Source: “Monetization”, https://create.roblox.com/docs/production/monetization.md (retrieved 2026-12-16). Strength: official.
54. **Splitting Point (Field Trip Z, 45M players in a year):** weekly updates, often finished about an hour before release with bugs fixed as reported; players tolerate small bugs but won’t wait a week; most Roblox games skip tutorials so the design itself must teach; social element first; Premium players were 10% to almost 50% of revenue across their games. Source: GameAnalytics interview with Janzen Madsen, https://gameanalytics.com/blog/splitting-point-how-field-trip-z-got-45m-players/ (updated 2025-02-26). Strength: named dev.
55. **Anime Dimensions:** a two-person team reached 90,000+ CCU in the first week and 10M users in 60 days; 30 updates since launch, several of which brought engagement back to launch levels. Source: “Making the leap from 100 players to 10 million”, GameAnalytics, https://www.gameanalytics.com/blog/making-the-leap-from-100-players-to-10-million (updated 2025-02-26). Strength: named dev.
56. **Adopt Me’s record update (439,537 CCU):** an in-world countdown banner players gathered around, short GIF previews on social media, YouTuber outreach; they recommend optimising for mobile, localising, and designing for all ages and skill levels. Source: “Developers Discuss the Update That Broke 400k Concurrent Players”, Roblox Developer (Medium), https://medium.com/roblox-developer/outstanding-achievement-developers-discuss-update-that-got-adopt-me-over-400k-concurrent-players-f3592d06a88. Strength: named dev.
57. **Experience events and update notices.** Up to 10 events at once; players who press “Notify Me” get notified when it starts; Trending Events needs at least 1,000 RSVPs within 7 days of start; the best events run **7-30 days**; submit at least 7 days ahead for off-platform featuring. Update announcements: 60 characters, one every three days, name specific new content, not “bug fixes.” Source: “Experience events and updates”, https://create.roblox.com/docs/production/promotion/experience-events (retrieved 2026-12-16). Strength: official.
58. **Experience notifications.** Only to opted-in users 13+; one per user per day per game; the opt-in prompt shows at most once per 30 days and its text is fixed; notifications must be personal and actionable; never require them to play; more engagement with your notifications earns more reach. Source: “Experience notifications”, https://create.roblox.com/docs/ja-jp/production/promotion/experience-notifications (Japanese page, retrieved 2026-11-18). Strength: official.
59. **Big updates cause weekend surges; tell Roblox in advance.** Dead Rails hit 1M CCU in March 2025 and used all available CPU capacity; large updates, especially on weekends, bring millions of joins at once; Roblox asks creators to flag major updates ahead of time. Source: “The Infrastructure Supporting Record-Breaking Experiences”, Anupam Singh (SVP Engineering), Roblox Newsroom, https://about.roblox.com/newsroom/2025/06/roblox-infrastructure-supporting-record-breaking-games, 2025-06-24. Strength: official.
60. **How Dead Rails broke out.** A familiar survival format with a surprising twist (Wild West zombies on a train), pushed by Roblox’s official TikTok, Instagram and X posts and by large YouTubers, reaching Top Trending and Up-and-Coming; CCU went from hundreds to over 200K at peaks. Source: “How Dead Rails became a Roblox hit”, Stephen Dypiangco, GameAnalytics, https://gameanalytics.com/blog/dead-rails-and-the-hit-makers-formula (updated 2026-09-03). Strength: analytics firm commentary.
61. **Horror on Roblox works through co-op, short rounds and secrets.** Evade uses three-minute rounds across many maps; Piggy’s mysteries keep players exploring; content creators love story chapters to theorise about. Source: “Why are horror games so popular on Roblox?”, Bryant Francis, Game Developer, https://gamedeveloper.com/design/why-are-horror-games-so-popular-on-roblox-, 2022-11-22. Strength: named dev.

##### I. Community, monetization, money from engagement

62. **Discord is not your player base.** Trihex Studios (Redcliff City, \~400k Monday DAU with two people): a Discord can become “an echo chamber of a vocal minority”; “Nothing speaks for the silent majority better than data”; track custom design events (e.g., new players who never spawn a house = UI problem); the audience is young and may not know other games’ conventions; weekly sprints with instant releases. Source: “Reaching a +40M playerbase: advice from Trihex Studios”, GameAnalytics, https://www.gameanalytics.com/blog/advice-from-the-devs-built-community-on-roblox (updated 2025-03-17). Strength: named dev.
63. **Creator Rewards pay for 10-minute sessions from spenders.** 5 Robux per day for each Active Spender (spent $9.99+ in 60 days) who spends 10+ minutes in your game, if it’s one of the first three games they launch that day; plus 35% of the first $100 of purchases by new or lapsed users you bring in via share link, direct link or name search, if the game averages 100+ DAU for 60 days. Source: “Creator Rewards”, https://create.roblox.com/docs/creator-rewards.md (retrieved 2026-12-16). Strength: official.
64. **Private servers and subscriptions.** Private servers can be free (turn off “Requires Robux”) or a monthly Robux subscription; Roblox Plus subscribers get paid private servers free and the creator still earns up to 100 Robux per subscriber per month based on time spent; changing the price cancels all subscriptions; can’t be combined with paid access. Subscription design: bundles, currency packs, VIP, season passes at $2.99/$4.99/$7.99/$14.99; deliver promised content on time to keep subscribers. Sources: “Private servers”, https://create.roblox.com/docs/en-us/production/monetization/private-servers; “Subscription design”, https://create.roblox.com/docs/production/game-design/subscription-design.md (retrieved Dec 2026). Strength: official.
65. **Rivals’ public numbers (third-party tracker).** Roblox’s top deathmatch shooter: 19.0B visits (Oct 2026), 5.1 favourites per 1,000 visits versus 0.32 for Grow a Garden; average CCU drifted down about a third from May (247k) to October 2026 (164k), with one-day peaks near 680k. The tracker warns an earlier version of its own page had unverified claims about Rivals’ matchmaking. Source: ROLearn case study, https://rolearn.dev/case-studies/fps-rivals-competitive-shooter-growth (retrieved 2026-12-16). Strength: community (tracker data, no developer input).
66. **Roblox-native FPS trend.** TTK (two brothers) went viral with a realistic military look, lean, stances, fire modes, NVGs and callouts, inspired by Ready or Not, and planned PvE co-op, story missions and a larger PvP mode. Source: PCGamesN, https://www.pcgamesn.com/roblox/ttk-testing-tactical-fps (no date shown). Strength: press.

---

#### 2. Candidate build rules (for the build agent)

Each rule should be checkable in Studio, in a test or in analytics. Finding numbers are in brackets. Numbers marked “tunable” must live in a Config so they can be changed and A/B tested without a publish \[19\].

**First session and onboarding**

1. A brand-new player can move and act within 15 seconds of the loading screen ending, and starts their first raid within 3 minutes of joining. Test: a timed fresh-account run on the baseline phone. \[1, 8, 13, 20\]
2. No step of the first session makes a new player wait for other players; if a squad/match fill takes over 30 s (tunable), deploy anyway (solo or bots). \[1, 13\]
3. The first raid for an account is a protected “first contract”: low-threat zone, no human PvP (or only other new players), guaranteed loot, a marked extract, and a guaranteed first combat encounter with a creature. \[36, 42, 45\]
4. Tutorial text is contextual (prompts at the moment they’re needed), at most one short line at a time, skippable, and shows the correct control for the player’s current input (`InputActionLabel` or equivalent). No front-loaded tutorial screen. \[8, 15, 16, 32, 54\]
5. The first successful extraction ends with a designed celebration (sound, VFX, stash reveal, reward) and then shows the next three goals (next trader unlock, next quest, next gear tier). \[8, 16\]
6. Early XP and rank thresholds are low: a new player ranks up at least once in their first raid (tunable). \[16\]
7. New players get a starter kit and a little soft currency on first join (amount tunable). \[16, 36\]

**Core loop, raids and gear fear**

8. A free basic loadout is always available from the hub, with no paywall and no cooldown longer than 1 raid (tunable), so a player is never locked out of raiding after a loss. \[36, 45, 48\]
9. Every player has a secure pocket of at least 2 slots that survives death and cannot be looted. It is never sold for Robux. \[35, 36, 39, 40\]
10. Quest progress, XP and “found” discoveries made before death are kept; only carried gear is lost. \[36\]
11. After 3 deaths in a row (tunable), the player receives a free supply bundle (materials or a kit). \[36\]
12. Default raid length is 15 minutes (tunable, test 10-20); extraction is possible from the first minute at at least one point; players can leave early by extracting. Target average session in the 13-24 minute band. \[9, 10, 12, 26, 46\]
13. Raid instances hold a small number of players sized to the zone, default 12-16 in squads of up to 4 (tunable); no zone may leave a player more than 60 s of travel (tunable) from loot, a creature or a point of interest. \[20, 26, 47\]
14. Any reset/season option is opt-in and grants only cosmetics or small quality-of-life perks, never damage, armour, stash power or combat stats over players who did not reset. \[37, 38, 39\]
15. Robux never buys damage, armour, ammo quality, loot odds, raid entry priority or a bigger secure pocket. Sellable: cosmetics, emotes, hub decorations, private servers, battle-pass cosmetics. \[35, 46, 53\]

**Combat feel**

16. Every confirmed hit produces, on the shooter’s client in the same frame it is confirmed: a hitmarker, a hit sound (distinct for headshot and kill), and a visible reaction on the target (flinch/stagger animation or VFX). Test: record a clip and check each hit. \[51, 52\]
17. Each weapon has its own firing, reload and tail sound; no two weapon classes share a fire sound. \[52\]
18. Shots that visibly overlap a target under the reticle register; log a “near\_miss” analytics event when the client saw an overlap but the server rejected the hit, and keep that rate under 2% in playtests (the 2% is my own starting target, not from a source). \[51\]
19. Time-to-kill values live in Config, not code. \[36, 41\]
20. Aim assist (Roblox’s `AimAssistController` or equivalent) is on for gamepad and touch, off for mouse, and eased off at point-blank range. \[33, 35\]

**Social and servers**

21. Players in the same Roblox party stay together: they land in the same hub server and are sent to the same raid via one `ReservedServerId`. Test with 2-4 accounts in a party. \[21, 22, 23\]
22. The hub has an “Invite friends” button using `PromptGameInvite` with `LaunchData` holding the inviter id; an invited friend spawns next to the inviter, and both get a cosmetic reward on the friend’s first extraction. \[22\]
23. The hub is a shared social space where players can see each other, show off cosmetics and gather before raids; it is not split into one-player instances. \[20, 27\]
24. Hub servers keep social slots for friends; never teleport a player away from a friend who just joined them. \[20, 24\]
25. Teleports run from the server only, retry up to 5 times with backoff, handle `TeleportInitFailed`, and never carry inventory in teleport data. \[23\]

**Mobile, controller and performance**

26. Every action is bound for keyboard/mouse, touch and gamepad through the Input Action System; the full loop (hub, stash, trade, raid, loot, extract) is playable with each input alone. Test in the Device Emulator and Controller Emulator. \[28, 32\]
27. Inventory and stash work by tap and by gamepad focus; no action needs hover or right-click only. \[28, 32\]
28. All UI is sized with Scale, respects device safe areas, and the HUD can be hidden for streamers/screenshots. \[20, 32\]
29. On the chosen baseline Android phone (2-4 GB RAM), hub and raid hold at least 30 FPS (target 60), show no steady FPS decline over 15 minutes, and join-to-gameplay takes under 10 seconds. StreamingEnabled is on. \[30, 31\]
30. Stay under the example low-end budget of 1,000 draw calls and 1M triangles in the busiest view; check with the Render stats. \[31\]
31. Footsteps, gunfire and creature sounds also have an optional on-screen direction indicator for players with sound off. \[35\]

**Analytics events to fire (server side)**

32. Onboarding funnel with `LogOnboardingFunnelStepEvent`, in order: 1 Joined, 2 Moved, 3 OpenedStash/Loadout, 4 DeployedFirstRaid, 5 FirstLootPickup, 6 FirstCreatureKill, 7 FirstExtract (or FirstDeath), 8 ReturnedToHub, 9 SecondRaidDeployed. \[17\]
33. A raid journey with `LogJourneyEvent`: Deploy -> FirstLoot -> FirstFight -> (Extracted | DiedPvE | DiedPvP | Disconnected), with custom fields for zone, squad size and input type. \[18\]
34. Custom events per raid: raid length, gear value in and out, cause of death, extraction point used, time to first contact, and whether the player quit within 60 s of a death. Economy events for every currency source and sink. \[17, 18, 62\]
35. Fire “invite\_sent”, “invite\_joined” and “party\_size\_at\_deploy” events. \[1, 21, 22\]
36. All balance numbers (loot rates, raid timer, starter kit, TTK, secure pocket size, XP curve) are Config keys so they can be A/B tested. \[16, 19\]

**UI, store and store page**

37. The hub shows the player’s current next goal at all times (one line). \[8, 15, 16\]
38. No fake countdowns, fake stock limits or permanent “sales”; any random paid item shows its odds and is checked with `PolicyService`. \[53\]
39. Notifications: ask for opt-in only after a positive moment (first extraction), never require it, and send only personal, actionable messages. \[58\]
40. Thumbnails: never a gun pointed at the viewer, no blood, no horrifying creature close-ups; show real gameplay; key text away from the bottom edge. \[6\]

---

#### 3. For the owner, not the build agent

**Targets to read your analytics against (what large games are reported to reach, not promises).**

- D1: median for 1M+ MAU games is about 10%; top 1% about 22%; one indie that reached 2k CCU aimed for at least 15% \[9, 12\]. D7: median 1.6%, top 1% about 9% \[9\]. Session: median about 10 min, top 5% about 17 min \[9\]. WonderWorks’ rule of thumb is 90th percentile across all discovery signals \[4\].
- Watch the first-session chart (share still playing at 5 minutes) after every update \[11\], and bounce under 60 s and 61-180 s \[1\].
- Read play days in the Day 2-7 and Day 8-28 buckets, not just D1, since that is what discovery now rewards \[1, 2\].
- Use the Analytics > Acquisition > Home Recommendations page and the reduced-exposure banner \[1, 3\].

**Playtesting.**

- Roblox’s recommended ladder: small invite-only tests, then a weekend or week-long public test, then a closed group beta, then open beta \[20\]. Team Test in Studio covers multi-client sessions; play with others for hours, because developers miss obvious issues \[14\].
- A/B tests need about 1,000 DAU to say anything; below 500 DAU, grow first and use playtests and funnels instead \[19\].
- Run tests for at least two weeks; don’t change other things mid-test \[19\].
- Test on a real low-end Android phone every week, not just the emulator \[30\].
- Watch new players without helping them; fix the biggest funnel drop first \[8, 17\].

**Launch and growth.**

- Release early with the core loop, then iterate weekly. Many top teams ship in 5-8 weeks and then update weekly \[4, 12, 20\].
- Ads are cheap and useful for getting early data or re-boosting after a big update; ad users don’t count toward RFY ranking \[3, 4, 12\].
- Keep 2-5 thumbnails active for personalization and add new ones with each major update \[6\].
- Tell Roblox before a big update and expect weekend surges \[59\].
- Reach out to YouTubers and TikTokers whose audience fits; tease updates with an in-world countdown and short clips \[56, 60\].
- An older audience is growing fast (US 18+ DAU +32%), which suits a Tarkov/Metro mood; but 35% of age-checked users are under 13, and thumbnails must stay broad-audience \[6, 29\].

**Update cadence and live ops.**

- Weekly small updates (monthly at minimum), each themed; a bigger system update every 2-3 months; keep a 6-12 month roadmap \[8, 20, 53\].
- Run events of 7-30 days and post them as Experience Events with their own thumbnail; aim for 1,000+ RSVPs to reach Trending Events \[57\].
- Community-wide goals (everyone’s contributions unlock a boss or zone) worked for Hunt \[43\].
- Use update announcements (one per 3 days, 60 characters, specific content) \[57\].
- Decide early whether AFTERGROWTH has wipes. Evidence supports opt-in resets with cosmetic rewards over forced wipes for a broad audience \[37, 38, 39\], but see Disagreements.

**Community.**

- Start a moderated Discord with channels for rules, announcements, bugs, suggestions and creative work \[20\], but decide from data, not the loudest voices \[62\].
- Be visibly present in the community; listen to understand rather than to promise \[43\].
- Cheating killed The Cycle; budget for server-side validation and fast bans from day one \[41, 44\].

**Monetization.**

- Fix retention first, then monetize; Roblox says monetization improvements help impressions only once retention is strong \[3\].
- Sell cosmetics, private servers, a season-pass cosmetic track and possibly a starter pack; never combat power (build rule 15) \[35, 46, 53, 64\].
- Creator Rewards pay for spenders who stay 10+ minutes as one of their first three games of the day, so a strong first session and a reason to start the day in AFTERGROWTH both pay \[63\].
- Consider free private servers early (they count as intentional co-play) and paid ones later \[1, 64\].
- Avoid timers that cut play short and fake urgency \[53\].

---

#### 4. Disagreements

1. **Hardcore vs approachable.** Buyanov (Tarkov) calls Arc Raiders “casual” and wants the most painful experience \[41\]; GAMES.GG says low stakes kill extraction games \[47\]. Arc Raiders, Exoborne, Hunt and Arena Breakout all built safety nets for new players \[35, 36, 42, 46\], and Dark and Darker had to undo a design that took loot from new players \[45\]. On Roblox, where 35% of users are under 13 and most are on phones \[28, 29\], the evidence leans toward safety nets for new players while keeping real loss of carried gear for everyone.
2. **Forced wipes vs optional vs none.** Tarkov and Rust force wipes \[41, 49\]; Project Delta wipes but keeps cosmetics and premium currency \[50\]; Arc Raiders and Delta Force make resets optional \[37, 38, 39\]; Exoborne has none \[46\]. Arc Raiders also found that its opt-in reset’s requirement felt like a “dark pattern” \[37\].
3. **Session length.** Roblox says get players to the fun within 5 minutes \[8\], and Roblox’s SVP says playtime past a threshold does not help discovery \[4\], with playtime capped at 60 min/day in ranking \[1\]. GameAnalytics data shows games with 19-24+ minute sessions retain and monetize better \[10\]. These fit together as: quick start, then raids long enough to matter, but don’t chase playtime past an hour.
4. **Discovery signal lists differ by date.** The April 2026 interview lists D7 retention, 7-day playtime, conversion and ARPPU \[4\]; the December 2026 docs list play days in D1/D2-7/D8-28 buckets, spend days and Robux spent \[1\]. Trust the current docs \[1\].
5. **Platform mix.** Roblox’s annual report says 80% of daily users are on mobile \[28\]; GameAnalytics’ network shows PC+mobile 48% and PC-only 38% \[10\]. The GameAnalytics sample is its own SDK users and its “PC + mobile” bucket counts players who use both. Either way, mobile must be fully supported.
6. **Free loadouts.** They reduce gear fear \[36, 48\], but Embark saw players get reckless with them and may trim them \[37\].
7. **Paid secure containers.** Arena Breakout sells “guaranteed safety boxes” while promising no paid combat advantage \[35\]; Delta Force earns safebox slots through missions \[39\]. Whether a paid secure pocket is pay-to-win is contested; the rules above keep it unpaid.
8. **Public test servers.** Roblox recommends staged public tests \[20\] and Splitting Point ships weekly with near-live testing \[54\]; Hunt moved away from its public test server so players aren’t “guinea pigs” \[43\].
9. **Time-to-kill.** Arc Raiders chose a longer TTK so players can react \[36\]; Tarkov’s realism implies short TTK \[41\]. Hence TTK is kept in Config.
10. **Daily rewards.** Common Roblox advice, but one shooter’s daily rewards did nothing for retention \[14\]; the reply was that fun matters more.
11. **How much friends help.** Roblox’s own figure is that sessions with friends run 1.9x longer \[21\]. A third-party article claims friends “roughly double” D7 retention, with no source (RoWatcher, https://rowatcher.com/news/the-roblox-retention-cliff-nobody-talks-about-day-7, 2026-10-15). Use Roblox’s figure.
12. **What counts as a qualified play.** A developer on X gives “>3-minute plays” \[7\]; Roblox’s docs give no minute threshold \[1, 3\].

---

#### 5. Sources tried that refused

- Roblox DevForum, “Recommended For You Algorithm Improvements That Better Value Long-Term Retention” (https://devforum.roblox.com/t/recommended-for-you-algorithm-improvements-that-better-value-long-term-retention/4684575): redirected to a Roblox maintenance page. The newsroom post covering it was read instead \[2\].
- Roblox DevForum, “Boost Your Discovery with the Improved Recommended For You Algorithm...” (https://devforum.roblox.com/t/boost-your-discovery-with-the-improved-recommended-for-you-algorithm-and-analytics-for-creators/3587441): redirected to maintenance.
- Roblox DevForum, “Party Is Here! Unlock a New Level of Engagement” (https://devforum.roblox.com/t/party-is-here-unlock-a-new-level-of-engagement/3282068): redirected to maintenance. The newsroom post and the SocialService reference were read instead \[21, 22\].
- NME, “The Cycle: Frontier producer has bet career on making extraction shooters more welcoming” (https://www.nme.com/news/the-cycle-frontier-producer-has-bet-career-on-making-extraction-shooters-more-welcoming-3413267): site error.
- X/Twitter: three posts refused (robots disallowed): https://x.com/SigmaTechRBLX/status/2028282497579221065, https://x.com/EvanZir/article/2074281929575174603, https://twitter.com/CasualEffects/status/1638655200725716992 (a GDC 2023 Roblox creator thread). Only a search snippet of the first is used \[7\].
- Reddit: a search restricted to reddit.com was rejected by the search proxy; no Reddit page could be reached.
- YouTube: not reachable from here (RDC and GDC talk videos not watched). The RDC 2024 rapid-prototyping talk page (https://events.roblox.com/public/videos/effective-game-design-under-pressure-using-rapid-prototyping-to-test-wild-ideas-and-create-impactful-experiences-2024-08-23) gave only a short description.
- Low-value pages read but not used as findings: DevForum “Arc Raiders inspired extraction shooter” (https://devforum.roblox.com/t/arc-raiders-inspired-extraction-shooter/4217744; screenshots only, one reply); TeleportService API reference (fields not shown; the Teleport guide was used instead).
- Not found as text: developer interviews for Blackhawk Rescue Mission 5, Apocalypse Rising 2, Project Delta, Pressure and Doors. Searches returned trackers, wikis and fan pages only.

## Reference library

Every row is a real place, object, plant, animal or game the agent copies one thing from. Before a task, save 1 to 3 photos from the linked page into the folder named in the section title, and write that file path on the prompt's REFERENCE line. The agent copies only what the last column says. The links are Wikipedia articles, Wikimedia Commons photo categories (free to use, with credit) and articles found on 2026-12-12.

**Setting: Russia or Ukraine** (your decision, 2026-12-13). Houses, cars, shops, signs, gear and the metro all follow a post-Soviet city. The American clapboard houses, taxis and pickups already built are now off-setting; the review says how to replace them without another full rollout. Your amber taxi shot stays a reference for light only.

```text
REFERENCE RULES (paste under the universal rules in every task):
- No build starts without at least one saved reference image at docs/references/<folder>/ named in this task. If none is saved, stop and ask the owner. Do not pick your own reference and do not start without one.
- Name the one thing you copy from it (shape, depth, wear pattern, density, colour range or light). Copy only that.
- Never copy a reference one to one, never trace another game's art, and never use another game's names, logos or characters.
- Your report puts the reference and your capture side by side at the same angle. If you can't match the angle, say so.
- If a written description and the owner's saved image disagree, the image wins.
- If no row in the reference library fits the task, say so instead of guessing.
```

### Places and landmarks (save to docs/references/places/)

| Thing | Real-world reference | Game reference | Copy only |
| --- | --- | --- | --- |
| Overgrown city blocks | [Pripyat](https://en.wikipedia.org/wiki/Pripyat); [Pripyat photos](https://commons.wikimedia.org/wiki/Category:Pripyat); [Buildings in Pripyat](https://commons.wikimedia.org/wiki/Category:Buildings_in_Pripyat) | TLOU2 downtown Seattle ([80.lv](https://80.lv/articles/how-naughty-dog-created-the-immersive-world-of-the-last-of-us-part-ii)) | Trees rising out of squares and roofs; growth following cracks and gutters |
| Overgrowth in general | [Overgrown structures](https://commons.wikimedia.org/wiki/Category:Overgrown_structures) |  | Which surfaces stay bare and which get covered |
| A landmark seen from far away | [Duga radar](https://en.wikipedia.org/wiki/Duga_radar); [Polissya hotel](https://en.wikipedia.org/wiki/Polissya_hotel) | Metro Exodus landmarks that pull the player on ([GamingBolt](https://gamingbolt.com/metro-exodus-interview-level-design-weapon-customization-horror-elements-and-more)) | One tall, unique silhouette that still reads through haze |
| Abandoned military town | [Skrunda-1](https://en.wikipedia.org/wiki/Skrunda-1) |  | Rows of identical blocks, emptied and broken, in tall grass |
| Zone edge | [Chernobyl exclusion zone](https://en.wikipedia.org/wiki/Chernobyl_exclusion_zone) |  | Checkpoints and fences with forest taking back the road |
| Emptied town | [Centralia, Pennsylvania](https://en.wikipedia.org/wiki/Centralia,_Pennsylvania) |  | A street grid where houses are gone and lots are meadow |
| Industrial ruin | [Packard plant](https://en.wikipedia.org/wiki/Packard_Automotive_Plant); [Decline of Detroit](https://en.wikipedia.org/wiki/Decline_of_Detroit) |  | Huge concrete bays, sagging floors, trees growing inside |

### Suburbs, houses and shops (save to docs/references/suburbs/)

| Thing | Real-world reference | Game reference | Copy only |
| --- | --- | --- | --- |
| Apartment blocks (most of the city) | [Khrushchevka](https://en.wikipedia.org/wiki/Khrushchyovka); [Khrushchev houses in Russia, photos](https://commons.wikimedia.org/wiki/Category:Khrushchev_houses_in_Russia); [Panel buildings in Russia](https://en.wikipedia.org/wiki/Panel_buildings_in_Russia) |  | Five-storey panel grid, balconies each closed in differently by their owners, stairwell doors at the base |
| Wooden houses at the town edge | [Izba](https://en.wikipedia.org/wiki/Izba); [Russian wooden architecture](https://en.wikipedia.org/wiki/Russian_wooden_architecture) |  | Log walls, carved window frames, steep roofs, picket fence and a vegetable plot |
| Ivy on buildings | [Buildings covered with climbing plants](https://commons.wikimedia.org/wiki/Category:Buildings_covered_with_climbing_plants); [Hedera helix](https://commons.wikimedia.org/wiki/Category:Hedera_helix); [Boston ivy](https://en.wikipedia.org/wiki/Parthenocissus_tricuspidata) | TLOU2: growth placed by water and sunlight ([80.lv](https://80.lv/articles/how-naughty-dog-created-the-immersive-world-of-the-last-of-us-part-ii)) | Ivy starting at soil or gutters and thinning as it climbs |
| Shops and public buildings | [Buildings in Pripyat](https://commons.wikimedia.org/wiki/Category:Buildings_in_Pripyat) |  | Wide glass shopfronts with a sign band above; concrete canopies |

### Metro and the Undercroft (save to docs/references/undercroft/)

| Thing | Real-world reference | Game reference | Copy only |
| --- | --- | --- | --- |
| Grand station hall | [Komsomolskaya](<https://en.wikipedia.org/wiki/Komsomolskaya_(Koltsevaya_line)>); [Mayakovskaya](<https://en.wikipedia.org/wiki/Mayakovskaya_(Moscow_Metro)>) | Metro series stations | The rhythm of arches, columns and ceiling lamps along the hall |
| Deep station | [Arsenalna](<https://en.wikipedia.org/wiki/Arsenalna_(Kyiv_Metro)>) |  | A very long escalator shaft that sells depth |
| Disused station | [City Hall station](<https://en.wikipedia.org/wiki/City_Hall_station_(IRT_Lexington_Avenue_Line)>); [Paris Metro ghost stations](https://commons.wikimedia.org/wiki/Category:Paris_Metro_ghost_stations); [Abandoned train stations](https://commons.wikimedia.org/wiki/Category:Abandoned_train_stations) |  | Grimy tile, dust along platform edges, dead light fittings |
| Tunnels | [Disused rail tunnels](https://commons.wikimedia.org/wiki/Category:Disused_rail_tunnels) |  | Cable runs, water on the floor, light dying down the tunnel |

### Checkpoints and barriers (save to docs/references/military/)

| Thing | Real-world reference | Game reference | Copy only |
| --- | --- | --- | --- |
| Barrier walls | [Hesco bastion](https://en.wikipedia.org/wiki/Hesco_bastion) |  | Mesh-and-fabric cubes, bulging and sagging |
| Tank traps | [Dragon's teeth](<https://en.wikipedia.org/wiki/Dragon's_teeth_(fortification)>) |  | Rows of concrete pyramids |
| Wire barricade | [Cheval de frise](https://en.wikipedia.org/wiki/Cheval_de_frise) |  | Crossed beams wrapped in wire |
| Fenced border | [Inner German border fortifications](https://en.wikipedia.org/wiki/Fortifications_of_the_inner_German_border) |  | The order of fence, cleared strip and watchtower |
| Crates, radios, vehicles | [Soviet ground forces equipment](https://en.wikipedia.org/wiki/List_of_equipment_of_the_Soviet_Ground_Forces) |  | Shapes for military props |

### Vehicles (save to docs/references/vehicles/)

| Thing | Real-world reference | Game reference | Copy only |
| --- | --- | --- | --- |
| Family car (the most common wreck) | [VAZ-2101](https://en.wikipedia.org/wiki/VAZ-2101); [Zhiguli](<https://en.wikipedia.org/wiki/Zhiguli_(car_brand)>) |  | Small boxy sedan proportions |
| Taxi and police sedan | [GAZ-24 Volga](https://en.wikipedia.org/wiki/GAZ-24); [Militsiya](https://en.wikipedia.org/wiki/Militsiya) |  | Long sedan body; taxi and police markings as worn paint |
| Vans and jeeps | [UAZ](https://en.wikipedia.org/wiki/UAZ) |  | Rounded van and boxy jeep shapes |
| Trucks | [ZIL-130](https://en.wikipedia.org/wiki/ZIL-130); [ZIL-131](https://en.wikipedia.org/wiki/ZIL-131) |  | Cab nose and flatbed or canvas back |
| Buses | [LAZ-695](https://en.wikipedia.org/wiki/LAZ-695) |  | Rounded bus body, left at a stop |
| Rusting wrecks | [Abandoned automobiles](https://commons.wikimedia.org/wiki/Category:Abandoned_automobiles); [Rusty automobiles](https://commons.wikimedia.org/wiki/Category:Rusty_automobiles) |  | Where rust starts: wheel arches, sills, door bottoms |

### Interiors (save to docs/references/interiors/)

| Thing | Real-world reference | Game reference | Copy only |
| --- | --- | --- | --- |
| Abandoned rooms | [Abandoned interiors](https://commons.wikimedia.org/wiki/Category:Abandoned_interiors) | TLOU2: every space has a history, a frozen moment, looted, or barricaded ([Cook & Becker](https://cookandbecker.com/en/article/250/art-directing-the-last-of-us-part-ii.html)) | Peeling paint, fallen ceilings, light only from openings |

### Plants (save to docs/references/foliage/)

| Thing | Real-world reference | Game reference | Copy only |
| --- | --- | --- | --- |
| Shrub growing out of walls and roofs | [Buddleja davidii](https://en.wikipedia.org/wiki/Buddleja_davidii) |  | Bushes rooted in cracks high up on buildings |
| Weed tree in lots and pavement | [Ailanthus altissima](https://en.wikipedia.org/wiki/Ailanthus_altissima) |  | Thickets of young trunks pushing through paving |
| First trees on rubble | [Silver birch](https://en.wikipedia.org/wiki/Betula_pendula) |  | Pale trunks in loose groups on rubble and roofs |
| Fern ground cover | [Bracken](https://en.wikipedia.org/wiki/Bracken) |  | Patches that turn brown unevenly |
| Ivy | [Hedera helix](https://commons.wikimedia.org/wiki/Category:Hedera_helix); [Boston ivy](https://en.wikipedia.org/wiki/Parthenocissus_tricuspidata) |  | Leaf size and how it hangs over edges |

### Light and weather (save to docs/references/lighting/)

| Thing | Real-world reference | Game reference | Copy only |
| --- | --- | --- | --- |
| Evening | [Golden hour](<https://en.wikipedia.org/wiki/Golden_hour_(photography)>) | Your amber street shot (docs/references/2026-12-04-target-look) | Long warm shadows from a low sun |
| Dusk | [Blue hour](https://en.wikipedia.org/wiki/Blue_hour) |  | Cold sky against warm lit openings |
| Light shafts | [Crepuscular rays](https://en.wikipedia.org/wiki/Crepuscular_rays); [Sunbeam](https://en.wikipedia.org/wiki/Sunbeam) | TLOU2 lights placed outside windows and doors ([80.lv](https://80.lv/articles/how-naughty-dog-created-the-immersive-world-of-the-last-of-us-part-ii)) | Beams only where there's haze and a gap for light |

### Weapons (save to docs/references/weapons/)

| Thing | Real-world reference | Game reference | Copy only |
| --- | --- | --- | --- |
| R-4 Carbine (AK-pattern) | [AK-47](https://en.wikipedia.org/wiki/AK-47) |  | Receiver shape, rivet layout, wood furniture |
| K-91 Longrifle (Mosin, your decision) | [Mosin-Nagant](https://en.wikipedia.org/wiki/Mosin%E2%80%93Nagant) |  | Long receiver, straight bolt handle, stock shape |
| P9 Sidearm (Makarov PM, your decision) | [Makarov pistol](https://en.wikipedia.org/wiki/Makarov_pistol); its official successor [MP-443 Grach](https://en.wikipedia.org/wiki/MP-443_Grach) for a later variant only |  | 161.5 mm long with a 93.5 mm barrel; one-piece checkered grip wrapping the frame; slim steel slide |
| Scrap Pistol and Carbine | \[Owner decision: 3 photos of pipe, clamp and plank builds\] | Metro series makeshift guns | Every part showing what it was salvaged from |

### Masks (save to docs/references/masks/)

| Thing | Real-world reference | Game reference | Copy only |
| --- | --- | --- | --- |
| Civil hood masks (pick per mask) | [GP-5](https://en.wikipedia.org/wiki/GP-5_gas_mask); [Soviet gas masks](https://en.wikipedia.org/wiki/Category:Gas_masks_of_the_Soviet_Union) |  | Rubber hood, round eyepieces, front filter |
| Military masks (pick per mask) | [PMK](https://en.wikipedia.org/wiki/PMK_gas_mask); [M40](https://en.wikipedia.org/wiki/M40_field_protective_mask); [M50](https://en.wikipedia.org/wiki/Joint_Service_General_Purpose_Mask_M-50/M-51) |  | Side filters, single or twin lens, strap harness |

### Clothing (save to docs/references/clothing/)

Your ban on green camo still holds: real Russian uniforms come in camo patterns, so every uniform here is built in plain khaki, olive, grey or faded black, worn and dirtied.

| Thing | Real-world reference | Who wears it | Copy only |
| --- | --- | --- | --- |
| **Civilian:** tracksuit | [Gopnik](https://en.wikipedia.org/wiki/Gopnik) (the three-stripe tracksuit look of 1990s Russian streets) | Players, Survivors, Scavengers | Zip-up track jacket and trousers, baggy at the knee, worn with a flat cap and cheap shoes. No real brand logos |
| **Civilian:** winter wear | [Ushanka](https://en.wikipedia.org/wiki/Ushanka); [Valenki](https://en.wikipedia.org/wiki/Valenki); sheepskin coat and wool scarf (owner photo) | Players, Survivors | Ear-flap fur hat, felt boots, heavy coat over knitwear: bulk and layering for cold |
| **Civilian:** work clothes | [Telogreika](https://en.wikipedia.org/wiki/Telogreika) | Players, Survivors, Scavengers | Quilted stitch lines and bulk; worn with canvas work trousers and rubber or kirza boots |
| **Civilian:** everyday | Leather jacket, knit cardigan, anorak, housecoat, headscarf (owner photos of 1980s and 1990s Soviet street wear) | Players, Survivors | Ordinary clothes worn too long: faded, patched, layered for the weather |
| **Civilian:** boots | [Russian boot](https://en.wikipedia.org/wiki/Russian_boot) (kirza tall boots) | Everyone | Tall boot shape, creased at the ankle, mud to the shin |
| **Military:** field uniform | [Afghanka](https://en.wikipedia.org/wiki/Afghanka) | Ex-military | Cut and pocket layout of the Soviet field uniform |
| **Military:** mountain suit | [Gorka suit](https://www.safar-publishing.com/post/gorka-suit-history-and-variations) | Ex-military, veteran players | Plain khaki canvas with a sewn-on hood, drawstring collar and darker reinforcing patches at elbows, knees and seat |
| **Military:** undershirt | [Telnyashka](https://en.wikipedia.org/wiki/Telnyashka) | Ex-military | Blue-and-white striped undershirt showing at the collar and cuffs; stripes faded, never bright |
| **Tactical:** old armour | [6B3 vest](https://en.wikipedia.org/wiki/6B3_ballistic_vest) | Ex-military, mid-tier players | Bulky 1980s vest with four magazine pockets across the front and side pouches; buckles at the shoulders |
| **Tactical:** chest rig | [Lifchik](https://equipment.fandom.com/wiki/Second_Pattern_Lifchik) | Scavengers, Ex-military, players | Canvas chest rig: three magazine pockets, small grenade and flare pouches, padded shoulder straps |
| **Tactical:** modern armour | [6B45 vest](https://en.wikipedia.org/wiki/6B45_ballistic_vest); [Ratnik](<https://en.wikipedia.org/wiki/Ratnik_(program)>) | Rare high-tier loot only | Modular plate vest with webbing front and back and a collar that raises; plain khaki, never camo |
| **Tactical:** helmet | [SSh-68](https://en.wikipedia.org/wiki/SSh-68) | Ex-military, players | Simple steel bowl with a slight flare at the rim; chipped paint |
| Cultist robes (your decision) | \[Owner: 2 photos of long hooded work coats or monastic robes\] | Cultists | TLOU2 [Seraphites](https://thelastofus.fandom.com/wiki/Seraphites): one plain, hooded, ankle-length outer layer every member wears the same way. Never their scars, symbols or colours |
| Outfit construction | — | Everyone | [Deepwoken outfits](https://deepwoken.fandom.com/wiki/Outfits): one named main garment over fitted layers; never their designs or colours |

### Roblox games to study for clothing and gear (save in-game screenshots to docs/references/clothing/roblox/)

I checked each game's Roblox page; I can't play them, so the agent or you should take the screenshots in game before copying anything. Copy the system, never their models, textures or names.

| Game | Why it fits AFTERGROWTH | Copy only |
| --- | --- | --- |
| [Blackhawk Rescue Mission 5](https://www.roblox.com/games/2916899287/p) (PLATINUM FIVE) | The best-known Roblox mil-sim; its page says over 1,000 outfit combinations | How a few slots (top, bottom, vest, helmet, pack) mix into many looks, and how gear reads on a blocky avatar at range |
| [Project Delta](https://www.roblox.com/th/games/7336302630/Project-Delta) (Vikings Studio) | Extraction survival after a nuclear plant disaster, with Rubles, traders and gear durability: the closest Roblox game to yours | How worn and damaged gear looks, and how traders show it. Look at its vests and rigs in game |
| [Zone STALKER](https://www.roblox.com/games/72072976067143/Zone-STALKER) (Zone of Decay, pre-alpha) | A STALKER-inspired extraction game with AI factions and loadout management, in a post-Soviet zone | How each faction is told apart by its gear; it's early, so judge each piece on its own |
| [Deepwoken](https://deepwoken.fandom.com/wiki/Outfits) | Already the bar for character finish | Layering and contrast, not designs |

### Creatures (save to docs/references/creatures/)

| Thing | Real-world reference | Game reference | Copy only |
| --- | --- | --- | --- |
| Shellback | [Coconut crab](https://en.wikipedia.org/wiki/Coconut_crab) |  | Armoured front and how the legs brace |
| Ashjaw | [Spotted hyena](https://en.wikipedia.org/wiki/Spotted_hyena) |  | Sloped back, heavy jaw, pack spacing |
| Longshank | [Maned wolf](https://en.wikipedia.org/wiki/Maned_wolf) |  | Very long legs and stilted gait |
| Gloamcrawler | [Solifugae](https://en.wikipedia.org/wiki/Windscorpion) |  | Low fast body, oversized jaws |
| Delver | [Olm](https://en.wikipedia.org/wiki/Olm); [Naked mole-rat](https://en.wikipedia.org/wiki/Naked_mole-rat); [Aye-aye](https://en.wikipedia.org/wiki/Long-fingered_lemur) |  | Pale skin with no eyes; long thin fingers |
| Skyharrow | [Shoebill](https://en.wikipedia.org/wiki/Shoebill) |  | The menace of the head and beak |
| Siltmaw: a giant catfish (your pick, 2026-12-13) | [Wels catfish](https://en.wikipedia.org/wiki/Wels_catfish) (body, head, mouth, barbels, skin); folklore flavour only: the [Vodyanoy](https://en.wikipedia.org/wiki/Vodyanoy), the Slavic river spirit who rides a catfish | Metro Exodus [Tsar Fish](https://metrovideogame.fandom.com/wiki/Tsar_Fish), as the thing to stay away from: no leg-like fins, slit reptile eyes, armoured or crocodile skin, boss fight, worshipping cult or "Tsar" name | The real fish's shape: long body tapering and flattening to the tail with a long low under-fin and a tiny back fin; broad flat head, very wide mouth with rows of short teeth; two long upper barbels and four short chin barbels; small milky eyes on top; smooth mottled olive-brown skin with a wet sheen, old hooks and line in the lip |

### This week's jobs (save to docs/references/slice/)

| Thing | Real-world reference | Game or engine reference | Copy only |
| --- | --- | --- | --- |
| The street left behind | [Pripyat](https://en.wikipedia.org/wiki/Pripyat) ; [Buildings in Pripyat, photos](https://commons.wikimedia.org/wiki/Category:Buildings_in_Pripyat) |  | Decaying walls, toys and gas masks left inside, plants back over paving |
| Garage row | [Russia's sheds and garages](https://www.new-east-archive.org/articles/show/2931/russia-sheds-garages-urbanism) |  | Roofs as one grey mass, 1990s steel doors, taller cells, a wall round the back |
| Courtyard and yard set | [A typical Soviet courtyard](https://www.gw2ru.com/lifestyle/234631-typical-soviet-courtyard) ; [Russian courtyards today](https://www.gw2ru.com/lifestyle/2240-typical-russian-courtyards-look) ; [Carpet hanger](https://en.wikipedia.org/wiki/Carpet_hanger) ; [Soviet playground](https://waytorussia.net/node/4819/) |  | Bench by the door, carpet frame, laundry poles, mushroom sandbox shade |
| Dacha plots | [Dacha](https://en.wikipedia.org/wiki/Dacha) |  | Small plots, glazed verandas, mansard roofs, fruit bushes along fences |
| Yellow gas pipe | [Why gas pipes are yellow (Ukrainian news)](https://novyny.live/ekonomi/energy/chomu-gazovi-trubi-zavzhdi-zhovti-ta-chi-mozhna-yikh-perefarbuvati-335403.html) |  | Yellow only, along the front on brackets, into the wall |
| Hogweed | [Heracleum sosnowskyi](https://en.wikipedia.org/wiki/Heracleum_sosnowskyi) |  | 3-5 m stands in ditches and roadsides, white flat flower heads |
| Enemy melee |  | [How Naughty Dog built TLOU2 melee](https://gamedeveloper.com/design/how-naughty-dog-defined-melee-attacks-and-behaviors-in-i-the-last-of-us-part-ii-i-) ; [Anatomy of an enemy attack in Dark Souls 3](https://www.gamedeveloper.com/game-platforms/anatomy-of-an-enemy-attack-in-dark-souls-3) | Long, clear tells; attack only in range, facing, with a clear path; the 5-part attack |
| Clips in Roblox |  | [AnimationTrack](https://create.roblox.com/docs/reference/engine/classes/AnimationTrack) | Play fade 0.1, weight 1, speed 1; AdjustSpeed; marker signals |
| Frame time |  | [Improve performance](https://create.roblox.com/docs/performance-optimization/improve) ; [MicroProfiler walkthrough](https://create.roblox.com/docs/performance-optimization/microprofiler/use-microprofiler) ; [Streaming](https://create.roblox.com/docs/workspace/streaming.md) | The labels to read and the fix for each cause |
| Stairs |  | [Humanoid](https://create.roblox.com/docs/reference/engine/classes/Humanoid) ; [DevForum on step height](https://devforum.roblox.com/t/3171223) | One invisible ramp under the steps; MaxSlopeAngle above the pitch |
| Environment essay notes (bob, 2026-12-16) | The owner's pasted notes on a video essay about post-apocalyptic places (the video itself wasn't opened): Pompeii, Hubert Robert, Gustave Dore, Joseph Gandy's ruined Bank of England, urban exploration | The Last of Us, Metro Exodus, Death Stranding, Dying Light, Horizon Zero Dawn, NieR: Automata, Mad Max | Three layers per place, decay that keeps the original, props with reasons, empty buildings, quiet: ENVIRONMENT STORY RULES sheet |

### Game references and what each is for

| Game | Where to look | Copy only |
| --- | --- | --- |
| The Last of Us Part II | [80.lv world article](https://80.lv/articles/how-naughty-dog-created-the-immersive-world-of-the-last-of-us-part-ii); [art direction](https://cookandbecker.com/en/article/250/art-directing-the-last-of-us-part-ii.html); [ArtStation gallery](https://magazine.artstation.com/2020/06/naughty-dog-the-last-of-us-part-ii-art-blast/); [Seattle blockout](https://www.thegamer.com/the-last-of-us-2-downtown-seattle-blockout/) | A reason for every object; decay with a cause; a concept for each space before building it |
| Metro Exodus | [GamingBolt interview](https://gamingbolt.com/metro-exodus-interview-level-design-weapon-customization-horror-elements-and-more); [PC Gamer](https://www.pcgamer.com/metro-exoduss-miserable-landscapes-put-other-modern-open-worlds-to-shame) | Landmarks that pull you on; handmade places, each with a story |
| Deepwoken | [Combat mechanics](https://deepwoken.fandom.com/wiki/Combat_Mechanics); [Outfits](https://deepwoken.fandom.com/wiki/Outfits) | Readable parries and posture; outfit silhouettes |

### Which references each prompt uses

| Prompt | Library sections | Save folder |
| --- | --- | --- |
| Scenes and map layout | Places; Interiors; Light | places/, interiors/ |
| Buildings and modular kits | Suburbs; Places; Metro | suburbs/, places/ |
| Foliage and overgrowth | Plants; Suburbs (ivy) | foliage/ |
| Ground, decals and wear | Places; Vehicles (rust) | places/ |
| Weapon models and animation | Weapons | weapons/ |
| Melee and enemy timing | Creatures; Deepwoken | creatures/ |
| Characters and clothing | Clothing | clothing/ |
| Faces and masks | Masks | masks/ |
| Creatures | Creatures | creatures/ |
| Lighting and interiors | Light; Interiors; Metro | lighting/, interiors/, undercroft/ |

### Fluid animation

```text
SHEET: FLUID ANIMATION RULES (every character clip built by a bpy script, from 2026-12-18)
Units: L = leg length (player 1.748 studs, NPC 1.931). 60 fps. A step is one footfall to the next (half a cycle). Phase u 0-1 across a step, 0 = leading foot's contact.
A. CADENCE FIRST (stride = speed / cadence)
 A1 Walk 12 (a jog on this rig): 3.2 steps/s, cycle 0.625 s (38 frames), step 3.75 studs (2.1 L), contact 0.19 s per foot (~60% of a step), airborne ~40%.
 A2 Sprint 21: 4.2 steps/s, cycle ~0.48 s (28-30 frames), step ~5 studs (2.9 L), contact 0.11-0.12 s, airborne 45-55%.
 A3 Crouch 7 (crouched run): 2.8 steps/s, step 2.5 studs (1.4 L), always one foot down, knees never straighten.
 A4 Speeds stay as set; don't lower any.
 A5 Config GAIT strides = measured strides of the new clips. AdjustSpeed within +-20% of a clip's own speed; outside that, switch clips.
B. POSES PER STEP
 Jog/sprint: Contact u=0: ball or midfoot lands 0.15-0.3 L ahead of the hips' ground point; knee 20-30 deg; foot 5-10 deg toe-down. Down at ~40% of contact: hips lowest, standing knee 40-50 deg (sprint 35-45). Push at end of contact: back hip extended 10-20 deg, ankle 20-35 deg toe-down, toe leaves last. Peak mid-flight: hips highest, swing heel high (near the seat in a sprint), front thigh 45-65 deg up.
 Crouch: hips 0.3-0.4 L lower than standing, lean 15-25 deg, knees 60-90 deg at contact; foot lifts fast (peak at 0.3 of swing), lowers slowly; very little bounce.
 Amplitudes (jog / sprint / crouch):
  hip bob total       0.07-0.10 L / 0.05-0.07 L / 0.02-0.03 L
  pelvis side shift   0.03 L / 0.02 L / 0.04 L, toward the standing foot
  pelvis yaw each way 5-7 / 6-9 / 2-4 deg
  pelvis roll         4-5 / 3-4 / 2-3 deg, swing side drops
  shoulders vs pelvis 10-14 / 12-18 / 3-5 deg each way, opposite the pelvis
  forward lean        5-8 / 8-14 / 15-25 deg
  knee contact/swing  20-30/90-110 / 15-25/110-130 / 60-90/100-120 deg
  shoulder swing      30-40 / 45-60 fwd, 30-45 back / 10-15 deg
  elbow bend          80-95 / 70-100 (opens on the back swing) / 40-60 deg
  ankle at push-off   20-30 / 25-35 / 10-15 deg toe-down
C. TIMING AND CURVES
 C1 No two parts peak on the same frame. Lag after the pelvis, as a fraction of a step: chest 0.07-0.13, neck/head 0.13-0.20; upper arm 0.07-0.13 after the opposite leg's extreme, forearm 0.13-0.27, hand/wrist 0.20-0.33.
 C2 Chest yaw vs pelvis yaw 140-150 deg out of phase in jog and sprint (not exactly 180); 30-90 deg in the crouch.
 C3 Hips drop into Down fast, rise slowly; impacts sharper than rises. Pose keys or a fundamental plus 2nd and 3rd harmonics, never one pure sine. A planted foot moves straight at exactly ground speed, no ease.
 C4 Second step differs from the first by 2-5% in arm and spine amplitude and up to 1 frame in timing; whole-number harmonics so the loop closes.
 C5 Spring pass on Waist, Neck, Shoulders, Elbows, Wrists: second-order spring (2-4 Hz, damping 0.4-0.6, response 1-2) driven by the parent's motion, run 3 cycles, keep the last, blend 30-60% over the keyed curve.
 C6 Export Neck. Head within 3 deg of travel direction in yaw, nods 2-4 deg a few frames after each contact. The head trail is the flattest on the body.
 C7 Feet roll: forefoot or midfoot lands, heel drops toward the floor in Down, rises through Push. R15 has no toe bone: keep the toe corner fixed in world and solve the ankle from it. The swing toe lifts to clear the floor.
 C8 Action clips (hits, search, pickup, doors, attacks; later, not now): no smoothstep stop at every key. Anticipation, action, overshoot, settle; breakdown keys so curves only stop on real holds; key times staggered per part as C1; moving holds (1-2 deg drift); BACK-style overshoot on impacts.
 C9 Bake one key per frame at 60 fps, Linear easing. A loop's last frame equals its first. No decimation. Blender 5.x: F-curves live in the action's channelbag.
D. CHECKS THE SCRIPT RUNS (one table per clip; every line passes before the look step)
 D1 Cadence: steps/s, step length in L, airborne share per step, within section A (+-10%).
 D2 Planted-foot drift under 0.05 studs per contact in Blender (in-game limit stays 0.2); no sinking below the floor by more than 0.02.
 D3 Stalls: per rotation channel, frames under 5% of the channel's peak angular speed while the motion keeps its direction. Loops: 0.
 D4 Spikes: per channel, peak jerk at most 4x its RMS; hand, foot or head trail never turns more than 45 deg between frames except at a contact.
 D5 Offsets: each child's peak lag behind its parent (cross-correlation over the loop) inside C1. 0 frames fails.
 D6 Twinning: left and right halves (mirrored, shifted half a cycle) correlate 0.97-0.995. 1.000 fails.
 D7 Every section B amplitude inside its range.
 D8 Centre of mass from part centres and masses (torso 50%, head 8%, thigh 10%, shin 4.5%, foot 1.5%, upper arm 3%, forearm 2%, hand 0.6%): in airborne frames its height fits a parabola within 0.02 studs, implied gravity 15-60 studs/s^2. Floatier fails.
 D9 Seam: first and last frames within 0.1 deg per joint; speed carries across the seam.
E. LOOK STEP (a clip is never done on numbers alone)
 E1 Render with Workbench, orthographic side and front cameras, 480 px, the real body mesh, a ground line, every frame of one cycle.
 E2 Three images: a contact sheet (every 2nd frame); an onion-skin overlay of the cycle with trails for head, both hands, both feet and the pelvis; a plot of every exported channel over 2 cycles with contact frames marked.
 E3 Look and fix: trails are smooth arcs with no corners (pelvis a figure 8 from the front, head the flattest); plots have no flat plateaus mid-motion; children visibly later than parents.
 E4 If docs/references/animation/ holds bob's recordings of reference games, pull frames with ffmpeg at Contact, Down, Push and Peak and set them beside the matching renders. Match pose shape (lean, knee lift, arm bend, stride against body size), not style.
 E5 Save a 3-loop MP4 or GIF (side and front together) in docs/previews/. bob judges the look; no scored review.
Never: drive every joint from one phase with zero offsets; smoothstep between every key; flat feet through the stance; mirror the two steps exactly; change speeds to hide sliding; decimate baked keys; call a clip done without the look step.

Stop report, besides what the first message listed: the section D table per loop, and old vs new steps/s, step length and airborne share.
```

Owner's decision (bob, 2026-12-18, "Use the video ranges"): for the jog, sprint and crouch run, the
ranges read off the game footage in docs/references/slice/animation-video-notes.md replace this sheet's
D7 and B ranges where they differ (forward lean; sprint front thigh; crouch hips, swing knee, shoulder
forward and back, elbow). They are listed in assets/blender/scripts/gait_checks.py (VIDEO).


## Sources

Pages I opened for this work, as of 2026-12-12. YouTube is blocked from this workspace, so no video was watched directly.

**Roblox docs and guides**

- [Roblox mesh specifications](https://create.roblox.com/docs/art/modeling/specifications)
- [Roblox SurfaceAppearance (PBR)](https://create.roblox.com/docs/art/modeling/surface-appearance)
- [Roblox texture specifications](https://create.roblox.com/docs/art/modeling/texture-specifications)
- [Roblox performance: improve](https://create.roblox.com/docs/performance-optimization/improve)
- [Roblox environment art course: develop polished assets](https://create.roblox.com/docs/tutorials/curriculums/environmental-art/develop-polished-assets)
- [Roblox Atmosphere](https://create.roblox.com/docs/environment/atmosphere)
- [Roblox basic animatable heads](https://create.roblox.com/docs/art/characters/facial-animation/create-basic-heads)
- [DevForum: trim textures in Blender](https://devforum.roblox.com/t/3171223)
- [DevForum: foliage texture atlases and meshes](https://devforum.roblox.com/t/3171224)
- [DevForum: Blender view model tutorial (FPS arms)](https://devforum.roblox.com/t/blender-28-view-model-tutorial-fps-arms/584568)

**Craft write-ups**

- [CG Cookie: 10 tips for first-person animation in Blender](https://cgcookie.com/lessons/general-tips-for-any-fps-animation)
- [Game Developer: anatomy of an enemy attack in Dark Souls 3](https://www.gamedeveloper.com/game-platforms/anatomy-of-an-enemy-attack-in-dark-souls-3)
- [Game Developer: how Naughty Dog defined melee in TLOU2](https://gamedeveloper.com/design/how-naughty-dog-defined-melee-attacks-and-behaviors-in-i-the-last-of-us-part-ii-i-)
- [80.lv: how Naughty Dog created the world of TLOU2](https://80.lv/articles/how-naughty-dog-created-the-immersive-world-of-the-last-of-us-part-ii)
- [80.lv: designing guns for games](https://80.lv/articles/designing-guns-for-games-tips-and-tricks/)
- [80.lv: video game guns, reference, baking, texturing](https://80.lv/articles/video-game-guns-reference-baking-texturing)
- [80.lv: tips on creating a perfect forest](https://80.lv/articles/tips-on-creating-a-perfect-forest/)
- [80.lv: basic environment workflow tips](https://80.lv/articles/basic-environment-workflow-tips)
- [Creative Bloq: Metro 2039 level design](https://creativebloq.com/entertainment/gaming/why-metro-2039-is-doubling-down-on-tightly-curated-story-first-level-design)
- [PC Gamer: Metro Exodus landscapes](https://www.pcgamer.com/metro-exoduss-miserable-landscapes-put-other-modern-open-worlds-to-shame)

**Reference and similar games**

- [Deepwoken wiki: combat mechanics](https://deepwoken.fandom.com/wiki/Combat_Mechanics)
- [TV Tropes: Rogue Lineage](https://www.tvtropes.org/pmwiki/pmwiki.php/VideoGame/RogueLineage)
- [Deltia's Gaming: After the Flash Wintertide](https://deltiasgaming.com/?p=277637)
- [Earnaldo: Project Delta vs Apocalypse Rising 2](https://earnaldo.com/blog/project-delta-vs-apocalypse-rising-2)
- [Earnaldo: Fallen Survival vs Apocalypse Rising 2](https://earnaldo.com/blog/fallen-survival-vs-apocalypse-rising-2)
- [Sportskeeda: Blackout Revival beginner's guide](https://www.sportskeeda.com/roblox-news/beginner-s-guide-roblox-blackout-revival)
- [80.lv: TTK Testing passes 8 million plays](https://80.lv/articles/realistic-roblox-fps-surpassed-8-million-plays-in-just-a-few-days)

**The game itself**

- The survivalbirds repository, `main` at Release 26 (0.17.0) and `world/overgrowth` at the Milestone 1 check (2026-12-11): docs (ART\_DIRECTION, CLOTHING\_DIRECTION, RIG\_PROPORTIONS, STYLE, WEAPONS\_KIT, DESIGN\_AGENT\_PROMPT), specs, configs and screenshots.

**Spec sheet measurements**

- [Wikipedia: Makarov pistol](https://en.wikipedia.org/wiki/Makarov_pistol)
- [Wikipedia: Mosin-Nagant](https://en.wikipedia.org/wiki/Mosin%E2%80%93Nagant)
- [Wikipedia: SSh-68](https://en.wikipedia.org/wiki/SSh-68)
- [Wikipedia: 6B3 ballistic vest](https://en.wikipedia.org/wiki/6B3_ballistic_vest)
- [Wikipedia: 6B45 ballistic vest](https://en.wikipedia.org/wiki/6B45_ballistic_vest)
- [Equipment wiki: Second Pattern Lifchik](https://equipment.fandom.com/wiki/Second_Pattern_Lifchik)
- [Safar Publishing: Gorka suit history](https://www.safar-publishing.com/post/gorka-suit-history-and-variations)
- [Wikipedia: Afghanka](https://en.wikipedia.org/wiki/Afghanka)
- [Wikipedia: Telogreika](https://en.wikipedia.org/wiki/Telogreika)
- [Wikipedia: Ushanka](https://en.wikipedia.org/wiki/Ushanka)
- [Wikipedia: Khrushchyovka](https://en.wikipedia.org/wiki/Khrushchyovka)
- [Wikipedia: Izba](https://en.wikipedia.org/wiki/Izba)
- [Wikipedia: VAZ-2101](https://en.wikipedia.org/wiki/VAZ-2101)
- [Wikipedia: Wels catfish](https://en.wikipedia.org/wiki/Wels_catfish)
