"""Free image-to-video with Wan 2.2 (14B, Lightning) on a Hugging Face ZeroGPU Space.

  i2v.py PHOTO.jpg [--prompt "..."] [--seconds 3.5] [--steps 6] [--seed N] [--out OUTDIR]
  i2v.py --all                      # every image in the project's input/ folder

Runs on Hugging Face's free shared GPUs (daily quota, may queue). The photo is uploaded to the Space.
Results are saved as MP4 in the project's output/ folder.
"""
import argparse
import shutil
import sys
import time
from pathlib import Path

SPACE = "zerogpu-aoti/wan2-2-fp8da-aoti-faster"
PROJECT = Path(__file__).resolve().parents[4]  # E:\ai video editing
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp"}
DEFAULT_PROMPT = "make this image come alive, cinematic motion, smooth animation"


def find_video(result):
    """The Space returns (video, seed); video may be a path string or a dict with 'video'/'path'."""
    v = result[0] if isinstance(result, (list, tuple)) else result
    if isinstance(v, dict):
        v = v.get("video") or v.get("path") or v.get("value")
        if isinstance(v, dict):
            v = v.get("path")
    seed = result[1] if isinstance(result, (list, tuple)) and len(result) > 1 else None
    return v, seed


def animate(client, image: Path, a, outdir: Path):
    from gradio_client import handle_file
    t0 = time.time()
    print(f"-> {image.name}: sending to {SPACE} ({a.seconds}s, {a.steps} steps)...", flush=True)
    result = client.predict(
        input_image=handle_file(str(image)),
        prompt=a.prompt,
        steps=a.steps,
        duration_seconds=a.seconds,
        seed=a.seed if a.seed is not None else 42,
        randomize_seed=a.seed is None,
        api_name="/generate_video",
    )
    src, seed = find_video(result)
    if not src or not Path(src).exists():
        sys.exit(f"no video returned: {result!r}")
    outdir.mkdir(parents=True, exist_ok=True)
    dst = outdir / f"{image.stem}_video_{int(time.time())}.mp4"
    shutil.copy(src, dst)
    print(f"   saved {dst}  (seed {seed}, {time.time() - t0:.0f}s)")
    return dst


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("image", nargs="?")
    p.add_argument("--all", action="store_true", help="animate every image in input/")
    p.add_argument("--prompt", default=DEFAULT_PROMPT)
    p.add_argument("--seconds", type=float, default=3.5)
    p.add_argument("--steps", type=float, default=6)
    p.add_argument("--seed", type=int)
    p.add_argument("--out", default=str(PROJECT / "output"))
    a = p.parse_args()

    if a.all:
        images = sorted(f for f in (PROJECT / "input").iterdir() if f.suffix.lower() in IMAGE_EXT)
    elif a.image:
        images = [Path(a.image)]
    else:
        p.error("give an image path or --all")
    images = [i for i in images if i.exists()] or sys.exit("no images found")

    from gradio_client import Client
    try:
        client = Client(SPACE, verbose=False)
    except Exception as ex:  # noqa: BLE001
        sys.exit(f"could not reach the Space (it may be sleeping or down): {ex}")
    for img in images:
        try:
            animate(client, img, a, Path(a.out))
        except Exception as ex:  # noqa: BLE001
            msg = str(ex)
            hint = (" - free daily GPU quota used up; try again later or tomorrow"
                    if "quota" in msg.lower() or "zerogpu" in msg.lower() else "")
            print(f"   FAILED {img.name}: {msg[:300]}{hint}", file=sys.stderr)


if __name__ == "__main__":
    main()
