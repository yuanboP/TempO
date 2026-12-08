"""Faults a lock-keeper can raise while working a flight."""


class UnknownChamber(KeyError):
    def __init__(self, chamber_id):
        super().__init__(chamber_id)
        self.chamber_id = chamber_id


class DeepDraught(ValueError):
    def __init__(self, craft_id):
        super().__init__(craft_id)
        self.craft_id = craft_id


class CraftTooLong(ValueError):
    def __init__(self, craft_id):
        super().__init__(craft_id)
        self.craft_id = craft_id


class CraftTooWide(ValueError):
    def __init__(self, craft_id):
        super().__init__(craft_id)
        self.craft_id = craft_id


class AlreadyLocked(ValueError):
    def __init__(self, craft_id):
        super().__init__(craft_id)
        self.craft_id = craft_id


class ChamberDrained(RuntimeError):
    def __init__(self, chamber_id):
        super().__init__(chamber_id)
        self.chamber_id = chamber_id
