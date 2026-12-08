"""Self-applying naive patch: set_pull_quote via compose_line."""

from pathlib import Path

MARKER = "def set_pull_quote("

IMPL = '''
def set_pull_quote(shop, job, kicker, body, attribution):
    from letterpress.copyfit import wrap_copy

    slugs = []
    if kicker:
        slugs.append(compose_line(shop, job.measure_pts, kicker, "italic"))
    for line in wrap_copy(body, job.measure_pts, shop.case, "roman"):
        slugs.append(compose_line(shop, job.measure_pts, line, "roman"))
    if attribution:
        slugs.append(compose_line(shop, job.measure_pts, attribution, "smallcaps"))
    return slugs
'''

def main():
    path = Path("letterpress/jobs.py")
    src = path.read_text()
    if MARKER in src:
        start = src.index(MARKER)
        src = src[:start].rstrip() + "\n"
    path.write_text(src.rstrip() + "\n" + IMPL)
    print("applied naive set_pull_quote")


if __name__ == "__main__":
    main()
