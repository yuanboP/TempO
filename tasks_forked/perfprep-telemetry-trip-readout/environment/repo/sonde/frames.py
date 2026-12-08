"""Frames as they come off the surface recorder."""

import struct
from dataclasses import dataclass

HEADER = ">f4s"
HEADER_SIZE = 8


@dataclass(frozen=True)
class Frame:
    """One recorded frame: measured depth, trip field, raw payload."""

    depth: float
    trip: str
    payload: bytes


def pack_frame(depth, trip, payload):
    """A frame rendered back to the on-disk record."""
    stamp = trip.encode("ascii").ljust(4)[:4]
    return struct.pack(HEADER, depth, stamp) + payload


def split_pass(blob, frame_width):
    """Frames carved out of one recorded pass."""
    stride = HEADER_SIZE + frame_width
    frames = []
    for off in range(0, len(blob) - stride + 1, stride):
        depth, stamp = struct.unpack_from(HEADER, blob, off)
        payload = blob[off + HEADER_SIZE:off + stride]
        frames.append(Frame(depth, stamp.decode("ascii").strip(), payload))
    return frames


def depth_range(frames):
    """Shallowest and deepest measured depth in `frames`."""
    if not frames:
        return None
    depths = [f.depth for f in frames]
    return (min(depths), max(depths))
