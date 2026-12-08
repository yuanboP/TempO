"""Reports produced for the floor supervisor."""

from . import profiles


def press_load_report(ctx, job):
    store = ctx.profiles()
    rows = []
    for form in job.forms:
        curve = store.resolve(job.press_id, form.stock)
        rows.append({"form": form.name, "load": round(curve.at(0.75) * len(form.pages), 4)})
    return rows


def standalone_report(job):
    store = profiles.ProfileStore()
    codes = job.stocks()
    return {
        "job": job.job_id,
        "stocks": codes,
        "peak": max(store.resolve(job.press_id, code).at(1.0) for code in codes),
    }
