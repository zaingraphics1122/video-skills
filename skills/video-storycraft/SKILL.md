---
name: video-storycraft
description: Editorial judgement for professional and cinematic video editing - script analysis and story structure, cinematic cutting technique (J/L cuts, match cuts, pacing, rhythm, shot variety), audience retention optimization with a transcript-based pacing/hook/dead-air analyzer, and selection of the best short-form clip candidates from long videos. Use when planning an edit, reviewing a script or rough cut, improving watch time or retention, choosing clips, or making an edit feel cinematic.
---

# Story, cinematic editing and retention

Analyzer: `& "$HOME\video-env\Scripts\python.exe" "$HOME\.claude\skills\video-storycraft\scripts\retention.py" <cmd> ...`
- `analyze BASE.words.json [--scenes scenes.json] --format short|long [--out report.json]` — hook check, WPM per 15 s, long pauses, fillers, cuts/min, static stretches, flags.
- `candidates BASE.words.json --min 20 --max 60 --top 8` — best self-contained clip windows for Shorts/Reels.
Inputs come from video-captions `transcribe` and video-autocut `scenes`.

## 1. Script analysis (before cutting)
Read the transcript/script and write a one-page edit plan:
- **Logline**: what the viewer gets, in one sentence.
- **Structure**: Hook (promise) -> Context (why it matters) -> Rising sections (each opens a loop and pays off the previous one) -> Climax/payoff -> CTA. Documentary: setup -> conflict -> turning point -> resolution.
- **Cut list**: tangents, repetitions, weak openers ("so, today I want to..."), retakes. Mark each with timestamps.
- **Visual plan**: per section, A-roll vs B-roll vs graphics; where emphasis/zoom/SFX land.

## 2. Cinematic editing technique
- Cut on action and on the eye-trace; cut *before* the viewer is ready to leave a shot.
- J-cuts (audio leads) into new scenes, L-cuts (audio trails) out of dialogue — makes conversation feel natural.
- Match cuts on shape/motion/colour for transitions instead of effects; save dissolves for time passing.
- Shot variety: wide to establish, medium to explain, close-up for emotion; do not cut between two similar framings (jump cut) unless it is a stylistic choice.
- Rhythm: vary shot length; speed up before a climax, hold after it. Cut music on downbeats.
- Silence is a tool: a beat of no music before a reveal hits harder.
- Colour and sound carry mood as much as the picture: plan grade (video-color) and sound design (video-audio) per act.

## 3. Retention optimization
- Hook: first 1-2 s (short) / 15-30 s (long) must state the payoff or open a curiosity loop; show the most striking visual first.
- Visual change every 2-4 s on short-form, 5-10 s on long-form (cut, zoom, B-roll, text, graphic).
- Open loops: tease what's coming ("the third one surprised me") before each section.
- Remove every pause > 0.5 s on short-form; tighten to natural rhythm on long-form.
- Re-hook at 30-40 % and before the last section (drop-off points).
- Captions always on for social; progress bar for tutorials/long Shorts (video-motion `progress`).
- End on payoff then CTA immediately; no long outros. Short-form loops: last line should flow into the first.

## 4. Process
1. transcribe -> 2. analyze/candidates -> 3. write the edit plan and show it to the user -> 4. execute with the other video-* skills -> 5. re-run `analyze` on the cut and fix remaining flags -> 6. QC and export.
