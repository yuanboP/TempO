"""Reference implementation (careful). Run with python3 from the repo root."""

import io
import os

TARGET = os.path.join("formeworks", "lockup.py")

ADDITION = '''

def carry_pressure(previous, revised):
    """Revised sorts holding the quoin pressures already dialled in earlier."""
    standing = previous.index()
    carried = []
    for sort in revised.sorts:
        prior = standing.get(fold(sort.key))
        if prior is None:
            carried.append(sort.replaced(pressure=DEFAULT_PRESSURE))
        else:
            carried.append(sort.replaced(pressure=prior.pressure))
    return carried
'''


def main():
    with io.open(TARGET, encoding="utf-8") as handle:
        source = handle.read()
    if "def carry_pressure(" in source:
        head, _sep, _tail = source.partition("\n\ndef carry_pressure(")
        source = head
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(source.rstrip("\n") + "\n" + ADDITION)


if __name__ == "__main__":
    main()
