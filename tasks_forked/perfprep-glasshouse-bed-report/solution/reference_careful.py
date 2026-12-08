"""Self applying reference implementation."""

import io
import os
import sys

TARGET = os.path.join("glasshouse", "controller.py")

METHOD = '\n    def bed_report(self, bed_id):\n        """Every active zone in *bed_id*, ordered by zone id."""\n        readings = []\n        for zone in sorted(self._registry.zones_in(bed_id), key=lambda z: z.zone_id):\n            if zone.state == "dormant":\n                continue\n            with self._pool.lease(zone.manifold) as link:\n                readings.append(\n                    ZoneReading(\n                        zone.zone_id, zone.tap, link.sample(zone.tap), link.position(zone.tap)\n                    )\n                )\n        return readings\n'


def main():
    if not os.path.exists(TARGET):
        sys.exit("run me from the repository root: %s not found" % TARGET)
    with io.open(TARGET, encoding="utf-8") as handle:
        source = handle.read()
    if "def bed_report(" in source:
        sys.exit("bed_report is already present")
    if not source.endswith("\n"):
        source += "\n"
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(source + METHOD)
    print("patched %s" % TARGET)


if __name__ == "__main__":
    main()
