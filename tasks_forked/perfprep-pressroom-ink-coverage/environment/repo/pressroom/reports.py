"""Reports the estimating desk pulls off a job ticket."""

from .jobs import Job


def job_totals(job):
    """Sheet count and cell count for a job."""
    cells = sum(len(sheet.cells) for sheet in job.sheets)
    return {"ticket": job.ticket, "sheets": len(job.sheets), "cells": cells}


def sheet_manifest(job):
    """One line per sheet: name, profile, how many cells carry ink."""
    return [
        {"sheet": s.name, "profile": s.profile, "cells": len(s.cells)}
        for s in job.sheets
    ]


def profile_split(job):
    """How many sheets run on each profile."""
    split = {}
    for sheet in job.sheets:
        split[sheet.profile] = split.get(sheet.profile, 0) + 1
    return dict(sorted(split.items()))


def is_single_profile(job):
    return isinstance(job, Job) and len(job.profiles_used()) <= 1
