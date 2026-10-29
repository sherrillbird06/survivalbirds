# Backlog

Requested changes parked for a later milestone. Each entry says where it came from and what done looks like.

## Repair minigame (requested after M5)

Replace the plain hold-to-repair on quest interactables (first: the radio tower transmitter in
"Static on the Ridge") with a skill-check repair in the spirit of a generator repair:

- Holding interact fills a repair bar over ~20–30 s; the server owns the progress, so it can't
  be skipped from the client, and it pauses (not resets) when you let go or get hit.
- At random moments a skill check appears: a dial with a needle sweeping past a small target
  zone; press the key while the needle is in the zone. A "great" hit gives a small bonus.
- A miss knocks progress back and makes a loud noise that nearby AI and creatures hear
  (through the same hearing path as gunshots), so a failed check can pull enemies in.
- Data-driven per interactable (duration, check frequency, zone size), so other repairs and
  hacks can reuse it.
