from tea_room import tray as traymod


class TastingRoom:
    def __init__(self, width=8, broker="floor"):
        self.tray = traymod.lay_tray(width)
        self.broker = broker
        self.width = width
