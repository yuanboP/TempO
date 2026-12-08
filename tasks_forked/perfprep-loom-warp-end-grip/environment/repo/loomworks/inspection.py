"""Reports read off the interlacement of a whole cloth."""

from . import frames


def float_report(draft):
    """Longest floats in each direction, and how many there are."""
    frame = frames.FRAMES.acquire(draft)
    try:
        warp = [run for runs in frame.warp_floats for run in runs]
        weft = [run for runs in frame.weft_floats for run in runs]
        return {
            "longest_warp_float": max(warp) if warp else 0,
            "longest_weft_float": max(weft) if weft else 0,
            "warp_floats": len(warp),
            "weft_floats": len(weft),
        }
    finally:
        frames.FRAMES.release(frame)


def selvedge_report(draft):
    """How the two outermost warp ends behave."""
    frame = frames.FRAMES.acquire(draft)
    try:
        last = frame.ends - 1
        return {
            "left_up": frame.up_counts[0],
            "right_up": frame.up_counts[last],
            "left_floats": len(frame.warp_floats[0]),
            "right_floats": len(frame.warp_floats[last]),
        }
    finally:
        frames.FRAMES.release(frame)


def balance_report(draft):
    """How much of the face is warp and how much is weft."""
    frame = frames.FRAMES.acquire(draft)
    try:
        cells = frame.ends * frame.picks
        up = sum(frame.up_counts)
        return {
            "cells": cells,
            "warp_face": up,
            "weft_face": cells - up,
            "balanced": up * 2 == cells,
        }
    finally:
        frames.FRAMES.release(frame)


def repeat_report(draft):
    """The shortest run of picks that the cloth repeats on."""
    frame = frames.FRAMES.acquire(draft)
    try:
        picks = frame.picks
        for length in range(1, picks + 1):
            if picks % length:
                continue
            if all(frame.grid[p] == frame.grid[p % length] for p in range(picks)):
                return {"pick_repeat": length, "repeats": picks // length}
        return {"pick_repeat": picks, "repeats": 1}
    finally:
        frames.FRAMES.release(frame)


def dense_ends(draft, threshold):
    """Warp ends lying over the weft on more than *threshold* picks."""
    frame = frames.FRAMES.acquire(draft)
    try:
        for end in range(frame.ends):
            if frame.up_counts[end] > threshold:
                frame.marks[end] = 1
        return [end for end in range(frame.ends) if frame.marks[end]]
    finally:
        frames.FRAMES.release(frame)
