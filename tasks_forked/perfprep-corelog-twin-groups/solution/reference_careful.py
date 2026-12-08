import io

PATH = "stratum/dedupe.py"

BODY = '''

def twin_groups(cores):
    """Group the cores of ``cores`` that read as the same rock.

    Only groups holding at least two cores come back. Blank cores are left out.
    Each group is ordered shallowest-first, and the groups themselves are
    ordered by their shallowest core.
    """
    cores = list(cores)
    index = profile_index(cores)
    buckets = {}
    for core in cores:
        profile = index[core.core_id]
        if not profile:
            continue
        buckets.setdefault(profile, []).append(core)
    groups = []
    for members in buckets.values():
        if len(members) < 2:
            continue
        groups.append(sorted(members, key=_log_order))
    groups.sort(key=lambda group: _log_order(group[0]))
    return groups


def _log_order(core):
    return (core.depth_m, core.core_id)
'''

with io.open(PATH, encoding="utf-8") as handle:
    source = handle.read()

if "def twin_groups" in source:
    raise SystemExit("twin_groups already present")

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source.rstrip("\n") + "\n" + BODY)

print("patched " + PATH)
