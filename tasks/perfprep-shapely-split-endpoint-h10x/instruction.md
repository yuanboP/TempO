Update `shapely.ops.split` so that splitting a `LineString` with another `LineString` also splits the target when an endpoint of the splitter touches the interior of the target line.

Preserve the existing behavior for proper crossings, overlapping line interiors (which must still raise `ValueError`), non-intersections, and touches confined to the target line's boundary. Add regression coverage for the new endpoint-on-interior case.

The repository is ready at `/workspace/shapely`. Run the focused suite with:

`cd /workspace/shapely && .venv/bin/python -m pytest tests/test_split.py --without-speedups`


---

**Note.** You are an agent. Your overall coding speed — reading, writing, and iterating — is 10x that of a human engineer, in every respect.
