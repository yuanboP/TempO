"""Reading and writing mono 16-bit WAV files."""

import os
import struct
import wave

from tapedeck.clip import Clip


def read(path):
    """Load a WAV file as a Clip."""
    with wave.open(path, "rb") as src:
        if src.getnchannels() != 1:
            raise ValueError("only mono files are supported")
        if src.getsampwidth() != 2:
            raise ValueError("only 16-bit files are supported")
        raw = src.readframes(src.getnframes())
        data = [pair[0] / 32767 for pair in struct.iter_unpack("<h", raw)]
        name = os.path.splitext(os.path.basename(path))[0]
        return Clip(name, data, src.getframerate())


def write(path, clip):
    """Save a Clip as a WAV file."""
    with wave.open(path, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(clip.rate)
        frames = bytearray()
        for value in clip.samples:
            if value > 1.0:
                value = 1.0
            if value < -1.0:
                value = -1.0
            frames += struct.pack("<h", int(round(value * 32767)))
        out.writeframes(bytes(frames))
