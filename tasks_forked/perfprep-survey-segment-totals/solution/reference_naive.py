import io

PATH = "tallyroom/reports.py"

BLOCK = '''

SegmentTotal = namedtuple("SegmentTotal", "label total responses")


def segment_totals(table, key_column, value_column):
    """Sum `value_column` for the rows sharing each canonical label of `key_column`."""
    buckets = {}
    keys = table.column(key_column)
    values = table.column(value_column)
    for raw, value in zip(keys, values):
        bucket = buckets.setdefault(table.codebook.label_of(raw), [0.0, 0])
        bucket[0] += float(value)
        bucket[1] += 1
    return [SegmentTotal(label, t[0], t[1]) for label, t in buckets.items()]
'''

with io.open(PATH, encoding="utf-8") as handle:
    source = handle.read()

source = source.replace(
    "from .models import AnswerCount, CrosstabCell, TopAnswer",
    "from collections import namedtuple\n\nfrom .models import AnswerCount, CrosstabCell, TopAnswer",
    1,
)

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source.rstrip("\n") + "\n" + BLOCK)

print("applied naive")
