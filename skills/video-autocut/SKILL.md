---
name: video-autocut
description: Smart scene detection, automatic cutting, dead-air/silence removal, cut-list (EDL-style JSON) rendering and B-roll selection and placement with fades and Ken Burns moves. Use when asked to find scenes or shots, split footage, auto-cut pauses, tighten a talking head or podcast, assemble a rough cut from timestamps, or lay B-roll over an A-roll.
---

# Scene detection, auto-cut and B-roll

Run: `& "$HOME\video-env\Scripts\python.exe" "$HOME\.claude\skills\video-autocut\scripts\autocut.py" <cmd> ...`

## Commands
| Command | What it does |
|---|---|
| `scenes IN --out DIR [--threshold 27] [--adaptive] [--split]` | PySceneDetect. Writes `scenes.json/csv` plus one thumbnail per scene. `--adaptive` for handheld/fast motion; lower threshold = more cuts. `--split` writes per-scene clips |
| `silence IN OUT [--noise -32dB --min 0.45 --pad 0.12] [--dry-run]` | Removes pauses using silencedetect; writes `OUT.cuts.json` you can edit and re-render. Micro-fades prevent clicks |
| `cutlist IN cuts.json OUT` | Renders any list of `{start,end}` segments in order (rough cut from a transcript or your own selection) |
| `broll MAIN plan.json OUT` | Overlays B-roll clips/images at timestamps, keeps the main audio |

B-roll plan format:
```json
[{"file":"city.mp4","at":5.0,"dur":3.0,"src_in":12.0,"fade":0.25},
 {"file":"photo.jpg","at":14.5,"dur":4.0,"ken_burns":true}]
```

## How to select and place B-roll (editorial rules)
1. Transcribe first (video-captions `transcribe`), then pick B-roll moments from the words: nouns, places, numbers, product mentions, abstract claims that need proof.
2. Cover jump cuts left by `silence` — put B-roll across the cut point, starting ~0.3 s before it.
3. Length 2-5 s per shot; never let B-roll sit over a punchline or an emotional face moment.
4. Match motion direction and colour temperature to the A-roll; grade B-roll with video-color.
5. Use `scenes` on stock reels to find usable shots fast, then read the thumbnails to choose.

## Tuning silence removal
- Noisy room: `--noise -28dB`. Quiet studio: `-38dB`.
- Natural pacing for storytelling: `--min 0.7 --pad 0.2`. Punchy shorts: `--min 0.3 --pad 0.06`.
- Always check `--dry-run` percentage first; >35 % removed usually means the threshold is too high.
- Filler words ("um", "uh") need the word-level transcript: build cuts.json from `words.json` gaps and render with `cutlist`.
