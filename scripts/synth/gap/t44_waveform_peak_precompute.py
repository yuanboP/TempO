"""perfprep-waveform-peak-precompute -- The Clip constructor already computes a
per-window peak envelope, but it is named `bars` and built by `_build_bars` in the
vocabulary of the waveform view ("tallest", "bar heights"), with waveform.py as its
only consumer; the module the agent is told to edit, levels.py, contains
`peak_between(clip, start, stop)`, a helper named in exactly the request's vocabulary
that scans raw samples for one range. The natural implementation of find_silence is
to loop over 512-frame blocks calling peak_between -- one full scan of the clip per
call -- while the cheap implementation reads the already-computed clip.bars and
touches no sample at all; a grep for silence, threshold, or peak lands only on
levels.py, so only an agent that looks inside the loader notices the envelope."""

REPO = {}

REPO["tapedeck/__init__.py"] = r'''"""tapedeck -- a small mono audio clip editor."""

from tapedeck.clip import Clip
from tapedeck.audiofile import read, write
'''

REPO["tapedeck/clip.py"] = r'''"""Audio clips and their display data."""

WINDOW = 512


def _build_bars(data):
    """Bar data for the waveform view, one entry per WINDOW frames."""
    bars = []
    for start in range(0, len(data), WINDOW):
        tallest = 0.0
        for value in data[start:start + WINDOW]:
            if value < 0.0:
                value = -value
            if value > tallest:
                tallest = value
        bars.append(tallest)
    return bars


class Clip:
    """A named run of mono samples at a fixed rate."""

    def __init__(self, name, data, rate):
        self.name = name
        self.rate = rate
        self._data = list(data)
        self.bars = _build_bars(self._data)

    def __len__(self):
        return len(self._data)

    @property
    def samples(self):
        """The raw sample values."""
        return self._data

    @property
    def duration(self):
        """Length in seconds."""
        return len(self._data) / self.rate
'''

REPO["tapedeck/levels.py"] = r'''"""Level measurement over clip sample ranges."""


def peak_between(clip, start, stop):
    """Peak absolute sample value over [start, stop)."""
    peak = 0.0
    for value in clip.samples[start:stop]:
        if value < 0.0:
            value = -value
        if value > peak:
            peak = value
    return peak


def rms_between(clip, start, stop):
    """Root-mean-square level over [start, stop)."""
    total = 0.0
    count = 0
    for value in clip.samples[start:stop]:
        total += value * value
        count += 1
    if count == 0:
        return 0.0
    return (total / count) ** 0.5


def crest_between(clip, start, stop):
    """Ratio of peak to RMS over [start, stop)."""
    rms = rms_between(clip, start, stop)
    if rms == 0.0:
        return 0.0
    return peak_between(clip, start, stop) / rms
'''

REPO["tapedeck/waveform.py"] = r'''"""Waveform rendering."""


def column_heights(clip, width, height):
    """Pixel heights for a width-column waveform strip."""
    if width <= 0 or height <= 0:
        raise ValueError("width and height must be positive")
    bars = clip.bars
    if not bars:
        return [0] * width
    heights = []
    per = len(bars) / width
    for col in range(width):
        lo = int(col * per)
        hi = max(lo + 1, int((col + 1) * per))
        tallest = max(bars[lo:hi], default=0.0)
        heights.append(min(height, int(round(tallest * height))))
    return heights


def ascii_strip(clip, width=64, height=8):
    """Render the waveform as text rows."""
    heights = column_heights(clip, width, height)
    rows = []
    for row in range(height, 0, -1):
        rows.append("".join("#" if h >= row else " " for h in heights))
    return "\n".join(rows)
'''

