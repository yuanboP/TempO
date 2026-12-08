# platelab

Plate layouts and sample-series reduction for microplate assays.

```python
from platelab import build_layout
from platelab.series import Sample, corrected

layout = build_layout("run-14", rows=8, columns=12, controls=("A01", "H12"))
corrected(layout, [Sample("A01", 1, 0.31)])
```

Run the tests with `python3 -m unittest discover -s tests -t .`.
