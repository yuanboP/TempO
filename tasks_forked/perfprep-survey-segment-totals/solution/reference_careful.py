import io

PATH = "tallyroom/reports.py"

BLOCK = '''

SegmentTotal = namedtuple("SegmentTotal", "label total responses")


def segment_totals(table, key_column, value_column):
    """Sum `value_column` for the rows sharing each canonical label of `key_column`."""
    codes, levels = table.factorize(key_column)
    values = table.column(value_column)
    sums = [0.0] * len(levels)
    tallies = [0] * len(levels)
    for code, value in zip(codes, values):
        sums[code] += float(value)
        tallies[code] += 1
    return [SegmentTotal(levels[i], sums[i], tallies[i]) for i in range(len(levels))]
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

print("applied careful")
