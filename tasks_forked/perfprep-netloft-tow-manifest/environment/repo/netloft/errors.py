class NetloftError(Exception):
    """Base error for the loft desk."""


class UnknownRack(NetloftError):
    def __init__(self, rack_id):
        self.rack_id = rack_id
        super().__init__(f"no rack named {rack_id!r} on the loft board")


class LoftBoardError(NetloftError):
    pass
