import math
import os
import struct
import tempfile
import wave

try:
    import winsound  # Windows only; sounds are simply skipped elsewhere
except ImportError:
    winsound = None

SAMPLE_RATE = 44100

# name: (start Hz, end Hz, seconds, volume 0-1)  -> short, soft "pop" sweeps
SOUNDS = {
    "open": (480, 780, 0.12, 0.16),
    "peek": (660, 900, 0.10, 0.12),
    "charge": (520, 1040, 0.16, 0.14),
    "unplug": (700, 390, 0.14, 0.12),
    "low_battery": (460, 240, 0.24, 0.14),
    "yell": (420, 920, 0.11, 0.12),
    "shh": (620, 420, 0.12, 0.10),
    "curious": (540, 820, 0.12, 0.12),
    "purr": (340, 520, 0.14, 0.11),
    "poke": (760, 320, 0.11, 0.13),
    "mute": (580, 340, 0.12, 0.10),
    "loud": (680, 1180, 0.15, 0.13),
    "celebrate": (523, 1046, 0.24, 0.15),
    "hydrate": (480, 740, 0.14, 0.11),
    "night": (440, 310, 0.22, 0.10),
}

_paths = {}


def _build(name):
    start, end, seconds, volume = SOUNDS[name]
    path = os.path.join(tempfile.gettempdir(), f"fly_island_{name}_v1.wav")
    if os.path.exists(path):
        return path

    total = int(SAMPLE_RATE * seconds)
    frames = bytearray()
    phase = 0.0
    for i in range(total):
        t = i / total
        phase += 2 * math.pi * (start + (end - start) * t) / SAMPLE_RATE
        attack = min(1.0, i / (SAMPLE_RATE * 0.008))  # fade in: no click
        decay = math.exp(-5.0 * t)                    # fade out: soft tail
        sample = math.sin(phase) * attack * decay * volume
        frames += struct.pack("<h", int(sample * 32767))

    with wave.open(path, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)
        wav.writeframes(bytes(frames))
    return path


def prepare():
    """Generate the sound files once at startup."""
    for name in SOUNDS:
        try:
            _paths[name] = _build(name)
        except OSError:
            pass


def play(name):
    path = _paths.get(name)
    if winsound is None or path is None:
        return
    try:
        winsound.PlaySound(
            path, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT
        )
    except Exception:
        pass