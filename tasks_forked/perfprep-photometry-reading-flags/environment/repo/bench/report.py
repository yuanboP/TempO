"""Plain text run sheets."""


def render(run):
    lines = ["profile %s" % run.profile.name]
    for index, level in enumerate(run.levels()):
        lines.append("  %02d  %.4f" % (index, level))
    lines.append("span %.4f" % run.span())
    lines.append("drift %.4f" % run.drift_mean())
    return "\n".join(lines)


def render_session(session):
    blocks = [render(run) for run in session.runs]
    return "\n--\n".join(blocks)
