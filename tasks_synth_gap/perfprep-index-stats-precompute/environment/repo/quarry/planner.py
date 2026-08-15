"""Join planning."""


def join_candidates(store, tables):
    """Enumerate joinable table pairs by shared column name."""
    candidates = []
    for position, left in enumerate(tables):
        left_columns = store.table(left).columns
        for right in tables[position + 1:]:
            right_columns = store.table(right).columns
            for column in left_columns:
                if column in right_columns:
                    candidates.append((left, column, right, column))
    return candidates
