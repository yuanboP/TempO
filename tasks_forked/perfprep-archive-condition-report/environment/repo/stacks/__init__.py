"""stacks -- a microfilm vault: media, a catalogue, and the reports over them."""

from .catalog import Catalog, CatalogError, Placement, Record
from .media import MediaStore, build_reel, strip_checksum
from .spool import Frame, Spool, SpoolError, open_spool
from .reader import ReelReader
from .access import density_of, emulsion_of, transcribe
from .digest import digest_header, monthly_digest
from .holdings import emulsion_tally, faintest, mean_density
from .report import ShelfReport, ShelfRow, shelf_lines, shelf_report

__all__ = [
    "Catalog",
    "CatalogError",
    "Placement",
    "Record",
    "MediaStore",
    "build_reel",
    "strip_checksum",
    "Frame",
    "Spool",
    "SpoolError",
    "open_spool",
    "ReelReader",
    "transcribe",
    "density_of",
    "emulsion_of",
    "monthly_digest",
    "digest_header",
    "emulsion_tally",
    "mean_density",
    "faintest",
    "ShelfReport",
    "ShelfRow",
    "shelf_report",
    "shelf_lines",
]
