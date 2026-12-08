"""Apply the careful reference implementation."""

FIRING = "kilnworks/firing.py"
REPORTS = "kilnworks/reports.py"

METHOD = '''
    def inversion_report(self, wares):
        """Minute at which each ware passes its silica inversion."""
        trace = self._trace
        settle = self.recipe.settle_minutes
        entries = []
        for ware in sorted(wares, key=lambda item: (item.shelf, item.ref)):
            index = curves.first_at(trace, ware.inversion_c)
            if index is None:
                minute = None
            else:
                minute = index + settle
            entries.append(InversionEntry(ware.ref, ware.shelf, minute))
        return entries
'''

RECORD = '''
InversionEntry = namedtuple("InversionEntry", "ref shelf minute")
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
        "from . import curves\nfrom .reports import InversionEntry\n",
        1,
    )
    src = src.rstrip("\n") + "\n" + METHOD
    with open(FIRING, "w") as handle:
        handle.write(src)


main()
