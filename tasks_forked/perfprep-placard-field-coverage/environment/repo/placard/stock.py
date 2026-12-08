"""The placard stock catalogue."""

from dataclasses import dataclass


class UnknownStock(KeyError):
    """Raised for a stock code that is not in the catalogue."""


@dataclass(frozen=True)
class Stock:
    code: str
    material: str
    source: str


_VITRINE = """
columns 1
text "Collection"
rule
field accession width=12
field title bold width=48
field maker width=32
group provenance
  field credit width=40
  field loan_ref width=16
end
rule
text "Handle with cotton gloves"
"""

_WALL = """
columns 2
text "Gallery label"
rule
field title bold width=60
field maker width=36
field date width=12
field medium width=44
group care
  field conservator width=28
  field last_check width=12
  rule
  field notes width=64
end
"""

_PLINTH = """
columns 1
field title bold width=40
rule
field maker width=30
field gallery width=10
group provenance
  field credit width=36
end
"""

_LOAN = """
columns 2
text "Loan record"
rule
field accession width=12
field loan_ref width=16
field lender width=40
field date width=12
group care
  field conservator width=28
  field notes width=64
end
rule
field title bold width=48
"""

CATALOGUE = {
    "VIT-140": Stock("VIT-140", "etched brass", _VITRINE),
    "WAL-220": Stock("WAL-220", "matt board", _WALL),
    "PLI-090": Stock("PLI-090", "anodised plate", _PLINTH),
    "LON-310": Stock("LON-310", "matt board", _LOAN),
}


def get(code):
    """The catalogue entry for ``code``."""
    try:
        return CATALOGUE[code]
    except KeyError:
        raise UnknownStock(code)


def codes():
    return sorted(CATALOGUE)
