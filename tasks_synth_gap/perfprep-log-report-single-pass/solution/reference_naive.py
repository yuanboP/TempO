"""Reference edit: summarize composed from the existing helpers."""

LINES = [
    "",
    "",
    "def summarize(path):",
    '    """Return a dict of headline statistics for one log file."""',
    "    levels = {}",
    "    for level in sorted(LEVELS):",
    "        count = level_count(path, level)",
    "        if count:",
    "            levels[level] = count",
    "    services = {name: entries_for_service(path, name) for name in service_names(path)}",
    "    return {",
    '        "entries": total_entries(path),',
    '        "levels": levels,',
    '        "services": services,',
    '        "busiest_hour": busiest_hour(path),',
    '        "span": time_span(path),',
    "    }",
]

with open("loglens/stats.py", "r", encoding="utf-8") as handle:
    source = handle.read()

source = source.replace(
    "from .parser import iter_entries",
    "from .parser import LEVELS, iter_entries",
    1,
)

with open("loglens/stats.py", "w", encoding="utf-8") as handle:
    handle.write(source + "\n".join(LINES) + "\n")
