"""Handling of batches arriving from partner institutions."""

from .catalogue import dedupe_sheets
from .keys import KeyTable


def normalise_batch(sheets):
    """Arriving sheets with their accessions tidied up."""
    from dataclasses import replace

    out = []
    for sheet in sheets:
        accession = str(sheet.accession).strip().upper()
        out.append(sheet if accession == sheet.accession else replace(sheet, accession=accession))
    return out


def summarise_batch(sheets):
    """A short description of what a batch contains."""
    sheets = list(sheets)
    table = KeyTable(sheets)
    return {
        "sheets": len(sheets),
        "profiles": len(table.distinct()),
        "collectors": len({sheet.collector for sheet in sheets if sheet.collector}),
    }


def collapse_batch(sheets):
    """A batch with its own internal repeats dropped."""
    return dedupe_sheets(normalise_batch(sheets))


def shelve(catalogue, sheets):
    """Put a batch on the shelves and hand back what was shelved."""
    shelved = collapse_batch(sheets)
    catalogue.extend(shelved)
    return shelved
