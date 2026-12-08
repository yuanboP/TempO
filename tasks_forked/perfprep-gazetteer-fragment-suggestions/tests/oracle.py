#!/usr/bin/env python3
"""Grade suggest_all: correctness first, then ladder construction count."""

import sys

sys.path.insert(0, ".")

import atlas.ladder as ladder_mod
from atlas.sample import build_atlas
import atlas.search as search_mod

SHARDS = 4
PER_SHARD = 250

HEADS = ("bel", "cor", "dun", "elm", "fen", "gar", "hal", "ink",
         "kel", "lom", "mor", "nar", "orr", "pel", "rhu", "sel",
         "tor", "ull", "ver", "wyn")


def fragments():
    out = []
    for head in HEADS:
        out.append(head)
        out.append(head[:2])
        out.append(head + "f")
    return out


def reference(atlas_obj, frags, limit):
    every = [e for s in atlas_obj.shards for e in s.entries]
    want = {}
    for frag in frags:
        if frag in want:
            continue
        rows = [e for e in every if e.key.startswith(frag)]
        rows.sort(key=lambda e: (-e.population, e.key))
        want[frag] = [e.name for e in rows[:limit]]
    return want


def main():
    suggest_all = getattr(search_mod, "suggest_all", None)
    if suggest_all is None:
        print("FAIL(correctness): atlas.search.suggest_all is missing")
        return 1

    frags = fragments()

    # ---- functional gate -------------------------------------------------
    try:
        gate_atlas = build_atlas(SHARDS, PER_SHARD)
        got = suggest_all(gate_atlas, frags, limit=5)
        want = reference(gate_atlas, frags, 5)
        if got != want:
            bad = [k for k in want if got.get(k) != want[k]]
            print("FAIL(correctness): wrong result for %r" % (bad[:3],))
            return 1
        if list(got.keys()) != list(want.keys()):
            print("FAIL(correctness): key order not preserved")
            return 1

        small = build_atlas(2, 30)
        if suggest_all(small, ["zzzz"], limit=5) != {"zzzz": []}:
            print("FAIL(correctness): unmatched fragment must map to []")
            return 1
        if len(suggest_all(small, [""], limit=1000)[""]) != len(small):
            print("FAIL(correctness): empty fragment must match every row")
            return 1
        if len(suggest_all(small, ["bel"], limit=2).get("bel", [])) > 2:
            print("FAIL(correctness): limit not honoured")
            return 1
    except Exception as exc:  # noqa: BLE001
        print("FAIL(correctness): raised %s: %s" % (type(exc).__name__, exc))
        return 1

    # ---- instrumentation, from outside the package -----------------------
    counter = {"n": 0}
    original_init = ladder_mod.PrefixLadder.__init__

    def counted_init(self, entries):
        counter["n"] += 1
        return original_init(self, entries)

    ladder_mod.PrefixLadder.__init__ = counted_init
    try:
        work_atlas = build_atlas(SHARDS, PER_SHARD)
        counter["n"] = 0
        suggest_all(work_atlas, frags, limit=5)
        observed = counter["n"]
    finally:
        ladder_mod.PrefixLadder.__init__ = original_init

    threshold = SHARDS * 2
    print("ladders built: %d (threshold %d, %d shards, %d fragments)"
          % (observed, threshold, SHARDS, len(set(frags))))
    if observed <= threshold:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
