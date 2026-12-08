"""Reference implementation (careful). Run with python3 from the repo root."""

import io
import os

TARGET = os.path.join("cellar", "cellarbook.py")

METHOD = '''
    def provenance_cards(self):
        """A provenance card for every bottle in the cellar, by code."""
        cards = []
        for rack in self.racks.in_order():
            if not rack.bottles:
                continue
            seal = self.seals.seal_of(rack)
            for position, bottle in enumerate(rack.bottles, 1):
                cards.append(
                    {
                        "code": bottle.code,
                        "vintage": bottle.vintage,
                        "varietal": bottle.varietal,
                        "rack_id": rack.rack_id,
                        "aisle": rack.aisle,
                        "position": position,
                        "card_ref": "%s/%02d" % (rack.rack_id, position),
                        "rack_seal": seal,
                    }
                )
        cards.sort(key=lambda card: card["code"])
        return cards
'''


def main():
    with io.open(TARGET, "r", encoding="utf-8") as handle:
        source = handle.read()
    if "def provenance_cards" in source:
        raise SystemExit("provenance_cards already present")
    if not source.endswith("\n"):
        source += "\n"
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(source + METHOD)


if __name__ == "__main__":
    main()
