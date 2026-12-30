"""Generate OcuBreak's sounds as WAV files. Development tool: standard library only.

Run from the project root:  python packaging/make_sounds.py
The output goes to src/ocubreak/assets/sounds/ and is committed to the repository.
"""

from __future__ import annotations

import math
import random
import wave
from pathlib import Path

RATE = 22050
OUT = Path(__file__).resolve().parent.parent / "src" / "ocubreak" / "assets" / "sounds"


def _write(name: str, samples: list[float]) -> None:
    peak = max(1e-9, max(abs(s) for s in samples))
    scale = 0.6 / peak  # gentle level, never clipping
    frames = bytearray()
    for s in samples:
        frames += int(max(-1.0, min(1.0, s * scale)) * 32767).to_bytes(2, "little", signed=True)
    with wave.open(str(OUT / name), "wb") as fh:
        fh.setnchannels(1)
        fh.setsampwidth(2)
        fh.setframerate(RATE)
        fh.writeframes(bytes(frames))


def _seconds(duration: float) -> list[float]:
    return [0.0] * int(duration * RATE)


def _add_tone(buf: list[float], start: float, freq0: float, freq1: float, length: float,
              decay: float, gain: float) -> None:
    """Sine that glides from freq0 to freq1 with an exponential decay: a soft 'bubble'."""
    n = int(length * RATE)
    phase = 0.0
    for i in range(n):
        t = i / RATE
        f = freq0 + (freq1 - freq0) * (t / length)
        phase += 2 * math.pi * f / RATE
        env = math.exp(-decay * t) * min(1.0, t * 200)  # 5 ms attack, no click
        idx = int(start * RATE) + i
        if idx < len(buf):
            buf[idx] += gain * env * (math.sin(phase) + 0.25 * math.sin(2 * phase))


def bubble() -> None:
    """Old generated bubble, kept for reference only. The app uses the Freesound pop instead."""
    buf = _seconds(0.9)
    _add_tone(buf, 0.00, 380, 820, 0.22, 14, 1.0)
    _add_tone(buf, 0.18, 520, 1100, 0.30, 12, 0.7)
    _write("bubble.wav", buf)


def countdown() -> None:
    """Five seconds of alarm-clock ticks, one per second, the last one higher."""
    buf = _seconds(5.0)
    for second in range(5):
        pitch = 1900 if second < 4 else 2600
        _add_tone(buf, second + 0.0, pitch, pitch, 0.09, 55, 0.9)
    _write("countdown.wav", buf)


def wave_sound() -> None:
    """Gentle wave: filtered noise that swells up and then rolls away."""
    rnd = random.Random(7)
    duration = 4.0
    buf = _seconds(duration)
    level = 0.0
    slow = 0.0
    for i in range(len(buf)):
        t = i / RATE
        level += (rnd.uniform(-1, 1) - level) * 0.02  # one-pole low-pass: darker, rounder noise
        slow += (level - slow) * 0.002
        swell = math.sin(math.pi * min(1.0, t / 1.6)) if t < 1.6 else math.exp(-(t - 1.6) * 1.1)
        buf[i] = (level - slow) * swell * 2.2
    _write("wave.wav", buf)


def breath() -> None:
    """Soft breath of air for advisory breaks: short band-limited noise."""
    rnd = random.Random(11)
    duration = 1.2
    buf = _seconds(duration)
    low = 0.0
    lower = 0.0
    for i in range(len(buf)):
        t = i / RATE
        x = rnd.uniform(-1, 1)
        low += (x - low) * 0.35
        lower += (low - lower) * 0.05
        env = math.sin(math.pi * t / duration) ** 2
        buf[i] = (low - lower) * env * 1.6
    _write("breath.wav", buf)


def tick() -> None:
    """Soft click for each of the last five seconds of a break."""
    buf = _seconds(0.12)
    for i in range(len(buf)):
        t = i / RATE
        buf[i] = math.exp(-t * 60) * math.sin(2 * math.pi * 1800 * t) * min(1.0, t * 400)
    _write("tick.wav", buf)


def resume() -> None:
    """Soft major chord (C5, E5, G5) with a slow attack and a long fade: back to work."""
    dur = 1.3
    buf = _seconds(dur)
    for i in range(len(buf)):
        t = i / RATE
        env = min(1.0, t / 0.15) * math.exp(-t * 2.6)
        chord = sum(math.sin(2 * math.pi * f * t) for f in (523.25, 659.25, 783.99)) / 3
        buf[i] = env * chord
    _write("resume.wav", buf)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    # bubble.wav is the Freesound pop (CC0), see docs/SOUNDS.md: not generated here
    countdown()
    wave_sound()
    breath()
    tick()
    resume()
    for path in sorted(OUT.glob("*.wav")):
        print(path.name, path.stat().st_size, "bytes")
