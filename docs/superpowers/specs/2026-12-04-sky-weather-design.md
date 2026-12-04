# Sky, day and weather (0.18.0)

The first of four projects that make the world feel full and post-apocalyptic. The others, in
order: abandoned cars, then landmarks (gas stations first), then ground and trees. The owner
handed over the order and the how on 2026-12-04 ("do whatever you think is best"). Every call
below is mine unless it says the owner's.

## Intent

The owner's "finished product" references (`docs/references/2026-12-04-target-look/`) are lit
warm: an amber, sepia haze down overgrown streets, golden evening light on the towers, a grey
overcast over an ivy manor. Today the game is one cold blue dusk all day, with fog that only
darkens at night (`Config/WorldLook`, set once by `MapService`). The sky should change through the
day and with the weather, so the same street feels different at dawn, in rain, in a dust haze, at
night. Weather also gives the post-apocalypse something to say: rare fallout storms that raise
radiation outdoors.

## Goals

1. **Times of day**, blended through 24 hours:

   | Time | Look |
   |---|---|
   | Night | Moonlit blue, dark but readable |
   | Dawn | Pink and amber |
   | Morning | Soft warm haze |
   | Midday | Neutral-warm overcast (ref 4) |
   | Golden hour | Strong amber and sepia (refs 1-3) |
   | Dusk | Deep orange, going to violet |

2. **Weather on a schedule** worked out from server time, like the clock, so every place shows
   the same weather at the same moment. The states:
   - **Clear:** the time of day's own haze.
   - **Overcast**
   - **Rain**
   - **Storm:** rain with lightning flashes and thunder.
   - **Fog:** a fog bank.
   - **Dust:** amber haze, as in refs 1-2.
   - **Ash:** grey flakes falling.
   - **Fallout:** a sickly green-yellow haze; rare.

   Each state holds for 6-14 real minutes, then blends into the next over a minute.
3. **Weather you can see and hear**, built around the camera:
   - rain streaks, ash flakes and dust motes, none of them falling under a roof;
   - a wet sheen on surfaces in rain;
   - lightning that lights the scene for a moment, then thunder after it;
   - rain, wind and thunder loops from Roblox's free library (PSE, like `Config/Audio`).
4. **Fallout raises radiation.** While it's over, outdoor air is one level hotter, from clean to
   light and up to deadly at most. Not in shelters, underground or under a roof. A distant siren
   warns 60 s before it arrives and the watch comes up on its own for a moment (no HUD: the game's
   Metro rule). The masks and filters you already have are the answer to it.
5. **Nothing that works today breaks:**
   - the forest's clearer, warmer air (`WorldLook.FOREST_AIR`) becomes a district change on top
     of the time and weather;
   - the Undercroft's dark (`UndergroundController`) still takes over below ground;
   - night is still night for the creatures (`WorldClock.isNight` is unchanged).

## Non-goals

- New map content: cars, landmarks and ground growth are the next projects.
- Puddles or wet materials. Roblox can't change a material's wetness, so rain gets the sheen
  only.
- Weather that changes AI behaviour, and seasons or snow.
- Distant smoke columns. Street fog ends at 640 studs, which hides anything further.

## Anti-goals

- Frame rate falling: particles stay within a fixed budget around the camera.
- Rain inside buildings or underground.
- Nights too dark to play without a flashlight.
- Fallout so frequent or so harsh that it feels like a punishment. It is rare (about 1 state in
  12) and never comes twice in a row.

## Approaches

1. **One client sky controller computing a look from pure functions (chosen).**
   - A pure `Util/Sky.look(hour, weather, air)` returns every Lighting value, from keyframes in
     `Config/Sky`.
   - A pure `Util/Weather.at(serverTime)` picks the state.
   - The client applies the result each tick. The server only sets a baseline once.
   - Testable with specs, there's one owner of Lighting, and it costs the server nothing.
2. **The server writes Lighting and it replicates.** Simple, but every change replicates to every
   client. It can't follow each player's district (forest air) or roof. And the client controllers
   already fight it (the server's fog colour loop against `AirController`).
3. **Tweens per weather change.** Less code, but a tween can't follow the clock moving while it
   plays, and it can't be tested.

## Design

- **`Config/Sky`**
  - `KEYS`: each hour key gives ambient, outdoor ambient, brightness, colour shift, exposure, fog
    colour, fog start and end, cloud cover, density and colour, grade (tint, saturation,
    contrast, brightness), bloom, sun rays and specular scale.
  - `WEATHER`: per state, overrides and multipliers on that look, plus particles, sounds and
    lightning.
  - `SCHEDULE`: hold times, blend time, state weights and the fallout rules.
- **`Util/Sky`** (pure)
  - Blends the keys by hour, wrapping past midnight; colours lerp, numbers lerp.
  - Applies the weather blend.
  - Applies the district air on top: the forest's fog thins to an Atmosphere, as `AirController`
    does today.
- **`Util/Weather`** (pure)
  - Time is cut into periods. Each period's state and length come from a hash of its index, so
    every place agrees with no server state.
  - It returns the state now, the state next, and how far the blend between them has gone.
  - A `WeatherForce` attribute on Workspace overrides it (QA).
- **`SkyController`** (client, replaces `AirController`): every 0.1 s computes the look and writes
  Lighting, `WorldGrade`, `WorldBloom`, `WorldRays`, `Terrain.Clouds` and the forest Atmosphere.
  `SkyController.surface()` returns what it last wrote.
- **`UndergroundController`** keeps its sound and reverb and exposes how far underground you are
  (`blend()`). `SkyController` blends its look toward the underground values by that amount, so
  Lighting has a single writer; the snapshot `UndergroundController` takes today goes.
- **`WeatherController`** (client):
  - Emitters on a part that follows the camera, switched off when a ray up finds a roof within
    60 studs, and off underground.
  - Lightning: a short spike in brightness and exposure on a timer, then thunder after a
    distance delay.
  - Looped sounds faded by weather, and the fallout siren and the watch raise 60 s before it.
  - Lightning strikes come from the same hash of time as the weather, so players together see
    the same flash.
- **Server**
  - `MapService` stops writing fog colour every tick; the baseline stays for Edit.
  - `RadiationService` adds the weather to outdoor air through a pure
    `Radiation.withWeather(level, state, covered)`. "Covered" is a ray up from the player's root
    hitting a roof within 60 studs.
- **QA:** a `weather` command (`ServerStorage.AG_DevQA`) forces a state, or clears the force with
  nil.

## Left to the builder

- The exact colour values, tuned in play against the references at each hour and state.
- Particle textures, from Roblox's defaults or the ones the game already ships.
- Which sound ids to use, from the free library.
- How much to strike out of `WorldLook` once `Config/Sky` owns the look.

## How it's checked

- Specs for both pure modules:
  - keys wrap continuously past midnight;
  - golden hour is warmer than midday, and night darker than dawn;
  - the weather is the same on every call for a given time;
  - holds stay within 6-14 min;
  - the blend is continuous;
  - fallout is under 1 state in 10 over a simulated week, and never twice in a row;
  - `withWeather` caps at 3 and gives 0 under cover.
- Play captures of the North at 6, 10, 13, 17, 19.5 and 23 h, and of every weather state, judged
  beside the references.
- Frame time measured with rain on, against the same view clear.
- Released as 0.18.0 to all four places. The map hasn't changed, so the baked release-26 files
  are synced to the new code instead of being rebaked.
