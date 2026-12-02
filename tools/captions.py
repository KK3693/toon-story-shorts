#!/usr/bin/env python3
"""captions.py - Ricks-style one-word burned-in captions from word timings.

Usage:
  python captions.py words.json captions.ass [--w 1080 --h 1920] [--y 0.63] [--size 0.036] [--per-card 1]
  ffmpeg -i video.mp4 -vf "ass=captions.ass:fontsdir=<tools>/fonts" -c:a copy captioned.mp4

words.json: [{"w"|"word": "He", "s"|"start": 0.08, "e"|"end": 0.20}, ...]  (kit timing.py or faster-whisper)
Measured reference style: one word per card (sometimes 2-3 short words), white heavy rounded sans, black stroke,
soft shadow, centred at ~58-70 % of frame height, hard swap on each word, no animation, punctuation kept.
Short function words (a, the, of, to, in...) are merged into the next word when the gap is tiny, like the reference.
"""
import json, sys, argparse

SHORT = {"a", "an", "the", "of", "to", "in", "on", "at", "is", "it", "and", "or", "he", "i", "by", "for"}


def ts(t):
    t = max(0.0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("words"); ap.add_argument("out")
    ap.add_argument("--w", type=int, default=1080); ap.add_argument("--h", type=int, default=1920)
    ap.add_argument("--y", type=float, default=0.63, help="caption centre as fraction of height")
    ap.add_argument("--size", type=float, default=0.036, help="font size as fraction of height")
    ap.add_argument("--per-card", type=int, default=1, help="max words per card (1 = reference style)")
    ap.add_argument("--font", default="Nunito Black")
    a = ap.parse_args()
    raw = json.load(open(a.words))
    W = [dict(w=(x.get("w") or x.get("word") or "").strip(), s=float(x.get("s", x.get("start"))),
              e=float(x.get("e", x.get("end")))) for x in raw]
    W = [x for x in W if x["w"]]
    # group: merge a short function word into the following word (reference shows "dug a", "he'd do")
    cards, i = [], 0
    while i < len(W):
        grp = [W[i]]
        while (len(grp) < max(a.per_card, 2) and grp[-1]["w"].lower().strip(",.") in SHORT and i + 1 < len(W)
               and W[i + 1]["s"] - grp[-1]["e"] < 0.12 and not grp[-1]["w"].endswith((".", "?", "!", ","))):
            i += 1; grp.append(W[i])
        while len(grp) < a.per_card and i + 1 < len(W) and not grp[-1]["w"].endswith((".", "?", "!", ",")):
            i += 1; grp.append(W[i])
        cards.append(dict(text=" ".join(x["w"] for x in grp), s=grp[0]["s"], e=grp[-1]["e"])); i += 1
    fs = round(a.h * a.size * 1.35)  # ASS size ~ cap height x 1.35
    outline = round(a.h * 0.0042); shadow = round(a.h * 0.0016)
    x, y = a.w // 2, round(a.h * a.y)
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {a.w}
PlayResY: {a.h}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{a.font},{fs},&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,{outline},{shadow},5,40,40,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    for k, c in enumerate(cards):
        end = cards[k + 1]["s"] if k + 1 < len(cards) else c["e"] + 0.4
        end = min(end, c["e"] + 0.35)          # nothing on screen during long pauses
        txt = c["text"].replace("{", "(").replace("}", ")")
        lines.append(f"Dialogue: 0,{ts(c['s'])},{ts(end)},Cap,,0,0,0,,{{\\pos({x},{y})}}{txt}")
    open(a.out, "w", encoding="utf-8").write(head + "\n".join(lines) + "\n")
    print(f"{len(cards)} caption cards from {len(W)} words -> {a.out}")


if __name__ == "__main__":
    main()
