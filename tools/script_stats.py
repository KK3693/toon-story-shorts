#!/usr/bin/env python3
"""script_stats.py - pacing + structure check for a narrated short.

Usage:
  python script_stats.py words.json            # [{"word": "He", "start": 0.08, "end": 0.2}, ...]
  python script_stats.py voice.wav --whisper   # transcribe first with faster-whisper (word timestamps)

Prints: words/s, first-word time, total and longest pauses, sentence lengths, where questions and
"You see," / "Well, it's called" land (seconds and % of runtime), plus PASS/FIX against the targets.
"""
import json, re, sys, statistics as st

TARGET = dict(wps=(3.6, 4.1), first_word_max=0.15, longest_pause_max=0.9, words=(200, 260),
              reveal_pct=(0.55, 0.85), sent_len_med=(10, 17))


def load(path, whisper):
    if not whisper:
        return json.load(open(path))
    from faster_whisper import WhisperModel  # pip install faster-whisper
    m = WhisperModel("small.en", compute_type="int8")
    segs, _ = m.transcribe(path, word_timestamps=True, vad_filter=False)
    return [dict(word=w.word.strip(), start=w.start, end=w.end) for s in segs for w in s.words]


def main():
    words = load(sys.argv[1], "--whisper" in sys.argv)
    toks = [w["word"].strip() for w in words if w["word"].strip()]
    t0, t1 = words[0]["start"], words[-1]["end"]
    gaps = [b["start"] - a["end"] for a, b in zip(words, words[1:])]
    wps = len(toks) / (t1 - t0)
    text = " ".join(toks)
    sents = [s for s in re.split(r"(?<=[.?!])\s+", text) if s.strip()]
    slen = [len(s.split()) for s in sents]
    marks = []
    for i, w in enumerate(toks):
        nxt = toks[i + 1].lower() if i + 1 < len(toks) else ""
        if w.lower().startswith("you") and nxt.startswith("see"):
            marks.append(("YOU SEE", words[i]["start"]))
        if w.lower().startswith("well") and nxt.startswith("it"):
            marks.append(("WELL IT'S", words[i]["start"]))
        if w.endswith("?"):
            marks.append(("QUESTION", words[i]["start"]))
    dur = t1
    late_reveal = [t for k, t in marks if k in ("YOU SEE", "WELL IT'S") and t / dur > 0.4]
    res = dict(words=len(toks), duration=round(dur, 2), wps=round(wps, 2), first_word=round(t0, 2),
               total_pause_over_0_25=round(sum(g for g in gaps if g > 0.25), 2), longest_pause=round(max(gaps), 2),
               sentences=len(sents), sentence_len_median=st.median(slen), hook=sents[0],
               hook_words=slen[0], marks=[(k, round(t, 1), f"{t / dur:.0%}") for k, t in marks])
    print(json.dumps(res, indent=1))
    chk = [("words/s", TARGET["wps"][0] <= wps <= TARGET["wps"][1]),
           ("voice starts by 0.15 s", t0 <= TARGET["first_word_max"]),
           ("no pause > 0.9 s", max(gaps) <= TARGET["longest_pause_max"]),
           ("200-260 words", TARGET["words"][0] <= len(toks) <= TARGET["words"][1]),
           ("hook is one sentence <= 19 words", slen[0] <= 19),
           ("reveal at 55-85 %", any(TARGET["reveal_pct"][0] <= t / dur <= TARGET["reveal_pct"][1] for t in late_reveal)),
           ("median sentence 10-17 words", TARGET["sent_len_med"][0] <= st.median(slen) <= TARGET["sent_len_med"][1])]
    for name, ok in chk:
        print(("PASS  " if ok else "FIX   ") + name)


if __name__ == "__main__":
    main()
