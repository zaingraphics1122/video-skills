---
name: video-color
description: Professional colour correction and cinematic grading with LUTs - primary correction (levels, white balance, contrast, saturation), bundled .cube looks (teal-orange, warm film, cool night, bleach bypass, vintage fade, moody green, clean contrast, B&W film), custom .cube LUT application with strength, shot matching between cameras, film grain, vignette, letterbox, and scopes/before-after stills for review. Use for any colour grading, LUT, colour correction or "make it look cinematic" request.
---

# Colour correction, grading and LUTs

Run: `& "$HOME\video-env\Scripts\python.exe" "$HOME\.claude\skills\video-color\scripts\grade.py" <cmd> ...`

## Commands
| Command | Purpose |
|---|---|
| `makeluts` | (Re)builds bundled 33-point `.cube` looks into `luts/` |
| `correct IN OUT [--wb auto] [--contrast 1.05 --saturation 1.05 --gamma 1.0 --temp 5600]` | Primary correction pass |
| `apply IN OUT --lut NAME_or_path.cube [--strength 0.85 --grain 6 --vignette --bars 2.39]` | Creative look |
| `match REF IN OUT [--strength 0.8]` | Matches IN's colour to REF (multi-camera, B-roll vs A-roll); saves the LUT too |
| `scopes IN OUT.jpg --t 5` | Image + waveform + vectorscope + histogram |
| `compare BEFORE AFTER OUT.jpg --t 5` | Side-by-side still |

Third-party LUTs (camera log-to-Rec.709 from Sony/Canon/Panasonic/Blackmagic etc.) can be passed as a `.cube` path. Apply the technical log LUT first at strength 1, then the creative look.

## Grading order (always)
1. **Technical**: log/HDR conversion (log LUT, or `zscale=t=linear,tonemap=hable,zscale=t=bt709` for HDR).
2. **Primary correction**: `correct` — fix exposure, white balance, contrast. Check `scopes`: blacks near 0-5 %, highlights below 95-100 %, skin tones on the vectorscope skin line.
3. **Shot matching**: `match` every shot in a scene to a hero shot.
4. **Creative look**: `apply` at 0.5-0.9 strength. Talking heads stay subtle (0.4-0.6) to protect skin.
5. **Finishing**: grain 4-8 for a film feel, vignette, letterbox only if the whole piece uses it.
6. Render `compare` and `scopes` stills and **look at them** (Read the jpg) before reporting the result.

## Look guide
- teal_orange: action, travel, commercial. warm_film: lifestyle, nostalgia, food. cool_night: thriller, tech.
- bleach_bypass: gritty documentary, war, sport. vintage_fade: retro, music video. moody_green: mystery, Fincher-esque.
- clean_contrast: corporate, YouTube talking head. bw_film: interviews, archival, dramatic moments.

Limits: no secondary qualifiers/power windows (masks) in pure FFmpeg; for skin-only or sky-only fixes use DaVinci Resolve, or the Shortyedit connector's `inspect_color_grade` tools.
