LINES = [
    "",
    "",
    "from quarry import scan",
    "",
    "",
    "def choose_join_order(store, candidates):",
    '    """Order candidate joins so the smallest side comes first."""',
    "    return sorted(candidates, key=lambda candidate: _smaller_side(store, candidate))",
    "",
    "",
    "def _smaller_side(store, candidate):",
    '    """Return the distinct count of the smaller join side."""',
    "    left_table, left_column, right_table, right_column = candidate",
    "    return min(scan.distinct_count(store, left_table, left_column),",
    "               scan.distinct_count(store, right_table, right_column))",
    "",
]

with open("quarry/planner.py", "a") as handle:
    handle.write("\n".join(LINES))
