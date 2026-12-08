"""Reference implementation (naive but correct) -- rewrites loomworks/dressing.py."""

import io
import os
import re

TARGET = os.path.join("loomworks", "dressing.py")

BODY = '''

def bobbin_ledger(session, warp):
    """One ledger line per strand for the winding room."""
    return [
        {
            "bobbin": "B%04d" % number,
            "tag": strand_tag(warp, strand),
            "fibre": strand.fibre,
            "twist": strand.twist,
            "dye_lot": strand.dye_lot,
        }
        for number, strand in enumerate(warp.iter_strands(), start=1)
    ]
'''


def main():
    with io.open(TARGET, encoding="utf-8") as handle:
        text = handle.read()
    text = re.sub(r"\n\ndef bobbin_ledger\(.*?(?=\n\ndef |\Z)", "", text, flags=re.S)
    text = text.rstrip("\n") + "\n" + BODY
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(text)


if __name__ == "__main__":
    main()
