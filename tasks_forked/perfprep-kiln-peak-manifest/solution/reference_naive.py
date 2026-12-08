
import io

IMPORT_ANCHOR = "from .registry import ProfileRegistry\n"
EXTRA_IMPORTS = "from . import library\nfrom .library import curve_for\n"

METHOD = '''
    def peak_manifest(self):
        # (piece_id, peak_c, total_minutes) for every booking held.
        rows = []
        for booking in self._bookings:
            if booking.profile not in library.RAW_PROFILES:
                continue
            curve = curve_for(booking.profile)
            rows.append((booking.piece_id, curve.peak_c, curve.total_minutes))
        rows.sort(key=lambda row: (-row[1], row[0]))
        return rows
'''

path = "kiln/schedule.py"
with io.open(path, "r", encoding="utf-8") as handle:
    source = handle.read()
source = source.replace(IMPORT_ANCHOR, IMPORT_ANCHOR + EXTRA_IMPORTS, 1)
if not source.endswith("\n"):
    source += "\n"
source += METHOD
with io.open(path, "w", encoding="utf-8") as handle:
    handle.write(source)
print("applied naive -> " + path)
