# Character proportions for modelling (AFTERGROWTH)

Measured from a live character in Studio, 2026-11-18. Every player is a **blocky R15 rig**, the
standard Roblox "block" body. All numbers are in **studs**. Author in studs, or say what unit you
used. The RDW-7 watch was authored in metres for a real wrist, so it had to be scaled ~17x. A real
wrist is round and 6 cm across; this one is a 1-stud square, so the scale came out wrong.

## Axes
Roblox uses **+Y up, −Z forward (the way the character faces), +X to the character's right**.
If you export glTF (+Z forward), say so; the game turns it 180° about Y.

## Body parts (size X × Y × Z, studs)

| Part | Size | Notes |
|---|---|---|
| Head | 1.20 × 1.20 × 1.20 | a rounded cube; its centre is 1.50 above the root |
| UpperTorso | 2.00 × 1.60 × 1.00 | chest; front face at Z = −0.50 |
| LowerTorso | 2.00 × 0.40 × 1.00 | belt line |
| Upper arm (each) | 1.00 × 1.17 × 1.00 | square in section |
| Forearm (each) | 1.00 × 1.05 × 1.00 | **1 × 1 square in section; the wrist is this, not a round wrist** |
| Hand (each) | 1.00 × 0.30 × 1.00 | a flat slab |
| Thigh (each) | 1.00 × 1.22 × 1.00 | |
| Shin (each) | 1.00 × 1.19 × 1.00 | |
| Foot (each) | 1.00 × 0.30 × 1.00 | |

Whole body: **5.1 studs tall** (feet at −3.0, top of head at +2.1 relative to the root), **4.1 wide**
across the arms at rest. The shoulder joints sit at **(±1.00, +0.56, 0)** from the chest's centre; the neck
joint is at **(0, +0.80, 0)**, the top of the chest.

## Clothing adds bulk
Players wear jackets and layered clothing over these blocks, about **0.1–0.15 studs** per side on
the arms and torso. Anything that wraps a limb should clear that.

## Fitting guidance per item

**Wrist watch / wrist devices**
- Strap: a square-ish loop around a **1.0 × 1.0** forearm plus clothing, inner size about **1.25 × 1.25**,
  about **0.25** deep along the arm.
- Watch face: **0.45–0.55 across**. The old one was 0.68, too big for a 1-stud forearm. Case about **0.12–0.16** thick.
- The face sits on the outside of the left forearm, about **0.25** up from the wrist end.
- 12 o'clock points along the arm's thickness (front/back), not along the arm; 3 o'clock toward the hand.

**Gas masks / head gear**
- Must cover a **1.20 cube** head. The facepiece should be about **1.25–1.35 wide** and **0.9–1.1 tall** so it
  sits on the face rather than inside the head.
- Eye lenses at about **+0.10 above the head's centre**, lens fronts at about **0.66 in front of the
  head's centre** (the face is at 0.60).
- Straps and hoods wrap the 1.2 cube. Hair accessories may poke through; keep hoods slightly bigger.
- Filters and canisters hang from the chin, about **0.5–0.7 below the head's centre**, and must not
  go far into the chest (its top is 0.06 below the head's bottom).

**Chest rigs / plate carriers**
- Wrap a **2.0 × 1.6 × 1.0** box plus clothing: inner about **2.2 × 1.6 × 1.25**.
- Pouches on the front face (Z ≈ −0.65).

**Backpacks**
- Sit on the back face of the chest (Z ≈ +0.5 to +0.6 from the chest's centre). Width ≤ 1.8, height ≤ 1.8.
- Rifles are slung diagonally across the back over the pack.

**Belts and holsters**
- Belt around a **2.0 × 0.4 × 1.0** lower torso.
- Pistol holster on the outside of the right thigh. Knife sheath point-down on the left hip.

**Weapons (held in the right hand)**
- The hand is a **1.0 × 0.3 × 1.0** slab. Grips should be about **0.15–0.2 across** so the hand reads as holding it.
- Current in-game lengths (keep them close, so the hold and aim poses still line up):
  - Rifle (R-4): about **3.3** long (stock to muzzle). The grip is 0.8 behind the receiver centre, the muzzle 2.4 in front of the grip.
  - Pistol (P9): about **0.85** long.
  - Bolt rifle (K-91): about **4.6** long, scope centre 0.66 above the grip.
- Mark these points in the model if you can, as named empties or attachments:
  - **Grip** (where the right hand holds)
  - **Muzzle**
  - **Sight** (the aim point on the sight line)
  - **Foregrip** (where the left hand goes)

## Units and export
- Studs, +Y up, −Z forward. One object per material, or name the materials clearly; the game colours by material.
- Keep each model under about **10,000 triangles**, and the watch under 5,000. They're seen at a few studs.
