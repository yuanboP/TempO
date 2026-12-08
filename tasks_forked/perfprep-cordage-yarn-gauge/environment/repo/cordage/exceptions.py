class CordageError(Exception):
    """Base error for the loft."""


class UnknownAlley(CordageError):
    def __init__(self, alley_id):
        super().__init__("no berth registered for alley %r" % (alley_id,))
        self.alley_id = alley_id


class InvalidSample(CordageError):
    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


class UnknownFibre(CordageError):
    def __init__(self, grade):
        super().__init__("no fibre grade %r on the loft cards" % (grade,))
        self.grade = grade
