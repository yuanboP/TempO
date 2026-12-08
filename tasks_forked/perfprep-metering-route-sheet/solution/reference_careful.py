import io, os, re

PATH = os.path.join("tapline", "routes.py")
BLOCK = '''

def route_sheet(link, route_id):
    """The reader's sheet for one walking route, one line per stop."""
    stops = stops_for(route_id)
    live = [meter.id for meter in stops if not meter.retired]
    taken = readings.snapshot(link, live)

    sheet = []
    for position, meter in enumerate(stops, 1):
        if meter.retired:
            reading = None
            status = "retired"
        else:
            reading = taken.get(meter.id)
            if reading is None:
                status = "missed"
            elif alerts.over_ceiling(meter, reading):
                status = "check"
            else:
                status = "ok"
        sheet.append({
            "stop": position,
            "meter": meter.id,
            "address": meter.address,
            "reading": reading,
            "status": status,
        })
    return sheet
'''

src = io.open(PATH, encoding="utf-8").read()
src = src.replace("from . import book, registry",
                  "from . import alerts, book, readings, registry", 1)
src = re.sub(r"\n+\Z", "\n", src) + BLOCK
io.open(PATH, "w", encoding="utf-8").write(src)
print("patched", PATH)