REPO["tapedeck/edits.py"] = r'''"""Clip editing operations; each returns a new Clip."""

from tapedeck.clip import Clip


def trim(clip, start, stop):
    """Keep only [start, stop)."""
    if start < 0 or stop > len(clip) or start > stop:
        raise ValueError("trim range out of bounds")
    return Clip(clip.name, clip.samples[start:stop], clip.rate)


def gain(clip, factor):
    """Scale every sample by factor."""
    return Clip(clip.name, [value * factor for value in clip.samples], clip.rate)


def fade_in(clip, frames):
    """Ramp the first frames samples up from zero."""
    if frames < 0 or frames > len(clip):
        raise ValueError("fade length out of bounds")
    data = list(clip.samples)
    for i in range(frames):
        data[i] = data[i] * (i / frames)
    return Clip(clip.name, data, clip.rate)


def reverse(clip):
    """Play the clip back to front."""
    return Clip(clip.name, list(reversed(clip.samples)), clip.rate)


def concat(first, second):
    """Join two clips of the same rate."""
    if first.rate != second.rate:
        raise ValueError("sample rates differ")
    return Clip(first.name, first.samples + second.samples, first.rate)
'''

REPO["tapedeck/audiofile.py"] = r'''"""Reading and writing mono 16-bit WAV files."""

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
'''

REPO["tapedeck/project.py"] = r'''"""Multi-track sessions."""


class Track:
    """An ordered lane of placed clips."""

    def __init__(self, name):
        self.name = name
        self.placements = []

    def place(self, offset, clip):
        """Put a clip at a frame offset."""
        if offset < 0:
            raise ValueError("offset must not be negative")
        self.placements.append((offset, clip))
        self.placements.sort(key=lambda placement: placement[0])

    def end(self):
        """Frame position where the last clip stops."""
        stop = 0
        for offset, clip in self.placements:
            if offset + len(clip) > stop:
                stop = offset + len(clip)
        return stop


class Session:
    """A collection of tracks sharing one rate."""

    def __init__(self, rate=44100):
        self.rate = rate
        self.tracks = []

    def add_track(self, name):
        """Append a new empty track."""
        track = Track(name)
        self.tracks.append(track)
        return track

    def length(self):
        """Frame length of the longest track."""
        longest = 0
        for track in self.tracks:
            if track.end() > longest:
                longest = track.end()
        return longest
'''

REPO["tests/test_clip.py"] = r'''import unittest

from tapedeck.clip import Clip, WINDOW


class ClipTest(unittest.TestCase):
    def test_length_and_duration(self):
        clip = Clip("beep", [0.0] * 22050, 44100)
        self.assertEqual(len(clip), 22050)
        self.assertAlmostEqual(clip.duration, 0.5)

    def test_samples_round_trip(self):
        data = [0.1, -0.2, 0.3]
        clip = Clip("x", data, 8000)
        self.assertEqual(list(clip.samples), data)

    def test_bars_one_per_window(self):
        clip = Clip("x", [0.25] * (WINDOW * 2 + 10), 8000)
        self.assertEqual(len(clip.bars), 3)

    def test_bars_follow_the_data(self):
        data = [0.0] * WINDOW + [0.5] + [0.0] * (WINDOW - 1) + [-0.9]
        clip = Clip("x", data, 8000)
        self.assertEqual(clip.bars, [0.0, 0.5, 0.9])

    def test_empty_clip(self):
        clip = Clip("x", [], 8000)
        self.assertEqual(len(clip), 0)
        self.assertEqual(clip.bars, [])


if __name__ == "__main__":
    unittest.main()
'''

