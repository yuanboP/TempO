"""Self-applying careful reference: one sailing sheet for the whole gate."""
import pathlib
import re

TARGET = pathlib.Path("ferrysheet/office.py")
MARKER = "def issue_foot_queue("
IMPL = '''
def issue_foot_queue(office, walkons):
    sailing = sheet_mod.SailingSheet(office)
    chits = []
    for walkon in walkons:
        chit = sailing.add(walkon.passenger, cycle=walkon.has_cycle)
        if chit is not None:
            chits.append(chit)
    sheet_mod.send_to_skipper(sailing)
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
    if "sheet_mod" not in src:
        src = "from ferrysheet import sheet as sheet_mod\n" + src
    TARGET.write_text(src)


if __name__ == "__main__":
    main()
