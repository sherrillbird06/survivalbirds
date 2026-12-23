# G1 gun feel: references (2026-12-22)

Frames were pulled with yt-dlp and ffmpeg. The watch-video skill's own pipeline couldn't run because
ffmpeg and ffprobe are not on PATH, so frames were cut with the ffmpeg in the rbxt bin folder. Sheets
are 6x4 tiles in time order.

| File | Source | What I took from it | Where it goes |
|---|---|---|---|
| tarkov_ak74_slowmo_sheet.jpg, t_009.jpg, t_011.jpg | "Escape From Tarkov - slow motion Ak 74", https://www.youtube.com/watch?v=dF4XGw8MkmQ | Each shot moves the gun in the hands (it rides up, comes back into the shoulder and rolls a little), while the world barely moves. The muzzle climbs and then drifts back toward the point of aim. Rule: the gun carries the motion, and the camera gets only a small punch. | Layer C hand kick, larger per gun; Layer B view punch kept small; aim recoil recovery |
| tarkov_pm_showcase_sheet.jpg | "Escape From Tarkov Weapons Showcase - PM (Makarov Pistol)", https://www.youtube.com/watch?v=IM-2N9YkT-w | A pistol held out in front snaps up hard on each shot and comes back fast. The aimed view stays readable between shots. Rule: a pistol kick is sharp, short and mostly muzzle-up. | P9 kick 10 degrees, settled by 0.12 s |
| mosin_slowmo_sheet.jpg, t_012.jpg, t_013.jpg | "Shooting the Mosin Nagant in slow motion", https://www.youtube.com/watch?v=6EkzzoVHLus | The whole upper body takes the shot: head and shoulder pushed back, the muzzle rises, then a slow settle of about half a second. Rule: the K-91 kicks far more, and much slower, than the R-4. | K-91 kick 12 degrees, back 0.14 studs, settled by about 0.3 s; largest view punch |
| makarov_range_sheet.jpg | "Makarov 9X18", https://www.youtube.com/watch?v=0bGJL6mcg7w | Two-handed stance with arms out. Small muzzle flip, and the arms soak it up and return. Rule: the pistol's kick lives in the wrists and arms, not the body. | P9 hand kick pivots at the grip |
| (transcript) | "Recoil & Ergonomics Explained! - Escape From Tarkov Beginners Guide!", https://www.youtube.com/watch?v=9G1Qinv6XSo | Vertical recoil is what matters, and horizontal is small. A full-auto burst jumps, then pulls back down toward the aim. Ergonomics and weight decide how fast you aim down sights and how much stamina aiming drains; at zero stamina the gun waves around. Crouching and going prone cut recoil. | Aim recoil heavier and vertical; ADS time per gun; breathing sway that grows as stamina falls |
| (article) | The Astronauts (Witchfire), "Making gun come to life", https://www.theastronauts.com/2019/03/making-gun-come-to-life/ | Feel is a stack of separate layers: hands, weapon, a small camera kick, aim recoil you re-acquire, flash, smoke, impacts. Horizontal kick resets faster than vertical. | Separate layers A, B and C; horizontal punch settles faster than vertical |
| (notes PDF) | Mattson, "A Second Shot", GDC 2024, https://media.gdcvault.com/gdc2024/Slides/GDC+slide+presentations/Mattson_Derek_ASecondShot_Notes.pdf | "Reticle is king", but the multi-probe system favours the shooter and the talk says it may not suit competitive multiplayer. Weapon feel is mostly hit reactions. | AFTERGROWTH is PvP, so the 23-stud muzzle check stops shots the gun can't make, instead of granting extra hits |

Rejected: "Slow Mo AK74u" (9N_XSXYOSlE) is another game's inspect animation; "AKS74U full auto (Slow
motion)" (44nXsJ4yty4) is a Lego model; the "Makarov" slow-motion clip (R-TBg-g9mNI) is a CO2 air
pistol. Two other AKS-74U clips were unavailable.
