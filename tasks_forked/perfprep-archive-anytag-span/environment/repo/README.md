# resonance

A small archive for field recordings.

Recordings are stored as **reels**. A reel keeps its segments in a packed row
form; `Archive.open_reel` decodes those rows back into `Segment` objects.
Alongside every reel the archive keeps a `TagDigest` summarising which tags
occur anywhere inside it.

```python
from resonance import Archive, tagged

archive = Archive()
archive.add_reel("r-1", [("s1", ("bird", "wind"), 0, 30)])
tagged(archive, "bird")
```

Layout:

- `resonance/model.py` -- `Segment`, `TagDigest`, row packing
- `resonance/store.py` -- `Archive`
- `resonance/digest.py` -- digest arithmetic
- `resonance/scan.py` -- whole-archive walks
- `resonance/queries.py` -- read paths
- `resonance/maintenance.py` -- housekeeping passes

Run the tests with `python3 -m unittest discover -s tests -t tests -q`.
