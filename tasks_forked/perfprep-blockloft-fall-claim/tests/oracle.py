import sys
import traceback


def _fail_correctness():
    print("FAIL(correctness)")
    sys.exit(0)


def _functional_gate():
    from blockloft.loft import FallHit, Loft, eligible_purchases
    from blockloft.purchase import Purchase

    loft = Loft("gate")
    loft.hang(Purchase("fore-luff", "luff $n:parts $cheek:sheave on $fall:rope"))
    loft.hang(Purchase("gun", "gun tackle $cheek:sheave [becket] on $fall:rope"))
    loft.hang(Purchase("whip", "single whip $cheek:sheave on $fall:rope"))
    loft.hang(Purchase("watch", "watch (tackle|purchase) $cheek:sheave on $fall:rope"))
    loft.hang(Purchase("plain", "deadeye lanyard"))

    hits = eligible_purchases(loft, "luff 3 lignum on manila")
    if not isinstance(hits, list):
        raise AssertionError("eligible_purchases must return a list")
    if [h.tag for h in hits] != ["fore-luff"]:
        raise AssertionError("unexpected tags for luff fall: %r" % [h.tag for h in hits])
    if hits[0].recipe != "luff $n:parts $cheek:sheave on $fall:rope":
        raise AssertionError("recipe not copied")
    if hits[0].binds != {"n": "3", "cheek": "lignum", "fall": "manila"}:
        raise AssertionError("binds mismatch: %r" % hits[0].binds)
    if not isinstance(hits[0], FallHit):
        raise AssertionError("expected FallHit")
    if not isinstance(hits[0].binds, dict):
        raise AssertionError("binds must be a dict")

    gun_with = eligible_purchases(loft, "gun tackle bronze becket on dacron")
    if [h.tag for h in gun_with] != ["gun"]:
        raise AssertionError("becket form missed gun")
    gun_without = eligible_purchases(loft, "gun tackle bronze on dacron")
    if [h.tag for h in gun_without] != ["gun"]:
        raise AssertionError("plain gun form missed")

    watch_a = eligible_purchases(loft, "watch tackle elm on hemp")
    watch_b = eligible_purchases(loft, "watch purchase elm on hemp")
    if [h.tag for h in watch_a] != ["watch"] or [h.tag for h in watch_b] != ["watch"]:
        raise AssertionError("alternation failed")

    plain = eligible_purchases(loft, "deadeye lanyard")
    if [h.tag for h in plain] != ["plain"] or plain[0].binds != {}:
        raise AssertionError("literal recipe failed")

    none = eligible_purchases(loft, "runner nylon on hide")
    if none != []:
        raise AssertionError("expected empty list, got %r" % none)

    refused = eligible_purchases(loft, "luff 3 oak on manila")
    if refused != []:
        raise AssertionError("kind rejection failed")

    before = [(p.tag, p.recipe, p.station, p.reeve) for p in loft.hung()]
    eligible_purchases(loft, "luff 4 bronze on wire")
    after = [(p.tag, p.recipe, p.station, p.reeve) for p in loft.hung()]
    if before != after:
        raise AssertionError("loft was mutated")

    loft.unhang("fore-luff")
    after_unhang = eligible_purchases(loft, "luff 3 lignum on manila")
    if after_unhang != []:
        raise AssertionError("unhung purchase still claimed")
    loft.hang(Purchase("fore-luff", "luff $n:parts $cheek:sheave on $fall:rope"))

    loft.hang(Purchase("luff-two", "luff $n:parts $cheek:sheave on $fall:rope"))
    both = eligible_purchases(loft, "luff 5 ash on sisal")
    if [h.tag for h in both] != ["fore-luff", "luff-two"]:
        raise AssertionError("hang order not preserved: %r" % [h.tag for h in both])

    hit = both[0]
    hit.binds["n"] = "mutated"
    again = eligible_purchases(loft, "luff 5 ash on sisal")
    if again[0].binds.get("n") != "5":
        raise AssertionError("binds shared mutable identity")


def _wrap_compile():
    import blockloft.reeve as reeve_mod

    orig = reeve_mod.compile_reeve
    box = {"n": 0}

    def wrapped(*args, **kwargs):
        box["n"] += 1
        return orig(*args, **kwargs)

    for mod in list(sys.modules.values()):
        if mod is None:
            continue
        try:
            if getattr(mod, "compile_reeve", None) is orig:
                setattr(mod, "compile_reeve", wrapped)
        except Exception:
            pass
    reeve_mod.compile_reeve = wrapped
    return box


def _workload_loft():
    from blockloft.loft import Loft
    from blockloft.purchase import Purchase

    recipes = [
        "luff $n:parts $cheek:sheave on $fall:rope",
        "gun tackle $cheek:sheave [becket] on $fall:rope",
        "watch (tackle|purchase) $cheek:sheave on $fall:rope",
        "single whip $cheek:sheave on $fall:rope",
        "runner $cheek:sheave on $fall:rope",
        "snatch $cheek:sheave on $fall:rope",
        "double $cheek:sheave [becket] on $fall:rope",
        "triple $cheek:sheave on $fall:rope",
        "fiddle $block:block $cheek:sheave on $fall:rope",
        "violin $block:block on $fall:rope",
        "luff $n:parts $cheek:sheave [becket] on $fall:rope",
        "gun (tackle|purchase) $cheek:sheave on $fall:rope",
        "single $block:block on $fall:rope",
        "deadeye lanyard",
        "span $cheek:sheave to $cheek:sheave on $fall:rope",
        "heel $block:block $n:parts on $fall:rope",
        "cat $block:block $cheek:sheave on $fall:rope",
        "stay (purchase|tackle) $n:parts on $fall:rope",
        "yard $cheek:sheave [becket] on $fall:rope",
        "boom $block:block on $fall:rope",
    ]
    loft = Loft("workload")
    for i, recipe in enumerate(recipes):
        loft.hang(Purchase("P%02d" % i, recipe, station="rail-%d" % i))
    return loft


def main():
    try:
        _functional_gate()
    except NotImplementedError:
        _fail_correctness()
    except Exception:
        traceback.print_exc()
        _fail_correctness()

    from blockloft.loft import eligible_purchases

    loft = _workload_loft()
    box = _wrap_compile()
    eligible_purchases(loft, "luff 3 lignum on manila")
    observed = box["n"]
    threshold = 3
    print("observed=%d threshold=%d" % (observed, threshold))
    if observed <= threshold:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
