class RecipeError(ValueError):
    """Raised when a grade recipe cannot be read."""


class UnknownGrade(KeyError):
    """Raised when a cook names a grade that is not in the book."""