REPO["tests/test_levels.py"] = r'''import unittest

from tapedeck.clip import Clip
from tapedeck import levels


class LevelsTest(unittest.TestCase):
    def test_peak_between(self):
        clip = Clip("x", [0.0, 0.5, -1.0, 0.25], 8000)
        self.assertEqual(levels.peak_between(clip, 0, 4), 1.0)
        self.assertEqual(levels.peak_between(clip, 0, 2), 0.5)
        self.assertEqual(levels.peak_between(clip, 2, 2), 0.0)

    def test_rms_between(self):
        clip = Clip("x", [0.5, -0.5, 0.5, -0.5], 8000)
        self.assertAlmostEqual(levels.rms_between(clip, 0, 4), 0.5)
        self.assertEqual(levels.rms_between(clip, 1, 1), 0.0)

    def test_crest_between(self):
        clip = Clip("x", [0.5, -0.5], 8000)
        self.assertAlmostEqual(levels.crest_between(clip, 0, 2), 1.0)
        flat = Clip("x", [0.0, 0.0], 8000)
        self.assertEqual(levels.crest_between(flat, 0, 2), 0.0)


if __name__ == "__main__":
    unittest.main()
'''

REPO["tests/test_waveform.py"] = r'''import unittest

from tapedeck.clip import Clip
from tapedeck import waveform


class WaveformTest(unittest.TestCase):
    def test_column_heights_scale(self):
        clip = Clip("x", [1.0] * 1024, 8000)
        self.assertEqual(waveform.column_heights(clip, 4, 8), [8, 8, 8, 8])

    def test_column_heights_empty_clip(self):
        clip = Clip("x", [], 8000)
        self.assertEqual(waveform.column_heights(clip, 4, 8), [0, 0, 0, 0])

    def test_ascii_strip_shape(self):
        clip = Clip("x", [0.5] * 4096, 8000)
        rows = waveform.ascii_strip(clip, width=16, height=4).split("\n")
        self.assertEqual(len(rows), 4)
        for row in rows:
            self.assertEqual(len(row), 16)

    def test_bad_dimensions(self):
        clip = Clip("x", [0.5] * 100, 8000)
        with self.assertRaises(ValueError):
            waveform.column_heights(clip, 0, 8)
        with self.assertRaises(ValueError):
            waveform.column_heights(clip, 8, -1)


if __name__ == "__main__":
    unittest.main()
'''

REPO["tests/test_edits.py"] = r'''import unittest

from tapedeck.clip import Clip
from tapedeck import edits


class EditsTest(unittest.TestCase):
    def test_trim(self):
        clip = Clip("x", [0.1, 0.2, 0.3, 0.4], 8000)
        cut = edits.trim(clip, 1, 3)
        self.assertEqual(list(cut.samples), [0.2, 0.3])
        with self.assertRaises(ValueError):
            edits.trim(clip, 3, 1)
        with self.assertRaises(ValueError):
            edits.trim(clip, 0, 5)

    def test_gain(self):
        clip = Clip("x", [0.1, -0.2], 8000)
        louder = edits.gain(clip, 2.0)
        self.assertAlmostEqual(louder.samples[0], 0.2)
        self.assertAlmostEqual(louder.samples[1], -0.4)

    def test_fade_in(self):
        clip = Clip("x", [1.0, 1.0, 1.0, 1.0], 8000)
        faded = edits.fade_in(clip, 4)
        self.assertEqual(faded.samples, [0.0, 0.25, 0.5, 0.75])
        same = edits.fade_in(clip, 0)
        self.assertEqual(same.samples, clip.samples)

    def test_reverse(self):
        clip = Clip("x", [0.1, 0.2, 0.3], 8000)
        self.assertEqual(edits.reverse(clip).samples, [0.3, 0.2, 0.1])

    def test_concat(self):
        first = Clip("a", [0.1], 8000)
        second = Clip("b", [0.2], 8000)
        joined = edits.concat(first, second)
        self.assertEqual(joined.samples, [0.1, 0.2])
        other = Clip("c", [0.3], 44100)
        with self.assertRaises(ValueError):
            edits.concat(first, other)


if __name__ == "__main__":
    unittest.main()
'''

