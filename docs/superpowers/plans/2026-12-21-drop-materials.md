# Drop crafting materials (job W3) Implementation Plan

> **For agentic workers:** executed inline (owner's instruction: do W3 in this session, then stop).

**Goal:** A player can put crafting materials on the ground for others; the server refuses everything else.

**Architecture:** Nothing in the game lets a player drop an item today: X in the pack destroys it, and
public drops come only from deaths. So this adds one remote (`DropItem`), one pure rule
(`Util/DropRules`) and one handler in LootService that reuses the public drops and `LootPickup`.

**Tech Stack:** Luau strict, Spec.T specs run in Studio Edit.

**Spec:** finish-queue.md, Job W3; CLAUDE.md "Raids, death and progression".

## Global Constraints

- An allowlist: kind `Material` AND an input of some recipe in Config/Crafting. A new kind of item
  (schematics don't exist yet) is refused until somebody allows it.
- Death, combat-log and rogue drops don't go through the rule: unchanged.
- Trades between players follow the same allowlist (Task 3). NPC traders and scrip are unchanged.
- Tips, fonts and touch files belong to other sessions: not touched.

## Review Focus

- A bad payload (nil, number, table, empty, 65+ characters): rejected before any lookup.
- An instance id the player doesn't own, or one in the stash: nothing happens.
- A dead player dropping or picking up: refused, so a corpse can't save loot from the death drop.
- The same drop fired twice: the item leaves the pack before it lands, so it can't be doubled.
- Issued or worn items: refused whatever their kind.

### Task 1: the rule

**Files:** Create `src/shared/Util/DropRules.luau`; Test `src/server/Tests/DropRules.spec.luau`

**Interfaces:** Produces `DropRules.isDroppable(template: Items.ItemTemplate?): boolean`,
`DropRules.refusal(item: { itemId: string, issued: boolean? }, worn: boolean): string?`,
`DropRules.request(payload: unknown): string?`

- [x] Spec for every item class, watched failing
- [x] The module, spec green

### Task 2: the drop

**Files:** Modify `src/shared/Net/init.luau` (`DropItem`, rate 2, burst 4, payload = instance id),
`src/server/Services/LootService.luau` (`onDropItem`; `onPickup` needs a living player),
`src/client/Controllers/InventoryController/{init,Panel}.luau` (X is DROP on a droppable stack)

- [x] Handler: alive, owned, `refusal`, remove from the pack, `dropPublic` at the feet
- [x] check.sh, all specs, then a playtest firing the real remotes for each class
- [x] roblox-reviewer, commit

### Task 3: trades between players (owner, 2026-12-22: "we should only be able to trade materials", between players)

**Files:** Modify `src/shared/Util/DropRules.luau`, `src/server/Services/TradeService.luau`,
`src/client/Controllers/TradeController.luau`; Test `src/server/Tests/DropRules.spec.luau`

**Interfaces:** Produces `DropRules.tradeRefusal(item: { itemId: string, issued: boolean? }, worn: boolean): string?`

- [x] Spec: a trade takes exactly what a drop takes, watched failing
- [x] `Offer` refuses anything else with a reason, and the swap checks every line again
- [x] The trade window lists only what can be offered
- [x] check.sh, all specs, a two-player test, roblox-reviewer, commit

NPC traders and scrip on the table are unchanged.
