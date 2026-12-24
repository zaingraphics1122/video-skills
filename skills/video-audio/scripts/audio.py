"""Voice enhancement, noise reduction, loudness, music ducking and sound-design layering.

  audio.py measure in.mp4
  audio.py enhance in.mp4 out.mp4 [--preset podcast|voiceover|interview|outdoor] [--lufs -14]
  audio.py denoise in.wav out.wav [--strength 0.8]          # spectral noise reduction (noisereduce)
  audio.py duck video.mp4 music.mp3 out.mp4 [--music-db -18 --duck 10]
  audio.py sfx video.mp4 plan.json out.mp4                   # [{"file":"whoosh.wav","at":3.2,"db":-6}]
  audio.py extract in.mp4 out.wav
"""
import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "video-toolkit" / "scripts"))
from vcommon import ffmpeg, probe, video_stream  # noqa: E402

VOICE_PRESETS = {
    # highpass rumble, gentle denoise, de-ess, EQ presence, compression, limiter
    "podcast":   "highpass=f=80,afftdn=nf=-25:tn=1,deesser=i=0.4,equalizer=f=200:t=q:w=1:g=-2,"
                 "equalizer=f=3500:t=q:w=1.2:g=3,equalizer=f=10000:t=h:w=2000:g=2,"
                 "acompressor=threshold=-20dB:ratio=3:attack=10:release=150:makeup=3",
    "voiceover": "highpass=f=70,afftdn=nf=-30,deesser=i=0.5,equalizer=f=120:t=q:w=1:g=2,"
                 "equalizer=f=4000:t=q:w=1:g=2.5,acompressor=threshold=-18dB:ratio=4:attack=5:release=120:makeup=4",
    "interview": "highpass=f=90,afftdn=nf=-22:tn=1,deesser=i=0.3,equalizer=f=300:t=q:w=1:g=-2,"
                 "equalizer=f=3000:t=q:w=1:g=2,acompressor=threshold=-22dB:ratio=2.5:attack=15:release=200:makeup=2",
    "outdoor":   "highpass=f=120,afftdn=nf=-20:tn=1,anlmdn=s=7,lowpass=f=12000,deesser=i=0.4,"
                 "equalizer=f=3000:t=q:w=1:g=3,acompressor=threshold=-20dB:ratio=3:makeup=3",
}


def measure(path):
    r = ffmpeg(["-i", path, "-af", "loudnorm=print_format=json", "-vn", "-f", "null", "-"], capture=True)
    js = r.stderr[r.stderr.rfind("{"): r.stderr.rfind("}") + 1]
    return json.loads(js)


