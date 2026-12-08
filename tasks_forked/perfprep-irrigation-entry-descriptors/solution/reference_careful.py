"""Reference implementation (careful). Run from the repository root."""

import io

PATH = "sluice/run.py"

OLD_IMPORT = "from .locator import Locator\n"
NEW_IMPORT = "from .labels import channel_path, service_tier\nfrom .locator import Locator\n"

OLD = '''    def record(self, minutes, flow_rate, note=""):
        entry = {
            "sequence": len(self.entries) + 1,
            "minutes": minutes,
            "flow_rate": flow_rate,
            "note": note,
        }
        self.entries.append(entry)
        return entry
'''

NEW = '''    def record(self, minutes, flow_rate, note=""):
        entry = {
            "sequence": len(self.entries) + 1,
            "minutes": minutes,
            "flow_rate": flow_rate,
            "note": note,
        }
        entry["channel"] = channel_path(self.locator)
        entry["district"] = self.locator.district
        entry["tier"] = service_tier(self.locator)
        self.entries.append(entry)
        return entry
'''

with io.open(PATH, encoding="utf-8") as handle:
    source = handle.read()

assert OLD_IMPORT in source and OLD in source, "unexpected %s" % PATH
source = source.replace(OLD_IMPORT, NEW_IMPORT, 1).replace(OLD, NEW, 1)

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source)

print("careful applied to %s" % PATH)
