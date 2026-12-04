# Sky, Day and Weather Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The sky changes through the day and with the weather, warm and hazy like the owner's
target-look references, with rain, storms, fog, dust, ash and rare fallout that raises radiation.

**Architecture:** Two pure modules turn an hour and a server time into a complete look:
`Util/Sky` from the `Config/Sky` keys, and `Util/Weather` from a hash of time. A client
`SkyController` is the single writer of Lighting. A client `WeatherController` adds the
particles, lightning and sounds. The server keeps a one-time baseline and adds fallout to outdoor
radiation.

**Tech Stack:** Luau (strict), Rojo, the project's own `Spec` runner (Studio Edit), the Studio MCP
for play captures.

**Spec:** `docs/superpowers/specs/2026-12-04-sky-weather-design.md`

## Global Constraints

- `--!strict` in every new module. `stylua src/` then `bash scripts/check.sh` must print "All
  checks passed."
- The hour stays `Lighting.ClockTime`, written by `WorldClockService`.
- `WorldClock.isNight` is unchanged (nightFrom 19.5, nightTo 5.5).
- Weather holds 6-14 real minutes and blends over 60 s. Fallout is about 1 state in 12 and never
  twice in a row.
- Fallout adds +1 radiation level outdoors, capped at 3. It adds 0 under cover, in shelters and
  underground.
- No HUD text: warnings are diegetic (a siren, the watch raised).
- Show only finished work. No gore.

## Review Focus

1. **Midnight wrap:** the look at 23.99 h and at 0.01 h must be nearly equal, with no pop.
2. **A weather change mid-blend while the hour moves:** the look must stay continuous.
3. **Rain under a roof or underground:** the emitters must be off.
4. **Being underground:** the Undercroft must stay as dark as today, whatever the weather.
5. **A QA force cleared with nil:** the schedule must resume where time puts it.

---

### Task 1: Times of day (`Config/Sky`, `Util/Sky`)

**Files:**
- Create: `src/shared/Config/Sky.luau`, `src/shared/Util/Sky.luau`
- Test: `src/server/Tests/Sky.spec.luau`

**Interfaces:**
- Produces: `export type Look` with these fields:
  - `ambient`, `outdoorAmbient`, `colorShiftTop`, `fogColor`, `cloudColor`, `gradeTint`: Color3
  - `brightness`, `exposure`, `fogStart`, `fogEnd`, `cloudCover`, `cloudDensity`, `saturation`,
    `contrast`, `gradeBrightness`, `bloom`, `sunRays`, `specular`: number
  - `atmosphere`: `{ density, offset, haze, glare: number, color, decay: Color3 }?`
- Produces: `Sky.atHour(hour: number): Look`, blending `Config/Sky.KEYS` (`{ hour: number, look }`,
  sorted, wrapping).
- Produces: `Sky.blend(a: Look, b: Look, t: number): Look`.
- Produces: `Sky.withWeather(look: Look, state: string, amount: number): Look`.
- Produces: `Sky.withAir(look: Look, forest: number): Look`, the `WorldLook.FOREST_AIR` two-half
  blend: the fog thins over the first half, then the atmosphere rises.
- Produces: `Sky.withUnder(look: Look, under: number): Look`, toward the `UndergroundController`
  values.
- Produces: `Sky.compose(hour, current, nextState, weatherBlend, forest, under): Look`.

- [ ] **Step 1:** Write the specs:
  - "the day wraps at midnight": each number field of `atHour(23.999)` against `atHour(0.001)`,
    `near` 1e-2.
  - "golden hour is warmer than midday": `fogColor.R - fogColor.B` at 17.5 is greater than at 13.
  - "night is darker than dawn": `brightness` at 0 is less than at 6.5.
  - "blend is linear at its ends": `blend(a, b, 0)` equals `a` and `blend(a, b, 1)` equals `b`.
  - "every weather state exists": `withWeather` for each `Config/Sky.STATES` doesn't error, and
    `withWeather(look, s, 0)` equals `look`.
  - "fog thins before the forest haze": `withAir(l, 0.4).atmosphere == nil` and
    `withAir(l, 1).atmosphere.density > 0`.
  - "underground is dark whatever the sky": `withUnder(atHour(13), 1).brightness` is under 0.2.
- [ ] **Step 2:** Run the specs (sync, then `run_specs.luau`). Expected: FAIL, because the modules
  don't exist.
- [ ] **Step 3:** Write `Config/Sky`:
  - `KEYS` at 0, 4.5, 5.5, 6.5, 8, 11, 14, 16.5, 17.75, 19, 20.25 and 22;
  - `STATES`: Clear, Overcast, Rain, Storm, Fog, Dust, Ash, Fallout;
  - `WEATHER` per state, as overrides with weights;
  - `UNDER`, moved from `UndergroundController`.

  Then write `Util/Sky`.
- [ ] **Step 4:** Run the specs. Expected: PASS, and the suite stays green.
- [ ] **Step 5:** Commit "Times of day and weather looks (Util/Sky)".

### Task 2: The weather schedule and fallout radiation

**Files:**
- Create: `src/shared/Util/Weather.luau`
- Modify: `src/shared/Config/Sky.luau` (`SCHEDULE`), `src/shared/Config/Radiation.luau`,
  `src/server/Services/RadiationService.luau`, `src/server/Services/DevQaService.luau`
- Test: `src/server/Tests/Weather.spec.luau`, `src/server/Tests/Radiation.spec.luau`