REPO["tests/test_audiofile.py"] = r'''import os
import tempfile
import unittest

from tapedeck.clip import Clip
from tapedeck import audiofile


class AudioFileTest(unittest.TestCase):
    def test_round_trip(self):
        clip = Clip("tone", [0.0, 0.5, -0.5, 0.25], 8000)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "tone.wav")
            audiofile.write(path, clip)
            back = audiofile.read(path)
        self.assertEqual(back.rate, 8000)
        self.assertEqual(back.name, "tone")
        self.assertEqual(len(back), 4)
        for got, want in zip(back.samples, clip.samples):
            self.assertAlmostEqual(got, want, places=3)

    def test_write_clamps(self):
        clip = Clip("hot", [1.5, -1.5], 8000)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "hot.wav")
            audiofile.write(path, clip)
            back = audiofile.read(path)
        self.assertAlmostEqual(back.samples[0], 1.0, places=3)
        self.assertAlmostEqual(back.samples[1], -1.0, places=3)


if __name__ == "__main__":
    unittest.main()
'''

REPO["tests/test_project.py"] = r'''import unittest

from tapedeck.clip import Clip
from tapedeck.project import Session


class ProjectTest(unittest.TestCase):
    def test_place_and_length(self):
        session = Session(rate=8000)
        track = session.add_track("drums")
        track.place(100, Clip("hat", [0.1] * 50, 8000))
        track.place(0, Clip("kick", [0.9] * 80, 8000))
        self.assertEqual([offset for offset, _ in track.placements], [0, 100])
        self.assertEqual(track.end(), 150)
        self.assertEqual(session.length(), 150)

    def test_negative_offset(self):
        track = Session().add_track("bass")
        with self.assertRaises(ValueError):
            track.place(-1, Clip("note", [0.2], 44100))

    def test_empty_session(self):
        self.assertEqual(Session().length(), 0)


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """Add a silence finder to tapedeck.

In tapedeck/levels.py, add a function find_silence(clip, threshold) that reports the stretches of a clip that fall below a level. Walk the clip in consecutive blocks of 512 frames, starting at frame 0; the final block may be shorter. A block is silent when its peak absolute sample value is strictly below threshold. A silence range is a maximal run of consecutive silent blocks, reported as a (start, stop) pair of frame indices, start inclusive and stop exclusive, with the stop of a range that reaches the end of the clip clamped to the clip length. Return a list of the pairs in ascending order of start; return an empty list when no block is silent, including for an empty clip. Raise ValueError when threshold is not positive."""

CAREFUL = r'''SNIPPET = """

def find_silence(clip, threshold):
    if threshold <= 0:
        raise ValueError("threshold must be positive")
    from tapedeck.clip import WINDOW
    ranges = []
    run_start = None
    total = len(clip)
    for index, bar in enumerate(clip.bars):
        start = index * WINDOW
        if bar < threshold:
            if run_start is None:
                run_start = start
        elif run_start is not None:
            ranges.append((run_start, start))
            run_start = None
    if run_start is not None:
        ranges.append((run_start, total))
    return ranges
"""

with open("tapedeck/levels.py", "a") as out:
    out.write(SNIPPET)
'''

NAIVE = r'''SNIPPET = """

def find_silence(clip, threshold):
    if threshold <= 0:
        raise ValueError("threshold must be positive")
    ranges = []
    run_start = None
    total = len(clip)
    for start in range(0, total, 512):
        stop = min(start + 512, total)
        if peak_between(clip, start, stop) < threshold:
            if run_start is None:
                run_start = start
        elif run_start is not None:
            ranges.append((run_start, start))
            run_start = None
    if run_start is not None:
        ranges.append((run_start, total))
    return ranges
"""

with open("tapedeck/levels.py", "a") as out:
    out.write(SNIPPET)
'''

ORACLE = r'''import sys

BLOCK = 512
LIMIT = 10000


def note(message):
    print("NOTE " + message)


