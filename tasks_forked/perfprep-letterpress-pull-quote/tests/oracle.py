#!/usr/bin/env python3
"""Grade set_pull_quote: correctness first, then stick constructions."""

from __future__ import annotations

import os
import sys
import traceback

sys.path.insert(0, os.getcwd())


def fail_correctness(detail=""):
    if detail:
        print(detail, file=sys.stderr)
    print("FAIL(correctness)")
    raise SystemExit(0)


def check_functional():
    try:
        from letterpress.copyfit import wrap_copy
        from letterpress.jobs import set_caption, set_headline, set_pull_quote
        from letterpress.shop import Job, Shop
    except Exception:
        traceback.print_exc()
        fail_correctness("import failed")

    shop = Shop()
    job = Job("broadside", 140)

    try:
        slugs = set_pull_quote(shop, job, "Note", "A short body.", "THE EDITOR")
    except Exception:
        traceback.print_exc()
        fail_correctness("set_pull_quote raised")

    if not isinstance(slugs, list) or len(slugs) != 3:
        fail_correctness("expected three slugs for a full quote")

    kicker, body_slug, attr = slugs
    if (kicker.text, kicker.style) != ("Note", "italic"):
        fail_correctness("kicker slug")
    if (body_slug.text, body_slug.style) != ("A short body.", "roman"):
        fail_correctness("body slug")
    if (attr.text, attr.style) != ("THE EDITOR", "smallcaps"):
        fail_correctness("attribution slug")
    for slug in slugs:
        if slug.measure_pts != job.measure_pts:
            fail_correctness("measure_pts")
        if slug.width_pts <= 0:
            fail_correctness("width_pts")

    expected_kicker_w = shop.case.text_width_pts("Note", "italic")
    if abs(kicker.width_pts - expected_kicker_w) > 1e-6:
        fail_correctness("kicker width")

    no_kick = set_pull_quote(shop, job, "", "A short body.", "THE EDITOR")
    if len(no_kick) != 2 or no_kick[0].style != "roman" or no_kick[1].style != "smallcaps":
        fail_correctness("empty kicker")

    no_attr = set_pull_quote(shop, job, "Note", "A short body.", "")
    if len(no_attr) != 2 or no_attr[0].style != "italic" or no_attr[1].style != "roman":
        fail_correctness("empty attribution")

    no_body = set_pull_quote(shop, job, "Note", "", "THE EDITOR")
    if len(no_body) != 2 or [s.style for s in no_body] != ["italic", "smallcaps"]:
        fail_correctness("empty body")

    long_body = (
        "the pressman locks the chase against the stone and pulls a proof "
        "from the tympan after the quoins bite"
    )
    wrapped = wrap_copy(long_body, job.measure_pts, shop.case, "roman")
    if len(wrapped) < 2:
        fail_correctness("fixture body should wrap")
    quoted = set_pull_quote(shop, job, "From the stone", long_body, "THE MAKEUP MAN")
    roman = [s for s in quoted if s.style == "roman"]
    if [s.text for s in roman] != wrapped:
        fail_correctness("body wrapping")
    if quoted[0].style != "italic" or quoted[-1].style != "smallcaps":
        fail_correctness("wrap order")

    head = set_headline(shop, job, "LATE EXTRA")
    cap = set_caption(shop, job, "A caption")
    if head.style != "display" or cap.style != "italic":
        fail_correctness("sibling jobs after pull quote")


def count_workload():
    import letterpress.stick as stick_mod
    from letterpress.copyfit import wrap_copy
    from letterpress.jobs import set_pull_quote
    from letterpress.shop import Job, Shop

    orig = stick_mod.ComposingStick.__init__
    observed = {"n": 0}

    def hooked(self, *args, **kwargs):
        observed["n"] += 1
        return orig(self, *args, **kwargs)

    stick_mod.ComposingStick.__init__ = hooked

    shop = Shop()
    job = Job("forme", 120)
    quotes = [
        (
            "Note",
            "copper thin spaces sit beside the quoins on the stone while the pressman locks the chase",
            "THE STONE HAND",
        ),
        (
            "Proof",
            "a galley of roman type waits under the tympan until the frisket clears the furniture",
            "THE PRESSMAN",
        ),
        (
            "Query",
            "reglets and leading keep the slugs from binding when the forme is planed down",
            "THE COMP",
        ),
        (
            "Mark",
            "the imposing stone takes the chase after the running head and folio have been set",
            "THE MAKEUP MAN",
        ),
        (
            "Take",
            "small caps on the attribution sit below the quoted body once the kicker is italic",
            "THE READER",
        ),
        (
            "Slug",
            "each line of the pull quote must follow the same measure as the surrounding job",
            "THE EDITOR",
        ),
        (
            "Rule",
            "a hanging body wraps against the job measure so the galley can take several slugs",
            "THE FOREMAN",
        ),
        (
            "Cast",
            "display heads and italic captions already travel through the crib under the stone",
            "THE DEVIL",
        ),
    ]

    total_slugs = 0
    for kicker, body, attribution in quotes:
        slugs = set_pull_quote(shop, job, kicker, body, attribution)
        if not slugs:
            fail_correctness("workload returned no slugs")
        total_slugs += len(slugs)
        wrapped = wrap_copy(body, job.measure_pts, shop.case, "roman")
        roman = [s.text for s in slugs if s.style == "roman"]
        if roman != wrapped:
            fail_correctness("workload wrap mismatch")

    if total_slugs < 16:
        fail_correctness("workload too small")

    return observed["n"]


def main():
    check_functional()
    count = count_workload()
    threshold = 4
    print(f"count={count} threshold={threshold}")
    if count <= threshold:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
