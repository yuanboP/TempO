from oast.intake import take_in


def sew_pockets(slip_text, house="main"):
    intake = take_in(slip_text, house=house)
    return intake.pocket_tally()
