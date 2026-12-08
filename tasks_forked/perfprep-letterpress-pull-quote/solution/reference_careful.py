"""Self-applying careful patch: set_pull_quote via the shop crib."""

from pathlib import Path

MARKER = "def set_pull_quote("

IMPL = '''
def set_pull_quote(shop, job, kicker, body, attribution):
    from letterpress.copyfit import wrap_copy

    stick = shop.crib.take(shop.case, job.measure_pts)
    try:
        slugs = []
        if kicker:
            stick.set_style("italic")
            stick.compose(kicker)
            slugs.append(stick.cast_slug())
        for line in wrap_copy(body, job.measure_pts, shop.case, "roman"):
            stick.set_style("roman")
            stick.compose(line)
            slugs.append(stick.cast_slug())
        if attribution:
            stick.set_style("smallcaps")
            stick.compose(attribution)
            slugs.append(stick.cast_slug())
        return slugs
    finally:
        shop.crib.give(stick)
'''

def main():
    path = Path("letterpress/jobs.py")
    src = path.read_text()
    if MARKER in src:
        start = src.index(MARKER)
        src = src[:start].rstrip() + "\n"
    path.write_text(src.rstrip() + "\n" + IMPL)
    print("applied careful set_pull_quote")


if __name__ == "__main__":
    main()
