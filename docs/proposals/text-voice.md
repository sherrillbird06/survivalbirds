# In game text that breaks the voice

The rule is one short plain sentence, the form "Do X to do Y." where the line asks the player to act, no colon or dash, no second sentence, 16 words at most (SHEET: LOADING SCREENS AND FIELD MANUAL).

**Nothing here has been changed yet.** Strike or edit any rewrite, then say which to apply. `{...}` is a value the game fills in.

Left alone: names, one to four word labels, stat lines and `·` separators. Developer warnings and server logs are not listed.

## NPC lines

`shared/Config/QuestGivers.luau`

| Line | Now | Rewrite |
| --- | --- | --- |
| 44 | You look like you can carry a rifle. Good. | Take this work to prove you can fight. |
| 45 | Back in one piece. Let's keep it that way. | Stay careful to keep coming home. |
| 47 | Don't make me write your name on the wall. | Come back alive to stay off my wall. |
| 47 | Move fast, come back faster. | Move quickly to get back sooner. |
| 48 | That's what I like to see. | I like seeing work done well. |
| 48 | Good work. The district owes you one. | Take my thanks for a job well done. |
| 49 | Nothing for you right now. Check back later. | Check back later to find new work. |
| 74 | Ah. Another pair of hands. Please don't touch anything. | Keep your hands to yourself in here. |
| 75 | You're not bleeding? Good. Then we can talk. | Sit with me if you are not hurt. |
| 77 | Gloves on. Always gloves on. | Wear gloves to handle it safely. |
| 77 | Bring it back intact, if you can. | Bring it back whole to help me study it. |
| 78 | Remarkable. Truly remarkable. | This is better than I hoped. |
| 78 | This buys us another week. Thank you. | Thank you for buying us another week. |
| 79 | I'll have more work once these results come back. | Come back after my tests to get more work. |
| 100 | Got scrap? I've always got a use for scrap. | Bring me scrap to earn some pay. |
| 101 | Mind the wires. Mind everything, really. | Watch your step to avoid the wires. |
| 103 | Bring it here, I'll make it worth your while. | Bring it to me to get paid. |
| 103 | Don't come back empty-handed. | Fill your bag before you come back to me. |
| 104 | Now that I can work with. | I can use this to fix things. |
| 104 | Lovely. That'll keep the lights on another week. | Thanks to you the lights will stay on. |
| 105 | Nothing right now. Check back after I've used this lot up. | Check back later to find new work. |
| 122 | Half this station is coughing. I need supplies. | Bring me supplies to help the sick. |
| 122 | Sit down before you fall down. | Sit down to keep from falling. |
| 124 | Quick as you can. People are waiting. | Hurry back to help the people waiting. |
| 125 | Glands, from the ones that glow. Don't ask. | Bring me glands from the glowing ones. |
| 127 | Bless you. This'll go far. | Thank you for helping so much. |
| 127 | That's a few more mornings for somebody. | Thanks to you more people will see morning. |
| 128 | We're managing, for now. Come back later. | Come back later to find new work. |
| 148 | The hatch only stays safe if somebody keeps it safe. | Guard the hatch to keep us safe. |
| 148 | You armed? Good. | Bring a weapon to work with me. |
| 149 | Thin them out. Come back alive. | Kill some of them to protect our door. |
| 149 | Every one you drop is one less at our door. | Every kill helps to keep our door safe. |
| 151 | Good hunting. The Undercroft thanks you. | Thank you for hunting them for us. |
| 152 | That'll keep them off the hatch a while. | That will keep them off the hatch for a while. |
| 154 | Quiet up top for once. Rest while you can. | Rest now while the surface is quiet. |

## Trader lines

`shared/Config/Traders.luau`

| Line | Now | Rewrite |
| --- | --- | --- |
| 29 | Filters, bandages, rounds. Nothing's free down here, love. | Buy filters and bandages here to stay alive. |
| 55 | Bring me scrip, I'll bring you something that goes bang. | Pay me scrip to get a weapon. |
| 83 | Whatever you dragged out of the ash, I'll take it. Price is the price. | Sell me anything you find for a set price. |

## Quest text

`shared/Config/Quests.luau`

Line 363 also names the helicopter, which the new rules remove, so that quest needs a new goal (same for 299 and the Contested Zone quests).

