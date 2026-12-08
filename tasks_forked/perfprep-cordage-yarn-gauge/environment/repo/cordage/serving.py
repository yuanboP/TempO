def serve_parcel(walk, alley_id, coil, turns):
    berth = walk.berth_named(alley_id)
    jenny = walk.jenny_for(berth)
    return jenny.serve(coil, turns)


def parcel_length_m(coil, turns):
    return round(coil.length_m * (turns / 40.0), 3)
