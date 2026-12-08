"""Apply the coverage-notes feature to cadastre/overlays.py."""

PATH = "cadastre/overlays.py"

NOTE_TYPE = '''

@dataclass(frozen=True)
class CoverageNote:
    code: str
    covered: bool
    note: str
'''

METHOD = '''
    def coverage_notes(self, rule_id, parcels) -> list:
        """One note per parcel saying how it sat against this overlay."""
        mask = self.mask_for(rule_id)
        notes = []
        for parcel in parcels:
            trace = mask.trace(parcel.code)
            notes.append(
                CoverageNote(
                    code=parcel.code,
                    covered=trace.covered,
                    note=masks.format_trace(trace),
                )
            )
        return notes
'''

ANCHOR_TYPE = '''@dataclass(frozen=True)
class Tally:
    rule_id: str
    inside: int
    outside: int
'''

ANCHOR_METHOD = "\n\ndef register_from_rows(rows)"


def main():
    with open(PATH) as handle:
        source = handle.read()
    if "coverage_notes" in source:
        raise SystemExit("already applied")
    source = source.replace(ANCHOR_TYPE, ANCHOR_TYPE + NOTE_TYPE, 1)
    source = source.replace(ANCHOR_METHOD, METHOD + ANCHOR_METHOD, 1)
    with open(PATH, "w") as handle:
        handle.write(source)


if __name__ == "__main__":
    main()