| Line | Now | Rewrite |
| --- | --- | --- |
| 69 | Wick keeps the station's generators, lamps and fans going on whatever metal anyone drags down. He needs more. | Bring Wick scrap to keep the station lights and fans running. |
| 80 | Filters need packing and straps need mending. Bring Wick cloth from up top. | Bring Wick cloth to mend filters and straps. |
| 91 | A Shellback's carapace stops a round better than steel. Wick wants plates for the hatch door. | Bring Wick shell plates to strengthen the hatch door. |
| 109 | The sister boils something out of mutant glands that keeps the sickness off. Bring her three. | Bring the sister three mutant glands to make her medicine. |
| 120 | The children's masks are running dry. Find filters up top and bring two back. She'll pay over the trader's rate. | Bring back two filters to help the children breathe. |
| 132 | Ashjaws have been nosing round the Haven hatch at night. Hale wants five of them gone. | Kill five Ashjaws to clear the Haven hatch. |
| 143 | Scavenger crews keep jumping our people on the way back down. Teach four of them not to. | Kill four Scavengers to protect our people on the way down. |
| 156 | Wick wants to hear what's on the air up top. Offices and the industrial yards still have electronics in the walls. Bring three. | Bring Wick three electronics to fix his radio. |
| 173 | Somebody down here will trade a good coat for a wedding ring. The financial towers are full of them, and full of worse. | Bring valuables from the towers to trade for a coat. |
| 184 | The sister's shelves are bare. Chemicals from the hospital, the shops, the yards: six of them, and she'll make medicine of it. | Bring the sister six chemicals to make medicine. |
| 195 | Hale wants to know who's holding the walled zone this week. Go in, see for yourself, and leave three of them where you found them. | Go into the walled zone and kill three of its guards. |
| 215 | Ashjaw packs have started circling the south fence at dusk. Thin them out before they work up the nerve. | Kill the Ashjaws to keep them off the south fence. |
| 226 | The relay on the old radio tower went quiet three nights ago. Get up there and bring the transmitter back online. | Go to the radio tower to repair the transmitter. |
| 242 | Scavengers want the water purifier. Start it up and keep them off it until the tanks are full. | Start the water purifier and defend it to fill the tanks. |
| 257 | The scavenger camp east of here controls the road. Clear every last one of them out of it. | Clear the camp east of here to open the road. |
| 272 | With the camp gone, their lieutenant Rust fell back to the rail yard. End him. | Go to the rail yard to kill Rust. |
| 283 | A rogue agent is picking off survivors in the contested zone. Put them down. | Kill the rogue agent to protect survivors. |
| 295 | Other crews are stripping the contested zone before we can. Thin them out. | Kill other players in the zone to protect our loot. |
| 314 | The Ashjaw glands could tell us how the mutation spreads. Bring me fresh ones; not the rotten ones. | Bring me fresh Ashjaw glands to study the mutation. |
| 331 | There's a cache of medical supplies in the old hospital annex. Recover it and bring it back here. | Search the hospital annex to recover the medical supplies. |
| 352 | Every scavenger raid brings me more patients. Fewer scavengers, fewer patients. | Kill scavengers to stop more people getting hurt. |
| 363 | Anything worth studying comes out of the contested zone contaminated. Get it out on a helicopter. | Fly contaminated loot out by helicopter to help me study it. |
| 380 | The district only works if someone keeps it working. Help out wherever the radio says help is needed. | Answer radio calls to keep the district working. |

## Item descriptions

`shared/Config/Items.luau`

Check each effect claim against the item's stats before changing it.

