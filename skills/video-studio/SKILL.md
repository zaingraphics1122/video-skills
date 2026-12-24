---
name: video-studio
description: Entry point and router for the local AI-assisted video editing environment. Use at the start of any end-to-end video project (commercial, cinematic, documentary, YouTube, Shorts/Reels/TikTok, podcast, faceless, motion graphics, automated production) to plan the pipeline and pick the right video-* skills, check the environment, and run a full edit from raw footage to a QC-passed export.
---

# Video studio — pipeline router

## Environment check (run once per session before heavy work)
```powershell
& "$HOME\video-env\Scripts\python.exe" "$HOME\.claude\skills\video-studio\scripts\doctor.py"
```

## Capability map
| Need | Skill |
|---|---|
| Probe, QC, export presets, batch render, FFmpeg/Python automation | video-toolkit |
| Scene detection, auto-cut, silence removal, rough cut from timestamps, B-roll placement | video-autocut |
| Colour correction, grading, LUTs, shot matching | video-color |
| Voice enhancement, noise reduction, mixing, music ducking, SFX, loudness | video-audio |
| Transcription, subtitles, translation, animated captions | video-captions |
| Titles, lower thirds, kinetic typography, overlays, Remotion | video-motion |
| Upscale, interpolation, slow-mo, stabilise, restore, tracking, object removal, AI generation (cloud) | video-ai-enhance |
| YouTube, Shorts/Reels/TikTok, podcast, documentary/faceless workflows, 9:16 reframe | video-formats |
| Script analysis, story structure, cinematic technique, retention analysis, clip picking | video-storycraft |

## Standard pipeline
1. **Ingest**: `vt.py probe` every file; `vt.py sheet` to look at footage.
2. **Story**: `captions.py transcribe` -> `retention.py analyze/candidates` -> edit plan (video-storycraft). Show the plan to the user.
3. **Assemble**: `autocut.py silence/cutlist`, `formats.py clip/reframe`, `vt.py concat`.
4. **Picture**: B-roll (`autocut.py broll`), enhance/stabilise, grade (`grade.py correct` -> `match` -> `apply`).
5. **Sound**: `audio.py denoise/enhance` -> `duck` music -> `sfx`.
6. **Graphics**: `motion.py` titles/lower thirds/kinetic type, `captions.py style` + `burn`.
7. **Deliver**: `vt.py export --preset ...` -> `vt.py qc --platform ...` -> look at frames before reporting.

## Ground rules
- Never modify or overwrite source footage; write new files next to it or in an `out/` folder.
- Ask before uploading local media to any cloud service, and before any credit-billed call (Shortyedit connector).
- Verify visually (frames/contact sheets) and numerically (`qc`) before claiming an edit is finished.
- Respect licences: only use music, stock, fonts and footage the user has rights to.
