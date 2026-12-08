from pathlib import Path

TARGET = Path("ropewalk/walk.py")
SNIPPET = """


def lay_lot(spec, coils):
    return [run_walk(spec, coil) for coil in coils]
"""


def main() -> None:
    src = TARGET.read_text()
    if "def lay_lot(" in src:
        return
    TARGET.write_text(src + SNIPPET)


if __name__ == "__main__":
    main()
