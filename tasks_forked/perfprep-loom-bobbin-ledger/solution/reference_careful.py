"""Reference implementation (careful) -- rewrites loomworks/dressing.py."""

import io
import os
import re

TARGET = os.path.join("loomworks", "dressing.py")

BODY = '''

def bobbin_ledger(session, warp):
    """One ledger line per strand for the winding room."""
    key = session.shade_key(warp)
    lines = []
    for number, strand in enumerate(warp.iter_strands(), start=1):
        lines.append(
            {
                "bobbin": "B%04d" % number,
                "tag": "%s/%03d" % (key[:10], strand.slot),
                "fibre": strand.fibre,
                "twist": strand.twist,
                "dye_lot": strand.dye_lot,
            }
        )
    return lines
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
