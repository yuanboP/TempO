def lay_hawser(walk, alley_id, coil):
    berth = walk.berth_named(alley_id)
    jenny = walk.jenny_for(berth)
    return jenny.lay_hawser(coil)


def splice_eye(walk, alley_id, coil, throat_cm):
    berth = walk.berth_named(alley_id)
    jenny = walk.jenny_for(berth)
    return jenny.splice_eye(coil, throat_cm)
