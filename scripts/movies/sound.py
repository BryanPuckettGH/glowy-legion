"""Soft sounds for the startup movies, made from sine waves. Usage: sound.py NAME out.wav"""

import sys
import wave

import numpy as np

R = 48000
name, out = sys.argv[1:]
length = {"Glow": 5, "Aurora": 6, "Rocket": 5.5}[name]
t = np.arange(int(R * length)) / R
y = np.zeros((2, len(t)))


def note(hz, at, long, vol, side=0.0, soft=0.02):
    x = t - at
    e = np.where(x > 0, np.minimum(1, x / soft) * np.exp(-np.maximum(x, 0) / long), 0)
    s = (np.sin(2 * np.pi * hz * x) + 0.3 * np.sin(4 * np.pi * hz * x) + 0.1 * np.sin(6 * np.pi * hz * x)) * e * vol
    y[0] += s * (1 - max(0, side))
    y[1] += s * (1 + min(0, side))


if name == "Glow":
    note(329.6, 0.4, 0.9, 0.16, -0.6)
    note(493.9, 0.75, 0.9, 0.16, 0.6)
    for i, hz in enumerate((164.8, 329.6, 415.3, 493.9, 659.3, 987.8)):
        note(hz, 3.05 + i * 0.03, 1.0, 0.13, (i % 3 - 1) * 0.4)
elif name == "Aurora":
    for i, hz in enumerate((110, 164.8, 220, 277.2, 329.6, 415.3)):
        note(hz * (1 + 0.001 * i), 0.3 + i * 0.45, 2.6, 0.11, (i % 3 - 1) * 0.5, 0.9)
    for i, hz in enumerate((1108.7, 1318.5, 1661.2)):
        note(hz, 2.6 + i * 0.5, 0.7, 0.04, (i - 1) * 0.7)
else:
    noise = np.random.default_rng(4).normal(size=len(t))
    low = np.convolve(noise, np.ones(180) / 180, "same")
    env = np.clip((t - 0.9) / 0.6, 0, 1) * np.clip((4.9 - t) / 1.9, 0, 1)
    y += low * env * 1.6
    for i, hz in enumerate((523.3, 523.3, 523.3)):       # three, two, one
        x = (t - 0.15 - i * 0.28)
        y += np.where((x > 0) & (x < 0.1), np.sign(np.sin(2 * np.pi * hz * x)) * 0.05, 0)
    for i, hz in enumerate((523.3, 659.3, 784, 1046.5)):
        x = (t - 3.4 - i * 0.12)
        y += np.where((x > 0) & (x < 0.11 + 0.3 * (i == 3)), np.sign(np.sin(2 * np.pi * hz * x)) * 0.05, 0)
y *= np.clip((length - t) / 0.7, 0, 1)
y = np.tanh(y) * 0.7
with wave.open(out, "wb") as w:
    w.setnchannels(2), w.setsampwidth(2), w.setframerate(R)
    w.writeframes((y.T * 32767).astype("<i2").tobytes())
