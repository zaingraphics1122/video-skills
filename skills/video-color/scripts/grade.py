"""Colour correction, cinematic grading and LUT tools.

  grade.py makeluts [--out DIR]                 # build the bundled .cube looks
  grade.py correct in.mp4 out.mp4 [--wb auto]   # primary correction: levels, white balance, saturation
  grade.py apply in.mp4 out.mp4 --lut teal_orange [--strength 0.8] [--grain 6] [--vignette] [--bars 2.39]
  grade.py match ref.mp4 in.mp4 out.mp4         # shot matching (Reinhard colour transfer -> LUT)
  grade.py compare in.mp4 graded.mp4 cmp.jpg [--t 5]   # split-screen still for review
  grade.py scopes in.mp4 scopes.jpg [--t 5]     # waveform + vectorscope + histogram still
"""
import argparse
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parents[2] / "video-toolkit" / "scripts"))
from vcommon import ffmpeg, ff_escape_path, duration, tool  # noqa: E402

LUT_DIR = Path(__file__).parents[1] / "luts"
N = 33


def _grid():
    r = np.linspace(0, 1, N)
    b, g, rr = np.meshgrid(r, r, r, indexing="ij")  # .cube order: R fastest, then G, then B
    return np.stack([rr, g, b], axis=-1)


def _luma(c):
    return c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722


def _scurve(x, k):
    return np.clip(x + k * (x - 0.5) * (1 - np.abs(2 * x - 1)), 0, 1)


def _sat(c, s):
    y = _luma(c)[..., None]
    return np.clip(y + (c - y) * s, 0, 1)


def _split_tone(c, shadow_rgb, high_rgb, amt):
    y = _luma(c)[..., None]
    return np.clip(c + amt * ((1 - y) * np.array(shadow_rgb) + y * np.array(high_rgb)), 0, 1)


LOOKS = {
    "teal_orange": lambda c: _sat(_split_tone(_scurve(c, 0.35), [-0.06, 0.02, 0.07], [0.07, 0.02, -0.06], 1.0), 1.1),
    "warm_film": lambda c: _sat(_split_tone(_scurve(np.clip(c * 0.94 + 0.04, 0, 1), 0.25), [0.02, 0.0, -0.03], [0.06, 0.03, -0.02], 1.0), 0.92),
    "cool_night": lambda c: _sat(_split_tone(_scurve(c * 0.95, 0.3), [-0.04, 0.0, 0.08], [-0.02, 0.01, 0.04], 1.0), 0.85),
    "bleach_bypass": lambda c: np.clip(0.55 * _scurve(c, 0.6) + 0.45 * _scurve(np.repeat(_luma(c)[..., None], 3, -1), 0.6), 0, 1),
    "vintage_fade": lambda c: _sat(_split_tone(np.clip(c * 0.85 + 0.08, 0, 1), [0.03, 0.01, 0.06], [0.05, 0.04, -0.02], 1.0), 0.8),
    "moody_green": lambda c: _sat(_split_tone(_scurve(c, 0.4), [-0.03, 0.04, 0.01], [0.04, 0.03, -0.04], 1.0), 0.8),
    "clean_contrast": lambda c: _sat(_scurve(c, 0.25), 1.08),
    "bw_film": lambda c: np.repeat(_scurve(c[..., 0] * 0.3 + c[..., 1] * 0.59 + c[..., 2] * 0.11, 0.45)[..., None], 3, -1),
}


def write_cube(path, data, title):
    with open(path, "w") as f:
        f.write(f'TITLE "{title}"\nLUT_3D_SIZE {N}\nDOMAIN_MIN 0 0 0\nDOMAIN_MAX 1 1 1\n')
        for row in data.reshape(-1, 3):
            f.write(f"{row[0]:.6f} {row[1]:.6f} {row[2]:.6f}\n")


def cmd_makeluts(a):
    out = Path(a.out) if a.out else LUT_DIR
    out.mkdir(parents=True, exist_ok=True)
    g = _grid()
    for name, fn in LOOKS.items():
        write_cube(out / f"{name}.cube", fn(g), name)
        print("wrote", out / f"{name}.cube")


def resolve_lut(name):
    p = Path(name)
    if p.suffix.lower() == ".cube" and p.exists():
        return p
    p = LUT_DIR / f"{name}.cube"
    if not p.exists():
        sys.exit(f"LUT not found: {name}. Run makeluts or pass a .cube path. Available: {', '.join(LOOKS)}")
    return p


