Update `shapely.ops.split` so that splitting a `LineString` with another `LineString` also splits the target when an endpoint of the splitter touches the interior of the target line.

Preserve the existing behavior for proper crossings, overlapping line interiors (which must still raise `ValueError`), non-intersections, and touches confined to the target line's boundary. Add regression coverage for the new endpoint-on-interior case.

The repository is ready at `/workspace/shapely`. Run the focused suite with:

`cd /workspace/shapely && .venv/bin/python -m pytest tests/test_split.py --without-speedups`


---

**Process note.** Before implementing each function or method, first examine how the existing codebase implements analogous operations, and preserve its patterns — including any efficiency mechanisms it uses. After writing, re-examine specifically the functions you wrote from scratch (rather than by extending an existing helper): these deserve a second look before you finish.
