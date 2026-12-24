"""Download a faster-whisper model with a plain resumable HTTP stream (avoids hub/Xet stalls).

  get_model.py tiny|base|small|medium|large-v3
Saves to ~/video-env/models/faster-whisper-<name>/, which captions.py uses automatically.
"""
import sys
import time
import urllib.request
from pathlib import Path

FILES = ["config.json", "tokenizer.json", "vocabulary.txt", "model.bin"]
REPO = {"large-v3": "Systran/faster-whisper-large-v3"}


CHUNK = 4 << 20  # ranged 4 MB requests: whole-file responses stall on some proxies/networks


def fetch(url, dst: Path):
    """Resumable download in fixed-size Range requests, retrying each chunk."""
    with urllib.request.urlopen(urllib.request.Request(url, headers={"Range": "bytes=0-0"}), timeout=60) as r:
        cr = r.headers.get("Content-Range")  # "bytes 0-0/TOTAL"
        total = int(cr.split("/")[-1]) if cr else int(r.headers.get("Content-Length", 0))
    have = dst.stat().st_size if dst.exists() else 0
    if have > total:
        have = 0; dst.unlink()
    t0, start = time.time(), have
    with open(dst, "ab") as f:
        while have < total:
            end = min(have + CHUNK, total) - 1
            for attempt in range(6):
                try:
                    req = urllib.request.Request(url, headers={"Range": f"bytes={have}-{end}"})
                    with urllib.request.urlopen(req, timeout=120) as r:
                        data = r.read()
                    break
                except Exception as ex:  # noqa: BLE001
                    print(f"\n  retry {attempt + 1} ({type(ex).__name__})", file=sys.stderr); time.sleep(3)
            else:
                sys.exit(f"download failed at byte {have}; rerun to resume")
            f.write(data); f.flush(); have += len(data)
            rate = (have - start) / max(time.time() - t0, 1e-3) / 1e6
            print(f"\r{dst.name}: {have / 1e6:.1f}/{total / 1e6:.1f} MB  {rate:.2f} MB/s", end="", file=sys.stderr)
    print(file=sys.stderr)


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else "small"
    repo = REPO.get(name, f"Systran/faster-whisper-{name}")
    out = Path.home() / "video-env" / "models" / f"faster-whisper-{name}"
    out.mkdir(parents=True, exist_ok=True)
    for fn in FILES:
        try:
            fetch(f"https://huggingface.co/{repo}/resolve/main/{fn}", out / fn)
        except urllib.error.HTTPError as e:
            if fn == "vocabulary.txt" and e.code == 404:
                continue  # some repos ship vocabulary.json instead
            raise
    print("MODEL READY", out)


if __name__ == "__main__":
    main()
