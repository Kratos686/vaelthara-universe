# The Awakening of Vælthara

An original 35-second dark-fantasy comic trailer, rendered at 1280 × 720 and
24 fps. Its hand-built scenes use a sepia ink-wash treatment, textured paper,
layered landscapes, silhouettes, and original fight choreography. It uses a
licensed external music track and contains no narration. The final five seconds
are a black comic-release promotion card.

The story moves from a peaceful ancient city, through a celestial invasion and
the defeat of its defenders, to an ancient eye, a final decision, and the
partial awakening of a buried giant. The giant's chained arms, armored torso,
and separated lower-body silhouette emerge against the city; the final image
keeps its actions a mystery.

The visual language is an original homage to illustrated ink-wash fantasy.
It does not reproduce the reference video's characters, frames, or choreography.

## Music

The trailer uses “Epic Games” by Ahjay Stelino, downloaded from
[Mixkit](https://mixkit.co/free-stock-music/mood/dark/) under the
[Mixkit Stock Music Free License](https://mixkit.co/license/#musicFree).
Mixkit describes its music license as permitting use in personal and commercial
projects without attribution. To render the trailer from source, obtain the
track from Mixkit under its current license and place it at
`audio/epic_games_mixkit.mp3`. The standalone MP3 is intentionally not included
in this repository; the rendered trailer contains the licensed score as part
of the finished audiovisual project.

## Render on Windows

The renderer uses Python with Pillow, NumPy, OpenCV, and imageio-ffmpeg:

```powershell
python -m pip install pillow numpy opencv-python imageio-ffmpeg
python render_trailer.py
```

The script trims and fades the licensed score to 35 seconds, then builds
`the_awakening_of_vaelthara.mp4` with H.264 video and AAC audio.