**Interfaces:**
- Produces: `Weather.at(serverTime: number, force: string?)`, returning
  `{ state, nextState: string, blend: number, untilChange: number }`.
- Produces: `Weather.current()`, which reads `Workspace:GetServerTimeNow()` and the
  `Workspace.WeatherForce` attribute.
- Produces: `Weather.strikes(serverTime: number, state: string): { number }`, the lightning
  times in the current 10 s slot.
- Produces: `Radiation.withWeather(level: number, state: string, covered: boolean): number`.

- [ ] **Step 1:** Write the specs:
  - "the same time gives the same weather";
  - "holds last 6 to 14 minutes", scanning a simulated week;
  - "the blend runs 0 to 1 over the last 60 s and is continuous": steps of 1 s change the blend
    by at most 1/60 + 1e-6;
  - "fallout is rare and never twice in a row": its share is under 0.1 over a week, and no two
    adjacent periods are both fallout;
  - "a force holds the state": `at(t, "Rain").state == "Rain"` and the blend is 0;
  - `withWeather`: `(0, "Fallout", false) == 1`, `(3, "Fallout", false) == 3`,
    `(2, "Fallout", true) == 2`, `(2, "Rain", false) == 2`.
- [ ] **Step 2:** Run them. Expected: FAIL.
- [ ] **Step 3:** Implement the schedule:
  - periods are cut from a fixed epoch;
  - each period's length and state come from an integer hash of its index;
  - fallout is turned down if the period before was fallout.

  Then:
  - `RadiationService.levelAt` applies `withWeather` to the district level, with "covered" from
    a ray up from the root (60 studs, excluding characters);
  - the `weather` QA command sets or clears `Workspace.WeatherForce`.
- [ ] **Step 4:** Run the specs. Expected: PASS, with the suite green.
- [ ] **Step 5:** Commit "Weather schedule; fallout raises outdoor radiation".

### Task 3: `SkyController`, the single writer of Lighting

**Files:**
- Create: `src/client/Controllers/SkyController.luau`
- Delete: `src/client/Controllers/AirController.luau`
- Modify: `src/client/Controllers/UndergroundController.luau` (expose `blend()`, stop writing
  Lighting), `src/server/Services/MapService/init.luau` (no fog loop), and the client bootstrap if
  it lists controllers by name.

**Interfaces:**
- Consumes: `Sky.compose`, `Weather.current`.
- Produces: `SkyController.surface(): Sky.Look`, the last look written.

- [ ] **Step 1:** Write `SkyController`. Every 0.1 s:
  - compose the look from the hour, the weather, the forest blend (district style, eased over
    `FOREST_AIR.seconds`) and `UndergroundController.blend()`;
  - write Lighting and the `WorldGrade`, `WorldBloom` and `WorldRays` effects, `Terrain.Clouds`,
    and a `SkyAir` Atmosphere (made or destroyed on demand).
- [ ] **Step 2:** Verify in play on the baked North:
  - captures at the QA hours 6, 10, 13, 17, 19.5 and 23, on the Financial street and in the
    Ridge forest;
  - one capture underground in the hub place.

  Expected: each reads as its time of day, the forest is clearer, and the Undercroft stays dark.
- [ ] **Step 3:** Run the suite and the checks. Commit "SkyController owns the light".

### Task 4: `WeatherController`: particles, lightning, sound, the fallout warning

**Files:**
- Create: `src/client/Controllers/WeatherController.luau`
- Modify: `src/shared/Config/Sky.luau` (particles and sounds per state),
  `src/shared/Config/Audio.luau` (the rain, wind, thunder and siren ids from the PSE library),
  `src/client/Controllers/WatchController.luau` (`glance(seconds)`)

- [ ] **Step 1:** Write it:
  - an anchored, non-colliding part 20 studs above the camera carries the Rain, Ash and Dust
    emitters, their rates scaled by the weather amount;
  - a ray up every 0.25 s finds a roof within 60 studs and turns them off, and underground they
    are off too;
  - lightning flashes at `Weather.strikes` times, and thunder follows 1-4 s later;
  - the loops are faded;
  - 60 s before fallout, the siren plays and `WatchController.glance(2.5)`.
- [ ] **Step 2:** Verify in play, forcing each state with QA:
  - one capture each;
  - a capture under a roof in rain;
  - frame time measured with Storm against Clear in the same view.

  Expected: no rain indoors, and frame time within 1 ms of Clear.
- [ ] **Step 3:** Run the suite and the checks. Commit "Weather you can see and hear".

### Task 5: Tune against the references and release 0.18.0

- [ ] **Step 1:** Tune the `Config/Sky` keys:
  - captures at 6, 10, 13, 17.5 and 19.5 h, Clear and Dust, beside
    `docs/references/2026-12-04-target-look`;
  - adjust until golden hour reads like refs 1-3 and midday overcast like ref 4.
- [ ] **Step 2:** Do a whole-branch review (fresh reviewer), then one fix pass.
- [ ] **Step 3:**
  - Set `Game.VERSION` to "0.18.0", with a patch note;
  - add a CHANGELOG entry;
  - in PROJECT_NOTES, document the sync-instead-of-rebake release path.
- [ ] **Step 4:** Release:
  - open each `build/release26_*.rbxl`;
  - run `sync.luau`;
  - check that `Map.AREA` is still the area;
  - save as `build/release27_*.rbxl` and publish over each place;
  - verify each publish's updateTime.
