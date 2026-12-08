import os

PATH = os.path.join("apiary", "inspections.py")

FUNC = """

def record_requeening_sweep(journal, hives, inspector, season, note=""):
    'Write a line for every hive going into winter behind a new queen.'
    requeened = []
    for hive in hives:
        if not hive.needs_requeening():
            continue
        journal.add(entry_for(hive, "requeen", inspector, season, note))
        requeened.append(hive.hive_id)
    journal.flush()
    return requeened
"""

with open(PATH, "a") as handle:
    handle.write(FUNC)

print("careful applied")
