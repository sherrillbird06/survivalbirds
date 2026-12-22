# L2 (fonts) captures

Local builds, Undercroft, Studio. The 3D world rendered plain white in both builds, so the UI is
shot over a flat dark backdrop; the watch face is its SurfaceGui copied to the screen.

- F-1 PASS: f1_cyrillic.jpg.
- F-2 PASS: no hits for the old fonts in src/.
- F-3 PASS (GetFamilyInfoAsync): PT Sans = Regular, Italic, Bold, Bold Italic; Jura = Light,
  Regular, Medium, Semi Bold, Bold.
- F-4 not captured: the loader waits for PT Sans before its first frame (by code only).

## Text sizes raised (owner's yes, 2026-12-21)

The "after" captures now show the sheet's sizes (body 15-16, caps labels 12-13, buttons 16, small
HUD 14). after_details.jpg is the patch-notes panel, now scrolling. Changed layouts not captured:
trader rows, craft rows, hotbar, ammo panel, and Roblox chat's font.