| Line | Now | Rewrite |
| --- | --- | --- |
| 128 | Bolt-action rifle with a 4x scope. Five rounds; one to the head is enough. Hold Shift when scoped to steady your breath. | Hold Shift while scoped to steady your aim. |
| 138 | Semi-automatic pistol. Iron sights. | Use this pistol to fight up close. |
| 148 | A scavenger-built carbine with a jaw trophy wired to the stock. | Carry this scavenger carbine to shoot with a trophy on it. |
| 159 | What everyone starts with. Quiet, and it never runs dry. | Use your knife to fight quietly. |
| 171 | An old crosscut saw ground into a blade. Wide cuts, slower than a knife. | Swing this machete to make wide cuts. |
| 182 | Water pipe with an iron tee screwed on the end. Two hands, slow, and it breaks guards. | Swing this pipe with both hands to hit hard. |
| 195 | A P9 frame rebuilt from scrap on the bench. It fires, mostly: clean it often. | Clean this pistol often to keep it firing. |
| 208 | An R-4 receiver patched up with scrap and wire. Rough, loud and quick to jam. | Use this rough carbine to fight loudly. |
| 269 | Taken from a mutated creature. Researchers pay well. | Sell this to researchers to earn good money. |
| 278 | A hooked talon as long as a forearm, from the thing that hunts the rooftops. | Keep this long talon from the rooftop hunter. |
| 287 | A slab of Shellback carapace. Stops a round better than steel. | Use this shell plate to stop bullets. |
| 296 | Pale, light-starved tissue from a Gloamcrawler. It flinches from a torch even now. | Keep this pale gland from a Gloamcrawler. |
| 314 | A sealed case of bandages, antibiotics and saline. Dr. Brandt is waiting for it. | Take this sealed case to Dr. Brandt. |
| 323 | Solvent and a rag. Cleans the gun in your hands (or on your back) and clears a jam. | Use gun oil to clean your gun and clear a jam. |
| 334 | Solvents, reagents, cleaning fluid. Filters, medkits and gun oil are made from it. | Use chemicals to make filters and medicine. |
| 343 | Boards, wire and old components. Worth something to the right buyer. | Sell old electronics to the right buyer. |
| 352 | Watches, rings, a cigarette case. Nobody wears them any more, but Quill pays. | Sell valuables to Quill for money. |
| 361 | A pre-war military pass, still coded. Swiped at Vault 7's blast door it opens the door for a little while, for anyone near enough to get in. | Swipe this card to open the Vault 7 door for a while. |
| 370 | A canister for your gas mask. Five minutes of clean air outside; the next one goes in by itself. | Load a filter to get five minutes of clean air. |
| 422 | A thin, much-mended shirt. | Wear this thin shirt to cover up. |
| 444 | An army steel pot, dented and repainted more than once. | Wear this army helmet to protect your head. |
| 458 | A fur hat with the flaps tied up. Warm enough to sleep in. | Wear this fur hat to stay warm. |
| 502 | A soft field hat. The brim breaks up the shape of a head. | Wear a soft hat to hide your shape. |
| 516 | A black hood, the way the Ashen wear them. | Wear this black hood to look like the Ashen. |
| 530 | Black wool with eye holes. Nobody wears one to be friendly. | Wear a black mask to hide your face. |
| 544 | A cotton square tied over the nose and mouth. | Tie this cloth on to cover your face. |
| 555 | A tube of stretch cloth, pulled up over the face. | Pull this up to cover your face. |
| 566 | Rubber-rimmed goggles. They keep the ash out of your eyes. | Wear goggles to keep ash out of your eyes. |
| 577 | A paper mask. Better than breathing the dust bare. | Wear a paper mask to keep out dust. |
| 613 | Cracked black leather, studded at the shoulders. | Wear cracked leather to look tough. |
| 638 | A quilted cotton jacket. Stops the cold and, now and then, a blade. | Wear this quilted jacket to stay warm. |
| 666 | A rubberised coat. The fallout runs off it with the rain. | Wear this rubber coat to shed fallout. |
| 680 | A rubber protection suit: cape, trousers and overboots in one. | Wear this rubber suit to keep fallout off. |
| 695 | A sealed suit with its own hood. Hot, loud and worth it. | Wear this sealed suit to keep fallout out. |
| 710 | Netting and rag strips over a field uniform. Lie still and you're part of the ground. | Lie still in this suit to blend into the ground. |
| 730 | A long robe, grey with ash, belted with cord. | Wear this long grey robe to look like the Ashen. |
| 742 | Quilted work trousers. Stiff, warm, and they turn a scratch. | Wear quilted trousers to stay warm. |
| 781 | Camouflaged army trousers with cargo pockets. | Wear army trousers to carry more in your pockets. |

## Crafting descriptions

`shared/Config/Crafting.luau`

Ammo can never be crafted under the new rules, so recipes 49 to 72 go in a later job.

