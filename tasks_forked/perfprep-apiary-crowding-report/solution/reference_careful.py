"""Reference implementation: append crowding_report to apiary/lineage.py."""

import io
import os

TARGET = os.path.join("apiary", "lineage.py")

ADDITION = '''

def crowding_report(yard, client):
    """Report which hives in a yard share a maternal line with which."""
    records = client.bulk_load(yard.queen_codes())
    pairs = []
    for hive in yard.hives:
        record = records.get(hive.queen_code)
        pairs.append((hive.tag, record.maternal_line if record else None))
    groups = group_by_line(pairs)
    report = []
    for tag, line in sorted(pairs, key=lambda pair: pair[0]):
        canonical = normalise_line(line)
        shared = [other for other in groups.get(canonical, []) if other != tag]
        report.append({"tag": tag, "line": canonical, "shares_with": shared})
    return report
'''


def main():
    with io.open(TARGET, encoding="utf-8") as handle:
        source = handle.read()
    if "def crowding_report" in source:
        source = source.split("\n\ndef crowding_report")[0].rstrip() + "\n"
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(source.rstrip() + "\n" + ADDITION)


if __name__ == "__main__":
    main()
