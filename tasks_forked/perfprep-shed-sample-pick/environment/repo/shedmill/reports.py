"""Charts drawn from drafts the vault already holds."""

from __future__ import annotations

from shedmill.vault import DraftVault


def threading_chart(vault: DraftVault, name: str) -> dict:
    draft = vault.lookup(name)
    return {
        "title": draft.title,
        "shafts": draft.shafts,
        "ends": draft.ends,
        "threading": list(draft.threading),
    }


def liftplan_chart(vault: DraftVault, name: str) -> dict:
    draft = vault.lookup(name)
    picks = [sorted(draft.lifted_shafts(index)) for index in range(draft.repeat)]
    return {"title": draft.title, "repeat": draft.repeat, "picks": picks}


def colourway_chart(vault: DraftVault, name: str) -> list[str]:
    draft = vault.lookup(name)
    return list(draft.warp_colors)
