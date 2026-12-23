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
- Its AKS-74U: strongest at 150-400 Hz, with more top than the Mosin. The R-4 follows that balance.
- The outdoor clip may have speech over parts of it, so its numbers were not used for tuning.

## The Free Firearm Sound Library (used in our files)
https://opengameart.org/content/the-free-firearm-sound-library, by Ben Jaszczak, Brian Nelson, Kevin
Heras and Matthew Nanney. Licence: CC0, no credit needed.
- Took: two near and two mid-distance shots of a real .380 Bersa. No free recording of a Makarov shot
  was found. .380 is the nearest round to 9x18, and both are small blowback pistols, so it is the
  P9's report, raised a little in pitch and with the low end held back.
- Took: four near and two mid-distance shots of a real AK-47. They sit under the R-4's report, sped
  up, and make its tail, mid and far versions. Each scrap gun is its parent gun's shot, rung through a pipe.
- Measured only: the library's real .45 (a 1911), to keep the P9 away from it. Energy centre: .45
  about 670 Hz, P9 830-940 Hz, R-4 560-570 Hz, K-91 350-400 Hz.

## Freesound (used in our files, from the site's own preview files)
- https://freesound.org/people/duesto/sounds/157900/ "AK-74U". CC BY 3.0: **credit duesto**. Its
  description says an AK-74 on a firing range. Took: the one shot, clipped in the recording. It is
  the R-4's report. No free AKS-74U shot was found; this is the same round from a longer barrel.
- https://freesound.org/people/dwightsabeast/sounds/543597/ "AK 47 Action Rack 4". CC BY 3.0: **credit
  dwightsabeast**. Took: the R-4's bolt and carrier, and the catch in its magazine sounds.
- https://freesound.org/people/KeshaFilm/sounds/711328/ "PM Reloading". CC0. Took: the P9's slide and
  magazine. Slowed down, it is also the body of the R-4's magazine: no free AK magazine was found.
- https://freesound.org/people/coolabc/sounds/578596/ "Makarov Reload". CC0. Measured only.
- Passed over: a "Makarov dry shot" (CC BY-NC, no commercial use), an AKS-74U magazine clip taken from
  a YouTube video, and an "AK-74M" shot that is computer-made.

## Looked at, nothing taken
Mosin bolt video, https://www.youtube.com/watch?v=N_XBuIDDoTU: measured only. Two more clips (a Makarov
outdoors, and guns from 100 m) would not download.
