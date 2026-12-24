"""Retention and pacing analysis from a word-level transcript (video-captions words.json) and optional scene list.

  retention.py analyze base.words.json [--scenes scenes/scenes.json] [--format short|long] [--out report.json]
  retention.py candidates base.words.json [--min 20 --max 60 --top 8]   # short-clip candidates from a long video

Reports: hook length/density, words-per-minute per window, dead-air gaps, visual change rate (cuts/min),
filler words, longest stretches without a visual change, and flags against format targets.
"""
import argparse
import json
import re
from pathlib import Path

FILLERS = {"um", "uh", "erm", "ah", "like", "basically", "actually", "literally", "so", "you know", "i mean", "kind of", "sort of"}
TARGETS = {"short": {"hook_s": 2.0, "wpm": (160, 210), "cut_every_s": 3.0, "max_gap_s": 0.5},
           "long": {"hook_s": 30.0, "wpm": (140, 180), "cut_every_s": 8.0, "max_gap_s": 1.2}}
HOOK_WORDS = re.compile(r"\b(you|your|how|why|secret|mistake|never|stop|nobody|this|here's|what if|\d+)\b", re.I)


def load_words(p):
    d = json.loads(Path(p).read_text(encoding="utf-8-sig"))
    return d["words"] if isinstance(d, dict) else d


def cmd_analyze(a):
    words = load_words(a.words)
    tg = TARGETS[a.format]
    total = words[-1]["end"] if words else 0
    flags = []
    # pacing per 15 s window
    win, windows = 15.0, []
    t = 0.0
    while t < total:
        n = sum(1 for w in words if t <= w["start"] < t + win)
        span = min(win, total - t)  # last window may be partial
        if span >= 3.0:
            windows.append({"t": round(t, 1), "wpm": round(n * 60 / span)})
        t += win
    slow = [w for w in windows if w["wpm"] < tg["wpm"][0] * 0.75]
    if slow:
        flags.append(f"{len(slow)} slow window(s) (<{int(tg['wpm'][0] * 0.75)} wpm) at {[w['t'] for w in slow[:10]]}s")
    gaps = [{"at": round(words[i]["end"], 2), "len": round(words[i + 1]["start"] - words[i]["end"], 2)}
            for i in range(len(words) - 1) if words[i + 1]["start"] - words[i]["end"] > tg["max_gap_s"]]
    if gaps:
        flags.append(f"{len(gaps)} pauses longer than {tg['max_gap_s']}s (consider video-autocut silence)")
    fillers = [{"w": w["w"], "at": w["start"]} for w in words if w["w"].lower().strip(".,!?") in FILLERS]
    hook_text = " ".join(w["w"] for w in words if w["start"] < tg["hook_s"])
    hook_hits = len(HOOK_WORDS.findall(hook_text))
    if hook_hits == 0:
        flags.append("hook has no direct-address / curiosity words in the first "
                     f"{tg['hook_s']}s - open with the payoff, a question or a bold claim")
    report = {"duration_s": round(total, 1), "format": a.format, "word_count": len(words),
              "avg_wpm": round(len(words) * 60 / total) if total else 0, "hook_text": hook_text,
              "hook_curiosity_words": hook_hits, "pace_windows": windows, "long_pauses": gaps[:50],
              "filler_count": len(fillers), "fillers": fillers[:100]}
    if a.scenes:
        sc = json.loads(Path(a.scenes).read_text(encoding="utf-8-sig"))
        lengths = [s["length"] for s in sc]
        report["cuts_per_min"] = round(len(sc) * 60 / total, 1) if total else 0
        long_shots = [s for s in sc if s["length"] > tg["cut_every_s"] * 2]
        report["static_stretches"] = [{"start": s["start"], "len": s["length"]} for s in long_shots]
        if long_shots:
            flags.append(f"{len(long_shots)} shot(s) longer than {tg['cut_every_s'] * 2}s with no visual change - "
                         "add B-roll, punch-in zoom, text or a graphic")
        report["avg_shot_s"] = round(sum(lengths) / len(lengths), 2) if lengths else None
    report["flags"] = flags
    out = json.dumps(report, indent=2, ensure_ascii=False)
    if a.out:
        Path(a.out).write_text(out, encoding="utf-8")
    print(out if not a.out else f"report -> {a.out}\nflags:\n- " + "\n- ".join(flags or ["none"]))


def cmd_candidates(a):
    words = load_words(a.words)
    # sentence segmentation on punctuation / long pauses
    sents, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        nxt_gap = words[i + 1]["start"] - w["end"] if i + 1 < len(words) else 9
        if w["w"].endswith((".", "?", "!")) or nxt_gap > 0.8:
            sents.append(cur); cur = []
    if cur:
        sents.append(cur)
    cands = []
    for i in range(len(sents)):
        start, text, j = sents[i][0]["start"], [], i
        while j < len(sents) and sents[j][-1]["end"] - start <= a.max:
            text.append(" ".join(w["w"] for w in sents[j]))
            end = sents[j][-1]["end"]
            if end - start >= a.min:
                first = " ".join(w["w"] for w in sents[i])
                score = len(HOOK_WORDS.findall(first)) * 2 + ("?" in first) * 2 + len(re.findall(r"\d", " ".join(text))) * 0.3
                cands.append({"start": round(start, 2), "end": round(end, 2), "dur": round(end - start, 1),
                              "score": round(score, 2), "first_line": first, "text": " ".join(text)})
            j += 1
    cands.sort(key=lambda c: -c["score"])
    picked = []
    for c in cands:  # non-overlapping top N
        if all(c["end"] <= p["start"] or c["start"] >= p["end"] for p in picked):
            picked.append(c)
        if len(picked) >= a.top:
            break
    print(json.dumps(picked, indent=2, ensure_ascii=False))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    x = s.add_parser("analyze"); x.add_argument("words"); x.add_argument("--scenes")
    x.add_argument("--format", default="long", choices=TARGETS); x.add_argument("--out"); x.set_defaults(f=cmd_analyze)
    x = s.add_parser("candidates"); x.add_argument("words"); x.add_argument("--min", type=float, default=20)
    x.add_argument("--max", type=float, default=60); x.add_argument("--top", type=int, default=8); x.set_defaults(f=cmd_candidates)
    a = p.parse_args(); a.f(a)


if __name__ == "__main__":
    main()
