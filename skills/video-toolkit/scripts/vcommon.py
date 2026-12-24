"""Shared helpers for the video skills: locate ffmpeg/ffprobe, run commands, probe media."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

_LINKS = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Links"


def tool(name: str) -> str:
    """Return a path to ffmpeg/ffprobe/ffplay, checking PATH then the winget links folder."""
    found = shutil.which(name)
    if found:
        return found
    cand = _LINKS / f"{name}.exe"
    if cand.exists():
        return str(cand)
    # winget user-scope install of Gyan.FFmpeg puts binaries here (on the user PATH only in new shells)
    pkgs = _LINKS.parent / "Packages"
    for hit in sorted(pkgs.glob(f"Gyan.FFmpeg*/ffmpeg-*/bin/{name}.exe"), reverse=True):
        return str(hit)
    sys.exit(f"[vcommon] {name} not found. Install with: winget install Gyan.FFmpeg")


def run(cmd, capture=False, check=True):
    """Run a command list. Prints it first so every step is reproducible."""
    cmd = [str(c) for c in cmd]
    print("$ " + " ".join(f'"{c}"' if " " in c else c for c in cmd), file=sys.stderr)
    res = subprocess.run(cmd, capture_output=capture, text=True, encoding="utf-8", errors="replace")
    if check and res.returncode != 0:
        if capture:
            print(res.stderr[-4000:], file=sys.stderr)
        sys.exit(f"[vcommon] command failed with exit code {res.returncode}")
    return res


def ffmpeg(args, capture=False, check=True):
    return run([tool("ffmpeg"), "-hide_banner", "-y", *args], capture=capture, check=check)


def probe(path) -> dict:
    res = run([tool("ffprobe"), "-v", "error", "-print_format", "json",
               "-show_format", "-show_streams", str(path)], capture=True)
    return json.loads(res.stdout)


def duration(path) -> float:
    return float(probe(path)["format"].get("duration", 0.0))


def video_stream(info: dict):
    return next((s for s in info["streams"] if s["codec_type"] == "video"), None)


def audio_stream(info: dict):
    return next((s for s in info["streams"] if s["codec_type"] == "audio"), None)


def fps_of(vs) -> float:
    num, den = vs.get("avg_frame_rate", "0/1").split("/")
    return float(num) / float(den) if float(den) else 0.0


def ff_escape_path(p) -> str:
    """Escape a path for use inside an ffmpeg filter argument (subtitles=, lut3d=, movie=)."""
    s = str(Path(p).resolve()).replace("\\", "/")
    return s.replace(":", "\\:").replace("'", "\\'")
