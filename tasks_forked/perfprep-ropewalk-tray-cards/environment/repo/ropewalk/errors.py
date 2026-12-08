class UnknownMark(KeyError):
    def __init__(self, mark):
        self.mark = mark
        super().__init__(mark)

    def __str__(self):
        return "unknown spindle mark: %r" % (self.mark,)


class DuplicateMark(ValueError):
    def __init__(self, mark):
        self.mark = mark
        super().__init__("duplicate spindle mark: %r" % (mark,))
