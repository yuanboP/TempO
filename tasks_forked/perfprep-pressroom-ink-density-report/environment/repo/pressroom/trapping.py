"""Trap width calculation."""


def trap_widths(ctx, job):
    store = ctx.profiles()
    widths = []
    for page in job.pages:
        curve = store.resolve(job.press_id, page.stock)
        widths.append(round(0.08 + curve.at(page.coverage) * 0.05, 5))
    return widths
