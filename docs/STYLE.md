# AFTERGROWTH style

This is the reference for colours, type and how the game should feel. Read it before making any UI,
look, sound or animation work. When something here changes, update this file in the same change.

## The feel in one line

Metro Exodus meets The Last of Us: a quiet, overgrown, hazy world you walk through with no HUD,
and tight, heavy, readable fights when a weapon comes out.

## World look

- **Day and evening:** warm sepia haze with golden light, and overcast is fine. Nights are dark and
  blue. See docs/references/2026-12-04-target-look.
- **Ground truth:** the benchmark city street. Nothing ships below it.
- **Materials:** PBR, worn and layered (base, then dirt, cracks, stains, then wet or dull shading).
  No flat grey, no visible tile repeat, no hard seams.
- **Plants:** geometry, never flat alpha cards alone. Overgrowth everywhere: ivy, grass through
  cracks, trees in lots.
- **Not wanted:** brick or low-poly houses, Creator Store models, ambient specks round the camera in
  clear weather (weather effects are fine), and a rainy look by default (rain is a weather state).

## UI palette (src/shared/Config/Theme.luau)

| Use | Colour |
|---|---|
| Panel | charcoal 26,27,28 at 35–55% see-through |
| Lines and rules | 150,150,146, or white for combat |
| Text | dirty off-white 214,212,204; dim 136,136,132 |
| Accent (selection, objectives) | pale 196,180,150 |
| Danger | muted red 176,58,48 |
| Health / stamina / armor | muted green / blue-grey / ash, used only where they must read at a glance |

The combat HUD uses near-white (236,236,230) on dark see-through backing, with 1 px rules
(Controllers/HudController/HudStyle).

## Type

- **Menus, panels, boards and world labels:** PT Sans Regular/Bold, all caps for labels
  (Theme.FONT, FONT_BOLD). Roblox chat uses it too. Creator Store font 12187606934; ReplicatedFirst/LoadingScreen keeps a
  copy of the id and loads it before the first frame.
- **HUD, prompts, numbers and the watch:** Jura SemiBold/Bold (Theme.HUD_FONT, HUD_FONT_BOLD).
- **Sizes (at 900 px tall):** body text 15-16, caps labels 12-13, buttons 16; HUD ammo 30,
  small HUD 14. Nothing under 12.
- **Logo and area titles:** image lettering (tools/make_logo.py for the logo), never a text font
  once imported.
- **Static signs and graffiti:** baked textures, not fonts (docs/signs-to-bake.md lists those
  still set in PT Sans). Boards whose words change at runtime stay SurfaceGui in PT Sans.
- **Never:** Gotham/Montserrat, Oswald, Roboto Condensed, Source Sans, Special Elite, Permanent
  Marker, Poppins, Fredoka, Bangers, Creepster, Stalinist One.
- No damage numbers. Words stay short: one or two words on a prompt.

## HUD rules

- **Exploring:** no HUD. Only messages, the hurt vignette and the mask's rim and fog.
- **Weapon out:**
  - a compact readout: thin circle reticle, arc hit marker, and a bottom-right
    weapon/ammo/health cluster;
  - it fades in over 0.2 s and out over 0.6 s, and dims to 40% after 6 s idle (Util/CombatHud).
- **Prompts:** a small key box and a word, shown whenever something is in reach.
- **Menus:** dark see-through panels, thin rules, condensed white type, crafting cards with recipe
  slots.
- **References:** take feel and layout from them, never their art, icons or exact UI.

## Camera and motion

- **Camera:** third person, tight over the shoulder, with lean and peek round cover. ADS pushes in.
  First person was tried and rejected.
- **Movement:** walk, sprint, crouch, prone, slide, roll, vault/mantle.
- **Weapons:** drawn by hand from back, holster or sheath (1, 2, 3; V puts away). Nothing
  auto-equips.
- **Animation:** made in Blender, full-body and committed (see the combat animation reference: coil,
  lunge). Melee is simple swings and a plain held block: no parry. No stiff default-animator poses.

## Sound

- Every meaningful action has a sound, layered per hit (whoosh, then clang or flesh impact) and
  timed to the animation.
- Shots: a crack plus a tail that fits the space.
- Pitch varies slightly so nothing repeats.

## Quality gates (from the owner's reels)

- **Models:** cut to a sensible face budget before shipping (raw scans and sculpts never ship).
- **Textures:** tiled by code with no single visible tile and no seams.
- **Maps:** every walkable part is reachable by jump and step (checked by raycast). Gaps are bridged.
- **Look passes** follow the steps: model, base colour, texture wear, shading, lighting, fog, post.
- **Judging:** in game lighting, in Play. Show the owner only finished, in-game-ready work.
