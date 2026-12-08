"""Exception types raised across the package."""


class ChandlerError(Exception):
    pass


class UnknownProfile(ChandlerError):
    def __init__(self, name):
        super().__init__("no such profile: " + str(name))
        self.name = name


class UnknownTint(ChandlerError):
    def __init__(self, tint):
        super().__init__("profile does not define tint: " + str(tint))
        self.tint = tint
