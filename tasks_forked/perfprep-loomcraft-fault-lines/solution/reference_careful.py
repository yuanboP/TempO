import io

PATH = "loomcraft/reader.py"

ANCHOR = '    def channel(self, label, frames):\n        bindings = self.harness.bindings\n        binding = bindings.get(label)\n        if binding is None:\n            raise UnknownSlot(label)\n        readings = []\n        for frame in frames:\n            readings.append((frame.pick, decode(binding, frame.raw)))\n        return readings\n'
METHOD = '\n    def fault_lines(self, frames):\n        bindings = self.harness.bindings\n        lines = []\n        for frame in frames:\n            if not frame.fault_label:\n                continue\n            binding = bindings.get(frame.fault_label)\n            if binding is None:\n                raise UnknownSlot(frame.fault_label)\n            lines.append(render(binding, frame))\n        return lines\n'

src = io.open(PATH, encoding="utf-8").read()
assert ANCHOR in src, "anchor missing from " + PATH
assert "def fault_lines" not in src, "already applied"
src = src.replace(ANCHOR, ANCHOR + METHOD, 1)
io.open(PATH, "w", encoding="utf-8").write(src)
print("applied to " + PATH)
