# Sermon slide and video tools

Written by the church's first publishing agent (Grok's bot) on 2026-12-13. They make the
single-slide sermon video: a 1920 by 1080 slide (speaker, title, passage) over audio
levelled to -16 LUFS.

**Assets are rebuilt, not committed.** The logo images, backgrounds and fonts are
binary files and stay out of the repository. On a new machine run
`python3 rebuild_assets.py` beside the scripts: it redraws the logo from
`branding/mark.svg`, the wordmark from the church name in `church.toml`, the four
gradient backgrounds, and copies Liberation Sans as the Selawik stand-in font.
Verified 2026-12-13: rebuilt from scratch and the test slide matched the one in
use.

## 1. Make the slide

    python3 make_slide.py --pastor "Chad Cronin" --title "Jesus, Hope of Nations" --verse "Matthew 12:15-21" --out slide.png

- `--layout bands` (default; the recent videos: title in the top band, passage bottom
  left, speaker bottom right, logo on the right). `--layout stacked` is the older style.
- `--bg green|autumn|teal|/path/to/image.jpg`. A custom image should be a clean
  background with no text or logo; the script adds the dark bands, the text and the logo,
  and crops to 16:9.
- Long titles shrink, then wrap to two lines.
- Needs Pillow, the images `assets/logo_icon.png` and `assets/logo_wordmark.png`, and
  the fonts Selawik Semilight (title and passage) and Liberation Sans (speaker), looked
  for in `fonts/` beside the script first.

## 2. Make the video

    ./make_video.sh AUDIO_FILE slide.png out.mp4

Any audio ffmpeg reads. Two-pass `loudnorm` (I=-16 LUFS, TP=-1.5, LRA=11, linear), H.264
(`-tune stillimage`, 30 fps, crf 19, yuv420p, a keyframe every 10 s), AAC 192k 48 kHz
stereo, `+faststart`. It measures the result and prints it. Settings can be overridden
with `TARGET_I`, `TARGET_TP`, `TARGET_LRA`, `FPS`, `KEYINT_SEC`.

Why 30 fps and a keyframe every 10 s: Spotify for Creators rejects video whose keyframes
are 15 s or more apart, and warns about a low frame rate. A 1 fps file with a keyframe
every 600 s was 51 MB and fine for YouTube, but Spotify rejected it. One file at these
settings works for YouTube, Spotify and Facebook; a 31-minute sermon is about 320 MB.
