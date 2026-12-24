"""Motion graphics and kinetic typography rendered with libass + FFmpeg (no After Effects needed).

  motion.py kinetic spec.json out.mov [--w 1920 --h 1080 --alpha]     # kinetic typography sequence
  motion.py lowerthird "Jane Doe" "Founder, Acme" out.mov [--dur 5 --alpha --accent 00A5FF]
  motion.py title "CHAPTER ONE" out.mov [--sub "The beginning" --dur 4 --style cinematic|punch|typewriter]
  motion.py overlay base.mp4 gfx.mov out.mp4 --at 3.0                  # composite an alpha graphic
  motion.py progress in.mp4 out.mp4 [--color 00A5FF --height 8]        # retention progress bar

kinetic spec.json:
  {"bg":"101010","items":[{"text":"STOP","at":0.0,"dur":0.8,"anim":"slam","size":180},
                          {"text":"scrolling.","at":0.8,"dur":1.2,"anim":"slide_up","color":"00E5FF"}]}
anims: slam, pop, slide_up, slide_left, fade, typewriter, spin_in, blur_in
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "video-toolkit" / "scripts"))
from vcommon import ffmpeg, ff_escape_path, duration, probe, video_stream  # noqa: E402


def t(sec):
    h, r = divmod(max(sec, 0), 3600); m, s = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def bgr(hexrgb):
    hexrgb = hexrgb.lstrip("#")
    return f"&H00{hexrgb[4:6]}{hexrgb[2:4]}{hexrgb[0:2]}&".upper()


def ass_doc(w, h, events, font="Arial Black", size=120):
    return ("[Script Info]\nScriptType: v4.00+\nScaledBorderAndShadow: yes\n"
            f"PlayResX: {w}\nPlayResY: {h}\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
            "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
            f"Style: K,{font},{size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,0,0,5,40,40,40,1\n"
            f"Style: Sub,Arial,{int(size * 0.4)},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,2,0,1,0,0,5,40,40,40,1\n\n"
            "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n" + "".join(events))


def anim_tags(kind, w, h, x, y, d_ms):
    if kind == "slam":
        return f"\\pos({x},{y})\\fscx250\\fscy250\\alpha&HFF&\\t(0,120,\\fscx100\\fscy100\\alpha&H00&)"
    if kind == "pop":
        return f"\\pos({x},{y})\\fscx0\\fscy0\\t(0,140,\\fscx115\\fscy115)\\t(140,220,\\fscx100\\fscy100)"
    if kind == "slide_up":
        return f"\\move({x},{y + h // 8},{x},{y},0,220)\\fad(150,0)"
    if kind == "slide_left":
        return f"\\move({x + w // 3},{y},{x},{y},0,250)\\fad(120,0)"
    if kind == "spin_in":
        return f"\\pos({x},{y})\\frz-90\\fscx40\\fscy40\\t(0,250,\\frz0\\fscx100\\fscy100)\\fad(100,0)"
    if kind == "blur_in":
        return f"\\pos({x},{y})\\blur20\\alpha&HFF&\\t(0,300,\\blur0\\alpha&H00&)"
    return f"\\pos({x},{y})\\fad(200,200)"  # fade


def render_ass(ass_text, out, w, h, dur, alpha, bg="000000", base_name=None):
    ass_path = Path(out).with_suffix(".ass")
    ass_path.write_text(ass_text, encoding="utf-8")
    if alpha:
        # libass does not write an alpha channel, so render a white-on-black matte from the same events
        # (all colours -> white, alpha bytes kept) and alphamerge it onto the colour pass.
        mask_path = Path(out).with_suffix(".mask.ass")
        mask_path.write_text(re.sub(r"&H([0-9A-Fa-f]{2})[0-9A-Fa-f]{6}", r"&H\g<1>FFFFFF", ass_text), encoding="utf-8")
        base = f"color=c=black:s={w}x{h}:r=30:d={dur}"
        fc = (f"{base},ass='{ff_escape_path(ass_path)}',format=rgb24[c];"
              f"{base},ass='{ff_escape_path(mask_path)}',format=gray[m];[c][m]alphamerge,format=yuva444p10le[v]")
        ffmpeg(["-filter_complex", fc, "-map", "[v]", "-c:v", "prores_ks", "-profile:v", "4444",
                "-pix_fmt", "yuva444p10le", out])
        mask_path.unlink(missing_ok=True)
    else:
        ffmpeg(["-f", "lavfi", "-i", f"color=c=0x{bg}:s={w}x{h}:r=30:d={dur}", "-vf", f"ass='{ff_escape_path(ass_path)}'",
                "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", out])
    print("wrote", out, "(ASS kept for editing:", ass_path, ")")


def cmd_kinetic(a):
    spec = json.loads(Path(a.spec).read_text(encoding="utf-8-sig"))
    w, h, ev = a.w, a.h, []
    total = 0
    for it in spec["items"]:
        st, du = float(it["at"]), float(it["dur"])
        total = max(total, st + du)
        x, y = it.get("x", w // 2), it.get("y", h // 2)
        tags = anim_tags(it.get("anim", "fade"), w, h, x, y, int(du * 1000))
        tags += f"\\fs{it.get('size', 120)}\\c{bgr(it.get('color', 'FFFFFF'))}"
        text = it["text"]
        if it.get("anim") == "typewriter":
            per = du * 0.6 / max(len(text), 1)
            text = "".join(f"{{\\alpha&HFF&\\t({int(i * per * 1000)},{int(i * per * 1000) + 1},\\alpha&H00&)}}{c}"
                           for i, c in enumerate(text))
            tags = f"\\pos({x},{y})\\fs{it.get('size', 120)}\\c{bgr(it.get('color', 'FFFFFF'))}"
        ev.append(f"Dialogue: 0,{t(st)},{t(st + du)},K,,0,0,0,,{{{tags}}}{text}\n")
    render_ass(ass_doc(w, h, ev, spec.get("font", "Arial Black")), a.output, w, h, spec.get("duration", total + 0.3),
               a.alpha, spec.get("bg", "000000"))


def cmd_lowerthird(a):
    w, h = a.w, a.h
    x0, y0 = int(w * 0.06), int(h * 0.78)
    bar_w, bar_h = int(w * 0.32), int(h * 0.11)
    acc = bgr(a.accent)
    d = a.dur
    ev = [
        # accent bar wipes in, holds, wipes out
        f"Dialogue: 0,{t(0)},{t(d)},K,,0,0,0,,{{\\an7\\pos({x0},{y0})\\c{acc}\\bord0\\shad0\\p1"
        f"\\clip(0,0,0,{h})\\t(0,350,\\clip(0,0,{w},{h}))\\t({int(d * 1000) - 350},{int(d * 1000)},\\clip(0,0,0,{h}))}}"
        f"m 0 0 l 12 0 12 {bar_h} 0 {bar_h}{{\\p0}}\n",
        f"Dialogue: 1,{t(0.15)},{t(d)},K,,0,0,0,,{{\\an7\\fs{int(bar_h * 0.5)}\\move({x0 - 40},{y0 - 4},{x0 + 28},{y0 - 4},0,300)"
        f"\\fad(200,250)}}{a.name}\n",
        f"Dialogue: 1,{t(0.35)},{t(d)},Sub,,0,0,0,,{{\\an7\\fs{int(bar_h * 0.3)}\\move({x0 - 40},{y0 + int(bar_h * 0.55)},"
        f"{x0 + 28},{y0 + int(bar_h * 0.55)},0,300)\\fad(200,250)}}{a.role}\n",
    ]
    _ = bar_w
    render_ass(ass_doc(w, h, ev), a.output, w, h, d, a.alpha)


def cmd_title(a):
    w, h, d = a.w, a.h, a.dur
    cx, cy = w // 2, h // 2
    ev = []
    if a.style == "cinematic":
        ev.append(f"Dialogue: 0,{t(0)},{t(d)},K,,0,0,0,,{{\\pos({cx},{cy})\\fsp40\\blur8\\alpha&HFF&"
                  f"\\t(0,900,\\fsp12\\blur0\\alpha&H00&)\\fad(0,600)\\fnArial\\b0\\fs{int(h * 0.09)}}}{a.text}\n")
    elif a.style == "punch":
        ev.append(f"Dialogue: 0,{t(0)},{t(d)},K,,0,0,0,,{{\\pos({cx},{cy})\\fscx300\\fscy300\\t(0,150,\\fscx100\\fscy100)"
                  f"\\fad(0,200)\\fs{int(h * 0.14)}}}{a.text}\n")
    else:  # typewriter
        per = min(0.08, d * 0.5 / max(len(a.text), 1))
        txt = "".join(f"{{\\alpha&HFF&\\t({int(i * per * 1000)},{int(i * per * 1000) + 1},\\alpha&H00&)}}{c}" for i, c in enumerate(a.text))
        ev.append(f"Dialogue: 0,{t(0)},{t(d)},K,,0,0,0,,{{\\pos({cx},{cy})\\fnConsolas\\fs{int(h * 0.08)}\\fad(0,300)}}{txt}\n")
    if a.sub:
        ev.append(f"Dialogue: 0,{t(0.6)},{t(d)},Sub,,0,0,0,,{{\\pos({cx},{cy + int(h * 0.1)})\\fad(400,500)}}{a.sub}\n")
    render_ass(ass_doc(w, h, ev, size=int(h * 0.1)), a.output, w, h, d, a.alpha, a.bg)


def cmd_overlay(a):
    ffmpeg(["-i", a.base, "-itsoffset", str(a.at), "-i", a.gfx, "-filter_complex",
            "[1:v]format=yuva420p[g];[0:v][g]overlay=eof_action=pass:format=auto[v]", "-map", "[v]", "-map", "0:a?",
            "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "copy", a.output])


def cmd_progress(a):
    d = duration(a.input)
    vs = video_stream(probe(a.input))
    ffmpeg(["-i", a.input, "-filter_complex",
            f"color=c=0x{a.color}:s={vs['width']}x{a.height}:r=30[b];"
            f"[0:v][b]overlay=x='-w+w*t/{d:.3f}':y=H-{a.height}:shortest=1:eval=frame[o]",
            "-map", "[o]", "-map", "0:a?", "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "copy", a.output])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)

    def common(x):
        x.add_argument("--w", type=int, default=1920); x.add_argument("--h", type=int, default=1080)
        x.add_argument("--alpha", action="store_true", help="transparent ProRes 4444 .mov for overlaying")
    x = s.add_parser("kinetic"); x.add_argument("spec"); x.add_argument("output"); common(x); x.set_defaults(f=cmd_kinetic)
    x = s.add_parser("lowerthird"); x.add_argument("name"); x.add_argument("role"); x.add_argument("output"); common(x)
    x.add_argument("--dur", type=float, default=5); x.add_argument("--accent", default="00A5FF"); x.set_defaults(f=cmd_lowerthird)
    x = s.add_parser("title"); x.add_argument("text"); x.add_argument("output"); common(x)
    x.add_argument("--sub"); x.add_argument("--dur", type=float, default=4); x.add_argument("--bg", default="000000")
    x.add_argument("--style", default="cinematic", choices=["cinematic", "punch", "typewriter"]); x.set_defaults(f=cmd_title)
    x = s.add_parser("overlay"); x.add_argument("base"); x.add_argument("gfx"); x.add_argument("output")
    x.add_argument("--at", type=float, default=0); x.set_defaults(f=cmd_overlay)
    x = s.add_parser("progress"); x.add_argument("input"); x.add_argument("output")
    x.add_argument("--color", default="00A5FF"); x.add_argument("--height", type=int, default=8); x.set_defaults(f=cmd_progress)
    a = p.parse_args(); a.f(a)


if __name__ == "__main__":
    main()
