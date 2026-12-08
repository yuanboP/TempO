class Strand:
    """One laid member of a hawser: twist, yarn count, and role."""

    def __init__(self, key, twist, yarns, heart=False, tarred=False):
        if not key:
            raise ValueError("strand key is required")
        if twist not in ("S", "Z"):
            raise ValueError("twist must be S or Z")
        self.key = key
        self.twist = twist
        self.yarns = int(yarns)
        self.heart = bool(heart)
        self.tarred = bool(tarred)

    def __repr__(self):
        return "Strand(%r, %s, yarns=%d)" % (self.key, self.twist, self.yarns)

    def __eq__(self, other):
        if not isinstance(other, Strand):
            return NotImplemented
        return (
            self.key == other.key
            and self.twist == other.twist
            and self.yarns == other.yarns
            and self.heart == other.heart
            and self.tarred == other.tarred
        )
