"""Turning frame payloads into calibrated readings."""

import struct

from .layout import resolve_channel

_FORMATS = {
    (1, False): ">B",
    (1, True): ">b",
    (2, False): ">H",
    (2, True): ">h",
    (4, False): ">I",
    (4, True): ">i",
}


def unpack_slot(payload, slot):
    """Calibrated value of `slot` inside one frame payload."""
    fmt = _FORMATS[(slot.width, slot.signed)]
    raw = struct.unpack_from(fmt, payload, slot.offset)[0]
    return raw * slot.scale + slot.zero


def read_channel(layout, payload, name):
    """Calibrated value of channel `name` in one frame payload."""
    return unpack_slot(payload, layout.slots[name])


def decode_frame(layout, payload):
    """Every channel of one frame, keyed by channel name."""
    return {name: unpack_slot(payload, slot)
            for name, slot in layout.slots.items()}


def decode_pass(layout, frames):
    """``(depth, readings)`` for every frame of a pass."""
    return [(f.depth, decode_frame(layout, f.payload)) for f in frames]


def channel_series(layout, frames, name):
    """``(depth, value)`` for one channel across a pass."""
    slot = layout.slots[name]
    return [(f.depth, unpack_slot(f.payload, slot)) for f in frames]


def peek(layout, payload, ref):
    """Calibrated value of `ref` -- a name or a sonde code -- in one frame."""
    _name, slot = resolve_channel(layout.channels, ref)
    return unpack_slot(payload, slot)
