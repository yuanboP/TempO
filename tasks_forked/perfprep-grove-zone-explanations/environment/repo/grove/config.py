"""Site files: named rulesets plus the zones that use them.

A site file looks like::

    ruleset sandy
      when moisture < 30 and temp > 18 then water 6
      otherwise hold
    end

    zone A1 sandy 12 Front bed
    zone A2 sandy 9 Second bed
"""

from .rules import load_ruleset
from .zones import Zone


class ConfigError(ValueError):
    pass


def _split(text):
    rulesets = {}
    zone_lines = []
    name = None
    body = []
    for number, raw in enumerate(text.splitlines(), start=1):
        stripped = raw.strip()
        if not stripped:
            continue
        if name is not None:
            if stripped == "end":
                rulesets[name] = "\n".join(body)
                name = None
                body = []
            else:
                body.append(stripped)
            continue
        if stripped.startswith("ruleset "):
            name = stripped.split(None, 1)[1].strip()
            if not name:
                raise ConfigError("line %d: ruleset needs a name" % number)
            body = []
        elif stripped.startswith("zone "):
            zone_lines.append((number, stripped))
        elif stripped.startswith("#"):
            continue
        else:
            raise ConfigError("line %d: unexpected %r" % (number, stripped))
    if name is not None:
        raise ConfigError("ruleset %r is not closed" % (name,))
    return rulesets, zone_lines


def load_site(text):
    """Read a site file and return the zones it declares."""
    rulesets, zone_lines = _split(text)
    for name, source in sorted(rulesets.items()):
        try:
            load_ruleset(source)
        except ValueError as exc:
            raise ConfigError("ruleset %r: %s" % (name, exc))
    zones = []
    for number, line in zone_lines:
        parts = line.split()
        if len(parts) < 4:
            raise ConfigError("line %d: zone needs id, ruleset, area and name" % number)
        zone_id, ruleset_name, area = parts[1], parts[2], parts[3]
        label = " ".join(parts[4:]) or zone_id
        if ruleset_name not in rulesets:
            raise ConfigError("line %d: no ruleset %r" % (number, ruleset_name))
        try:
            area_m2 = float(area)
        except ValueError:
            raise ConfigError("line %d: %r is not an area" % (number, area))
        zones.append(Zone(zone_id, label, rulesets[ruleset_name], area_m2))
    return zones
