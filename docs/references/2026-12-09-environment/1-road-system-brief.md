# Owner's brief, 2026-12-09: road system

Pasted by the owner after "ngl that still looks bad" (about the weathered plaza paving). Kept
verbatim; the design is `docs/superpowers/specs/2026-12-09-environment-overhaul-design.md`.

---

Road System Design & Development — Post-Apocalyptic Open World
I want you to design and implement a highly detailed, believable road system throughout the game world. Do not approach this as simply creating flat asphalt surfaces for players to walk or drive on. I want roads that feel like they belong to an actual geographical location that has experienced years of abandonment, environmental deterioration, and societal collapse.
The goal is to create roads that resemble real-world infrastructure while maintaining the visual identity of our post-apocalyptic Roblox game.

1. Road Construction & Geometry
Roads should have believable real-world construction and proportions.

* Create properly proportioned two-lane roads, four-lane roads, highways, rural roads, and smaller residential streets.
* Include realistic road widths, shoulders, curbs, sidewalks, medians, and elevation changes.
* Roads should follow the natural terrain rather than appearing artificially placed on top of it.
* Incorporate gradual turns, intersections, hills, slopes, dips, and uneven surfaces.
* Avoid perfectly straight roads unless geographically appropriate.
* Ensure roads connect logically to buildings, settlements, industrial areas, parking lots, and other infrastructure.

2. Asphalt & Surface Detail
Road surfaces must look physically believable.
Include:

* Cracked and fractured asphalt.
* Faded lane markings.
* Road patches from previous maintenance.
* Potholes and broken pavement.
* Exposed aggregate and deteriorated road edges.
* Faded pedestrian crossings.
* Tire marks and oil stains.
* Dirt and vegetation gradually reclaiming pavement.
* Drainage grates and manhole covers.
* Occasional exposed concrete beneath deteriorated asphalt.

Avoid using a single repeated asphalt texture across the entire map. Introduce variation in material appearance, color, roughness, and deterioration.

3. Environmental Storytelling
The roads should communicate that people once lived, worked, and traveled through this environment.
Add environmental details such as:

* Abandoned and deteriorating vehicles.
* Overturned cars and trucks.
* Abandoned roadside barriers.
* Broken streetlights.
* Damaged road signs.
* Fallen trees blocking sections of roads.
* Roadside debris and scattered belongings.
* Abandoned checkpoints and makeshift barricades.
* Abandoned emergency response vehicles.
* Overgrown vegetation emerging through pavement cracks.
* Collapsed sections of road where appropriate.

Every detail should have a believable reason for being there. Avoid randomly scattering props without considering the environment.

4. Road Infrastructure
Build a complete infrastructure system, not just road surfaces.
Include:

* Realistic intersections and turning lanes.
* Traffic lights, including damaged or nonfunctional ones.
* Stop signs and yield signs.
* Street name signs.
* Highway signage and exit markers.
* Guardrails and concrete barriers.
* Road reflectors and faded markings.
* Sidewalks and pedestrian crossings.
* Storm drains and drainage channels.
* Utility poles and overhead cables.
* Roadside retaining walls.
* Bridges, underpasses, and culverts where appropriate.

5. Environmental Variation
Different areas should have different road conditions.
Urban areas:

* Wide streets and multiple lanes.
* Dense intersections.
* Damaged sidewalks.
* Abandoned vehicles.
* Traffic infrastructure.
* Extensive deterioration and debris.

Suburban areas:

* Residential streets.
* Driveways and curbs.
* Sidewalks.
* Neighborhood intersections.
* Abandoned parked vehicles.

Rural areas:

* Narrow roads.
* Worn asphalt.
* Gravel shoulders.
* Dirt roads and connecting paths.
* Overgrown vegetation.
* Damaged wooden fences.

Industrial areas:

* Heavy-duty access roads.
* Concrete loading areas.
* Truck routes.
* Damaged industrial pavement.
* Large parking lots and service roads.

Highways:

* Multiple lanes.
* Dividers and guardrails.
* Exit ramps.
* Overpasses.
* Roadside barriers.
* Abandoned vehicles and road obstructions.

6. Roblox Visual Direction
IMPORTANT: This is still a Roblox game.
I want high-quality environmental modeling without abandoning Roblox's visual identity.
Use:

* Detailed but optimized meshes.
* PBR materials where supported.
* Realistic material variation.
* Carefully constructed geometry.
* Natural lighting and shadows.
* Appropriate surface imperfections.

The goal is to achieve a grounded, immersive visual style similar to the environmental presentation of The Last of Us Part I/II and Metro Exodus, adapted to Roblox proportions, character design, and rendering capabilities.
Do not make the roads look like generic Roblox terrain, low-effort AI-generated environments, or repetitive modular asset packs.

7. Technical Implementation
Before implementing anything:

1. Inspect the existing map, terrain, road assets, and environment architecture.
2. Understand how the current world is constructed.
3. Identify existing systems and assets that can be reused.
4. Develop a coherent road layout that integrates with the current environment.
5. Break implementation into manageable milestones.

Technical requirements:

* Use modular road components where appropriate.
* Avoid excessive Part counts and unnecessary geometry.
* Optimize collision geometry.
* Use consistent material and texture resolution.
* Ensure roads connect seamlessly.
* Avoid visible gaps, floating geometry, and overlapping surfaces.
* Maintain performance across lower-end Roblox devices.
* Ensure the road system supports future expansion.

8. Quality Standards
I want you to prioritize quality over simply finishing quickly.
Do not:

* Generate repetitive road sections.
* Use flat, uniform asphalt everywhere.
* Place roads without considering terrain.
* Use excessive random debris.
* Make every road equally damaged.
* Create unrealistic intersections.
* Sacrifice visual quality for convenience.
* Rebuild existing systems without first inspecting them.

Every road should feel deliberately designed.

Final Objective
I want players to feel like they are exploring an abandoned real-world environment that once had a functioning transportation network.
When players travel through the world, they should encounter roads with recognizable construction, believable deterioration, environmental storytelling, and geographical continuity.
The road network should feel like a cohesive part of the world rather than an asset placed into it.
Treat this as a professional environment-design task. Inspect first, plan second, implement third, and validate the results in-game.
