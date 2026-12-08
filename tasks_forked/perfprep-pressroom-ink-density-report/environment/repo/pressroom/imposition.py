"""Form planning."""

from . import stock as stock_mod


def plan_forms(ctx, job):
    store = ctx.profiles()
    plans = []
    for form in job.forms:
        curve = store.resolve(job.press_id, form.stock)
        caliper = stock_mod.grade(form.stock)["caliper"]
        plans.append(
            {
                "form": form.name,
                "pages": len(form.pages),
                "shim": round(caliper * len(form.pages) * curve.at(0.5), 4),
            }
        )
    return plans
