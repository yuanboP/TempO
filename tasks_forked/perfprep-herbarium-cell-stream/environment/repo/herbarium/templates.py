"""The label templates this institution has printed over the years."""

from .schema import SheetSchema, Slot

HOUSE_SLOTS = (
    Slot("accession", "Accession No.", kind="integer", required=True,
         aliases=("Acc. no", "Sheet number")),
    Slot("taxon", "Determination", required=True,
         aliases=("Name of plant", "Species")),
    Slot("family", "Family", aliases=("Nat. Ord.",)),
    Slot("collector", "Collected by", required=True,
         aliases=("Legit", "Coll.")),
    Slot("collector_number", "Collector's No.", kind="integer",
         aliases=("Coll. no",)),
    Slot("gathered_on", "Date of gathering", kind="date",
         aliases=("Date", "Collected")),
    Slot("locality", "Locality", required=True, aliases=("Habitat & locality",)),
    Slot("altitude", "Altitude (m)", kind="integer", aliases=("Elevation",)),
    Slot("notes", "Field notes", kind="list", repeatable=True,
         aliases=("Remarks", "Observations")),
    Slot("determiners", "Determined by", kind="list", repeatable=True,
         aliases=("Det.",)),
)


def house_template():
    """The schema every sheet in the general collection is read against."""
    return SheetSchema("house", HOUSE_SLOTS)


def loan_template():
    """The house template plus the two boxes a loan slip adds."""
    return house_template().extend(
        Slot("borrower", "Lending institution", aliases=("Loaned to",)),
        Slot("returned_on", "Date returned", kind="date"),
    )
