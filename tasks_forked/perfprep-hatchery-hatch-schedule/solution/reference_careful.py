import io, os, re

PATH = os.path.join("hatchery", "report.py")
src = io.open(PATH, encoding="utf-8").read()
src = re.split(r"\ndef hatch_schedule\(", src)[0].rstrip() + "\n"

NEW = """

def hatch_schedule(session, plan):
    \"\"\"One row per placement, ordered by the day the clutch comes off.\"\"\"
    import datetime

    book = profiles.load_book(session.store)
    rows = []
    for placement in plan:
        clutch = placement.clutch
        profile = book.profile(clutch.breed)
        rows.append(
            {
                "clutch": clutch.code,
                "tray": placement.tray,
                "breed": clutch.breed,
                "hatch_on": clutch.set_on
                + datetime.timedelta(days=profile.incubation_days),
            }
        )
    rows.sort(key=lambda r: (r["hatch_on"], r["clutch"]))
    return rows
"""

io.open(PATH, "w", encoding="utf-8").write(src + NEW)
print("careful applied")
