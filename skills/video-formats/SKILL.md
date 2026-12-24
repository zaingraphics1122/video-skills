---
name: video-formats
description: Format-specific production workflows - YouTube long-form, YouTube Shorts / Instagram Reels / TikTok (face-tracked 9:16 reframing, clip extraction, hooks, captions), podcast and talking-head editing (two-camera layouts, audiograms, dead-air removal), and documentary / faceless video production (Ken Burns image sequences with crossfades over voiceover). Use when the request names a platform or a genre: YouTube video, Shorts, Reels, TikTok, podcast, talking head, interview, documentary, faceless channel, repurposing long video into clips.
---

# Platform and genre workflows

Run: `& "$HOME\video-env\Scripts\python.exe" "$HOME\.claude\skills\video-formats\scripts\formats.py" <cmd> ...`

| Command | Purpose |
|---|---|
| `reframe IN OUT --mode face\|center\|blur` | 16:9 -> 9:16. `face` follows the largest face with a smoothed virtual camera |
| `clip IN OUT --start S --end E` | Frame-accurate excerpt |
| `podcast2 CAMA CAMB OUT --layout split\|stack` | Two-person layout (16:9 split or 9:16 stack) |
| `audiogram AUDIO OUT --image cover.jpg` | Waveform video for audio-only podcasts |
| `faceless plan.json voice.mp3 OUT` | Ken Burns images/clips with crossfades, cut to the voiceover |

Combine with: video-autocut (silence, B-roll), video-captions, video-audio, video-color, video-motion, video-toolkit (`export` + `qc`), video-storycraft (structure, retention).

## YouTube long-form pipeline
1. `transcribe` -> analyse structure with video-storycraft (hook, chapters, payoff).
2. `silence` cut (natural pacing `--min 0.6`), remove retakes from the transcript via `cutlist`.
3. B-roll every 5-15 s over jump cuts; zoom punch-ins (`crop` + scale 110-120 %) on emphasis to vary framing.
4. Grade (`clean_contrast` at 0.5), voice `enhance --preset voiceover`, music `duck`.
5. Lower thirds, chapter title cards, `bold` or `clean` captions.
6. `export --preset youtube-1080` (or 4K) -> `qc --platform youtube`. Write chapter timestamps from the cut.

## Shorts / Reels / TikTok pipeline
1. From long video: transcribe, find 20-60 s self-contained moments with a strong first line (see storycraft "clip selection").
2. `clip` -> `reframe --mode face` -> `silence --min 0.3 --pad 0.06`.
3. Hook in the first 1-2 s: on-screen text title (video-motion `title --style punch`) + the strongest line first.
4. `pop` or `hormozi` captions, pattern interrupt every 2-4 s (zoom, B-roll, SFX).
5. `export --preset shorts|instagram|tiktok` -> `qc --platform shorts`. Keep text out of the top 15 % and bottom 20 %.

## Podcast / talking head
- `audio enhance --preset podcast --lufs -16` first, then `silence --min 0.8 --pad 0.2` (keep conversational rhythm).
- Multi-cam: cut to whoever is speaking; wide shot every 30-60 s; reaction shots for laughs.
- Deliver: full episode (16:9), audio-only MP3 (`export --preset podcast-audio`), 3-5 vertical clips.

## Documentary / faceless
- Script first (storycraft), record or generate voiceover (Shortyedit `generate_voiceover` if the user approves credits).
- Build `plan.json` so each image/clip covers one sentence (3-6 s); use archival photos with Ken Burns, maps, text cards.
- Grade the whole piece with one look (`bleach_bypass`/`warm_film`), add `box` captions, ambient music ducked under VO, room tone.
- Credit every archival/stock source and confirm the user holds the rights.
