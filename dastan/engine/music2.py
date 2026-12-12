"""Calm cinematic background music for Dastan episodes: no whooshes, no hits, no beeps.
Eastern (Hijaz) mood: warm string pad, low drone, soft frame drum, plucked oud-like melody.
usage: python music2.py spec.json out.wav   (spec: total, seed)
"""
import json, sys
import numpy as np

SR = 48000
spec = json.load(open(sys.argv[1]))
OUT = sys.argv[2]
TOTAL = float(spec["total"])
rng = np.random.default_rng(spec.get("seed", 7))
N = int(TOTAL * SR) + SR
mix = np.zeros((N, 2), np.float32)

BPM = 76.0
BEAT = 60.0 / BPM
BAR = BEAT * 4
D = 146.83  # D3


def hz(semi):
    return D * 2 ** (semi / 12)


# D Hijaz: D Eb F# G A Bb C
SCALE = [0, 1, 4, 5, 7, 8, 10, 12, 13, 16, 17, 19]
CHORDS = [[0, 4, 7], [1, 5, 8], [0, 4, 7], [-2, 1, 5], [0, 3, 7], [1, 5, 8], [-2, 1, 5], [0, 4, 7]]


def add(sig, at, pan=0.0, gain=1.0):
    i = int(at * SR)
    if i >= N:
        return
    sig = sig[: N - i] * gain
    mix[i:i + len(sig), 0] += sig * (1 - max(0, pan))
    mix[i:i + len(sig), 1] += sig * (1 + min(0, pan))


def pad(freqs, dur):
    t = np.arange(int(dur * SR)) / SR
    s = np.zeros_like(t)
    for f in freqs:
        for det in (-0.12, 0.0, 0.13):
            ff = f * 2 ** (det / 12)
            s += np.sin(2 * np.pi * ff * t + rng.random() * 6) * 0.6 + np.sin(2 * np.pi * ff * 2 * t) * 0.15
    env = np.minimum(1, t / 1.2) * np.minimum(1, (dur - t) / 1.2)
    lfo = 0.8 + 0.2 * np.sin(2 * np.pi * 0.2 * t)
    return (s * env * lfo / (len(freqs) * 3)).astype(np.float32)


def pluck(f, dur=1.6):
    t = np.arange(int(dur * SR)) / SR
    s = np.zeros_like(t)
    for k in range(1, 9):
        s += np.sin(2 * np.pi * f * k * t) * (0.9 ** k) / k * np.exp(-t * (2.5 + k * 1.3))
    s *= np.minimum(1, t / 0.004)
    return s.astype(np.float32)


def drum(low=True):
    dur = 0.6
    t = np.arange(int(dur * SR)) / SR
    f = (70 if low else 140) * (1 + 0.6 * np.exp(-t * 30))
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * (7 if low else 14))
    slap = rng.standard_normal(len(t)) * np.exp(-t * 60) * 0.15
    return ((body + slap) * 0.5).astype(np.float32)


bars = int(TOTAL / BAR) + 1
for b in range(bars):
    t0 = b * BAR
    ch = CHORDS[b % len(CHORDS)]
    add(pad([hz(c) for c in ch] + [hz(ch[0] + 12)], BAR + 1.5), t0, gain=0.55)
    add(pad([hz(-12)], BAR + 1.5), t0, gain=0.45)  # drone
    intro = False  # drums from the first second (hook)
    if not intro:
        for k, (bt, low) in enumerate([(0, True), (1.5, False), (2, True), (3, False), (3.5, False)]):
            add(drum(low), t0 + bt * BEAT, pan=0.15 if not low else 0, gain=(0.5 if b < 3 else 0.35) if low else 0.18)
    if b >= 1:
        # melody: a short phrase every other bar, moving in the scale
        if b % 2 == 1:
            start = rng.integers(3, 8)
            for k, step in enumerate([0, 1, 2, 1, 0, -1, 0]):
                idx = int(np.clip(start + step, 0, len(SCALE) - 1))
                add(pluck(hz(SCALE[idx] + 12)), t0 + k * BEAT * 0.5 + (BEAT if k > 3 else 0), pan=-0.25, gain=0.22)
        else:
            add(pluck(hz(SCALE[0] + 12), 2.5), t0, pan=-0.2, gain=0.18)

# simple room reverb (two short delays) and gentle master
for d, g in [(0.083, 0.25), (0.131, 0.18), (0.29, 0.1)]:
    k = int(d * SR)
    mix[k:] += mix[:-k] * g
t = np.arange(N) / SR
fade = np.minimum(1, t / 2.5) * np.clip((TOTAL - t) / 3.0, 0, 1)
mix *= fade[:, None]
mix = mix[: int(TOTAL * SR)]
mix /= max(1e-6, np.abs(mix).max()) / 0.7
pcm = (mix * 32767).astype("<i2")
import wave
with wave.open(OUT, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print("music:", OUT, f"{TOTAL:.1f}s")
