"""Reference edit: summarize built as one walk over the file."""

LINES = [
    "",
    "",
    "def summarize(path):",
    '    """Return a dict of headline statistics for one log file."""',
    "    entries = 0",
    "    levels = {}",
    "    services = {}",
    "    hours = {}",
    "    first = last = None",
    "    for entry in iter_entries(path):",
    "        entries += 1",
    "        levels[entry.level] = levels.get(entry.level, 0) + 1",
    "        services[entry.service] = services.get(entry.service, 0) + 1",
    "        hours[entry.ts.hour] = hours.get(entry.ts.hour, 0) + 1",
    "        if first is None or entry.ts < first:",
    "            first = entry.ts",
    "        if last is None or entry.ts > last:",
    "            last = entry.ts",
    "    if hours:",
    "        top = max(hours.values())",
    "        busiest = min(hour for hour, count in hours.items() if count == top)",
    "    else:",
    "        busiest = None",
    "    return {",
    '        "entries": entries,',
    '        "levels": {name: levels[name] for name in sorted(levels)},',
    '        "services": {name: services[name] for name in sorted(services)},',
    '        "busiest_hour": busiest,',
    '        "span": None if first is None else (first, last),',
    "    }",
]

with open("loglens/stats.py", "a", encoding="utf-8") as handle:
    handle.write("\n".join(LINES) + "\n")
