"""Environment check for the video skills: tools, FFmpeg features, Python packages, skills present."""
import importlib
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "video-toolkit" / "scripts"))
from vcommon import tool  # noqa: E402

ok = True


def check(label, cond, hint=""):
    global ok
    print(f"[{'OK ' if cond else 'MISSING'}] {label}" + ("" if cond else f"  -> {hint}"))
    ok &= bool(cond)


ff = tool("ffmpeg")
ver = subprocess.run([ff, "-version"], capture_output=True, text=True).stdout.splitlines()[0]
print(ver)
filters = subprocess.run([ff, "-hide_banner", "-filters"], capture_output=True, text=True).stdout
encoders = subprocess.run([ff, "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
for f in ["lut3d", "ass", "subtitles", "loudnorm", "ebur128", "vidstabdetect", "minterpolate", "zscale",
          "sidechaincompress", "afftdn", "deesser", "xfade", "zoompan", "delogo", "blackdetect", "freezedetect"]:
    check(f"ffmpeg filter {f}", f" {f} " in filters, "use the Gyan full build")
for e in ["libx264", "libx265", "prores_ks", "aac", "libmp3lame"]:
    check(f"ffmpeg encoder {e}", f" {e} " in encoders)
for m in ["scenedetect", "cv2", "numpy", "srt", "faster_whisper", "pyloudnorm", "noisereduce", "soundfile", "PIL"]:
    try:
        importlib.import_module(m); check(f"python {m}", True)
    except (FileNotFoundError, OSError) as ex:  # DLL load failure, not a missing package
        check(f"python {m}", False, f"native DLL failed to load - install the VC++ runtime: "
                                    f"winget install Microsoft.VCRedist.2015+.x64 ({ex.__class__.__name__})")
    except Exception as ex:  # noqa: BLE001
        check(f"python {m}", False, f"pip install into video-env ({ex.__class__.__name__})")
check("node (Remotion, optional)", shutil.which("node") or Path(r"C:\Program Files\nodejs\node.exe").exists(),
      "winget install OpenJS.NodeJS.LTS")
skills = Path(__file__).parents[2]
for s in ["video-toolkit", "video-autocut", "video-color", "video-audio", "video-captions", "video-motion",
          "video-ai-enhance", "video-formats", "video-storycraft", "video-studio"]:
    check(f"skill {s}", (skills / s / "SKILL.md").exists())
print("\nALL CHECKS PASSED" if ok else "\nSOME CHECKS FAILED")
sys.exit(0 if ok else 1)
