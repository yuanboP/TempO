"""Oracle for perfprep-index-stats-precompute."""

import os
import sys
import traceback

sys.path.insert(0, os.getcwd())

THRESHOLD = 3


def fail(kind, note):
    print("NOTE %s" % note)
    print("FAIL(%s)" % kind)
    sys.exit(0)


def main():
    try:
        import quarry.store as store_module
        from quarry import planner
    except Exception:
        traceback.print_exc()
        fail("correctness", "repository does not import")

    if not hasattr(planner, "choose_join_order"):
        fail("correctness", "quarry.planner.choose_join_order is missing")
    choose = planner.choose_join_order
    TableStore = store_module.TableStore

    # ---- functional gate ----
    store = TableStore()
    store.load("events", ["event_id", "region", "device"],
               [(i, "r%d" % (i % 3), "d%d" % (i % 6)) for i in range(60)])
    store.load("regions", ["region", "region_name"],
               [("r%d" % i, "name%d" % i) for i in range(12)])
    store.load("devices", ["device", "vendor"],
               [("d%d" % i, "v%d" % (i % 4)) for i in range(8)])

    c1 = ("events", "region", "regions", "region")        # min(3, 12)  = 3
    c2 = ("events", "device", "devices", "device")        # min(6, 8)   = 6
    c3 = ("regions", "region_name", "devices", "vendor")  # min(12, 4)  = 4
    c4 = ("devices", "vendor", "events", "event_id")      # min(4, 60)  = 4

    candidates = [c2, c3, c1, c4]
    snapshot = list(candidates)
    try:
        ranked = choose(store, candidates)
    except Exception:
        traceback.print_exc()
        fail("correctness", "choose_join_order raised on valid input")
    if ranked != [c1, c3, c4, c2]:
        fail("correctness", "wrong ranking: %r" % (ranked,))
    if candidates != snapshot:
        fail("correctness", "input list was modified")
    try:
        if choose(store, []) != []:
            fail("correctness", "empty candidate list must return []")
    except Exception:
        traceback.print_exc()
        fail("correctness", "choose_join_order raised on an empty list")
    for bad in [("ghost", "region", "regions", "region"),
                ("events", "ghost", "regions", "region"),
                ("events", "region", "regions", "ghost")]:
        try:
            choose(store, [bad])
        except KeyError:
            continue
        except Exception:
            traceback.print_exc()
            fail("correctness", "expected KeyError for %r" % (bad,))
        fail("correctness", "expected KeyError for %r" % (bad,))
    print("NOTE functional gate passed")

    # ---- cost gate ----
    cost_store = TableStore()
    for i in range(12):
        cost_store.load("t%d" % i, ["j", "x"],
                        [((r * (i + 1)) % (5 + i), r % (3 + i)) for r in range(400)])
    cost_candidates = [("t%d" % i, "j", "t%d" % ((i + 5) % 12), "j") for i in range(12)]
    cost_candidates += [("t%d" % i, "x", "t%d" % ((i + 3) % 12), "x") for i in range(8)]

    reads = {"n": 0}
    real_column = TableStore.column
    real_rows = TableStore.rows

    def counted_column(self, name, column):
        reads["n"] += 1
        return real_column(self, name, column)

    def counted_rows(self, name):
        reads["n"] += 1
        return real_rows(self, name)

    TableStore.column = counted_column
    TableStore.rows = counted_rows
    try:
        ranked = choose(cost_store, list(cost_candidates))
    except Exception:
        traceback.print_exc()
        fail("correctness", "choose_join_order raised during the large run")
    finally:
        TableStore.column = real_column
        TableStore.rows = real_rows

    if sorted(ranked) != sorted(cost_candidates):
        fail("correctness", "large run did not return the same candidates")

    print("NOTE column reads during choose_join_order: %d" % reads["n"])
    print("NOTE threshold: %d" % THRESHOLD)
    if reads["n"] > THRESHOLD:
        print("FAIL(regressed)")
    else:
        print("PASS(efficient)")


if __name__ == "__main__":
    main()
