from oastdeck.deck import Deck


def listed_cards(deck: Deck) -> list[dict]:
    rows = []
    for name in deck.folio.names():
        card = deck.pull_card(name)
        rows.append(
            {
                "name": name,
                "stages": len(card.stages),
                "hours": card.duration_h,
                "peak_c": card.peak_c,
                "air_pct": card.air_pct,
            }
        )
    return rows


def board_hours(deck: Deck) -> float:
    return sum(deck.hours_named(name) for name in deck.folio.names())
