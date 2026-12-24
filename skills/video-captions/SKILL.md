---
name: video-captions
description: Automatic subtitles and multilingual captions with local Whisper (faster-whisper, word-level timestamps), translation of subtitle files, and animated kinetic caption styles (word-by-word pop highlight, karaoke sweep, bold YouTube, boxed documentary, clean broadcast) as ASS files, burned-in or as soft subtitle tracks. Use for transcription, subtitles, SRT/ASS, captions for Shorts/Reels/TikTok, kinetic typography captions or translating captions into other languages.
---

# Subtitles, multilingual captions and animated captions

Run: `& "$HOME\video-env\Scripts\python.exe" "$HOME\.claude\skills\video-captions\scripts\captions.py" <cmd> ...`

## Commands
| Command | Purpose |
|---|---|
| `transcribe IN --out BASE [--model small] [--lang en] [--translate]` | Writes `BASE.srt`, `BASE.words.json` (word timings), `BASE.txt`. CPU int8. Uses a local model from `get_model.py` when present |
| `style BASE.words.json OUT.ass --preset pop --w 1080 --h 1920 --words 3` | Animated word-timed captions |
| `srt2ass IN.srt OUT.ass --preset clean --w 1920 --h 1080` | Style any SRT (including translated ones) |
| `burn IN SUBS.ass OUT` | Hard-burn captions (libass) |
| `soft IN SUBS.srt OUT.mp4 --lang spa` | Selectable subtitle track |

Presets: `clean`, `bold`, `pop` (word pop + yellow active word), `karaoke`, `box`, `hormozi`.

## Getting models
Models are not bundled. Download once with the resumable downloader (the Hugging Face hub client stalls on this machine):
`& "$HOME\video-env\Scripts\python.exe" -I "$HOME\.claude\skills\video-captions\scripts\get_model.py" small`
Saved under `~/video-env/models/faster-whisper-<name>`; `transcribe --model <name>` uses it automatically. Measured link speed here was ~0.13 MB/s, so `small` (~480 MB) takes about an hour: run it in the background. `tiny` (~75 MB) is installed for quick drafts.

## Model choice on this PC (CPU only, 16 GB RAM)
- `base`: fast drafts. `small`: default, good English. `medium`: better accents/other languages, ~3x slower.
- `large-v3`: best quality, very slow on CPU — use only for short clips or when accuracy matters most.

## Multilingual workflow
1. `transcribe` in the source language (auto-detected or `--lang`).
2. To English: `--translate` (Whisper does it directly).
3. To any other language: read `BASE.srt`, translate each cue's text yourself, keep numbering and timestamps identical, save as `BASE.<lang>.srt`. Keep lines <= 42 chars (16:9) or <= 25 chars (9:16), max 2 lines; reflow long cues.
4. `srt2ass` + `burn` for hard subs, or `soft` for one track per language.
5. Fonts: non-Latin scripts (Arabic, Urdu, Hindi, CJK) need a font with those glyphs installed; pass its folder with `--fontsdir` and edit the `Fontname` in the ASS header (e.g. "Noto Naskh Arabic", "Noto Sans Devanagari").

## Caption rules for retention
- Short-form: 1-3 words per card, centre-lower third (preset handles the safe zone), active-word highlight.
- Long-form YouTube: full sentences, `clean` or `bold`, 2 lines max.
- Always proofread the transcript for names, brands and numbers before styling — Whisper mishears proper nouns.
- Render a still at a caption moment and look at it before delivering.
