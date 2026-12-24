"""Core FFmpeg automation: probe, quality control, export presets, batch rendering, concat, contact sheets.

Usage examples:
  vt.py probe in.mp4
  vt.py qc in.mp4 --platform youtube
  vt.py export in.mp4 out.mp4 --preset youtube-1080
  vt.py batch "D:/clips/*.mov" D:/out --preset shorts --jobs 2
  vt.py concat a.mp4 b.mp4 c.mp4 -o joined.mp4
  vt.py sheet in.mp4 sheet.jpg --cols 4 --rows 4
"""
import argparse
import glob
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from vcommon import ffmpeg, probe, video_stream, audio_stream, fps_of, duration  # noqa: E402

# name: (scale filter or None, video args, audio args, container hint)
PRESETS = {
    "youtube-4k":   ("scale=3840:2160:force_original_aspect_ratio=decrease,pad=3840:2160:(ow-iw)/2:(oh-ih)/2",
                     ["-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p", "-profile:v", "high"],
                     ["-c:a", "aac", "-b:a", "384k", "-ar", "48000"], -14),
    "youtube-1080": ("scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2",
                     ["-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", "-profile:v", "high"],
                     ["-c:a", "aac", "-b:a", "320k", "-ar", "48000"], -14),
    "shorts":       ("scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2",
                     ["-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p", "-maxrate", "12M", "-bufsize", "24M"],
                     ["-c:a", "aac", "-b:a", "256k", "-ar", "48000"], -14),
    "instagram":    ("scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2",
                     ["-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p", "-maxrate", "8M", "-bufsize", "16M", "-r", "30"],
                     ["-c:a", "aac", "-b:a", "192k", "-ar", "48000"], -14),
    "tiktok":       ("scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2",
                     ["-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p", "-maxrate", "10M", "-bufsize", "20M"],
                     ["-c:a", "aac", "-b:a", "192k", "-ar", "44100"], -14),
    "web-small":    ("scale=-2:720",
                     ["-c:v", "libx264", "-preset", "medium", "-crf", "24", "-pix_fmt", "yuv420p", "-movflags", "+faststart"],
                     ["-c:a", "aac", "-b:a", "128k"], -16),
    "hevc-archive": (None, ["-c:v", "libx265", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p10le", "-tag:v", "hvc1"],
                     ["-c:a", "aac", "-b:a", "320k"], None),
    "prores-hq":    (None, ["-c:v", "prores_ks", "-profile:v", "3", "-pix_fmt", "yuv422p10le"],
                     ["-c:a", "pcm_s24le"], None),
    "podcast-audio": (None, ["-vn"], ["-c:a", "libmp3lame", "-b:a", "192k", "-ar", "44100"], -16),
}

PLATFORM_SPECS = {  # target loudness (LUFS), true-peak ceiling, preferred aspect
    "youtube": (-14, -1.0, "16:9"), "shorts": (-14, -1.0, "9:16"), "tiktok": (-14, -1.0, "9:16"),
    "instagram": (-14, -1.0, "9:16"), "podcast": (-16, -1.0, None), "broadcast": (-23, -1.0, "16:9"),
}


def cmd_probe(a):
    info = probe(a.input)
    vs, au = video_stream(info), audio_stream(info)
    out = {"file": a.input, "duration_s": round(float(info["format"].get("duration", 0)), 3),
           "size_mb": round(int(info["format"].get("size", 0)) / 1e6, 2),
           "bitrate_kbps": round(int(info["format"].get("bit_rate", 0)) / 1000)}
    if vs:
        out["video"] = {"codec": vs["codec_name"], "w": vs["width"], "h": vs["height"],
                        "fps": round(fps_of(vs), 3), "pix_fmt": vs.get("pix_fmt"),
                        "color": {k: vs.get(k) for k in ("color_space", "color_transfer", "color_primaries")}}
    if au:
        out["audio"] = {"codec": au["codec_name"], "rate": au.get("sample_rate"), "channels": au.get("channels")}
    print(json.dumps(out, indent=2))


def loudness(path):
    r = ffmpeg(["-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture=True)
    tail = r.stderr[r.stderr.rfind("Summary:"):]
    i = re.search(r"I:\s+(-?[\d.]+) LUFS", tail)
    lra = re.search(r"LRA:\s+(-?[\d.]+) LU", tail)
    tp = re.search(r"Peak:\s+(-?[\d.]+) dBFS", tail)
    return (float(i.group(1)) if i else None, float(lra.group(1)) if lra else None,
            float(tp.group(1)) if tp else None)


def cmd_qc(a):
    info = probe(a.input)
    vs, au = video_stream(info), audio_stream(info)
    tgt_lufs, tgt_tp, aspect = PLATFORM_SPECS[a.platform]
    report, issues = {"file": a.input, "platform": a.platform}, []
    if vs:
        w, h = vs["width"], vs["height"]
        report["resolution"] = f"{w}x{h}"
        report["fps"] = round(fps_of(vs), 3)
        if vs.get("pix_fmt") not in ("yuv420p", "yuvj420p") and a.platform != "broadcast":
            issues.append(f"pix_fmt {vs.get('pix_fmt')} may not play everywhere; use yuv420p for delivery")
        if aspect == "9:16" and not h > w:
            issues.append("expected vertical 9:16 video")
        if aspect == "16:9" and not w > h:
            issues.append("expected horizontal 16:9 video")
        r = ffmpeg(["-i", a.input, "-vf", "blackdetect=d=0.5:pix_th=0.10,freezedetect=n=0.003:d=2",
                    "-an", "-f", "null", "-"], capture=True)
        blacks = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", r.stderr)
        freezes = re.findall(r"freeze_start: ([\d.]+)", r.stderr)
        report["black_segments"] = [(float(s), float(e)) for s, e in blacks]
        report["freeze_starts"] = [float(s) for s in freezes]
        if blacks:
            issues.append(f"{len(blacks)} black segment(s) >= 0.5s")
        if freezes:
            issues.append(f"{len(freezes)} frozen segment(s) >= 2s")
    if au:
        i, lra, tp = loudness(a.input)
        report.update({"integrated_lufs": i, "lra_lu": lra, "true_peak_dbfs": tp})
        if i is not None and abs(i - tgt_lufs) > 1.0:
            issues.append(f"loudness {i} LUFS, target {tgt_lufs} (+/-1)")
        if tp is not None and tp > tgt_tp:
            issues.append(f"true peak {tp} dBFS exceeds {tgt_tp}")
    else:
        issues.append("no audio stream")
    report["issues"] = issues
    report["pass"] = not issues
    print(json.dumps(report, indent=2))


def export_one(src, dst, preset, normalize=True, extra_vf=None):
    scale, vargs, aargs, lufs = PRESETS[preset]
    vf = ",".join(f for f in (extra_vf, scale) if f)
    args = ["-i", src]
    if vf and "-vn" not in vargs:
        args += ["-vf", vf]
    args += vargs
    if normalize and lufs is not None:
        args += ["-af", f"loudnorm=I={lufs}:TP=-1.0:LRA=11"]
    args += aargs
    if Path(dst).suffix.lower() in (".mp4", ".mov", ".m4v") and "-movflags" not in vargs:
        args += ["-movflags", "+faststart"]
    ffmpeg(args + [dst])
    return dst


def cmd_export(a):
    export_one(a.input, a.output, a.preset, not a.no_normalize, a.vf)


def cmd_batch(a):
    files = sorted(glob.glob(a.pattern, recursive=True))
    if not files:
        sys.exit("no files match " + a.pattern)
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    ext = ".mov" if a.preset == "prores-hq" else (".mp3" if a.preset == "podcast-audio" else ".mp4")
    jobs = []
    for f in files:
        dst = out / (Path(f).stem + a.suffix + ext)
        if dst.exists() and not a.overwrite:
            print(f"skip (exists): {dst}", file=sys.stderr)
            continue
        jobs.append((f, str(dst)))
    with ThreadPoolExecutor(max_workers=a.jobs) as ex:
        for d in ex.map(lambda j: export_one(j[0], j[1], a.preset, True, a.vf), jobs):
            print("done:", d)


def cmd_concat(a):
    n = len(a.inputs)
    args = []
    for f in a.inputs:
        args += ["-i", f]
    w, h = a.size.split("x")
    parts = "".join(
        f"[{i}:v]scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={a.fps},format=yuv420p[v{i}];"
        f"[{i}:a]aformat=sample_rates=48000:channel_layouts=stereo[a{i}];" for i in range(n))
    chain = "".join(f"[v{i}][a{i}]" for i in range(n))
    fc = parts + f"{chain}concat=n={n}:v=1:a=1[v][a]"
    ffmpeg(args + ["-filter_complex", fc, "-map", "[v]", "-map", "[a]",
                   "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-c:a", "aac", "-b:a", "256k", a.output])


def cmd_sheet(a):
    d = duration(a.input)
    n = a.cols * a.rows
    step = max(d / n, 0.1)
    ffmpeg(["-i", a.input, "-vf", f"fps=1/{step:.3f},scale=480:-2,tile={a.cols}x{a.rows}", "-frames:v", "1", a.output])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    x = s.add_parser("probe"); x.add_argument("input"); x.set_defaults(f=cmd_probe)
    x = s.add_parser("qc"); x.add_argument("input"); x.add_argument("--platform", default="youtube", choices=PLATFORM_SPECS); x.set_defaults(f=cmd_qc)
    x = s.add_parser("export"); x.add_argument("input"); x.add_argument("output")
    x.add_argument("--preset", default="youtube-1080", choices=PRESETS); x.add_argument("--vf", help="extra filters applied before scaling")
    x.add_argument("--no-normalize", action="store_true"); x.set_defaults(f=cmd_export)
    x = s.add_parser("batch"); x.add_argument("pattern"); x.add_argument("outdir")
    x.add_argument("--preset", default="youtube-1080", choices=PRESETS); x.add_argument("--vf")
    x.add_argument("--jobs", type=int, default=1); x.add_argument("--suffix", default="")
    x.add_argument("--overwrite", action="store_true"); x.set_defaults(f=cmd_batch)
    x = s.add_parser("concat"); x.add_argument("inputs", nargs="+"); x.add_argument("-o", "--output", required=True)
    x.add_argument("--size", default="1920x1080"); x.add_argument("--fps", default="30"); x.set_defaults(f=cmd_concat)
    x = s.add_parser("sheet"); x.add_argument("input"); x.add_argument("output")
    x.add_argument("--cols", type=int, default=4); x.add_argument("--rows", type=int, default=4); x.set_defaults(f=cmd_sheet)
    a = p.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
