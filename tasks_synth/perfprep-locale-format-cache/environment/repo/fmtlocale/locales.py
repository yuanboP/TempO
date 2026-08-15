
"""Locale rules."""

ROOT = {
    "decimal": ".",
    "group": ",",
    "currency": "$",
    "currency_first": True,
    "percent": "%",
    "units": ("B", "kB", "MB", "GB"),
}

LOCALES = {
    "en": dict(ROOT),
    "de": dict(ROOT, decimal=",", group=".", currency="EUR", currency_first=False),
    "fr": dict(ROOT, decimal=",", group=" ", currency="EUR", currency_first=False),
    "ja": dict(ROOT, currency="JPY", units=("B", "KB", "MB", "GB")),
}


def rules_for(locale):
    """The rules for a locale, falling back to the root rules."""
    return LOCALES.get(locale, ROOT)
