## Screen a whole tray in one call

`assaylab.screening` can screen a single sample today (`screen_one`). Tray
handoffs arrive as a list of tubes and the lab leads want one report back for
the whole tray instead of stitching single verdicts together themselves.

Add `screen_batch` to `assaylab/screening.py`.

Behaviour:

- `screen_batch(samples, threshold=DEFAULT_THRESHOLD)`.
- `samples` is any iterable of `Sample` (a list, a generator, anything) and is
  consumed once.
- Returns a `ScreenReport` whose `results` is a tuple of `Result`, one per
  sample, in the order the samples were handed over.
- Each `Result` carries the sample's code, its family, the measured value, and
  `flagged` set when that value is at or above `threshold` -- the same verdict
  `screen_one` reaches for the same sample and the same threshold.
- `threshold` may be given positionally or by keyword and defaults to
  `DEFAULT_THRESHOLD`.
- An empty iterable yields a report with `total == 0`, no flagged results and
  no clear results.

The existing test suite must keep passing.