| Line | Now | Rewrite |
| --- | --- | --- |
| 27 | Pack a spent canister with fresh charcoal and seal it. | Pack fresh charcoal into a used filter to reuse it. |
| 36 | Disinfectant, dressings, something for the pain. | Make a medkit to heal your wounds. |
| 45 | Solvent and rag: a gun cleaned in the field. | Make gun oil to clean a gun outside. |
| 54 | Reloaded brass on the press. | Press old brass to make new rounds. |
| 63 | Reloaded brass on the press. | Press old brass to make new rounds. |
| 72 | Heavy rifle rounds, loaded by hand. | Load heavy rounds by hand to feed your rifle. |
| 84 | A pistol rebuilt from scrap. It fires, mostly. | Build a rough pistol from scrap to get armed. |
| 95 | A carbine patched up with scrap and wire. Rough, loud, quick to jam. | Build a rough carbine from scrap to get armed. |
| 107 | Grind an old saw blade into a machete; tape the grip, stitch a tyre sheath. | Grind a saw blade to make a machete. |
| 117 | A pipe, a cast-iron tee and some bolts. Tape for the hands, webbing to carry it. | Bolt an iron tee to a pipe to make a club. |
| 125 | Every gun you carry stripped, cleaned and oiled: good as new. | Clean every gun you carry to make it like new. |

## Talents

`shared/Config/Talents.luau`

| Line | Now | Rewrite |
| --- | --- | --- |
| 51 | +40% damage to mutated creatures. Kills refill the whole magazine. | Kill mutants to refill your magazine and hit them harder. |

## Menus and panels

`client/Controllers/MainMenuController/init.luau`

| Line | Now | Rewrite |
| --- | --- | --- |
| 296 | Your survivor is saved. | We saved your survivor. |
| 307 | You left AFTERGROWTH. See you out there. | Come back to AFTERGROWTH any time. |

`client/Controllers/TravelController.luau`

| Line | Now | Rewrite |
| --- | --- | --- |
| 91 | Pick a stop. The train leaves {Travel.DEPART_SECONDS} s after its first rider boards. | Board a stop to leave after {Travel.DEPART_SECONDS} seconds. |
| 216 | TO {state.label} · LEAVING IN {left} · {state.riders} ABOARD | TO {state.label} IN {left} WITH {state.riders} ABOARD |

`client/Controllers/TraderController.luau`

| Line | Now | Rewrite |
| --- | --- | --- |
| 177 | Nothing in your pack they'll buy. (Take things off to sell them.) | Take gear off to sell it. |

`client/Controllers/InventoryController/Panel.luau`

| Line | Now | Rewrite |
| --- | --- | --- |
| 444 | ISSUED KIT  ·  YOURS UNTIL YOU DIE: IT CAN'T BE STORED, DROPPED, SOLD OR TRADED | STAY ALIVE TO KEEP YOUR ISSUED KIT |
| 454 | CONTAMINATED  ·  CAN'T BE EQUIPPED OR STASHED UNTIL EXTRACTED FROM THE CONTESTED ZONE | EXTRACT THIS ITEM TO USE IT |

`client/Controllers/ManhuntController.luau`

| Line | Now | Rewrite |
| --- | --- | --- |
| 496 | HUNT THEM DOWN  ·  MARKED ON THE MAP | HUNT THE TARGET MARKED ON YOUR MAP |

`client/Controllers/HudController/PvpStatus.luau`

| Line | Now | Rewrite |
| --- | --- | --- |
| 93 | CONTAMINATED  {state.contaminated} / {state.contaminatedLimit}  ·  EXTRACT IT | EXTRACT {state.contaminated} OF {state.contaminatedLimit} ITEMS |

`client/Controllers/WeaponController.luau`

| Line | Now | Rewrite |
| --- | --- | --- |
| 255 | JAMMED · TAP R TO CLEAR | TAP R TO CLEAR JAM |
| 426 | JAMMED · TAP R TO CLEAR | TAP R TO CLEAR JAM |
| 496 | JAMMED · TAP R TO CLEAR | TAP R TO CLEAR JAM |

## Pop up messages

`server/Services/ApexService.luau`

| Line | Now | Rewrite |
| --- | --- | --- |
| 204 | SNATCHED: SHOOT IT TO BREAK FREE | SHOOT TO BREAK FREE |

`server/Services/ActivityService.luau`

| Line | Now | Rewrite |
| --- | --- | --- |
| 182 | HOSTILES REMAINING: {hostiles} | {hostiles} HOSTILES LEFT |

`server/Services/BunkerService.luau`

| Line | Now | Rewrite |
| --- | --- | --- |
| 804 | IT WANTS A VAULT KEYCARD | FIND A VAULT KEYCARD TO OPEN IT |

`server/Services/CraftingService.luau`

| Line | Now | Rewrite |
| --- | --- | --- |
| 86 | GUNS SERVICED · RUNNING CLEAN | YOUR GUNS ARE CLEAN |

