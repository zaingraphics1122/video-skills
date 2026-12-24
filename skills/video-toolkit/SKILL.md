---
name: video-toolkit
description: Core local video engine (FFmpeg + Python) for probing media, quality control, export presets for YouTube/Shorts/Reels/TikTok/podcast/ProRes, batch rendering of whole folders, concatenation and contact sheets. Use for any FFmpeg automation, Python video processing, batch editing, automated rendering, export optimization or video QC task, and as the base layer for the other video-* skills.
---

# Video toolkit (FFmpeg automation, batch render, QC, export)

Foundation of the video-editing environment. Every other `video-*` skill imports `scripts/vcommon.py`.

## Environment
- FFmpeg full build (Gyan, winget `Gyan.FFmpeg`): includes libx264/x265, libass, vidstab, zscale, lut3d, loudnorm, rubberband.
- Python venv: `$HOME\video-env` — always run scripts with it:
  `& "$HOME\video-env\Scripts\python.exe" "$HOME\.claude\skills\video-toolkit\scripts\vt.py" <cmd> ...`
- Python packages in the venv: scenedetect, opencv-contrib-python-headless 4.x (pinned <5: OpenCV 5 dropped Haar face detection; do **not** `pip install opencv-python`, it would shadow contrib), numpy, srt, pillow, faster-whisper, pyloudnorm, noisereduce, soundfile.
- Health check: `& "$HOME\video-env\Scripts\python.exe" "$HOME\.claude\skills\video-studio\scripts\doctor.py"`
- `drawtext` needs an explicit `fontfile='C\:/Windows/Fonts/arial.ttf'` (this build has no fontconfig file); libass (`ass`/`subtitles`) finds Windows fonts on its own.
- Hardware: CPU-only rendering (Intel iGPU). `-c:v h264_qsv` may work for fast drafts; use libx264 for finals.

## Commands (`scripts/vt.py`)
| Command | Purpose |
|---|---|
| `probe IN` | JSON: codec, resolution, fps, pix_fmt, colour tags, audio |
| `qc IN --platform youtube\|shorts\|tiktok\|instagram\|podcast\|broadcast` | Loudness (EBU R128 integrated, LRA, true peak), black frames, frozen frames, aspect, pix_fmt. Prints `issues` and `pass` |
| `export IN OUT --preset P [--vf FILTERS] [--no-normalize]` | Delivery encode with loudness normalization |
| `batch "GLOB" OUTDIR --preset P --jobs N` | Same over many files; skips existing outputs unless `--overwrite` |
| `concat A B C -o OUT [--size 1920x1080 --fps 30]` | Conform + join clips (each needs an audio stream) |
| `sheet IN OUT.jpg` | Contact sheet to review a video visually (read the jpg with the Read tool) |

Presets: `youtube-4k, youtube-1080, shorts, instagram, tiktok, web-small, hevc-archive, prores-hq, podcast-audio`.

## Workflow rules
1. `probe` every source first; note fps, VFR, colour space (HDR footage needs `zscale` tonemapping before grading).
2. Never overwrite source media. Write to a new output path.
3. Work in an intermediate (`prores-hq` or CRF 12-16) when a clip passes through several stages; encode delivery once at the end.
4. Finish every delivery with `qc` for its platform and fix any reported issue before handing over.
5. Visually verify with `sheet` (or `ffmpeg -ss T -frames:v 1 frame.jpg`) and read the image — do not claim a look you have not seen.

## Delivery targets
- YouTube: 16:9, H.264 high, yuv420p, -14 LUFS, TP -1 dBTP, 1080p CRF 18 / 4K CRF 17.
- Shorts/Reels/TikTok: 1080x1920, 30 or 60 fps, -14 LUFS, keep text in safe zone (top 15% and bottom 20% hold UI).
- Podcast audio: -16 LUFS stereo (-19 mono), MP3 192k.
- Broadcast: -23 LUFS (EBU R128).

Related skills: video-autocut, video-color, video-audio, video-captions, video-motion, video-formats, video-ai-enhance, video-storycraft.