def two_pass_loudnorm(path, pre_chain, lufs, tp=-1.0, lra=11):
    """Measure after pre_chain, then return a linear-mode loudnorm filter string."""
    af = (pre_chain + "," if pre_chain else "") + f"loudnorm=I={lufs}:TP={tp}:LRA={lra}:print_format=json"
    r = ffmpeg(["-i", path, "-af", af, "-vn", "-f", "null", "-"], capture=True)
    m = json.loads(r.stderr[r.stderr.rfind("{"): r.stderr.rfind("}") + 1])
    return (f"loudnorm=I={lufs}:TP={tp}:LRA={lra}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
            f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")


def out_codec_args(src, dst):
    has_v = video_stream(probe(src)) is not None and Path(dst).suffix.lower() in (".mp4", ".mov", ".mkv")
    a = ["-c:v", "copy"] if has_v else ["-vn"]
    ext = Path(dst).suffix.lower()
    a += ["-c:a", "pcm_s24le"] if ext == ".wav" else (["-c:a", "libmp3lame", "-b:a", "192k"] if ext == ".mp3"
                                                     else ["-c:a", "aac", "-b:a", "256k"])
    return a + ["-ar", "48000"]


def cmd_measure(a):
    m = measure(a.input)
    print(json.dumps({"integrated_lufs": float(m["input_i"]), "true_peak": float(m["input_tp"]),
                      "lra": float(m["input_lra"]), "threshold": float(m["input_thresh"])}, indent=2))


def cmd_enhance(a):
    # limit peaks *before* the measured loudnorm pass so the final gain lands on target with TP headroom
    chain = VOICE_PRESETS[a.preset] + ",alimiter=limit=0.5:level=false:attack=2:release=50"
    ln = two_pass_loudnorm(a.input, chain, a.lufs, tp=-1.5)
    ffmpeg(["-i", a.input, "-af", f"{chain},{ln}", *out_codec_args(a.input, a.output), a.output])


def cmd_denoise(a):
    import noisereduce as nr
    import soundfile as sf
    with tempfile.TemporaryDirectory() as td:
        wav = Path(td) / "in.wav"
        ffmpeg(["-i", a.input, "-vn", "-ac", "1", "-ar", "48000", str(wav)], capture=True)
        data, sr = sf.read(str(wav))
        clean = nr.reduce_noise(y=data, sr=sr, prop_decrease=a.strength, stationary=a.stationary)
        sf.write(a.output, clean, sr, subtype="PCM_24")
    print("wrote", a.output)


def cmd_duck(a):
    fc = (f"[1:a]volume={a.music_db}dB,aloop=loop=-1:size=2e9[m];"
          f"[0:a]asplit=2[v][sc];"
          f"[m][sc]sidechaincompress=threshold=0.03:ratio={a.duck}:attack=80:release=600[md];"
          f"[v][md]amix=inputs=2:duration=first:dropout_transition=2:normalize=0,"
          f"loudnorm=I={a.lufs}:TP=-1:LRA=11[out]")
    ffmpeg(["-i", a.video, "-i", a.music, "-filter_complex", fc, "-map", "0:v?", "-map", "[out]",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", a.output])


def cmd_sfx(a):
    plan = json.loads(Path(a.plan).read_text(encoding="utf-8-sig"))
    args, fc, labels = ["-i", a.video], [], ["[0:a]"]
    for i, s in enumerate(plan, start=1):
        args += ["-i", s["file"]]
        ms = int(float(s["at"]) * 1000)
        fc.append(f"[{i}:a]volume={s.get('db', -6)}dB,adelay={ms}|{ms}[s{i}];")
        labels.append(f"[s{i}]")
    fc.append("".join(labels) + f"amix=inputs={len(labels)}:duration=first:normalize=0,alimiter=limit=0.9[out]")
    ffmpeg(args + ["-filter_complex", "".join(fc), "-map", "0:v?", "-map", "[out]",
                   "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", a.output])


def cmd_extract(a):
    ffmpeg(["-i", a.input, "-vn", "-c:a", "pcm_s24le", "-ar", "48000", a.output])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    x = s.add_parser("measure"); x.add_argument("input"); x.set_defaults(f=cmd_measure)
    x = s.add_parser("enhance"); x.add_argument("input"); x.add_argument("output")
    x.add_argument("--preset", default="podcast", choices=VOICE_PRESETS); x.add_argument("--lufs", type=float, default=-14)
    x.set_defaults(f=cmd_enhance)
    x = s.add_parser("denoise"); x.add_argument("input"); x.add_argument("output")
    x.add_argument("--strength", type=float, default=0.8); x.add_argument("--stationary", action="store_true"); x.set_defaults(f=cmd_denoise)
    x = s.add_parser("duck"); x.add_argument("video"); x.add_argument("music"); x.add_argument("output")
    x.add_argument("--music-db", type=float, default=-18); x.add_argument("--duck", type=float, default=8)
    x.add_argument("--lufs", type=float, default=-14); x.set_defaults(f=cmd_duck)
    x = s.add_parser("sfx"); x.add_argument("video"); x.add_argument("plan"); x.add_argument("output"); x.set_defaults(f=cmd_sfx)
    x = s.add_parser("extract"); x.add_argument("input"); x.add_argument("output"); x.set_defaults(f=cmd_extract)
    a = p.parse_args(); a.f(a)


if __name__ == "__main__":
    main()
