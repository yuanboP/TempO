#!/usr/bin/env python3
import sys


def fail_correctness():
    print("FAIL(correctness)")
    sys.exit(0)


def main():
    try:
        from caskloft.form import raise_form as _raise_form
        from caskloft.loft import FormLoft
        from caskloft.order import CaskOrder
        from caskloft.shop import fitting_blanks
        from caskloft.stave import StaveBlank, dress_blank
    except Exception:
        fail_correctness()
        return

    def order_of(gallons, species, char_level=3):
        return CaskOrder(
            gallons=gallons,
            stave_species=species,
            char_level=char_level,
            hoop_count=6,
            heading_mm=22,
            bilge_swell=0.08,
        )

    def blank_of(ticket, form, **overrides):
        body = dict(
            ticket=ticket,
            species=form.species,
            length_mm=form.stave_length_mm + 30,
            width_mm=max(form.min_width_mm, form.notch_span_mm) + 6,
            thickness_mm=form.min_thick_mm + 2,
            moisture_pct=(form.min_moisture + form.max_moisture) / 2.0,
            quarter_sawn=True,
            heartwood=True,
        )
        body.update(overrides)
        return StaveBlank(**body)

    try:
        loft = FormLoft()
        order = order_of(59, "white_oak")
        form = loft.form_for(order)
        good_a = blank_of("A", form)
        good_b = blank_of("B", form, length_mm=form.stave_length_mm + 80)
        short = blank_of("S", form, length_mm=form.stave_length_mm - 12)
        ash = blank_of("W", form, species="ash")
        flat = blank_of("F", form, quarter_sawn=False)
        sap = blank_of("H", form, heartwood=False)
        thin = blank_of("T", form, thickness_mm=form.min_thick_mm - 2)
        wet = blank_of("M", form, moisture_pct=form.max_moisture + 3.0)

        truck = [short, good_a, ash, flat, good_b, sap, thin, wet]
        got = fitting_blanks(loft, order, truck)
        if got != [good_a, good_b]:
            fail_correctness()
            return
        if got[0] is not good_a or got[1] is not good_b:
            fail_correctness()
            return

        if fitting_blanks(loft, order, []) != []:
            fail_correctness()
            return

        none = fitting_blanks(loft, order, [short, ash, flat])
        if none != []:
            fail_correctness()
            return

        only = fitting_blanks(loft, order, [good_b])
        if only != [good_b] or only[0] is not good_b:
            fail_correctness()
            return

        before = list(truck)
        fitting_blanks(loft, order, truck)
        if truck != before:
            fail_correctness()
            return

        chestnut = order_of(30, "chestnut", char_level=1)
        cform = loft.form_for(chestnut)
        c_ok = blank_of(
            "C",
            cform,
            quarter_sawn=False,
            heartwood=False,
        )
        c_short = blank_of(
            "CS",
            cform,
            length_mm=cform.stave_length_mm - 8,
            quarter_sawn=False,
            heartwood=False,
        )
        mixed = fitting_blanks(loft, chestnut, [c_short, c_ok])
        if mixed != [c_ok] or mixed[0] is not c_ok:
            fail_correctness()
            return

        # Cross-check against dress_blank on a form already held by this loft.
        expected = [
            b
            for b in truck
            if dress_blank(form, b).accepted
        ]
        if fitting_blanks(loft, order, truck) != expected:
            fail_correctness()
            return
    except Exception:
        fail_correctness()
        return

    import caskloft.form as form_mod

    real = form_mod.raise_form
    seen = {"n": 0}

    def wrapped(spec):
        seen["n"] += 1
        return real(spec)

    form_mod.raise_form = wrapped

    work_loft = FormLoft()
    work_order = order_of(47, "red_oak", char_level=2)
    seed = real(work_order)
    work_blanks = []
    for i in range(24):
        work_blanks.append(
            blank_of(
                "W%02d" % i,
                seed,
                length_mm=seed.stave_length_mm + 20 + (i % 5),
            )
        )

    try:
        result = fitting_blanks(work_loft, work_order, work_blanks)
    except Exception:
        fail_correctness()
        return

    if result != work_blanks:
        fail_correctness()
        return

    observed = seen["n"]
    threshold = 4
    print("observed=%d threshold=%d" % (observed, threshold))
    if observed <= threshold:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
