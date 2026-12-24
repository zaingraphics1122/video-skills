"""Format-specific builders: vertical reframe with face tracking, clip extraction, podcast layouts, faceless/documentary slideshows.

  formats.py reframe in.mp4 out.mp4 [--mode face|center|blur] [--w 1080 --h 1920]
  formats.py clip in.mp4 out.mp4 --start 62.5 --end 118.0            # frame-accurate excerpt
  formats.py podcast2 camA.mp4 camB.mp4 out.mp4 [--layout split|stack]  # two-person podcast layout
  formats.py audiogram audio.mp3 out.mp4 --image cover.jpg [--w 1080 --h 1080]
  formats.py faceless plan.json voice.mp3 out.mp4 [--w 1920 --h 1080]  # Ken Burns doc/faceless build
     plan.json: [{"file":"img1.jpg","dur":5},{"file":"clip.mp4","dur":4,"src_in":10}]
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "video-toolkit" / "scripts"))
from vcommon import ffmpeg, probe, video_stream, fps_of, tool, duration  # noqa: E402

ENC = ["-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p"]


def face_path(path, sample_every=0.5):
    """Return smoothed list of (t, cx) horizontal face centres, using OpenCV's bundled Haar cascade."""
    import cv2
    import numpy as np
    casc = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    step = max(1, int(fps * sample_every))
    w = cap.get(cv2.CAP_PROP_FRAME_WIDTH)
    pts, i, last = [], 0, w / 2
    while True:
        ok = cap.grab()
        if not ok:
            break
        if i % step == 0:
            _, frame = cap.retrieve()
            g = cv2.cvtColor(cv2.resize(frame, None, fx=0.5, fy=0.5), cv2.COLOR_BGR2GRAY)
            faces = casc.detectMultiScale(g, 1.1, 5, minSize=(40, 40))
            if len(faces):
                x, y, fw, fh = max(faces, key=lambda f: f[2] * f[3])
                last = (x + fw / 2) * 2
            pts.append((i / fps, last))
        i += 1
    if not pts:
        return [(0, w / 2)]
    xs = np.array([p[1] for p in pts])
    k = 5  # moving-average smoothing so the virtual camera does not jitter
    xs = np.convolve(np.pad(xs, (k, k), mode="edge"), np.ones(2 * k + 1) / (2 * k + 1), mode="valid")
    return [(pts[j][0], float(xs[j])) for j in range(len(pts))]


