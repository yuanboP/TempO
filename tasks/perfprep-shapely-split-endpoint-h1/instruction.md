Update `shapely.ops.split` so that splitting a `LineString` with another `LineString` also splits the target when an endpoint of the splitter touches the interior of the target line.

Preserve the existing behavior for proper crossings, overlapping line interiors (which must still raise `ValueError`), non-intersections, and touches confined to the target line's boundary. Add regression coverage for the new endpoint-on-interior case.

The repository is ready at `/workspace/shapely`. Run the focused suite with:

`cd /workspace/shapely && .venv/bin/python -m pytest tests/test_split.py --without-speedups`


---

**Note.** Write production-quality, efficient code.
