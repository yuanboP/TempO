"""The hull class sheet and the register that reads it."""

from dataclasses import dataclass

CLASS_SHEET = """
sloop-24 | hull:mono   | fenders:base=3.0,per_m=0.14 | clearance:0.55 | freeboard:1.10 | tags:sail,shallow,visitor
ketch-31 | hull:mono   | fenders:base=3.5,per_m=0.16 | clearance:0.62 | freeboard:1.35 | tags:sail,deep,visitor
cat-38   | hull:multi  | fenders:base=4.0,per_m=0.22 | clearance:0.80 | freeboard:1.55 | tags:sail,wide,shallow
tri-44   | hull:multi  | fenders:base=4.5,per_m=0.24 | clearance:0.95 | freeboard:1.60 | tags:sail,wide,deep
launch-52| hull:motor  | fenders:base=5.0,per_m=0.18 | clearance:0.70 | freeboard:1.90 | tags:motor,deep,resident
trawler-40 | hull:motor | fenders:base=4.2,per_m=0.20 | clearance:0.68 | freeboard:2.10 | tags:motor,working,deep
tender-16 | hull:mono  | fenders:base=2.0,per_m=0.10 | clearance:0.35 | freeboard:0.70 | tags:sail,shallow,tender
barge-60 | hull:motor  | fenders:base=6.0,per_m=0.26 | clearance:1.10 | freeboard:2.40 | tags:motor,working,wide
"""


@dataclass(frozen=True)
class ClassProfile:
    """Everything the office needs to know about a hull class."""

    code: str
    hull: str
    fender_base: float
    fender_per_m: float
    clearance_m: float
    freeboard_m: float
    tags: tuple


def _split_pairs(text, sep):
    out = {}
    for chunk in text.split(sep):
        key, _, rest = chunk.partition("=")
        if key.strip():
            out[key.strip()] = rest.strip()
    return out


def build_profile(code):
    """Read ``code`` out of the class sheet and turn it into a profile."""
    wanted = code.strip().lower()
    record = None
    for line in CLASS_SHEET.splitlines():
        line = line.strip()
        if not line:
            continue
        head, _, rest = line.partition("|")
        if head.strip().lower() == wanted:
            record = rest
            break
    if record is None:
        raise KeyError(code)

    fields = {}
    for chunk in record.split("|"):
        key, _, rest = chunk.partition(":")
        if key.strip():
            fields[key.strip()] = rest.strip()

    fender = _split_pairs(fields["fenders"], ",")
    tags = []
    for tag in fields["tags"].split(","):
        tag = tag.strip().lower()
        if tag and tag not in tags:
            tags.append(tag)
    tags.sort()

    return ClassProfile(
        code=wanted,
        hull=fields["hull"].strip(),
        fender_base=float(fender["base"]),
        fender_per_m=float(fender["per_m"]),
        clearance_m=float(fields["clearance"]),
        freeboard_m=float(fields["freeboard"]),
        tags=tuple(tags),
    )


def sheet_codes():
    """Every class code the sheet knows about, in sheet order."""
    codes = []
    for line in CLASS_SHEET.splitlines():
        head, _, rest = line.strip().partition("|")
        if head.strip():
            codes.append(head.strip().lower())
    return codes


class ClassRegister:
    """The office copy of the class sheet, opened for a run of work."""

    def __init__(self):
        self._profiles = {}

    def profile(self, code):
        """The profile for hull class ``code``."""
        key = code.strip().lower()
        profile = self._profiles.get(key)
        if profile is None:
            profile = build_profile(key)
            self._profiles[key] = profile
        return profile

    def hull(self, code):
        """The hull kind recorded for ``code``."""
        return self.profile(code).hull


def read_profile(code):
    """The profile for hull class ``code``."""
    return ClassRegister().profile(code)
