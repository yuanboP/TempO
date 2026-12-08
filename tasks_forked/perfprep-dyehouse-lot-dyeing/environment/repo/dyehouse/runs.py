"""Jobs the studio runs from the order book."""

from . import vats
from .bench import Dyehouse


def dye_skein(skein, recipe, litres=vats.DEFAULT_LITRES):
    """Dye one skein and hand it back."""
    house = Dyehouse(litres)
    try:
        return house.bath(recipe).immerse(skein)
    finally:
        house.retire()


def sample_lot(skeins, recipe, litres=vats.DEFAULT_LITRES):
    """Predicted uptake for every skein in the lot, in order."""
    house = Dyehouse(litres)
    try:
        bath = house.bath(recipe)
        return [bath.sample(skein) for skein in skeins]
    finally:
        house.retire()


def rinse_lot(dyed_items, recipe, litres=vats.DEFAULT_LITRES):
    """Wash a lot of dyed skeins down to their fast colour."""
    house = Dyehouse(litres)
    try:
        bath = house.bath(recipe)
        return [bath.rinse(item) for item in dyed_items]
    finally:
        house.retire()


def strip_lot(dyed_items, recipe, litres=vats.DEFAULT_LITRES):
    """Take a lot of dyed skeins back to bare fibre."""
    house = Dyehouse(litres)
    try:
        bath = house.bath(recipe)
        return [bath.strip(item) for item in dyed_items]
    finally:
        house.retire()


def slip_for(recipe):
    """The slip a recipe would be written up as."""
    house = Dyehouse()
    try:
        return house.bath(recipe).key
    finally:
        house.retire()
