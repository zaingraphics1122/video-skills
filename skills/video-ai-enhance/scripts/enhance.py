"""Upscaling, frame interpolation, slow motion, stabilization, restoration, object tracking and removal.

  enhance.py upscale in.mp4 out.mp4 [--scale 2 | --height 2160]
  enhance.py interpolate in.mp4 out.mp4 --fps 60                    # motion-compensated (minterpolate)
  enhance.py slowmo in.mp4 out.mp4 --factor 4                        # optical-flow style slow motion
  enhance.py stabilize in.mp4 out.mp4 [--smooth 15]                  # two-pass vid.stab
  enhance.py restore in.mp4 out.mp4 [--denoise 4 --sharpen 0.8 --deflicker]
  enhance.py track in.mp4 track.json --box x,y,w,h [--start 0]       # OpenCV tracker -> per-frame boxes
  enhance.py blurtrack in.mp4 track.json out.mp4 [--mode blur|pixelate|black]   # censor/hide a tracked object
  enhance.py remove in.mp4 out.mp4 --box x,y,w,h [--from 0 --to 5]   # static object/logo/watermark removal (delogo inpaint)
  enhance.py removetrack in.mp4 track.json out.mp4                   # moving-object removal (OpenCV inpaint per frame)
  enhance.py frame in.mp4 out.jpg --t 3.0                            # grab a frame to pick box coordinates
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "video-toolkit" / "scripts"))
from vcommon import ffmpeg, probe, video_stream, fps_of, tool  # noqa: E402

ENC = ["-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p"]


def cmd_upscale(a):
    vs = video_stream(probe(a.input))
    h = a.height or int(vs["height"] * a.scale)
    h -= h % 2
    vf = f"scale=-2:{h}:flags=lanczos+accurate_rnd+full_chroma_int,unsharp=5:5:0.6:5:5:0.0"
    ffmpeg(["-i", a.input, "-vf", vf, *ENC, "-c:a", "copy", a.output])


def cmd_interpolate(a):
    ffmpeg(["-i", a.input, "-vf", f"minterpolate=fps={a.fps}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1",
            *ENC, "-c:a", "copy", a.output])


def cmd_slowmo(a):
    vs = video_stream(probe(a.input))
    fps = fps_of(vs) or 30
    ffmpeg(["-i", a.input, "-vf", f"minterpolate=fps={fps * a.factor:.3f}:mi_mode=mci:mc_mode=aobmc:vsbmc=1,"
            f"setpts={a.factor}*PTS", "-r", f"{fps:.3f}", *ENC, "-an", a.output])


def cmd_stabilize(a):
    trf = Path(a.output).with_suffix(".trf")
    trf_esc = str(trf).replace("\\", "/").replace(":", "\\:")
    ffmpeg(["-i", a.input, "-vf", f"vidstabdetect=shakiness=6:accuracy=15:result='{trf_esc}'", "-f", "null", "-"])
    ffmpeg(["-i", a.input, "-vf", f"vidstabtransform=input='{trf_esc}':smoothing={a.smooth}:zoom=0:optzoom=1,unsharp=5:5:0.6",
            *ENC, "-c:a", "copy", a.output])
    trf.unlink(missing_ok=True)


def cmd_restore(a):
    chain = []
    if a.deflicker:
        chain.append("deflicker=size=5:mode=pm")
    if a.denoise:
        chain.append(f"hqdn3d={a.denoise}:{a.denoise * 0.75}:{a.denoise * 1.5}:{a.denoise * 1.1}")
    if a.sharpen:
        chain.append(f"unsharp=5:5:{a.sharpen}:3:3:0.0")
    ffmpeg(["-i", a.input, "-vf", ",".join(chain) or "null", *ENC, "-c:a", "copy", a.output])


def parse_box(s):
    return tuple(int(v) for v in s.split(","))


def cmd_frame(a):
    ffmpeg(["-ss", str(a.t), "-i", a.input, "-frames:v", "1", a.output])
    vs = video_stream(probe(a.input))
    print(f"frame size {vs['width']}x{vs['height']} — box coordinates are in these pixels")


def make_tracker(cv2):
    for name in ("TrackerCSRT_create", "TrackerKCF_create", "TrackerMIL_create"):
        for mod in (cv2, getattr(cv2, "legacy", None)):
            if mod is not None and hasattr(mod, name):
                return getattr(mod, name)(), name
    sys.exit("no OpenCV tracker available")


def cmd_track(a):
    import cv2
    cap = cv2.VideoCapture(a.input)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    cap.set(cv2.CAP_PROP_POS_MSEC, a.start * 1000)
    ok, frame = cap.read()
    if not ok:
        sys.exit("cannot read video")
    tracker, name = make_tracker(cv2)
    tracker.init(frame, parse_box(a.box))
    idx = int(round(a.start * fps))
    boxes = {idx: list(parse_box(a.box))}
    lost = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        idx += 1
        ok, box = tracker.update(frame)
        if ok:
            boxes[idx] = [int(v) for v in box]
        else:
            lost += 1
            if idx - 1 in boxes:
                boxes[idx] = boxes[idx - 1]
    Path(a.output).write_text(json.dumps({"fps": fps, "tracker": name, "boxes": boxes}))
    print(f"tracked {len(boxes)} frames with {name}; lost on {lost} frames -> {a.output}")


def _frame_pipe(a_in, w, h, fps, out, audio_src):
    reader = subprocess.Popen([tool("ffmpeg"), "-v", "error", "-i", a_in, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                              stdout=subprocess.PIPE)
    writer = subprocess.Popen([tool("ffmpeg"), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
                               "-s", f"{w}x{h}", "-r", f"{fps}", "-i", "-", "-i", audio_src, "-map", "0:v", "-map", "1:a?",
                               *ENC, "-c:a", "copy", out], stdin=subprocess.PIPE)
    return reader, writer


def _process_tracked(a, fn):
    import numpy as np
    vs = video_stream(probe(a.input)); w, h = vs["width"], vs["height"]
    data = json.loads(Path(a.track).read_text(encoding="utf-8-sig"))
    boxes = {int(k): v for k, v in data["boxes"].items()}
    reader, writer = _frame_pipe(a.input, w, h, fps_of(vs) or data["fps"], a.output, a.input)
    i, size = 0, w * h * 3
    while True:
        buf = reader.stdout.read(size)
        if len(buf) < size:
            break
        frame = np.frombuffer(buf, np.uint8).reshape(h, w, 3).copy()
        if i in boxes:
            x, y, bw, bh = boxes[i]
            pad = int(max(bw, bh) * 0.1)
            x0, y0, x1, y1 = max(0, x - pad), max(0, y - pad), min(w, x + bw + pad), min(h, y + bh + pad)
            if x1 > x0 and y1 > y0:
                frame = fn(frame, x0, y0, x1, y1)
        writer.stdin.write(frame.tobytes())
        i += 1
    writer.stdin.close(); writer.wait(); reader.wait()
    print("wrote", a.output)


def cmd_blurtrack(a):
    import cv2

    def fn(f, x0, y0, x1, y1):
        roi = f[y0:y1, x0:x1]
        if a.mode == "pixelate":
            small = cv2.resize(roi, (max(1, (x1 - x0) // 16), max(1, (y1 - y0) // 16)))
            f[y0:y1, x0:x1] = cv2.resize(small, (x1 - x0, y1 - y0), interpolation=cv2.INTER_NEAREST)
        elif a.mode == "black":
            f[y0:y1, x0:x1] = 0
        else:
            k = max(31, ((x1 - x0) // 3) | 1)
            f[y0:y1, x0:x1] = cv2.GaussianBlur(roi, (k, k), 0)
        return f
    _process_tracked(a, fn)


def cmd_removetrack(a):
    import cv2
    import numpy as np

    def fn(f, x0, y0, x1, y1):
        mask = np.zeros(f.shape[:2], np.uint8)
        mask[y0:y1, x0:x1] = 255
        return cv2.inpaint(f, mask, 7, cv2.INPAINT_TELEA)
    _process_tracked(a, fn)


def cmd_remove(a):
    x, y, w, h = parse_box(a.box)
    vs = video_stream(probe(a.input)); W, H = vs["width"], vs["height"]
    # delogo needs a 1px border of real pixels around the box to interpolate from
    x, y = max(1, x), max(1, y)
    w, h = min(w, W - x - 1), min(h, H - y - 1)
    vf = f"delogo=x={x}:y={y}:w={w}:h={h}"
    if a.to is not None:
        vf += f":enable='between(t,{a.from_},{a.to})'"
    ffmpeg(["-i", a.input, "-vf", vf, *ENC, "-c:a", "copy", a.output])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    x = s.add_parser("upscale"); x.add_argument("input"); x.add_argument("output")
    x.add_argument("--scale", type=float, default=2); x.add_argument("--height", type=int); x.set_defaults(f=cmd_upscale)
    x = s.add_parser("interpolate"); x.add_argument("input"); x.add_argument("output"); x.add_argument("--fps", type=float, default=60)
    x.set_defaults(f=cmd_interpolate)
    x = s.add_parser("slowmo"); x.add_argument("input"); x.add_argument("output"); x.add_argument("--factor", type=float, default=4)
    x.set_defaults(f=cmd_slowmo)
    x = s.add_parser("stabilize"); x.add_argument("input"); x.add_argument("output"); x.add_argument("--smooth", type=int, default=15)
    x.set_defaults(f=cmd_stabilize)
    x = s.add_parser("restore"); x.add_argument("input"); x.add_argument("output"); x.add_argument("--denoise", type=float, default=4)
    x.add_argument("--sharpen", type=float, default=0.8); x.add_argument("--deflicker", action="store_true"); x.set_defaults(f=cmd_restore)
    x = s.add_parser("frame"); x.add_argument("input"); x.add_argument("output"); x.add_argument("--t", type=float, default=0)
    x.set_defaults(f=cmd_frame)
    x = s.add_parser("track"); x.add_argument("input"); x.add_argument("output"); x.add_argument("--box", required=True)
    x.add_argument("--start", type=float, default=0); x.set_defaults(f=cmd_track)
    x = s.add_parser("blurtrack"); x.add_argument("input"); x.add_argument("track"); x.add_argument("output")
    x.add_argument("--mode", default="blur", choices=["blur", "pixelate", "black"]); x.set_defaults(f=cmd_blurtrack)
    x = s.add_parser("removetrack"); x.add_argument("input"); x.add_argument("track"); x.add_argument("output")
    x.set_defaults(f=cmd_removetrack)
    x = s.add_parser("remove"); x.add_argument("input"); x.add_argument("output"); x.add_argument("--box", required=True)
    x.add_argument("--from", dest="from_", type=float, default=0); x.add_argument("--to", type=float); x.set_defaults(f=cmd_remove)
    a = p.parse_args(); a.f(a)


if __name__ == "__main__":
    main()
