import io

PATH = "stratum/dedupe.py"

IMPORT_OLD = "from .profiles import profile_index"
IMPORT_NEW = "from .profiles import profile_index, profile_of, same_profile"

BODY = '''

def twin_groups(cores):
    """Group the cores of ``cores`` that read as the same rock.

    Only groups holding at least two cores come back. Blank cores are left out.
    Each group is ordered shallowest-first, and the groups themselves are
    ordered by their shallowest core.
    """
    cores = list(cores)
    collected = []
    for core in cores:
        if not profile_of(core):
            continue
        for members in collected:
            if same_profile(core, members[0]):
                members.append(core)
                break
        else:
            collected.append([core])
    groups = []
    for members in collected:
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
if IMPORT_OLD not in source:
    raise SystemExit("import line not found")

source = source.replace(IMPORT_OLD, IMPORT_NEW, 1)

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source.rstrip("\n") + "\n" + BODY)

print("patched " + PATH)
