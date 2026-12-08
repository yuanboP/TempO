"""Ad-hoc tint queries typed at the console prompt."""

from .lookup import resolve_tint


def describe_tint(profile_name, tint):
    swatch = resolve_tint(profile_name, tint)
    return "%s %s rgb%s" % (swatch.name, swatch.hex, swatch.rgb)
