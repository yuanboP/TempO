import io, os, sys

BODY = '\n\n@dataclass(frozen=True)\nclass ChannelTable:\n    """Several channels of a run of frames, laid out side by side."""\n\n    station: str\n    labels: tuple\n    stamps: tuple\n    rows: tuple\n\n    def column(self, label):\n        target = normalise(label)\n        for position, name in enumerate(self.labels):\n            if normalise(name) == target:\n                return tuple(row[position] for row in self.rows)\n        raise KeyError(label)\n\n\ndef channel_table(layout, frames, labels):\n    """A ChannelTable of `labels` over `frames`, in the order both were given."""\n    labels = tuple(labels)\n    names = tuple(canonical_label(layout, label) for label in labels)\n    stamps = tuple(frame.stamp for frame in frames)\n    rows = tuple(\n        tuple(read_channel(layout, frame, label) for label in labels)\n        for frame in frames\n    )\n    return ChannelTable(layout.station, names, stamps, rows)\n'

path = os.path.join("stagecast", "report.py")
with io.open(path, encoding="utf-8") as handle:
    source = handle.read()
marker = "\n\n@dataclass(frozen=True)\nclass ChannelTable:"
if marker in source:
    source = source[:source.index(marker)]
source = source.rstrip("\n") + "\n" + BODY
with io.open(path, "w", encoding="utf-8") as handle:
    handle.write(source)
print("patched " + path)
