import io

PATH = "alloykit/refinery.py"
ANCHOR = "\n\ndef _splice("

ADDITION = '''
    # -- scratch formulas ----------------------------------------------

    def program_from_source(self, source):
        """Program for formula ``source`` handed straight in."""
        mark = hashlib.sha1(source.encode("utf-8")).hexdigest()[:12]
        return self._program(("scratch", mark, None), source, "<scratch>")

    def charge_from_source(self, source, tonnage):
        """Element -> kilograms for a heat of the scratch formula ``source``."""
        return self.program_from_source(source).charge(tonnage)
'''

with io.open(PATH, encoding="utf-8") as fh:
    text = fh.read()

if "program_from_source" in text:
    raise SystemExit("already applied")
if ANCHOR not in text:
    raise SystemExit("anchor missing in %s" % PATH)

head, tail = text.split(ANCHOR, 1)
with io.open(PATH, "w", encoding="utf-8") as fh:
    fh.write(head + ADDITION + ANCHOR + tail)

print("applied careful to %s" % PATH)
