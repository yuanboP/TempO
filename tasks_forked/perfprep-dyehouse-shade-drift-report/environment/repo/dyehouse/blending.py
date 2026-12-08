"""Blending dye weights into a vat."""

from . import vats


def blend_into(vat, recipe):
    """Stir one recipe into an already conditioned vat."""
    bath = vat.bath
    curve = vat.curve
    capacity = vat.capacity
    for i, grams in enumerate(recipe.grams):
        slot = i % capacity
        bath[slot] += grams * (1.0 + curve[slot])
    return vat


def sample_shade(recipe, capacity=vats.DEFAULT_CAPACITY):
    """Return the shade reading for a single recipe."""
    vat = vats.charge_vat(capacity)
    blend_into(vat, recipe)
    return vat.reading()


def shade_of(vat):
    return round(vat.reading(), 6)
