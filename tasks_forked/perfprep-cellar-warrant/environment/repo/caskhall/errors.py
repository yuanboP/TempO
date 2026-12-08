class CaskhallError(Exception):
    """Base error for the cellar desk."""


class UnknownCellar(CaskhallError):
    def __init__(self, cellar):
        super().__init__("no gauge assigned for cellar %r" % (cellar,))
        self.cellar = cellar


class UnboundExcise(CaskhallError):
    def __init__(self):
        super().__init__("desk has no excise mark")


class BadSlip(CaskhallError):
    def __init__(self, message):
        super().__init__(message)


class ClosedDesk(CaskhallError):
    def __init__(self):
        super().__init__("desk is closed")
