def draught_by_pool(log):
    muster = log.muster("pool")
    return muster.total("draught")


def wait_by_flag(log):
    muster = log.muster("flag")
    return muster.peak("wait_min")


def cargo_by_pool(log):
    muster = log.muster("pool")
    return muster.total("cargo_t")


def occupancy(log, key):
    muster = log.muster(key)
    return muster.count()


def peak_draught_members(log, mark):
    muster = log.muster("pool")
    members = muster.members(mark)
    if not members:
        return []
    peak = max(p.draught for p in members)
    return [p for p in members if p.draught == peak]
