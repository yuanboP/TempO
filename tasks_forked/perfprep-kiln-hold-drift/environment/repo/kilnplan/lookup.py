"""Point lookups against a profile."""

from . import response


def shelf_of(profile, shelf_id):
    """Return the shelf carrying *shelf_id*."""
    for shelf in profile.shelves:
        if shelf.id == shelf_id:
            return shelf
    raise KeyError(shelf_id)


def element_of(profile, element_id):
    """Return the element carrying *element_id*."""
    for element in profile.elements:
        if element.id == element_id:
            return element
    raise KeyError(element_id)


def shelf_lag(profile, shelf_id):
    """Return the lag *profile* shows at shelf *shelf_id*."""
    return response.compile_response(profile).lag[shelf_id]


def element_gain(profile, element_id):
    """Return the gain *profile* delivers through element *element_id*."""
    return response.compile_response(profile).gain[element_id]
