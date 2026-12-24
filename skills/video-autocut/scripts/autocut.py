"""Scene detection, silence/dead-air removal, cut-list rendering and B-roll placement.

  autocut.py scenes in.mp4 --out scenes/ [--threshold 27] [--split]
  autocut.py silence in.mp4 out.mp4 [--noise -32dB --min 0.45 --pad 0.12]
  autocut.py cutlist in.mp4 cuts.json out.mp4        # [{"start":1.2,"end":4.8}, ...]
  autocut.py broll main.mp4 plan.json out.mp4        # B-roll overlays, main audio kept
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "video-toolkit" / "scripts"))
from vcommon import ffmpeg, duration, probe, video_stream  # noqa: E402


def cmd_scenes(a):
    from scenedetect import detect, ContentDetector, AdaptiveDetector, split_video_ffmpeg
    det = AdaptiveDetector() if a.adaptive else ContentDetector(threshold=a.threshold, min_scene_len=a.min_frames)
    scenes = detect(a.input, det, show_progress=False)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    rows = [{"scene": i + 1, "start": round(s.get_seconds(), 3), "end": round(e.get_seconds(), 3),
             "length": round(e.get_seconds() - s.get_seconds(), 3)} for i, (s, e) in enumerate(scenes)]
    with open(out / "scenes.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["scene", "start", "end", "length"]); w.writeheader(); w.writerows(rows)
    (out / "scenes.json").write_text(json.dumps(rows, indent=2))
    # one thumbnail per scene (midpoint) for visual review
    for r in rows:
        mid = (r["start"] + r["end"]) / 2
        ffmpeg(["-ss", f"{mid:.3f}", "-i", a.input, "-frames:v", "1", "-vf", "scale=480:-2",
                str(out / f"scene_{r['scene']:03d}.jpg")], capture=True)
    if a.split and scenes:
        split_video_ffmpeg(a.input, scenes, output_dir=str(out), show_progress=False)
    print(f"{len(rows)} scenes -> {out / 'scenes.json'}")


def detect_speech_segments(path, noise, min_sil, pad):
    r = ffmpeg(["-i", path, "-af", f"silencedetect=noise={noise}:d={min_sil}", "-vn", "-f", "null", "-"], capture=True)
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    total = duration(path)
    keep, cur = [], 0.0
    for s, e in zip(starts, ends + [total] * (len(starts) - len(ends))):
        if s - cur > 0.05:
            keep.append((max(0, cur - pad), min(total, s + pad)))
        cur = e
    if total - cur > 0.05:
        keep.append((max(0, cur - pad), total))
    merged = []
    for s, e in keep:  # merge overlaps created by padding
        if merged and s <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], e))
        else:
            merged.append((s, e))
    return merged, total


def render_segments(src, segs, out, has_video=True):
    parts, labels = [], []
    for i, (s, e) in enumerate(segs):
        if has_video:
            parts.append(f"[0:v]trim=start={s:.3f}:end={e:.3f},setpts=PTS-STARTPTS[v{i}];")
        parts.append(f"[0:a]atrim=start={s:.3f}:end={e:.3f},asetpts=PTS-STARTPTS,"
                     f"afade=t=in:d=0.01,afade=t=out:st={max(0, e - s - 0.01):.3f}:d=0.01[a{i}];")
        labels.append((f"[v{i}]" if has_video else "") + f"[a{i}]")
    n = len(segs)
    fc = "".join(parts) + "".join(labels) + f"concat=n={n}:v={1 if has_video else 0}:a=1" + ("[v][a]" if has_video else "[a]")
    script = Path(out).with_suffix(".filter.txt")
    script.write_text(fc)  # long graphs go through a file to avoid the Windows command-line limit
    args = ["-i", src, "-/filter_complex", str(script)]
    args += (["-map", "[v]", "-c:v", "libx264", "-crf", "17", "-preset", "medium"] if has_video else [])
    args += ["-map", "[a]", "-c:a", "aac", "-b:a", "256k", out]
    ffmpeg(args)
    script.unlink(missing_ok=True)


def cmd_silence(a):
    segs, total = detect_speech_segments(a.input, a.noise, a.min, a.pad)
    kept = sum(e - s for s, e in segs)
    print(f"keeping {len(segs)} segments, {kept:.1f}s of {total:.1f}s ({100 * (1 - kept / total):.1f}% removed)")
    Path(a.output).with_suffix(".cuts.json").write_text(json.dumps([{"start": s, "end": e} for s, e in segs], indent=2))
    if not a.dry_run:
        render_segments(a.input, segs, a.output, video_stream(probe(a.input)) is not None)


def cmd_cutlist(a):
    cuts = json.loads(Path(a.cuts).read_text(encoding="utf-8-sig"))
    segs = [(float(c["start"]), float(c["end"])) for c in cuts]
    render_segments(a.input, segs, a.output, video_stream(probe(a.input)) is not None)


def cmd_broll(a):
    """plan.json: [{"file":"b1.mp4","at":5.0,"dur":3.0,"src_in":0,"fade":0.25,"ken_burns":false}]"""
    plan = json.loads(Path(a.plan).read_text(encoding="utf-8-sig"))
    vs = video_stream(probe(a.main)); W, H = vs["width"], vs["height"]
    args, fc, last = ["-i", a.main], [], "[0:v]"
    for i, b in enumerate(plan, start=1):
        is_img = Path(b["file"]).suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")
        args += (["-loop", "1", "-t", str(b["dur"]), "-i", b["file"]] if is_img
                 else ["-ss", str(b.get("src_in", 0)), "-t", str(b["dur"]), "-i", b["file"]])
        fade = b.get("fade", 0.25)
        chain = f"[{i}:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1"
        if b.get("ken_burns") or is_img:
            frames = int(float(b["dur"]) * 30)
            chain += (f",scale={W * 2}:-2,zoompan=z='min(zoom+0.0008,1.15)':d={frames}"
                      f":x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps=30")
        chain += (f",format=yuva420p,fade=t=in:st=0:d={fade}:alpha=1,"
                  f"fade=t=out:st={float(b['dur']) - fade}:d={fade}:alpha=1,setpts=PTS-STARTPTS+{b['at']}/TB[b{i}];")
        fc.append(chain)
        fc.append(f"{last}[b{i}]overlay=eof_action=pass:enable='between(t,{b['at']},{float(b['at']) + float(b['dur'])})'[o{i}];")
        last = f"[o{i}]"
    graph = "".join(fc).rstrip(";")
    script = Path(a.output).with_suffix(".filter.txt"); script.write_text(graph)
    ffmpeg(args + ["-/filter_complex", str(script), "-map", last, "-map", "0:a?",
                   "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-c:a", "copy", a.output])
    script.unlink(missing_ok=True)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    x = s.add_parser("scenes"); x.add_argument("input"); x.add_argument("--out", default="scenes")
    x.add_argument("--threshold", type=float, default=27.0); x.add_argument("--min-frames", type=int, default=15)
    x.add_argument("--adaptive", action="store_true"); x.add_argument("--split", action="store_true"); x.set_defaults(f=cmd_scenes)
    x = s.add_parser("silence"); x.add_argument("input"); x.add_argument("output")
    x.add_argument("--noise", default="-32dB"); x.add_argument("--min", type=float, default=0.45)
    x.add_argument("--pad", type=float, default=0.12); x.add_argument("--dry-run", action="store_true"); x.set_defaults(f=cmd_silence)
    x = s.add_parser("cutlist"); x.add_argument("input"); x.add_argument("cuts"); x.add_argument("output"); x.set_defaults(f=cmd_cutlist)
    x = s.add_parser("broll"); x.add_argument("main"); x.add_argument("plan"); x.add_argument("output"); x.set_defaults(f=cmd_broll)
    a = p.parse_args(); a.f(a)


if __name__ == "__main__":
    main()
