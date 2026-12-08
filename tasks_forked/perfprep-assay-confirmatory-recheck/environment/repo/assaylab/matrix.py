"""Per-matrix handling rules."""

_CONFIRM = {
    "serum": 2.0,
    "plasma": 2.5,
    "urine": 5.0,
    "saline": 1.0,
}

_RECOVERY_TARGET = {
    "serum": 0.95,
    "plasma": 0.93,
    "urine": 0.88,
    "saline": 1.0,
}


def known_matrices():
    """Every matrix with handling rules on file."""
    return sorted(_CONFIRM)


def confirm_factor(matrix_name):
    """The dilution a confirmatory read uses for this matrix."""
    return _CONFIRM.get(matrix_name, 1.0)


def recovery_target(matrix_name):
    """The expected recovery fraction for this matrix."""
    return _RECOVERY_TARGET.get(matrix_name, 1.0)
