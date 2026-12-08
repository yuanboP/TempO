class LimeworksError(Exception):
    pass


class TicketSyntax(LimeworksError):
    def __init__(self, line: str) -> None:
        super().__init__(f"cannot read ticket line: {line!r}")
        self.line = line


class EmptyTicket(LimeworksError):
    def __init__(self) -> None:
        super().__init__("ticket names no stone or no layers")


class UnknownStone(LimeworksError):
    def __init__(self, kind: str) -> None:
        super().__init__(f"yard does not stock {kind!r}")
        self.kind = kind


class UnknownBurn(LimeworksError):
    def __init__(self, name: str) -> None:
        super().__init__(f"no burn filed as {name!r}")
        self.name = name


class MismatchedStone(LimeworksError):
    def __init__(self, wanted: str, got: str) -> None:
        super().__init__(f"dressing wants {wanted!r}, load is {got!r}")
        self.wanted = wanted
        self.got = got
