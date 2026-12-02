#!/usr/bin/env python3
"""mix.py - lock music + SFX to a fixed ratio under the voice, then write mix_raw.wav (48 kHz stereo).

Usage:
  python mix.py voice.(mp3|wav) music.wav sfx.wav [--music-db -9] [--sfx-db -9] [--out mix_raw.wav]

Levels are set against the voice's GATED RMS (only 50 ms blocks where the voice is active), so pauses don't skew it.
- music bed: --music-db below the voice (default -9 dB; the reference bed sits ~5-10 dB under speech;
  the cartoon-audio-short kit uses -6 dB, i.e. 50 %)
- SFX: --sfx-db below the voice, then peaks capped at 0.7 x the voice peak, so no hit pokes over the narration
One linear gain per stem; no ducking/compression here (finish.sh does the loudness step). The voice is never altered.
Prints measured levels so they can be checked. Needs ffmpeg + numpy.
"""
import argparse, subprocess, sys
import numpy as np

SR = 48000


def load(path):
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"])
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def gated_rms(x, gate_db=-45.0):
    mono = x.mean(1); n = int(SR * 0.05); k = len(mono) // n
    if k == 0:
        return float(np.sqrt(np.mean(mono ** 2)) + 1e-12)
    b = np.sqrt(np.mean(mono[:k * n].reshape(k, n) ** 2, 1)) + 1e-12
    act = b[20 * np.log10(b) > gate_db]          # blocks where the signal is actually present
    act = act if len(act) else b
    return float(np.sqrt(np.mean(act ** 2)))


def db(x): return 20 * np.log10(max(x, 1e-12))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("voice"); ap.add_argument("music"); ap.add_argument("sfx")
    ap.add_argument("--music-db", type=float, default=-9.0); ap.add_argument("--sfx-db", type=float, default=-9.0)
    ap.add_argument("--out", default="mix_raw.wav")
    a = ap.parse_args()
    v, m, s = load(a.voice), load(a.music), load(a.sfx)
    n = len(v)
    m = np.pad(m, ((0, max(0, n - len(m))), (0, 0)))[:n]; s = np.pad(s, ((0, max(0, n - len(s))), (0, 0)))[:n]
    rv = gated_rms(v); pv = float(np.abs(v).max())
    gm = (rv * 10 ** (a.music_db / 20)) / max(gated_rms(m, -60), 1e-9)
    m *= gm
    if np.abs(s).max() > 1e-6:
        gs = (rv * 10 ** (a.sfx_db / 20)) / max(gated_rms(s, -60), 1e-9)
        s *= gs
        pk = np.abs(s).max()
        if pk > 0.7 * pv:
            s *= 0.7 * pv / pk
    out = v + m + s
    pk = np.abs(out).max()
    if pk > 0.98:
        out *= 0.98 / pk
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ac", "2", "-ar", str(SR), "-i", "-", "-c:a", "pcm_s16le", a.out],
                   input=out.astype(np.float32).tobytes(), check=True)
    print(f"voice gated RMS {db(rv):.1f} dBFS, peak {db(pv):.1f}")
    print(f"music {db(gated_rms(m, -60)) - db(rv):+.1f} dB vs voice (target {a.music_db:+.1f})")
    if np.abs(s).max() > 1e-6:
        print(f"sfx   {db(gated_rms(s, -60)) - db(rv):+.1f} dB vs voice (target <= {a.sfx_db:+.1f}), sfx peak {db(np.abs(s).max()):.1f} dBFS")
    print(f"-> {a.out}  ({n / SR:.2f} s)")


if __name__ == "__main__":
    main()
