from pathlib import Path

TARGET = Path("ropewalk/walk.py")
SNIPPET = """


def lay_lot(spec, coils):
    plan = lay.compile_lay(spec)
    struck = []
    for coil in coils:
        struck.append(lay.strike(plan, coil))
    return struck
"""


def main() -> None:
    src = TARGET.read_text()
    if "def lay_lot(" in src:
        return
    TARGET.write_text(src + SNIPPET)


if __name__ == "__main__":
    main()