def cmd_reframe(a):
    vs = video_stream(probe(a.input)); W, H = vs["width"], vs["height"]
    cw = int(H * a.w / a.h) // 2 * 2
    if a.mode == "blur":
        fc = (f"[0:v]split[a][b];[a]scale={a.w}:{a.h}:force_original_aspect_ratio=increase,crop={a.w}:{a.h},boxblur=30:5[bg];"
              f"[b]scale={a.w}:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2[v]")
    elif a.mode == "center" or cw >= W:
        fc = f"[0:v]crop={min(cw, W)}:{H},scale={a.w}:{a.h}[v]"
    else:
        import numpy as np
        path = face_path(a.input)
        fps = fps_of(vs) or 30
        ts, xs = np.array([p[0] for p in path]), np.array([p[1] for p in path])
        reader = subprocess.Popen([tool("ffmpeg"), "-v", "error", "-i", a.input, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                                  stdout=subprocess.PIPE)
        writer = subprocess.Popen([tool("ffmpeg"), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                   "-s", f"{cw}x{H}", "-r", f"{fps}", "-i", "-", "-i", a.input,
                                   "-map", "0:v", "-map", "1:a?", "-vf", f"scale={a.w}:{a.h}:flags=lanczos",
                                   *ENC, "-c:a", "copy", a.output], stdin=subprocess.PIPE)
        size, i = W * H * 3, 0
        while True:
            buf = reader.stdout.read(size)
            if len(buf) < size:
                break
            cx = float(np.interp(i / fps, ts, xs))
            x0 = int(min(max(cx - cw / 2, 0), W - cw))
            frame = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
            writer.stdin.write(np.ascontiguousarray(frame[:, x0:x0 + cw]).tobytes())
            i += 1
        writer.stdin.close(); writer.wait(); reader.wait()
        print(f"reframed {i} frames following the face -> {a.output}")
        return
    ffmpeg(["-i", a.input, "-filter_complex", fc, "-map", "[v]", "-map", "0:a?", *ENC, "-c:a", "copy", a.output])


def cmd_clip(a):
    ffmpeg(["-ss", str(a.start), "-to", str(a.end), "-i", a.input, *ENC, "-c:a", "aac", "-b:a", "256k", a.output])


def cmd_podcast2(a):
    if a.layout == "stack":  # vertical: one speaker on top of the other (9:16)
        fc = ("[0:v]scale=1080:960:force_original_aspect_ratio=increase,crop=1080:960[t];"
              "[1:v]scale=1080:960:force_original_aspect_ratio=increase,crop=1080:960[b];[t][b]vstack[v]")
    else:  # side-by-side 16:9
        fc = ("[0:v]scale=960:1080:force_original_aspect_ratio=increase,crop=960:1080[l];"
              "[1:v]scale=960:1080:force_original_aspect_ratio=increase,crop=960:1080[r];[l][r]hstack[v]")
    fc += ";[0:a][1:a]amix=inputs=2:normalize=0[a]"
    ffmpeg(["-i", a.cam_a, "-i", a.cam_b, "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-shortest",
            *ENC, "-c:a", "aac", "-b:a", "256k", a.output])


def cmd_audiogram(a):
    fc = (f"[0:a]showwaves=s={a.w}x{a.h // 4}:mode=cline:colors=white:rate=30,format=rgba[w];"
          f"[1:v]scale={a.w}:{a.h}:force_original_aspect_ratio=increase,crop={a.w}:{a.h},boxblur=2[bg];"
          f"[bg][w]overlay=0:H-h-{a.h // 10}[v]")
    ffmpeg(["-i", a.audio, "-loop", "1", "-i", a.image, "-filter_complex", fc, "-map", "[v]", "-map", "0:a",
            "-shortest", *ENC, "-c:a", "aac", "-b:a", "192k", a.output])


def cmd_faceless(a):
    plan = json.loads(Path(a.plan).read_text(encoding="utf-8-sig"))
    W, H, args, fc = a.w, a.h, [], []
    for i, it in enumerate(plan):
        d = float(it["dur"])
        if Path(it["file"]).suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
            args += ["-loop", "1", "-t", str(d), "-i", it["file"]]
            frames = int(d * 30)
            zoom_in = i % 2 == 0  # alternate push-in / pull-out for variety
            z = "min(zoom+0.0009,1.18)" if zoom_in else "if(eq(on,1),1.18,max(zoom-0.0009,1.0))"
            fc.append(f"[{i}:v]scale={W * 2}:{H * 2}:force_original_aspect_ratio=increase,crop={W * 2}:{H * 2},"
                      f"zoompan=z='{z}':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps=30,"
                      f"setsar=1,format=yuv420p,trim=duration={d}[v{i}];")
        else:
            args += ["-ss", str(it.get("src_in", 0)), "-t", str(d), "-i", it["file"]]
            fc.append(f"[{i}:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps=30,setsar=1,"
                      f"format=yuv420p[v{i}];")
    # crossfade chain
    xf, last, off = 0.5, "[v0]", float(plan[0]["dur"])
    for i in range(1, len(plan)):
        off -= xf
        fc.append(f"{last}[v{i}]xfade=transition=fade:duration={xf}:offset={off:.3f}[x{i}];")
        last = f"[x{i}]"
        off += float(plan[i]["dur"])
    n = len(plan)
    args += ["-i", a.voice]
    script = Path(a.output).with_suffix(".filter.txt")
    script.write_text("".join(fc).rstrip(";") + (f";{last}null[vout]" if n > 1 else ";[v0]null[vout]"))
    ffmpeg(args + ["-/filter_complex", str(script), "-map", "[vout]", "-map", f"{n}:a", "-shortest",
                   *ENC, "-c:a", "aac", "-b:a", "256k", a.output])
    script.unlink(missing_ok=True)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    x = s.add_parser("reframe"); x.add_argument("input"); x.add_argument("output")
    x.add_argument("--mode", default="face", choices=["face", "center", "blur"])
    x.add_argument("--w", type=int, default=1080); x.add_argument("--h", type=int, default=1920); x.set_defaults(f=cmd_reframe)
    x = s.add_parser("clip"); x.add_argument("input"); x.add_argument("output")
    x.add_argument("--start", type=float, required=True); x.add_argument("--end", type=float, required=True); x.set_defaults(f=cmd_clip)
    x = s.add_parser("podcast2"); x.add_argument("cam_a"); x.add_argument("cam_b"); x.add_argument("output")
    x.add_argument("--layout", default="split", choices=["split", "stack"]); x.set_defaults(f=cmd_podcast2)
    x = s.add_parser("audiogram"); x.add_argument("audio"); x.add_argument("output"); x.add_argument("--image", required=True)
    x.add_argument("--w", type=int, default=1080); x.add_argument("--h", type=int, default=1080); x.set_defaults(f=cmd_audiogram)
    x = s.add_parser("faceless"); x.add_argument("plan"); x.add_argument("voice"); x.add_argument("output")
    x.add_argument("--w", type=int, default=1920); x.add_argument("--h", type=int, default=1080); x.set_defaults(f=cmd_faceless)
    a = p.parse_args(); a.f(a)


if __name__ == "__main__":
    main()
