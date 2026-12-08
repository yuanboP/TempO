from oastdeck.types import DryRecord, HopLot, KilnCard


def write_record(card: KilnCard, lot: HopLot) -> DryRecord:
    drop = (
        0.35 * card.duration_h
        + 0.02 * card.air_pct
        + 0.04 * (card.peak_c - 50.0)
    )
    floor = 8.0
    moisture_out = lot.moisture_in - drop
    if moisture_out < floor:
        moisture_out = floor
    moisture_out = round(moisture_out, 2)
    dry_matter = lot.wet_kg * (1.0 - lot.moisture_in / 100.0)
    denom = 1.0 - moisture_out / 100.0
    dry_kg = round(dry_matter / denom, 3)
    return DryRecord(
        ticket_no=lot.ticket_no,
        variety=lot.variety,
        dry_kg=dry_kg,
        moisture_out=moisture_out,
        peak_c=round(card.peak_c, 2),
        hours=round(card.duration_h, 3),
        air_pct=card.air_pct,
    )


def sample_note(card: KilnCard, lot: HopLot) -> dict:
    record = write_record(card, lot)
    mid = card.setpoints[len(card.setpoints) // 2] if card.setpoints else card.peak_c
    return {
        "ticket_no": lot.ticket_no,
        "variety": lot.variety,
        "mid_c": round(mid, 2),
        "peak_c": record.peak_c,
        "hours": record.hours,
        "moisture_out": record.moisture_out,
    }


def reprint_lines(record: DryRecord) -> list[str]:
    return [
        f"ticket {record.ticket_no}",
        f"variety {record.variety}",
        f"dry {record.dry_kg} kg",
        f"moisture {record.moisture_out}",
        f"peak {record.peak_c} C",
        f"hours {record.hours}",
        f"air {record.air_pct}",
    ]
