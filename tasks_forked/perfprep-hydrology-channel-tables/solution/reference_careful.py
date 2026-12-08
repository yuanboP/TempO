import io, os, sys

BODY = '\n\n@dataclass(frozen=True)\nclass ChannelTable:\n    """Several channels of a run of frames, laid out side by side."""\n\n    station: str\n    labels: tuple\n    stamps: tuple\n    rows: tuple\n\n    def column(self, label):\n        target = normalise(label)\n        for position, name in enumerate(self.labels):\n            if normalise(name) == target:\n                return tuple(row[position] for row in self.rows)\n        raise KeyError(label)\n\n\ndef channel_table(layout, frames, labels):\n    """A ChannelTable of `labels` over `frames`, in the order both were given."""\n    labels = tuple(labels)\n    names = []\n    slots = []\n    for label in labels:\n        spec = layout.spec_for(label)\n        if spec is None:\n            names.append(label)\n            slots.append(None)\n        else:\n            names.append(spec.name)\n            slots.append(layout.slot_for(label))\n    stamps = []\n    rows = []\n    for frame in frames:\n        cells = []\n        for slot in slots:\n            if slot is None or slot >= len(frame.values):\n                cells.append(None)\n            else:\n                cells.append(frame.values[slot])\n        stamps.append(frame.stamp)\n        rows.append(tuple(cells))\n    return ChannelTable(layout.station, tuple(names), tuple(stamps), tuple(rows))\n'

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
