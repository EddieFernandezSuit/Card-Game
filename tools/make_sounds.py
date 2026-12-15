"""Generate the game's synthesized sound effects as WAV files.

    python tools/make_sounds.py

Writes assets/sounds/level_up.wav and assets/sounds/card_death.wav. The sounds
are built from plain sine waves and noise, so they are original and need no
licence. Tweak the numbers below and rerun to change them.
"""

import math
import random
import struct
import wave
from pathlib import Path

RATE = 44100
OUT_DIR = Path(__file__).resolve().parents[1] / 'assets' / 'sounds'


def silence(seconds):
    return [0.0] * int(RATE * seconds)


def mix(track, sound, start_seconds, gain=1.0):
    """Add ``sound`` into ``track`` starting at ``start_seconds``."""
    start = int(RATE * start_seconds)
    for i, sample in enumerate(sound):
        if start + i < len(track):
            track[start + i] += sample * gain


def bell(freq, seconds, decay=6.0):
    """A bright chime: a few harmonics with a quick attack and a ringing decay."""
    samples = []
    for i in range(int(RATE * seconds)):
        t = i / RATE
        attack = min(1.0, t / 0.004)
        envelope = attack * math.exp(-t * decay)
        tone = (math.sin(2 * math.pi * freq * t)
                + 0.45 * math.sin(2 * math.pi * freq * 2 * t)
                + 0.18 * math.sin(2 * math.pi * freq * 3.01 * t) * math.exp(-t * 10))
        samples.append(tone * envelope)
    return samples


def level_up():
    """A rising major arpeggio ending on a shimmering high chime."""
    track = silence(1.0)
    notes = [523.25, 659.25, 783.99]  # C5, E5, G5
    for n, freq in enumerate(notes):
        mix(track, bell(freq, 0.35, decay=9), n * 0.07, gain=0.55)
    # Final C6, held longer, with a gentle shimmer (slight detune and tremolo)
    final = bell(1046.5, 0.75, decay=4.5)
    detuned = bell(1049.5, 0.75, decay=4.5)
    for i in range(len(final)):
        tremolo = 0.85 + 0.15 * math.sin(2 * math.pi * 9 * i / RATE)
        final[i] = (final[i] + detuned[i]) * 0.5 * tremolo
    mix(track, final, 0.21, gain=0.8)
    # Sparkle: tiny high pings on top
    for n, freq in enumerate([2093.0, 2637.0, 3136.0]):
        mix(track, bell(freq, 0.12, decay=30), 0.24 + n * 0.05, gain=0.15)
    return track


def card_death():
    """A soft thump that sinks in pitch, a crumble of noise, and a falling two-note sigh."""
    rng = random.Random(7)  # Fixed seed: the same sound every time it is rebuilt
    track = silence(0.85)

    # Thump: a sine that slides from 170 Hz down to 45 Hz
    phase = 0.0
    thump = []
    for i in range(int(RATE * 0.45)):
        t = i / RATE
        freq = 45 + 125 * math.exp(-t * 9)
        phase += 2 * math.pi * freq / RATE
        thump.append(math.sin(phase) * min(1.0, t / 0.003) * math.exp(-t * 7))
    mix(track, thump, 0.0, gain=0.9)

    # Crumble: noise, smoothed so it sounds dull rather than hissy, fading out
    noise, smooth = [], 0.0
    for i in range(int(RATE * 0.35)):
        t = i / RATE
        smooth += 0.12 * (rng.uniform(-1, 1) - smooth)
        noise.append(smooth * math.exp(-t * 10) * (1 + 0.6 * math.sin(2 * math.pi * 23 * t)))
    mix(track, noise, 0.01, gain=1.6)

    # Sigh: two soft falling notes (E flat 4 to B flat 3)
    for start, freq, seconds in [(0.12, 311.13, 0.25), (0.3, 233.08, 0.5)]:
        sigh = []
        for i in range(int(RATE * seconds)):
            t = i / RATE
            bend = 1 - 0.06 * (t / seconds)  # Droops in pitch as it fades
            envelope = min(1.0, t / 0.02) * math.exp(-t * 5)
            # Triangle-ish tone: softer than a square, warmer than a sine
            x = math.sin(2 * math.pi * freq * bend * t)
            sigh.append((x + 0.2 * math.sin(2 * math.pi * freq * bend * 3 * t)) * envelope)
        mix(track, sigh, start, gain=0.35)
    return track


def write_wav(path, samples):
    peak = max(abs(s) for s in samples) or 1.0
    fade = int(RATE * 0.03)
    frames = bytearray()
    for i, sample in enumerate(samples):
        if i >= len(samples) - fade:  # Short fade so it never clicks at the end
            sample *= (len(samples) - i) / fade
        frames += struct.pack('<h', int(sample / peak * 0.9 * 32767))
    with wave.open(str(path), 'wb') as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes(bytes(frames))


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, make in [('level_up', level_up), ('card_death', card_death)]:
        path = OUT_DIR / f'{name}.wav'
        write_wav(path, make())
        print(f'wrote {path}')


if __name__ == '__main__':
    main()
