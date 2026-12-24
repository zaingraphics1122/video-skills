---
name: image-to-video
description: Free AI image-to-video - animate a photo into a short cinematic clip with Wan 2.2 on Hugging Face's free shared GPUs, saving MP4s into this project's output folder. Use when the user asks to turn a photo or image into a video, animate a picture, or make an AI video from an image (photo se video).
---

# Image to video (free, Wan 2.2 via Hugging Face)

Project folders: put photos in `E:\ai video editing\input\`, videos land in `E:\ai video editing\output\`.

Run:
```powershell
& "$HOME\video-env\Scripts\python.exe" -I "E:\ai video editing\.claude\skills\image-to-video\scripts\i2v.py" "E:\ai video editing\input\photo.jpg" --prompt "the woman smiles and turns her head, slow camera push-in"
```
- `--all` animates every image in `input\`.
- `--seconds 3.5` (default; up to ~5) `--steps 6` (4 = faster, 8 = better) `--seed 123` to repeat a result.

## Writing the prompt (translate the user's Urdu/English request into English)
Describe motion, not the picture: subject action + camera move + mood.
- "gentle wind moves her hair, she blinks and smiles, slow dolly-in, soft cinematic light"
- "waves crash on the rocks, clouds drift, slow aerial pan right"
- "steam rises from the coffee cup, camera slowly orbits, warm morning light"
One action per clip. For a longer video make several clips and join them with video-toolkit `concat`, then add music/captions/grade with the other video-* skills.

## Facts to tell the user
- Free, but Hugging Face's free GPU quota is limited per day (a few clips); if it says quota exceeded, wait and retry later or tomorrow. The Space may queue or be asleep for a minute.
- The photo is uploaded to the public Hugging Face Space for processing - ask before sending private/personal photos.
- Output (verified 2026-12-24): ~3.5 s, 16 fps, 832x480 (or 480x832 for portrait), ~45 s per clip. For smooth playback run video-ai-enhance `interpolate --fps 30` (or 60) and `upscale` afterwards.
- Only animate images the user has rights to; never make deceptive videos of real people.

## Other route
The Hugging Face connector (account malikzain1609) has Space runs disabled (`gradio=none`). If the user enables Gradio Spaces in huggingface.co/settings/mcp, `dynamic_space` can invoke `zerogpu-aoti/wan2-2-fp8da-aoti-faster` (needs a public image URL) and `mcp-tools/wan-2-2-first-last-frame` (start + end frame).
