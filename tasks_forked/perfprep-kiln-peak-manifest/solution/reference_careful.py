
import io

METHOD = '''
    def peak_manifest(self):
        # (piece_id, peak_c, total_minutes) for every booking held.
        rows = []
        for booking in self._bookings:
            if not self._registry.known(booking.profile):
                continue
            curve = self._registry.curve(booking.profile)
            rows.append((booking.piece_id, curve.peak_c, curve.total_minutes))
        rows.sort(key=lambda row: (-row[1], row[0]))
        return rows
'''

path = "kiln/schedule.py"
with io.open(path, "r", encoding="utf-8") as handle:
    source = handle.read()
if not source.endswith("\n"):
    source += "\n"
source += METHOD
with io.open(path, "w", encoding="utf-8") as handle:
    handle.write(source)
print("applied careful -> " + path)
