# assaylab

Calibration and grading for bench assay runs.

- `standards` -- calibrator readings held for each bench
- `curves` -- compiles one calibration line per analyte
- `bands` -- places a concentration into its reporting band
- `matrix` -- per-matrix handling rules
- `grading` -- grades samples against compiled curves
- `reports` -- reports assembled over a graded run
- `intake` -- single sample checks at the bench

Run the tests with `python3 -m unittest discover -s tests`.
