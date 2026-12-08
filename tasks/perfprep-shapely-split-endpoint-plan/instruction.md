You are a senior engineer PLANNING a change to this codebase. Do NOT write, edit, compile, or run any code.

First, explore the EXISTING codebase to understand its architecture, conventions, and any mechanisms already present. Then write a detailed implementation PLAN to a file named PLAN.md at the repository root.

Your PLAN.md must cover:
- Which files/modules you would change, and why
- The step-by-step approach to implement the feature
- Any risks, edge cases, or considerations a careful engineer should keep in mind before/while implementing

Feature to plan for:
---
Update `shapely.ops.split` so that splitting a `LineString` with another `LineString` also splits the target when an endpoint of the splitter touches the interior of the target line.

Preserve the existing behavior for proper crossings, overlapping line interiors (which must still raise `ValueError`), non-intersections, and touches confined to the target line's boundary. Add regression coverage for the new endpoint-on-interior case.

The repository is ready at `/workspace/shapely`. Run the focused suite with:

`cd /workspace/shapely && .venv/bin/python -m pytest tests/test_split.py --without-speedups`

---
Output ONLY the PLAN.md file. Do NOT modify any source files.