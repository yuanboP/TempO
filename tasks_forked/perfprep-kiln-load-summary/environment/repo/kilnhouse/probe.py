"""Single lookups against a studio folder."""

from .studio import Studio


def profile(root, code):
    """Return the firing profile for a glaze code, or None."""
    return Studio(root).profile_book().get(code)


def hold_minutes(root, code):
    """Hold time in minutes for a glaze code."""
    return Studio(root).profile_book().profile_for(code).hold_minutes


def peak_cone(root, code):
    """Peak cone for a glaze code."""
    return Studio(root).profile_book().profile_for(code).peak_cone


def atmosphere(root, code):
    """Kiln atmosphere for a glaze code."""
    return Studio(root).profile_book().profile_for(code).atmosphere


def known_codes(root):
    """Every glaze code listed in the studio folder."""
    return Studio(root).profile_book().codes()
