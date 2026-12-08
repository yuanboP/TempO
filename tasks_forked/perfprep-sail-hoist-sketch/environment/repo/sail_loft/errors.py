class PlanMissing(KeyError):
    def __init__(self, name):
        super().__init__(name)
        self.name = name


class SketchError(ValueError):
    def __init__(self, message, line=None):
        super().__init__(message)
        self.line = line
