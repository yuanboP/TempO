class TarCoat:
    def __init__(self, key, coats, already_tarred):
        self.key = key
        self.coats = int(coats)
        self.already_tarred = bool(already_tarred)

    def __repr__(self):
        return "TarCoat(%r, coats=%d)" % (self.key, self.coats)


def coat_tar(plan, mark, coats):
    """Schedule Stockholm-tar coats for the strand hanging at *mark*."""
    spindle = plan._register.by_mark[mark]
    return TarCoat(spindle.strand.key, coats, spindle.strand.tarred)
