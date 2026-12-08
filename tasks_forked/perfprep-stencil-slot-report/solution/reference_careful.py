"""Reference implementation: adds Press.slot_report."""

import io
import os

TARGET = os.path.join("stencil", "press.py")

METHOD = '''
    def slot_report(self, name):
        keys = set()
        for node in grammar.walk(self.plate(name)):
            if isinstance(node, grammar.Slot):
                keys.add(node.key)
            elif isinstance(node, grammar.Group):
                keys.add(node.key)
        return sorted(keys)
'''


def main():
    with io.open(TARGET, encoding="utf-8") as handle:
        text = handle.read()
    if "def slot_report" in text:
        raise SystemExit("slot_report already present")
    if not text.endswith("\n"):
        text += "\n"
    text += METHOD
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(text)
    print("patched %s" % TARGET)


if __name__ == "__main__":
    main()
