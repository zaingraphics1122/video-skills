---
name: video-motion
description: Motion graphics, animation and kinetic typography for video - animated title cards (cinematic, punch, typewriter), lower thirds with accent bars, kinetic typography sequences from a JSON spec (slam, pop, slide, spin, blur, typewriter), transparent ProRes 4444 graphics for overlaying, compositing graphics onto footage, and retention progress bars; plus a Remotion (React) path for complex code-driven animation. Use for titles, lower thirds, animated text, intros, kinetic type, overlays or any motion-graphics request.
---

# Motion graphics and kinetic typography

Run: `& "$HOME\video-env\Scripts\python.exe" "$HOME\.claude\skills\video-motion\scripts\motion.py" <cmd> ...`

## Commands (libass + FFmpeg, fully local)
| Command | Purpose |
|---|---|
| `kinetic spec.json OUT [--w --h --alpha]` | Kinetic typography sequence (see spec in the script docstring) |
| `lowerthird "Name" "Role" OUT [--accent 00A5FF --dur 5 --alpha]` | Animated name strap |
| `title "TEXT" OUT [--sub ... --style cinematic\|punch\|typewriter --dur 4 --alpha]` | Title card |
| `overlay BASE GFX OUT --at 3.0` | Composite an alpha graphic at a time |
| `progress IN OUT [--color 00A5FF]` | Bottom progress bar (retention device for long Shorts/tutorials) |

`--alpha` writes ProRes 4444 with transparency (`.mov`) — use it for anything to be overlaid. Each render also keeps the `.ass` file, so text/timing can be edited and re-rendered.

For vertical output pass `--w 1080 --h 1920`.

## Kinetic typography craft
- Cut text to the beat or the voice: each card's `at` = the word's start time from video-captions `words.json`.
- 1-3 words per card, 120-220 px on 1080p. One emphasis colour, everything else white.
- Vary animation by meaning: `slam` for impact words, `slide_up` for continuation, `typewriter` for data/quotes, `blur_in` for reveals.
- Hold the final card 0.5-1 s longer than the rest.

## Advanced: Remotion (React-based motion graphics)
Node.js LTS is installed. For complex animation (charts, 3D-ish layouts, logo animations, data-driven templates):
```powershell
npx create-video@latest my-motion --template blank
cd my-motion; npm run dev      # Remotion Studio preview
npx remotion render src/index.ts MyComp out.mp4
```
This downloads Remotion from npm on first use (ask the user first). Remotion's licence is free for individuals and small teams; larger companies need a company licence — mention it for commercial work.

## Fonts
Default fonts are Arial Black/Arial/Consolas (Windows built-ins). For brand fonts, install the font in Windows (or pass a fonts folder) and edit the `Fontname` in the generated `.ass`.