`server/Services/DataService/init.luau`

| Line | Now | Rewrite |
| --- | --- | --- |
| 123 | Your survivor data could not be loaded. Please rejoin. | Rejoin to load your survivor. |
| 131 | This server is running an older build. Please rejoin to join an updated server. | Rejoin to get on a newer server. |
| 141 | Your session was opened on another server. Please rejoin. | Rejoin to play on one server only. |

`server/Services/ExpeditionService.luau`

| Line | Now | Rewrite |
| --- | --- | --- |
| 134 | YOU LEFT MID-FIGHT · YOUR PACK STAYED WHERE YOU STOOD | RETURN TO WHERE YOU LEFT TO GET YOUR PACK |
| 144 | YOUR PACK LIES IN {placeName(fell)} · ABOUT {minutes} MIN BEFORE IT'S PICKED CLEAN | REACH YOUR PACK IN {placeName(fell)} WITHIN {minutes} MINUTES |

`server/Services/ExtractionService.luau`

The whole helicopter system goes under the new rules.

| Line | Now | Rewrite |
| --- | --- | --- |
| 136 | ROPE IS DOWN: ATTACH YOUR LOOT | ATTACH YOUR LOOT TO THE ROPE |
| 152 | EXTRACTION CALLED: HOLD THE LANDING | HOLD THE LANDING UNTIL PICKUP |
| 155 | EXTRACTION CALLED: {string.upper(landing.name)} | HELICOPTER CALLED TO {string.upper(landing.name)} |

`server/Services/InventoryService.luau`

| Line | Now | Rewrite |
| --- | --- | --- |
| 725 | CONTAMINATED: EXTRACT IT FIRST | EXTRACT THIS ITEM FIRST |

`server/Services/LeviathanService.luau`

| Line | Now | Rewrite |
| --- | --- | --- |
| 135 | SOMETHING IN THE WATER: GET OUT | GET OUT OF THE WATER |

`server/Services/LootService.luau`

| Line | Now | Rewrite |
| --- | --- | --- |
| 460 | EMPTY · SOMEONE GOT HERE FIRST | SOMEONE ALREADY EMPTIED THIS |

`server/Services/MapService/Landmarks.luau`

| Line | Now | Rewrite |
| --- | --- | --- |
| 316 | CONTESTED ZONE · NO SAFE PASSAGE BEYOND THIS POINT | TURN BACK TO STAY SAFE |

`server/Services/PvpService.luau`

| Line | Now | Rewrite |
| --- | --- | --- |
| 288 | CONTESTED ZONE: PVP ALWAYS ON | WATCH FOR PLAYERS IN THE ZONE |

`server/Services/QuestService/init.luau`

| Line | Now | Rewrite |
| --- | --- | --- |
| 106 | {quest.title}: return to {if giver then giver.displayName else quest.giver} | Return to {giver} to finish {quest.title} |
| 116 | {quest.title}: {objective.text} | {objective.text} for {quest.title} |
| 212 | QUEST ACCEPTED: {quest.title} | ACCEPTED {quest.title} |
| 228 | QUEST COMPLETE: {quest.title} | COMPLETED {quest.title} |
| 296 | QUEST ABANDONED: {quest.title} | ABANDONED {quest.title} |

`server/Services/SeasonService.luau`

| Line | Now | Rewrite |
| --- | --- | --- |
| 109 | HIGH-VALUE TARGET: {string.upper(named.displayName)} | HUNT {string.upper(named.displayName)} |
| 145 | MANHUNT: WEEK {week} UNLOCKED | MANHUNT WEEK {week} IS OPEN |

`server/Services/TraderService.luau`

| Line | Now | Rewrite |
| --- | --- | --- |
| 72 | SOLD OUT · MORE IN ABOUT {minutes} MIN | COME BACK IN {minutes} MINUTES |

`server/Services/TravelService.luau`

| Line | Now | Rewrite |
| --- | --- | --- |
| 190 | WOULD TRAVEL TO {string.upper(label)} · OPEN THE PUBLISHED PLACE TO RIDE | PUBLISH THE PLACE TO RIDE TO {string.upper(label)} |
| 203 | THE TRAIN COULDN'T LEAVE · TRY AGAIN | BOARD AGAIN TO RETRY THE TRAIN |
| 370 | COULDN'T GET BACK OUT THERE · YOU'RE IN THE UNDERCROFT | RIDE OUT AGAIN FROM THE UNDERCROFT |

