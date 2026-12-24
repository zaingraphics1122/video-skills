"""Automatic subtitles, multilingual captions and animated (kinetic) caption styles.

  captions.py transcribe in.mp4 --out base [--model small] [--lang en] [--translate]
       -> base.srt, base.words.json, base.txt   (--translate = Whisper translate-to-English)
  captions.py style base.words.json out.ass --preset pop [--w 1080 --h 1920 --words 3]
  captions.py srt2ass in.srt out.ass --preset clean [--w 1920 --h 1080]
  captions.py burn in.mp4 subs.ass out.mp4
  captions.py soft in.mp4 subs.srt out.mp4 --lang eng       # selectable subtitle track (mp4 mov_text)

Presets: clean (broadcast lower subtitle), bold (YouTube heavy outline), pop (word-by-word scale-pop
highlight, Shorts/Reels), karaoke (sweeping fill), box (boxed text, documentary), hormozi (all caps, big, yellow active word)
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "video-toolkit" / "scripts"))
from vcommon import ffmpeg, ff_escape_path  # noqa: E402

FONT = "Arial Black"


def ts_srt(t):
    h, r = divmod(t, 3600); m, s = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int(round((s % 1) * 1000)) % 1000:03d}"


def ts_ass(t):
    h, r = divmod(max(t, 0), 3600); m, s = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


MODELS_DIR = Path.home() / "video-env" / "models"


def cmd_transcribe(a):
    import os
    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")  # the Xet download backend stalls on this machine
    from faster_whisper import WhisperModel
    local = MODELS_DIR / f"faster-whisper-{a.model}"
    src = str(local) if (local / "model.bin").exists() else a.model
    print(f"model: {src}", file=sys.stderr)
    model = WhisperModel(src, device="cpu", compute_type="int8")
    # Decode with our FFmpeg instead of faster-whisper's PyAV path (version-fragile): 16 kHz mono float32
    import subprocess
    import numpy as np
    from vcommon import tool
    pcm = subprocess.run([tool("ffmpeg"), "-v", "error", "-i", a.input, "-vn", "-ac", "1", "-ar", "16000",
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    audio = np.frombuffer(pcm, np.float32)
    segs, info = model.transcribe(audio, language=a.lang, task="translate" if a.translate else "transcribe",
                                  word_timestamps=True, vad_filter=True)
    print(f"language={info.language} p={info.language_probability:.2f}", file=sys.stderr)
    srt, words, text = [], [], []
    for i, s in enumerate(segs, start=1):
        srt.append(f"{i}\n{ts_srt(s.start)} --> {ts_srt(s.end)}\n{s.text.strip()}\n")
        text.append(s.text.strip())
        for w in (s.words or []):
            words.append({"w": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3), "p": round(w.probability, 3)})
    base = Path(a.out)
    base.with_suffix(".srt").write_text("\n".join(srt), encoding="utf-8")
    base.with_suffix(".words.json").write_text(json.dumps({"language": info.language, "words": words}, ensure_ascii=False, indent=1), encoding="utf-8")
    base.with_suffix(".txt").write_text("\n".join(text), encoding="utf-8")
    print(f"wrote {base}.srt / .words.json / .txt ({len(words)} words)")


def header(w, h, preset):
    fs = int(h * (0.075 if preset in ("pop", "hormozi") else 0.055 if preset == "bold" else 0.045))
    if w > h:  # landscape: smaller text
        fs = int(fs * 0.85)
    mv = int(h * (0.28 if h > w else 0.07))  # vertical: above platform UI
    styles = {
        "clean":   f"Style: Default,Arial,{fs},&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,2,1,2,60,60,{mv},1",
        "bold":    f"Style: Default,{FONT},{fs},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,5,2,2,60,60,{mv},1",
        "pop":     f"Style: Default,{FONT},{fs},&H00FFFFFF,&H0000E5FF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,6,3,2,60,60,{mv},1",
        "karaoke": f"Style: Default,{FONT},{fs},&H0000E5FF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,5,2,2,60,60,{mv},1",
        "box":     f"Style: Default,Arial,{fs},&H00FFFFFF,&H00FFFFFF,&H00000000,&HA0000000,0,0,0,0,100,100,0,0,3,10,0,2,60,60,{mv},1",
        "hormozi": f"Style: Default,{FONT},{fs},&H00FFFFFF,&H0000FFFF,&H00000000,&H96000000,-1,0,0,0,100,100,1,0,1,7,4,2,60,60,{mv},1",
    }
    return ("[Script Info]\nScriptType: v4.00+\nWrapStyle: 0\nScaledBorderAndShadow: yes\n"
            f"PlayResX: {w}\nPlayResY: {h}\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
            "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
            f"{styles[preset]}\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")


def ev(start, end, text):
    return f"Dialogue: 0,{ts_ass(start)},{ts_ass(end)},Default,,0,0,0,,{text}\n"


def chunk(words, n, max_gap=0.6):
    group = []
    for w in words:
        if group and (len(group) >= n or w["start"] - group[-1]["end"] > max_gap or group[-1]["w"].endswith((".", "?", "!"))):
            yield group; group = []
        group.append(w)
    if group:
        yield group


def cmd_style(a):
    data = json.loads(Path(a.words).read_text(encoding="utf-8-sig"))
    words = data["words"] if isinstance(data, dict) else data
    out = [header(a.w, a.h, a.preset)]
    yellow, white = r"\c&H0000E5FF&", r"\c&H00FFFFFF&"
    for g in chunk(words, a.per_card):
        txt = [w["w"].upper() if a.preset in ("pop", "hormozi") else w["w"] for w in g]
        g_start, g_end = g[0]["start"], max(g[-1]["end"], g[0]["start"] + 0.4)
        if a.preset == "karaoke":
            line = "".join(f"{{\\kf{int((w['end'] - w['start']) * 100)}}}{t} " for w, t in zip(g, txt))
            out.append(ev(g_start, g_end, line.strip()))
        elif a.preset in ("pop", "hormozi"):
            for i, w in enumerate(g):  # one event per active word: active word coloured + scale pop
                end = g[i + 1]["start"] if i + 1 < len(g) else g_end
                parts = []
                for j, t in enumerate(txt):
                    if j == i:
                        parts.append(f"{{{yellow}\\fscx115\\fscy115\\t(0,90,\\fscx100\\fscy100)}}{t}{{{white}}}")
                    else:
                        parts.append(t)
                intro = r"{\fad(40,0)}" if i == 0 else ""
                out.append(ev(w["start"], end, intro + " ".join(parts)))
        else:
            out.append(ev(g_start, g_end, r"{\fad(80,80)}" + " ".join(txt)))
    Path(a.output).write_text("".join(out), encoding="utf-8")
    print("wrote", a.output)


def parse_srt(path):
    import srt
    return list(srt.parse(Path(path).read_text(encoding="utf-8-sig")))


def cmd_srt2ass(a):
    out = [header(a.w, a.h, a.preset)]
    for s in parse_srt(a.input):
        out.append(ev(s.start.total_seconds(), s.end.total_seconds(), r"{\fad(80,80)}" + s.content.replace("\n", r"\N")))
    Path(a.output).write_text("".join(out), encoding="utf-8")
    print("wrote", a.output)


def cmd_burn(a):
    flt = "ass" if a.subs.lower().endswith(".ass") else "subtitles"
    vf = f"{flt}='{ff_escape_path(a.subs)}'"
    if a.fontsdir:
        vf += f":fontsdir='{ff_escape_path(a.fontsdir)}'"
    ffmpeg(["-i", a.input, "-vf", vf, "-c:v", "libx264", "-crf", "17", "-preset", "medium",
            "-pix_fmt", "yuv420p", "-c:a", "copy", a.output])


def cmd_soft(a):
    ffmpeg(["-i", a.input, "-i", a.subs, "-map", "0", "-map", "1", "-c", "copy", "-c:s", "mov_text",
            "-metadata:s:s:0", f"language={a.lang}", a.output])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    x = s.add_parser("transcribe"); x.add_argument("input"); x.add_argument("--out", required=True)
    x.add_argument("--model", default="small"); x.add_argument("--lang"); x.add_argument("--translate", action="store_true")
    x.set_defaults(f=cmd_transcribe)
    presets = ["clean", "bold", "pop", "karaoke", "box", "hormozi"]
    x = s.add_parser("style"); x.add_argument("words"); x.add_argument("output")
    x.add_argument("--preset", default="pop", choices=presets); x.add_argument("--w", type=int, default=1080)
    x.add_argument("--h", type=int, default=1920); x.add_argument("--words", dest="per_card", type=int, default=3); x.set_defaults(f=cmd_style)
    x = s.add_parser("srt2ass"); x.add_argument("input"); x.add_argument("output")
    x.add_argument("--preset", default="clean", choices=presets); x.add_argument("--w", type=int, default=1920)
    x.add_argument("--h", type=int, default=1080); x.set_defaults(f=cmd_srt2ass)
    x = s.add_parser("burn"); x.add_argument("input"); x.add_argument("subs"); x.add_argument("output")
    x.add_argument("--fontsdir"); x.set_defaults(f=cmd_burn)
    x = s.add_parser("soft"); x.add_argument("input"); x.add_argument("subs"); x.add_argument("output")
    x.add_argument("--lang", default="eng"); x.set_defaults(f=cmd_soft)
    a = p.parse_args(); a.f(a)


if __name__ == "__main__":
    main()
