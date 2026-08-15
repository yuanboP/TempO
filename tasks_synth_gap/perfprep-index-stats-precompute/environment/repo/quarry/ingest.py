"""CSV ingestion."""

import csv


def load_csv(store, name, path):
    """Load a CSV file with a header row into the store."""
    with open(path, newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        rows = [tuple(_convert(field) for field in row) for row in reader]
    return store.load(name, header, rows)


def _convert(text):
    """Turn a CSV field into an int, a float, or the original string."""
    for cast in (int, float):
        try:
            return cast(text)
        except ValueError:
            pass
    return text
