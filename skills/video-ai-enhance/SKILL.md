---
name: video-ai-enhance
description: Video enhancement, upscaling, frame interpolation, slow motion, stabilization, restoration (denoise, sharpen, deflicker), motion tracking, tracked blur/pixelate (faces, plates), and object or watermark removal (static delogo or tracked inpainting); plus routing to cloud AI video generation (text-to-video, image-to-video, AI upscaling, segmentation) through the Shortyedit connector. Use for upscale, 60fps, slow-mo, shaky footage, old/noisy footage, tracking, removing objects, or generating AI video shots from text or images.
---

# AI video generation and enhancement

## Local tools
Run: `& "$HOME\video-env\Scripts\python.exe" "$HOME\.claude\skills\video-ai-enhance\scripts\enhance.py" <cmd> ...`

| Command | Purpose |
|---|---|
| `upscale IN OUT [--scale 2 \| --height 2160]` | Lanczos upscale + sharpening (classical, not generative) |
| `interpolate IN OUT --fps 60` | Motion-compensated frame interpolation |
| `slowmo IN OUT --factor 4` | Synthesised slow motion (drops audio) |
| `stabilize IN OUT [--smooth 15]` | Two-pass vid.stab |
| `restore IN OUT [--denoise 4 --sharpen 0.8 --deflicker]` | Clean noisy/old footage |
| `frame IN OUT.jpg --t 3` | Grab a frame; look at it to choose box coordinates |
| `track IN track.json --box x,y,w,h --start 0` | OpenCV tracker (CSRT/KCF/MIL, best available) |
| `blurtrack IN track.json OUT --mode blur\|pixelate\|black` | Hide a tracked face/plate/logo |
| `remove IN OUT --box x,y,w,h [--from --to]` | Static logo/object removal (delogo) |
| `removetrack IN track.json OUT` | Moving-object removal by per-frame inpainting (works for small objects on simple backgrounds) |

Workflow for tracking: `frame` -> read the image -> pick the box -> `track` -> check `lost` frames count -> `blurtrack`/`removetrack` -> grab a frame mid-shot to confirm.

## Honest limits on this machine (Intel HD 620, no CUDA)
- Upscaling here is classical. Generative upscalers (Real-ESRGAN, Topaz) need a GPU; Real-ESRGAN ncnn-vulkan *can* run on Intel iGPUs slowly if the user wants to install it.
- `minterpolate` is CPU-heavy (~1-3 fps at 1080p) and can warp on fast motion; RIFE gives cleaner results but needs a GPU.
- `removetrack` uses classical inpainting, not generative fill; large objects on detailed backgrounds will smear. For those, use the cloud route below or DaVinci Resolve/After Effects.
- Local text-to-video / image-to-video models are not practical on this hardware.

## Cloud AI generation (Shortyedit connector — already connected)
Use these MCP tools for generative work. **Every generation costs Shorty credits; the account currently has 0 credits.** Check `account_status`, quote the cost, and get the user's approval before any paid call. Ask before uploading local media.
- Text-to-video / shot generation: `generate_video_shot`, `generate_keyframe_shot`
- Image-to-video: `animate_photo`; images: `generate_image`
- Enhancement: `upscale_video`, `optical_flow_slow_motion`, `stabilize_footage`, `reduce_noise`
- Tracking/segmentation: `track_object`, `track_planar_surface`, `segment_video`, `segment_frame`
- Voice/music/SFX: `generate_voiceover`, `generate_sound_effect_job`, `choose_soundtrack`
Follow that connector's own rules (projects, quotes, approvals) — read `list_skills` there before a full edit.

## Prompting AI video shots (text-to-video / image-to-video)
Describe: subject + action, camera move (slow dolly in, orbit, handheld), lens (35 mm, shallow depth of field), lighting (golden hour, neon rim light), style, duration. One action per shot; generate 4-6 s shots and cut them together rather than one long shot.
