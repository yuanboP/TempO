"""Self-applying naive reference: walk-up helper once per walk-on."""
import pathlib
import re

TARGET = pathlib.Path("ferrysheet/office.py")
MARKER = "def issue_foot_queue("
IMPL = '''
def issue_foot_queue(office, walkons):
    chits = []
    for walkon in walkons:
        chit = issue_chit(office, walkon.passenger, cycle=walkon.has_cycle)
        if chit is not None:
            chits.append(chit)
    return chits
'''


def main():
    src = TARGET.read_text()
    if MARKER in src:
        src = re.sub(
            r"\ndef issue_foot_queue\([^)]*\):(?:\n(?:[ \t].*)?\n)*",
            "\n",
            src,
        )
    src = src.rstrip() + "\n" + IMPL
    TARGET.write_text(src)


if __name__ == "__main__":
    main()
