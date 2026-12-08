"""Apply the naive (correct, costly) reference implementation."""

FIRING = "kilnworks/firing.py"
REPORTS = "kilnworks/reports.py"

METHOD = '''
    def inversion_report(self, wares):
        """Minute at which each ware passes its silica inversion."""
        entries = []
        for ware in sorted(wares, key=lambda item: (item.shelf, item.ref)):
            minute = query.crossing_minute(self.recipe, ware.inversion_c)
            entries.append(InversionEntry(ware.ref, ware.shelf, minute))
        return entries
'''


def main():
    with open(REPORTS) as handle:
        reports_src = handle.read()
    if "InversionEntry" not in reports_src:
        reports_src = reports_src.replace(
            'PeakEntry = namedtuple("PeakEntry", "ref peak_c")\n',
            'PeakEntry = namedtuple("PeakEntry", "ref peak_c")\n'
            'InversionEntry = namedtuple("InversionEntry", "ref shelf minute")\n',
        )
        with open(REPORTS, "w") as handle:
            handle.write(reports_src)

    with open(FIRING) as handle:
        src = handle.read()
    src = src.replace(
        "from . import curves\n",
        "from . import curves\nfrom . import query\n"
        "from .reports import InversionEntry\n",
        1,
    )
    src = src.rstrip("\n") + "\n" + METHOD
    with open(FIRING, "w") as handle:
        handle.write(src)


main()
