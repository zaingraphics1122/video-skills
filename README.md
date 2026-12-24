# Video Skills for Claude Code

A modular, local-first AI video editing toolkit packaged as [Claude Code](https://code.claude.com) skills. Claude reads each skill's `SKILL.md` and drives FFmpeg and Python to do professional editing work on your own computer, with no paid service required.

## Skills

| Skill | What it does |
|---|---|
| `video-studio` | Entry point: plans the pipeline, picks the right skill, environment health check (`doctor.py`) |
| `video-toolkit` | Probe, quality control (EBU R128 loudness, black/frozen frames), export presets (YouTube, Shorts, Reels, TikTok, podcast, ProRes), batch render, concat, contact sheets |
| `video-autocut` | Scene detection, silence / dead-air removal, cut-list rendering, B-roll placement with fades and Ken Burns |
| `video-color` | Colour correction, 8 built-in cinematic LUTs (teal-orange, film, noir, bleach bypass...), custom `.cube` LUTs, shot matching, grain, letterbox, scopes |
| `video-audio` | Voice enhancement presets, noise reduction, two-pass loudness normalization, music ducking, SFX layering |
| `video-captions` | Local Whisper transcription, multilingual subtitles, animated captions (word pop, karaoke, bold, boxed) |
| `video-motion` | Kinetic typography, title cards, lower thirds, transparent ProRes 4444 graphics, progress bars |
| `video-ai-enhance` | Upscale, frame interpolation, slow motion, stabilization, restoration, object tracking, blur and removal |
| `video-formats` | Face-tracked 9:16 reframing, clip extraction, podcast layouts, audiograms, faceless/documentary builds |
| `video-storycraft` | Script analysis, cinematic editing rules, retention analyzer, best-clip finder for Shorts |
| `image-to-video` | Free AI image-to-video (Wan 2.2) on Hugging Face's free shared GPUs |

## Requirements

- Windows 10/11 (macOS/Linux work with path changes)
- [FFmpeg](https://www.gyan.dev/ffmpeg/builds/) full build: `winget install Gyan.FFmpeg`
- Python 3.12: `winget install Python.Python.3.12`
- Microsoft Visual C++ runtime (for Whisper): `winget install Microsoft.VCRedist.2015+.x64`
- Optional: Node.js LTS for Remotion motion graphics

## Install

1. Copy the `video-*` folders from `skills/` into `~/.claude/skills/`. Copy `image-to-video` into your project's `.claude/skills/` (or `~/.claude/skills/` and adjust the project paths in its `SKILL.md`).
2. Create the Python environment:
   ```powershell
   py -3.12 -m venv "$HOME\video-env"
   & "$HOME\video-env\Scripts\python.exe" -m pip install scenedetect "opencv-contrib-python-headless<5" numpy srt pillow faster-whisper pyloudnorm noisereduce soundfile gradio_client
   ```
3. Build the bundled LUTs and download a Whisper model:
   ```powershell
   & "$HOME\video-env\Scripts\python.exe" "$HOME\.claude\skills\video-color\scripts\grade.py" makeluts
   & "$HOME\video-env\Scripts\python.exe" -I "$HOME\.claude\skills\video-captions\scripts\get_model.py" small
   ```
4. Check everything:
   ```powershell
   & "$HOME\video-env\Scripts\python.exe" "$HOME\.claude\skills\video-studio\scripts\doctor.py"
   ```

Then ask Claude in plain language, e.g. *"cut the pauses out of interview.mp4, add pop captions and export it for Shorts"*.

## Notes

- Everything except `image-to-video` runs locally on the CPU; a GPU is not required.
- `image-to-video` uploads the image to a public Hugging Face Space and is limited by Hugging Face's free daily GPU quota.
- Only edit and publish media you have the rights to.

## License

[MIT](LICENSE)
