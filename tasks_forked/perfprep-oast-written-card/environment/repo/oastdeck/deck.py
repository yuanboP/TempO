from oastdeck.cards import transcribe_card
from oastdeck.folio import Folio
from oastdeck.records import reprint_lines, sample_note, write_record
from oastdeck.types import DryRecord, HopLot, KilnCard


class Deck:
    def __init__(self, folio: Folio) -> None:
        self.folio = folio
        self._rack: dict[str, KilnCard] = {}

    def pull_card(self, name: str) -> KilnCard:
        if name not in self._rack:
            self._rack[name] = transcribe_card(self.folio.lookup(name))
        return self._rack[name]

    def dry_named(self, name: str, lot: HopLot) -> DryRecord:
        return write_record(self.pull_card(name), lot)

    def sample_named(self, name: str, lot: HopLot) -> dict:
        return sample_note(self.pull_card(name), lot)

    def reprint_named(self, name: str, lot: HopLot) -> list[str]:
        return reprint_lines(self.dry_named(name, lot))

    def hours_named(self, name: str) -> float:
        return self.pull_card(name).duration_h

    def peak_named(self, name: str) -> float:
        return self.pull_card(name).peak_c

    def air_named(self, name: str) -> int:
        return self.pull_card(name).air_pct
