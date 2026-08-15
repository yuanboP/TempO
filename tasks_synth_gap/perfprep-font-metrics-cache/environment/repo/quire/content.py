"""PDF content-stream helpers."""

from quire.metrics import width_of


def escape_text(text):
    """Escape a string for use in a PDF literal string."""
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def text_op(text, font, size, x, y):
    """Return the operator run that shows text at (x, y)."""
    return "BT /%s %g Tf %g %g Td (%s) Tj ET" % (font, size, x, y, escape_text(text))


def centered_text_op(text, font, size, x_left, x_right, y):
    """Return the operator run that centers text between two x coordinates."""
    x = x_left + (x_right - x_left - width_of(text, font, size)) / 2.0
    return text_op(text, font, size, x, y)


def right_aligned_text_op(text, font, size, x_right, y):
    """Return the operator run that ends text at x_right."""
    return text_op(text, font, size, x_right - width_of(text, font, size), y)
