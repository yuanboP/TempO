"""Sheet compilation: inheritance chain -> merged blocks -> stock-trimmed geometry."""

from . import stocks

BLOCK_KEYS = ("width", "height", "leading", "indent")


class Sheet(object):
    def __init__(self, sheet_id, stock, blocks, leading):
        self.sheet_id = sheet_id
        self.stock = stock
        self.blocks = blocks
        self.leading = leading

    def __repr__(self):
        return "Sheet(%r, %r, blocks=%d)" % (self.sheet_id, self.stock, len(self.blocks))

    def names(self):
        return sorted(self.blocks)

    def block(self, name):
        try:
            return self.blocks[name]
        except KeyError:
            raise KeyError("sheet %r has no block %r" % (self.sheet_id, name))

    def capacity(self, name):
        block = self.block(name)
        return block["height"] // block["leading"]

    def measure(self, name, lines):
        block = self.block(name)
        room = max(1, block["width"] - block["indent"])
        used = 0
        for line in lines:
            length = len(line)
            if length <= room:
                used += 1
            else:
                used += (length + room - 1) // room
        return used


def _chain(sheet_id, sources):
    chain = []
    seen = set()
    current = sheet_id
    while current is not None:
        if current in seen:
            raise ValueError("cyclic sheet inheritance at %r" % (current,))
        seen.add(current)
        try:
            source = sources[current]
        except KeyError:
            raise KeyError("no such sheet %r" % (current,))
        chain.append(source)
        current = source.get("extends")
    chain.reverse()
    return chain


def _merge(chain):
    blocks = {}
    leading = 12
    for source in chain:
        leading = source.get("leading", leading)
        for name, rules in source.get("blocks", {}).items():
            merged = dict(blocks.get(name, {}))
            merged.update(rules)
            blocks[name] = merged
    return blocks, leading


def _normalize(blocks, leading, adjust):
    out = {}
    for name in sorted(blocks):
        rules = blocks[name]
        block = {}
        for key in BLOCK_KEYS:
            block[key] = int(rules.get(key, 0))
        if not block["leading"]:
            block["leading"] = leading
        block["width"] = max(1, block["width"] + adjust["width_delta"])
        block["height"] = max(0, block["height"] + adjust["height_delta"])
        block["leading"] = max(1, block["leading"] + adjust["leading_delta"])
        baselines = []
        position = block["leading"]
        while position <= block["height"]:
            baselines.append(position)
            position += block["leading"]
        block["baselines"] = len(baselines)
        block["slack"] = block["height"] - (baselines[-1] if baselines else 0)
        out[name] = block
    return out


def compile_sheet(sheet_id, sources, stock):
    chain = _chain(sheet_id, sources)
    blocks, leading = _merge(chain)
    adjust = stocks.adjustment(stock)
    return Sheet(sheet_id, stock, _normalize(blocks, leading, adjust), leading)
