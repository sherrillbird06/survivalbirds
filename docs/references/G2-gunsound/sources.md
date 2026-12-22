# G2 gun sound: references (2026-12-22)

Video sound was pulled with yt-dlp and the ffmpeg in the rbxt bin folder, then measured (level over
time, energy per band). It was not judged by ear. No sound from any game or video is in our files.

## Real Mosin recording (used in our files)
"Gunshot Sounds" by Tabasco, https://opengameart.org/content/gunshot-sounds
- Took: five real Mosin Nagant shots and clean bolt cycles. The K-91's snap, body, tail, mid and far
  versions and all its bolt sounds are cut from it.
- Its limits: nothing above 9 kHz, almost nothing under 150 Hz, and squashed loud. So the top of the
  snap, the sub, the dry click and the cases are synthesized in assets/audio/build_gun_audio.py.
- Licence: the page says CC0, but the text file in the zip says "Copyright (c) 2009 Vincent Sevedge",
  CC BY 3.0. Credit Vincent Sevedge in the game's credits to be safe.

## Hunt: Showdown sound design notes
https://80.lv/articles/crytek-on-the-sound-design-of-hunt-showdown and
https://blog.playstation.com/?p=221483 (read through a summary)
- Took: shots carry across the map and thin out realistically, so the far version is heard past 1,000
  studs.
- Took: a wide gap between quiet and loud, and heavy, gritty mechanics, so the bolt is prominent.
- Neither page covers indoor against outdoor shots, or layers.

## Tarkov shot clips (measured only)
"All Indoor Gun Sounds", https://www.youtube.com/watch?v=z_pLoltjgnM (Mosin at 9:12), and "Learn All
the Gun Sounds", https://www.youtube.com/watch?v=l9nWXgm1H3M (Mosin at 20:15)
- Took: a quieter click just ahead of the shot, then a dense full-loud block of about 70-100 ms.
- Took: indoors it is down 30 dB by about 0.67 s. The space is in the tail, not in the shot.
- Took: real energy under 60 Hz, which is why the K-91 has its own sub layer.
- The outdoor clip may have speech over parts of it, so its numbers were not used for tuning.

## Looked at, nothing taken
Mosin bolt video, https://www.youtube.com/watch?v=N_XBuIDDoTU: measured only. Two more clips (a Makarov
outdoors, and guns from 100 m) would not download; the Makarov one is needed again for the P9.
