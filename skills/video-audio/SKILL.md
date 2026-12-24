---
name: video-audio
description: Professional sound design, audio mixing and voice enhancement for video and podcasts - voice cleanup chains (podcast, voiceover, interview, outdoor), spectral noise reduction, two-pass EBU R128 loudness normalization, music ducking under dialogue with sidechain compression, timed sound-effect layering (whooshes, hits, risers), and loudness measurement. Use for any audio fix, mix, mastering, noise, music bed or SFX request on a video or audio file.
---

# Sound design, mixing and voice enhancement

Run: `& "$HOME\video-env\Scripts\python.exe" "$HOME\.claude\skills\video-audio\scripts\audio.py" <cmd> ...`

## Commands
| Command | Purpose |
|---|---|
| `measure IN` | Integrated LUFS, true peak, LRA |
| `enhance IN OUT --preset podcast\|voiceover\|interview\|outdoor --lufs -14` | Highpass, FFT denoise, de-ess, EQ, compression, two-pass loudnorm, limiter. Video stream is copied untouched |
| `denoise IN OUT.wav [--strength 0.8 --stationary]` | Stronger spectral noise reduction (fans, hiss, AC) before `enhance` |
| `duck VIDEO MUSIC OUT [--music-db -18 --duck 8]` | Loops music, ducks it under the voice automatically, masters to target |
| `sfx VIDEO plan.json OUT` | Places SFX: `[{"file":"whoosh.wav","at":3.2,"db":-6}]` |
| `extract IN OUT.wav` | 48 kHz 24-bit WAV for external work |

## Mixing standards
- Dialogue sits at -14 LUFS for YouTube/social, -16 for podcasts, -23 for broadcast; true peak <= -1 dBTP.
- Music bed under speech: about -18 to -24 dB relative to voice; ducking ratio 6-10.
- Fill the stereo field with music/SFX; keep voice mono-centred.
- SFX design for edits: whoosh 0.1-0.2 s *before* a transition, hit/impact *on* the cut, riser ending on the reveal, subtle UI clicks on text pop-ins. Keep SFX -6 to -12 dB under voice.
- Room tone: never leave digital silence between cuts in documentary/podcast work — loop 1-2 s of room tone underneath.
- Order: denoise -> enhance -> edit -> music/SFX -> final loudness check with `measure` (or video-toolkit `qc`).

## Sound sources
No SFX/music library is bundled. Use the user's own licensed files, royalty-free libraries they provide, or generate them via the Shortyedit connector (`generate_sound_effect_job`, `choose_soundtrack`, `add_background_music`) when the user has credits there.
