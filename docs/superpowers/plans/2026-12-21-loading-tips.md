# Loading Tips Implementation Plan (finish job L1)

**Goal:** Plain "do X to do Y" tips, one per load, a Field Manual page, and a list of other text that breaks the voice.
**Spec:** SHEET: LOADING SCREENS AND FIELD MANUAL; finish-queue Job L1.
**Constraints:** one sentence, no colon or dash, 16 words max (under 12 preferred); no "HINT" heading; 3 text items max on screen.
**Review Focus:** the teleport GUI carries its tip to the next place; a tip arriving before Shared replicates; the manual scrolling on keyboard and gamepad; tips that describe removed features.

- [ ] Hints.spec and tools/check_tips.py for the voice rules; watch them fail.
- [ ] Config/Hints: `GROUPS = { {title, tips} }`, flat `LIST`.
- [ ] Loader and LoadingScreen: one tip, no heading, no logo.
- [ ] MainMenuController: FIELD MANUAL item and scrolling panel.
- [ ] docs/proposals/text-voice.md.
- [ ] check.sh, roblox-reviewer, commit.
