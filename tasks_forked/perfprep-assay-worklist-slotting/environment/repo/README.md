# assaylab

Worklist tooling for a wet-chemistry assay bench.

The lab hangs a handful of instruments off one serial bus.  A run document
names the instruments that are wired up and the samples that have been
accepted; `assaylab` turns that into the runs an operator starts.

```
python -m assaylab.cli run.json
```

Layout:

* `assaylab/link.py` -- serial transport and the capability profile an
  instrument reports.
* `assaylab/bench.py` -- the instruments a run is allowed to touch.
* `assaylab/samples.py` -- accepted samples.
* `assaylab/worklist.py` -- buckets and loadings.
* `assaylab/schedule.py` -- the numbers on the scheduling screen.
* `assaylab/config.py`, `assaylab/cli.py` -- run documents and the console.

Tests:

```
python -m unittest discover -s tests -t .
```
