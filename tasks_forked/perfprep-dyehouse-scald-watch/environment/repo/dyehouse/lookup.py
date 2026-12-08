"""Single-shade reads against the archive."""


def recipe_for(shed, shade):
    """The written-up recipe for one shade code."""
    return shed.archive.fetch_recipe(shade)


def bath_c_for(shed, shade):
    """The bath temperature, in Celsius, one shade calls for."""
    return recipe_for(shed, shade).bath_c


def dwell_for(shed, shade):
    """The dwell time, in minutes, one shade calls for."""
    return recipe_for(shed, shade).minutes