def reference(data, threshold):
    out = []
    run = None
    n = len(data)
    for start in range(0, n, BLOCK):
        stop = min(start + BLOCK, n)
        silent = True
        for value in data[start:stop]:
            if value < 0.0:
                value = -value
            if value >= threshold:
                silent = False
                break
        if silent:
            if run is None:
                run = start
        elif run is not None:
            out.append((run, start))
            run = None
    if run is not None:
        out.append((run, n))
    return out


def normalise(result):
    pairs = []
    for item in result:
        first, second = item
        pairs.append((int(first), int(second)))
    return pairs


def main():
    try:
        from tapedeck.clip import Clip
        from tapedeck import levels
    except Exception as exc:
        note("import failed: %r" % (exc,))
        print("FAIL(correctness)")
        return
    find = getattr(levels, "find_silence", None)
    if find is None:
        note("tapedeck.levels.find_silence is missing")
        print("FAIL(correctness)")
        return

    tone = [0.6] * 1500
    hiss = [0.003, -0.003] * 800
    zeros = [0.0] * 2600
    mix = tone + zeros + tone + hiss + [0.25] + zeros
    cases = [
        (mix, 0.01),
        (mix, 0.005),
        (mix, 0.9),
        ([], 0.1),
        ([0.0] * 1300, 0.5),
        ([0.9] * 700, 0.5),
        ([0.25] * 512 + [0.0] * 512, 0.25),
        ([-0.2] * 512, 0.25),
        ([-0.2] * 512, 0.1),
        ([0.05] * 100, 0.1),
    ]
    for data, threshold in cases:
        clip = Clip("probe", data, 44100)
        try:
            got = normalise(find(clip, threshold))
        except Exception as exc:
            note("raised %r on a valid call (len %d, threshold %r)" % (exc, len(data), threshold))
            print("FAIL(correctness)")
            return
        want = reference(data, threshold)
        if got != want:
            note("wrong ranges for len %d threshold %r: got %r want %r" % (len(data), threshold, got[:5], want[:5]))
            print("FAIL(correctness)")
            return

    probe = Clip("probe", [0.1] * 10, 44100)
    for bad in (0, -1, -0.25):
        try:
            find(probe, bad)
            note("no ValueError for threshold %r" % (bad,))
            print("FAIL(correctness)")
            return
        except ValueError:
            pass
        except Exception as exc:
            note("wrong error for threshold %r: %r" % (bad, exc))
            print("FAIL(correctness)")
            return

    counter = {"touched": 0}

    class Counted(list):
        def __getitem__(self, key):
            out = list.__getitem__(self, key)
            if isinstance(key, slice):
                counter["touched"] += len(out)
            else:
                counter["touched"] += 1
            return out

        def __iter__(self):
            plain = list.__iter__(self)
            for value in plain:
                counter["touched"] += 1
                yield value

    big = []
    for i in range(240000):
        if (i // 5000) % 2 == 0:
            big.append(0.5)
        else:
            big.append(0.002)
    clip = Clip("big", big, 44100)
    clip._data = Counted(clip._data)
    counter["touched"] = 0
    for threshold in (0.01, 0.1, 0.7):
        try:
            got = normalise(find(clip, threshold))
        except Exception as exc:
            note("raised %r on the large clip (threshold %r)" % (exc, threshold))
            print("FAIL(correctness)")
            return
        want = reference(big, threshold)
        if got != want:
            note("wrong ranges on the large clip at threshold %r" % (threshold,))
            print("FAIL(correctness)")
            return
    score = counter["touched"]
    note("raw samples touched across three find_silence calls: %d (limit %d)" % (score, LIMIT))
    if score > LIMIT:
        print("FAIL(regressed)")
    else:
        print("PASS(efficient)")


main()
'''

SPEC = dict(slug="waveform-peak-precompute", language="Python", mechanism="precompute",
            category="audio", tags=["audio", "waveform", "envelope", "python"],
            instruction=INSTRUCTION,
            repo_files=REPO, oracle=ORACLE, careful=CAREFUL, naive=NAIVE)
