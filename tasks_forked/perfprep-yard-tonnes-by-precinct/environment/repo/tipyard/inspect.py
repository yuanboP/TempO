from tipyard.catchment import precinct_of, resolve_origin


def describe_origin(mark):
    rec = resolve_origin(mark)
    if rec is None:
        return {
            "mark": mark,
            "lot": None,
            "precinct": precinct_of(mark),
        }
    return {
        "mark": rec.mark,
        "lot": rec.lot,
        "precinct": rec.precinct,
    }