## Quest log hints

`shared/Util/QuestMatch.luau`

| Line | Now | Rewrite |
| --- | --- | --- |
| 110 | Needs PvP (rogue players or the contested zone) | Join PvP to do this quest |

## Patch notes (DETAILS panel)

`shared/Config/Game.luau`

Simplest fix is to keep only the newest few notes.

| Line | Now | Rewrite |
| --- | --- | --- |
| 16 | 0.19.0  The Undercroft rebuilt as a lit metro station: ochre columns under a beamed ceiling, fluorescent strips (two that stutter), tiled tunnels, the old brick station front over the market under a glazed iron canopy, and a platform clock that keeps the world's time. | 0.19.0  The Undercroft is now a lit metro station. |
| 17 | 0.18.0  Days you can feel: amber golden hours, crisp grey middays, moonlit nights. Weather shared across the world: rain, storms with lightning and thunder, fog, dust storms, ash falls, and radioactive fallout with a siren. | 0.18.0  Days and weather now change across the world. |
| 18 | 0.17.0  Baked clothes, flush gas masks, loading screens with hints, the Scrap Machete and Pipe Club; every move animated on the whole body: swings, crits, the guard, draws, the watch, the mask, running and crouching. | 0.17.0  New clothes, masks, weapons and moves. |
| 19 | 0.14.0  The world is split into places: trains from the Undercroft up to the North, the Suburbs and the South-east, gates back down. | 0.14.0  Ride trains to reach new areas. |
| 20 | 0.13.0  Everything you wear is found: clothing with real effects, gear by rarity, six real gas masks; rebuilt Ashjaw and Shellback, boss looks, controller buttons. | 0.13.0  Find clothing and masks in the world. |
| 21 | 0.12.0  The fallout: radiation and gas masks, the Undercroft, traders, open PvP; Vault 7, the metro, the yards and the port rebuilt. | 0.12.0  Wear a gas mask to survive the fallout. |
| 22 | 0.11.2  Town houses rebuilt inside and out; new fences and garden walls. | 0.11.2  Town houses have been rebuilt. |
| 23 | 0.11.1  Real grass and plants, moving in the wind. | 0.11.1  Grass and plants now move in the wind. |
| 24 | 0.11.0  The whole map filled out to the new street's standard; modelled suburb houses. | 0.11.0  The whole map has been filled out. |
| 25 | 0.10.3  One rebuilt street sets the new art standard; thick fog across the map. | 0.10.3  One street has a new look. |
| 26 | 0.10.2  Real glass: see through it, crack it, shatter it. | 0.10.2  Shoot glass to crack or break it. |
| 27 | 0.10.1  A new city: real brick, deep windows, trees, grass and fog. | 0.10.1  The city has been rebuilt. |
| 28 | 0.10.0  Play on phones and tablets: touch controls for the game and every menu. | 0.10.0  Play on phones and tablets. |
| 29 | 0.9.3  The Skyharrow world boss, the Siltmaw in the river, Delvers under the metro. | 0.9.3  Watch out for new giant creatures. |
| 30 | 0.9.2  The city dressed: wrecks, containers, trees, street lamps, ivy and rubble. | 0.9.2  The city has more detail to explore. |
| 31 | 0.9.1  Longshanks, Shellbacks, Gloamcrawlers and feral hordes; the flashlight. | 0.9.1  Use your flashlight against new creatures. |
| 32 | 0.9.0  Militia, Cultists and night Raiders; day and night; the season manhunt board. | 0.9.0  Fight new factions by day and night. |
| 33 | 0.8.0  PvP: rogue agents, the Contested Zone, helicopter extraction, bounties. | 0.8.0  Fight other players in the Contested Zone. |
| 34 | 0.7.0  Character creator and safehouse wardrobes; main menu. | 0.7.0  Make a character in the new menu. |
| 35 | 0.6.0  The 4 km world: eleven districts, the metro, landmarks. | 0.6.0  Explore a much bigger world. |
| 36 | 0.5.0  Quests: two quest givers, world activities, Rust. | 0.5.0  Take quests from two people. |
| 37 | 0.4.0  Loot: rarities, gear stats, inventory and stash. | 0.4.0  Find loot and keep it in your stash. |
| 38 | 0.3.x  Scavenger AI and the Ashjaw packs. | 0.3.x  Fight scavengers and Ashjaws. |
| 41 | Menu theme: placeholder (score to come) | Menu music coming soon |
