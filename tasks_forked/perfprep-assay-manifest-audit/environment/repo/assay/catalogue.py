"""The grade catalogue: raw rule text as the metallurgists maintain it.

Each line is ``field op value | severity | code``.  Nothing here is parsed;
:mod:`assay.rulebook` turns the text into something a bench can run.
"""

RAW_GRADES = {
    "OX-14": [
        "cu >= 0.80 | hold | CU_RICH",
        "cu >= 0.35 | note | CU_PAY",
        "as >= 0.05 | hold | AS_PENALTY",
        "fe >= 22.0 | note | FE_HIGH",
        "s  >= 1.20 | note | S_HIGH",
        "au >= 1.50 | note | AU_PAY",
    ],
    "SUL-3": [
        "s  >= 8.00 | hold | S_SULPHIDE",
        "s  >= 4.00 | note | S_HIGH",
        "cu >= 1.10 | note | CU_RICH",
        "pb >= 0.90 | hold | PB_PENALTY",
        "zn >= 2.50 | note | ZN_PAY",
    ],
    "CAR-9": [
        "c  >= 3.00 | hold | CARBON_PREG",
        "c  >= 1.20 | note | CARBON_TRACE",
        "au >= 2.20 | note | AU_PAY",
        "as >= 0.02 | hold | AS_PENALTY",
        "sb >= 0.40 | note | SB_HIGH",
        "fe >= 15.0 | note | FE_HIGH",
    ],
    "MIX-2": [
        "cu >= 0.60 | note | CU_PAY",
        "zn >= 1.80 | note | ZN_PAY",
        "pb >= 1.40 | hold | PB_PENALTY",
        "s  >= 5.00 | note | S_HIGH",
    ],
}


def load_catalogue():
    """Return a fresh copy of the raw rule text, keyed by grade code."""
    return {code: list(lines) for code, lines in RAW_GRADES.items()}


def known_grades():
    return sorted(RAW_GRADES)
