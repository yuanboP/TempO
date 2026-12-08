from pathlib import Path

path = Path("ropewalk/tickets.py")
text = path.read_text()
needle = "from ropewalk.lay import Lay\n"
if "from ropewalk.hemp import run_of" not in text:
    text = text.replace(needle, "from ropewalk.hemp import run_of\n" + needle, 1)
old = (
    "def serving_ticket(lay):\n"
    '    raise NotImplementedError("serving_ticket is not yet implemented")\n'
)
new = '''def serving_ticket(lay):
    if not isinstance(lay, Lay):
        raise TypeError("serving_ticket expects a Lay")

    def rec(node, parent_run=None):
        run = run_of(node)
        if parent_run is None:
            share = 1.0
        elif parent_run:
            share = run / parent_run
        else:
            share = 0.0
        return {
            "mark": node.mark,
            "fathoms": run,
            "share": share,
            "children": [rec(part, run) for part in node.parts],
        }

    return rec(lay.root)
'''
if old not in text:
    raise SystemExit("serving_ticket stub not found")
path.write_text(text.replace(old, new, 1))
