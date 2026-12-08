import os

PATH = os.path.join("apiary", "inspections.py")

FUNC = """

def record_requeening_sweep(journal, hives, inspector, season, note=""):
    'Write a line for every hive going into winter behind a new queen.'
    requeened = []
    for hive in hives:
        if not hive.needs_requeening():
            continue
        journal.post(entry_for(hive, "requeen", inspector, season, note))
        requeened.append(hive.hive_id)
    return requeened
"""

with open(PATH, "a") as handle:
    handle.write(FUNC)

print("naive applied")
