# Pickups kit

What every item looks like lying where it dropped, readable at 10 studs, and the pack icon rendered
from the same model (`docs/DESIGN_AGENT_PROMPT.md` section 8). Built by
`assets/blender/scripts/build_pickups.py` (`--icons` also renders `assets/ui/icons/<Item>.png`, 256 x
256, transparent: an orthographic three-quarter view, warm key and cool rim light, a fine ink line).
In `ReplicatedStorage.Assets.Pickups` (`assets/roblox/Pickups.rbxm`, upload asset 71045137017050,
imported by `scripts/studio/import_pickups.luau`). `Config/Pickups` maps items to models and icons;
`LootController` lays the model where a drop lands, in place of the old spinning marker, and keeps
the rarity beam, the label and the prompt.

Every model rests on y = 0 about its own origin and has no PrimaryPart (a mesh part carries the
upload's turn). Markings are geometry: raised crosses, bands, stencilled text.

| Model | Item | What | Triangles |
|---|---|---|---|
| Filter | Mask Filter | olive screw-on canister, threaded neck, intake holes, stencilled band | ~2.4k |
| Medkit | Medkit | dented enamel tin, red crosses on lid and front, hinge and latch | ~2.4k |
| GunOil | Gun Oil | tall olive tin with a screw cap and a paper OIL label, standing on a rag | ~3.0k |
| ArmorKit | Armor Kit | two shooter's-cut plates, one in a canvas cover, strapped and buckled, stamped III | ~1.8k |
| Chemicals | Chemicals | brown glass jerry jar with a cork, a hazard diamond and a TOXIC label | ~3.5k |
| Electronics | Electronics | circuit board with chips, capacitors and traces, two valves in sockets, a coil of copper wire | ~2.5k |
| Valuables | Valuables | rings, a pocket watch, a locket on a chain, coins | ~2.6k |
| Scrap | Scrap | bent sheet, a rusted pipe, bolts and nuts, a bracket | ~1.5k |
| Cloth | Cloth | a folded bolt of blue-grey fabric tied with string | ~1.8k |
| MutantGland | Mutant Gland | a pale veined sac with a duct stump; unsettling, not bloody | ~4.8k |
| GloamGland | Gloam Gland | the same in a translucent membrane over a faintly glowing core | ~6.7k |
| ChitinPlate | Chitin Plate | a curved, ridged shell fragment with a broken edge | ~1.8k |
| BoneShard | Bone Shard | a pale splinter | ~0.6k |
| HarrowTalon | Skyharrow Talon | a big curved claw, pale at the point, a leather tie at the root | ~1.1k |
| Keycard | Vault Keycard | military card with a red band, a big stamped 7, a chip and a red lanyard | ~2.1k |
| AmmoNine | 9mm | cardboard box with a blue band, three loose rounds | ~4.3k |
| AmmoFive | 5.56 | olive ammo can with a yellow band, a stripper clip of rounds | ~5.6k |
| AmmoSeven | 7.62 | cardboard box with a red band, a stripper clip of longer rounds | ~6.2k |
| MedicalSupplies | Medical Supplies (quest) | a banded wooden crate with red-cross panels and rope handles | ~4.3k |
| Gloves | any brand's gloves | a pair of leather gloves with canvas cuffs | ~3.0k |
| Boots | any brand's boots | a pair of laced leather boots on rubber soles | ~2.8k |
| BeltRig | any brand's belt rig | a webbing belt with three pouches and a buckle | ~2.1k |
| PlateCarrier | any brand's plate carrier | a canvas carrier with three magazine pouches and straps | ~1.7k |

Not in this kit: weapons lie as their own model (`Util/WeaponModel`, on their side), a dropped
respirator is the worn GM-41 mask scaled to 1.1 studs, face up, and a dropped pack is the worn pack
on its side.

## Not yet
- Pack icons for the weapons, the respirator and the pack (they keep their glyphs).
- Containers with an open, searched look (section 9).
