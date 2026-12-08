"""Mite treatments applied across a yard."""

from .entries import entry_for


def record_treatment_pass(journal, hives, inspector, season, product):
    """Write a line for every hive that took the treatment."""
    treated = []
    for hive in hives:
        journal.add(entry_for(hive, "treat", inspector, season, product))
        treated.append(hive.hive_id)
    journal.flush()
    return treated


def record_withdrawal_check(journal, hives, inspector, season, product):
    """Write a line for every hot-tempered hive still inside withdrawal."""
    held = []
    for hive in hives:
        if hive.temperament != "hot":
            continue
        journal.add(entry_for(hive, "treat", inspector, season, "hold " + product))
        held.append(hive.hive_id)
    journal.flush()
    return held