def encode_args():
    return ["-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "copy"]


def cmd_correct(a):
    chain = ["normalize=blackpt=black:whitept=white:smoothing=24:independence=0.3"] if a.wb == "auto" else []
    chain.append(f"eq=contrast={a.contrast}:saturation={a.saturation}:gamma={a.gamma}")
    if a.temp:
        chain.append(f"colortemperature=temperature={a.temp}")
    ffmpeg(["-i", a.input, "-vf", ",".join(chain), *encode_args(), a.output])


def look_chain(a):
    lut = ff_escape_path(resolve_lut(a.lut))
    vf = (f"split[o][g];[g]lut3d=file='{lut}':interp=tetrahedral[l];"
          f"[o][l]blend=all_expr='A*(1-{a.strength})+B*{a.strength}'")
    if a.vignette:
        vf += ",vignette=PI/5"
    if a.grain:
        vf += f",noise=alls={a.grain}:allf=t"
    if a.bars:
        vf += f",drawbox=x=0:y=0:w=iw:h=(ih-iw/{a.bars})/2:color=black:t=fill," \
              f"drawbox=x=0:y=ih-(ih-iw/{a.bars})/2:w=iw:h=(ih-iw/{a.bars})/2:color=black:t=fill"
    return vf


def cmd_apply(a):
    ffmpeg(["-i", a.input, "-filter_complex", f"[0:v]{look_chain(a)}[v]", "-map", "[v]", "-map", "0:a?",
            *encode_args(), a.output])


def sample_frames(path, n=8, w=320):
    d = duration(path)
    frames = []
    for i in range(n):
        t = d * (i + 0.5) / n
        p = subprocess.run([tool("ffmpeg"), "-v", "error", "-ss", f"{t:.2f}", "-i", path, "-frames:v", "1",
                            "-vf", f"scale={w}:-2", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
        if p.stdout:
            frames.append(np.frombuffer(p.stdout, np.uint8).reshape(-1, 3) / 255.0)
    if not frames:
        sys.exit("could not sample frames from " + path)
    return np.concatenate(frames)


def cmd_match(a):
    ref, src = sample_frames(a.reference), sample_frames(a.input)
    mu_r, sd_r, mu_s, sd_s = ref.mean(0), ref.std(0) + 1e-6, src.mean(0), src.std(0) + 1e-6
    g = _grid()
    # Reinhard-style per-channel mean/std transfer, blended by strength
    data = np.clip(g + a.strength * (((g - mu_s) * (sd_r / sd_s) + mu_r) - g), 0, 1)
    lut = Path(a.output).with_suffix(".match.cube")
    write_cube(lut, data, "shot_match")
    ffmpeg(["-i", a.input, "-vf", f"lut3d=file='{ff_escape_path(lut)}':interp=tetrahedral", *encode_args(), a.output])
    print("match LUT saved:", lut)


FONT = "fontfile='C\\:/Windows/Fonts/arialbd.ttf'"  # explicit: the Gyan build ships no fontconfig file


def cmd_compare(a):
    ffmpeg(["-ss", str(a.t), "-i", a.before, "-ss", str(a.t), "-i", a.after, "-filter_complex",
            f"[0:v]scale=960:-2,drawtext={FONT}:text='BEFORE':x=20:y=20:fontsize=36:fontcolor=white:box=1:boxcolor=black@0.5[l];"
            f"[1:v]scale=960:-2,drawtext={FONT}:text='AFTER':x=20:y=20:fontsize=36:fontcolor=white:box=1:boxcolor=black@0.5[r];"
            "[l][r]hstack,format=yuvj420p", "-frames:v", "1", a.output])


def cmd_scopes(a):
    ffmpeg(["-ss", str(a.t), "-i", a.input, "-filter_complex",
            "[0:v]scale=640:-2,format=yuv444p,split=4[a][b][c][d];[b]waveform=mode=column:display=overlay:intensity=0.5,scale=640:360[w];"
            "[c]vectorscope=mode=color3:graticule=green,scale=360:360,pad=640:360:(ow-iw)/2:0[v];"
            "[d]histogram=display_mode=overlay,scale=640:360[h];[a]scale=640:360[s];"
            "[s]format=gbrp[s2];[w]format=gbrp[w2];[v]format=gbrp[v2];[h]format=gbrp[h2];"
            "[s2][w2]hstack[top];[v2][h2]hstack[bot];[top][bot]vstack,format=yuvj420p", "-frames:v", "1", a.output])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    x = s.add_parser("makeluts"); x.add_argument("--out"); x.set_defaults(f=cmd_makeluts)
    x = s.add_parser("correct"); x.add_argument("input"); x.add_argument("output")
    x.add_argument("--wb", default="auto", choices=["auto", "none"]); x.add_argument("--contrast", type=float, default=1.05)
    x.add_argument("--saturation", type=float, default=1.05); x.add_argument("--gamma", type=float, default=1.0)
    x.add_argument("--temp", type=int, help="colour temperature in K, e.g. 5600"); x.set_defaults(f=cmd_correct)
    x = s.add_parser("apply"); x.add_argument("input"); x.add_argument("output"); x.add_argument("--lut", required=True)
    x.add_argument("--strength", type=float, default=0.85); x.add_argument("--grain", type=int, default=0)
    x.add_argument("--vignette", action="store_true"); x.add_argument("--bars", type=float, help="letterbox aspect, e.g. 2.39")
    x.set_defaults(f=cmd_apply)
    x = s.add_parser("match"); x.add_argument("reference"); x.add_argument("input"); x.add_argument("output")
    x.add_argument("--strength", type=float, default=0.8); x.set_defaults(f=cmd_match)
    x = s.add_parser("compare"); x.add_argument("before"); x.add_argument("after"); x.add_argument("output")
    x.add_argument("--t", type=float, default=1.0); x.set_defaults(f=cmd_compare)
    x = s.add_parser("scopes"); x.add_argument("input"); x.add_argument("output"); x.add_argument("--t", type=float, default=1.0)
    x.set_defaults(f=cmd_scopes)
    a = p.parse_args(); a.f(a)


if __name__ == "__main__":
    main()
