from .desk import Desk
from .marks import DEFAULT_EXCISE


def open_desk(excise=None):
    desk = Desk()
    desk.bind_excise(DEFAULT_EXCISE if excise is None else excise)
    return desk


def dip_cask(slip, excise=None):
    desk = open_desk(excise=excise)
    try:
        return desk.dip(slip)
    finally:
        desk.close()
