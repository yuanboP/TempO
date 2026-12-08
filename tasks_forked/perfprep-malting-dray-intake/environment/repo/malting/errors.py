"""Exceptions raised by the malt house."""


class UnknownMaltster(Exception):
    def __init__(self, maltster: str) -> None:
        self.maltster = maltster
        super().__init__(maltster)


class UnknownCistern(Exception):
    def __init__(self, cistern: str) -> None:
        self.cistern = cistern
        super().__init__(cistern)


class LightSack(Exception):
    def __init__(self, ticket: str) -> None:
        self.ticket = ticket
        super().__init__(ticket)


class SteepClosed(Exception):
    def __init__(self, cistern: str) -> None:
        self.cistern = cistern
        super().__init__(cistern)
