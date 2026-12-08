# dyehouse

Small-lot dyeing planner for the sample room.

```python
from dyehouse import Recipe, Swatch
from dyehouse.runs import run_lot

madder = Recipe("madder", ("madder-root", "weld"))
report = run_lot([Swatch("a", madder), Swatch("b", madder, 2.0)])
print(report.shades())
```

Run the tests with:

```
python3 -m unittest discover -s tests -t .
```
