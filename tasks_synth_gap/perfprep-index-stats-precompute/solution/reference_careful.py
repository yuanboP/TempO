LINES = [
    "",
    "",
    "def choose_join_order(store, candidates):",
    '    """Order candidate joins so the smallest side comes first."""',
    "    return sorted(candidates, key=lambda candidate: _smaller_side(store, candidate))",
    "",
    "",
    "def _smaller_side(store, candidate):",
    '    """Return the join-key variety of the smaller side."""',
    "    left_table, left_column, right_table, right_column = candidate",
    "    return min(_variety(store, left_table, left_column),",
    "               _variety(store, right_table, right_column))",
    "",
    "",
    "def _variety(store, table, column):",
    '    """Look up a column variety on the table profile."""',
    "    for profile in store.table(table).profile:",
    "        if profile.name == column:",
    "            return profile.variety",
    "    raise KeyError(column)",
    "",
]

with open("quarry/planner.py", "a") as handle:
    handle.write("\n".join(LINES))
