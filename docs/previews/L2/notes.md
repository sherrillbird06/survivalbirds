# L2 (fonts) captures

Local builds, Undercroft, Studio. The 3D world rendered plain white in both builds, so the UI is
shot over a flat dark backdrop; the watch face is its SurfaceGui copied to the screen.

- F-1 PASS: f1_cyrillic.jpg.
- F-2 PASS: no hits for the old fonts in src/.
- F-3 PASS (GetFamilyInfoAsync): PT Sans = Regular, Italic, Bold, Bold Italic; Jura = Light,
  Regular, Medium, Semi Bold, Bold.
- F-4 not captured: the loader waits for PT Sans before its first frame (by code only).
