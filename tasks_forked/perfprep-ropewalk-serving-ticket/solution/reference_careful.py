from pathlib import Path

path = Path("ropewalk/tickets.py")
text = path.read_text()
old = (
    "def serving_ticket(lay):\n"
    '    raise NotImplementedError("serving_ticket is not yet implemented")\n'
)
new = '''def serving_ticket(lay):
    if not isinstance(lay, Lay):
        raise TypeError("serving_ticket expects a Lay")

    def fibre_fathoms(node):
        if hasattr(node, "ply"):
            return float(node.fathoms) * int(node.ply)
        return None

    def rec(node):
        leaf = fibre_fathoms(node)
        if leaf is not None:
            ticket = {
                "mark": node.mark,
                "fathoms": leaf,
                "share": 1.0,
                "children": [],
            }
            return leaf, ticket
        child_rows = [rec(part) for part in node.parts]
        run = 0.0
        for child_run, _ticket in child_rows:
            run += child_run
        children = []
        for child_run, child_ticket in child_rows:
            row = {
                "mark": child_ticket["mark"],
                "fathoms": child_ticket["fathoms"],
                "share": (child_run / run) if run else 0.0,
                "children": child_ticket["children"],
            }
            children.append(row)
        ticket = {
            "mark": node.mark,
            "fathoms": run,
            "share": 1.0,
            "children": children,
        }
        return run, ticket

    _run, ticket = rec(lay.root)
    ticket["fathoms"] = lay.yarn_run()
    ticket["share"] = 1.0
    return ticket
'''
if old not in text:
    raise SystemExit("serving_ticket stub not found")
path.write_text(text.replace(old, new, 1))
