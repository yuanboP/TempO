"""A deterministic gazetteer used by the tests and the demo script."""

from .model import Entry, Shard, Atlas

HEADS = ("bel", "cor", "dun", "elm", "fen", "gar", "hal", "ink",
         "kel", "lom", "mor", "nar", "orr", "pel", "rhu", "sel",
         "tor", "ull", "ver", "wyn")
TAILS = ("ford", "mere", "wick", "combe", "stead", "thwaite", "holm",
         "bury", "dale", "garth", "hithe", "leigh", "moor", "ness")
REGIONS = ("northreach", "eastmarch", "southfold", "westlow",
           "midfell", "highwater")


def _rows(region, count, offset):
    rows = []
    for i in range(count):
        head = HEADS[(i * 7 + offset) % len(HEADS)]
        tail = TAILS[(i * 5 + offset) % len(TAILS)]
        name = (head + tail).capitalize()
        key = "%s%s%03d" % (head, tail, i)
        population = 200 + ((i * 3607 + offset * 911) % 90000)
        rows.append(Entry(key, name, region, population))
    return rows


def build_atlas(shards=4, per_shard=250):
    """A gazetteer with *shards* regions of *per_shard* rows each."""
    out = []
    for n in range(shards):
        region = REGIONS[n % len(REGIONS)]
        out.append(Shard(region, _rows(region, per_shard, n)))
    return Atlas(out)
